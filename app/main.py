import asyncio
import logging
import os
import re
import secrets
import time
import uuid
from typing import Literal
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.engine.audit import Audit
from app.engine.detector import Detector
from app.engine.erasure import erase
from app.engine.vault import TOKEN, Vault, restore, tokenize

for name in (
    "uvicorn.access",
    "httpx",
    "httpcore",
    "presidio-analyzer",
    "presidio_analyzer",
):
    logging.getLogger(name).disabled = True


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant", "system", "developer"]
    content: str = Field(min_length=1, max_length=16000)


class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid")
    messages: list[Message] = Field(min_length=1, max_length=32)
    model: str = "mock"
    temperature: float | None = Field(None, ge=0, le=2)
    max_tokens: int | None = Field(None, gt=0, le=8192)
    stream: Literal[False] = False


async def echo(policy, payload):
    return payload["messages"][-1]["content"]


async def provider(policy, payload):
    prefix = policy.replace("-", "_")
    url = os.environ[prefix + "_URL"]
    if not url.startswith("https://"):
        raise ValueError("HTTPS required")
    async with httpx.AsyncClient(timeout=25, trust_env=False) as client:
        response = await client.post(
            url,
            json=payload,
            headers={"Authorization": "Bearer " + os.environ[prefix + "_KEY"]},
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]


def valid_id(value):
    return re.fullmatch(r"[A-Za-z0-9_-]{1,80}", value)


SAMPLES = {
    "IN-DPDP": "Bhai, PAN ABCPD1234K aur UPI demo@okbank verify kar do.",
    "EU-GDPR": "Please confirm IBAN DE89 3704 0044 0532 0130 00 for demo@example.test.",
    "US-HIPAA": "Patient MRN-123456, DOB 03/22/1985. Call (202) 555-0100.",
}


def create_app(
    *, live=False, redis_url=None, key=None, mode="auto", model="mock", instance=None
):
    if live and (not redis_url or not key or len(key) < 32 or model == "mock"):
        raise RuntimeError("live mode requires Redis, gateway credential and model")
    if live and not redis_url.startswith("rediss://"):
        raise RuntimeError("live Redis requires TLS")
    api = instance if instance is not None else FastAPI()
    state = api.state
    state.detector = Detector("hybrid" if live else mode)
    state.vault = Vault(redis_url)
    state.audit = Audit()
    state.upstream = provider if live else echo
    state.timeout = 1.0
    state.slots = asyncio.Semaphore(8)

    @api.middleware("http")
    async def guard(request, call_next):
        if (
            request.url.path != "/health"
            and key
            and not secrets.compare_digest(
                request.headers.get("authorization", "").encode(),
                ("Bearer " + key).encode(),
            )
        ):
            return JSONResponse({"detail": "unauthorized"}, 401)
        try:
            return await call_next(request)
        except Exception:
            return JSONResponse({"detail": "unavailable"}, 503)

    @api.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "invalid request"}, 422)

    @api.get("/", include_in_schema=False)
    async def index():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @api.get("/health")
    async def health():
        return {
            "status": "ok",
            "detector": state.detector.mode,
            "upstream": "live" if live else "mock",
        }

    @api.get("/v1/audit/summary")
    async def summary():
        return state.audit.summary()

    @api.delete("/v1/users/{user_id}/data")
    async def remove(user_id: str):
        if not valid_id(user_id):
            raise HTTPException(400, "invalid subject")
        start = time.perf_counter()
        try:
            result = await state.vault.run(erase, state.vault, user_id)
        except Exception:
            state.audit.record(None, None, "erase_failed", start)
            raise HTTPException(503, "erasure unavailable") from None
        state.audit.record(None, None, "erased", start)
        return result

    async def detect(policy, texts):
        async with state.slots:
            return await asyncio.to_thread(
                lambda: [state.detector.detect(policy, t) for t in texts]
            )

    @api.post("/v1/chat/completions")
    async def chat(body: Chat, request: Request):
        start = time.perf_counter()
        policy = request.headers.get("x-region-policy", "")
        subject = request.headers.get("x-user-id", "")
        purpose = request.headers.get("x-consent-purpose", "")
        if (
            policy not in state.detector.packs
            or not valid_id(subject)
            or not valid_id(purpose)
        ):
            raise HTTPException(400, "invalid policy, subject or purpose")
        texts = [m.content for m in body.messages]
        if (
            body.model != model
            or sum(map(len, texts)) > 32000
            or any(TOKEN.search(t) for t in texts)
        ):
            raise HTTPException(400, "unsupported input")
        try:
            generation = await state.vault.run(state.vault.begin, subject)
            hits = await asyncio.wait_for(detect(policy, texts), state.timeout)
            masked, mapping = tokenize(texts, hits)
            payload = body.model_dump(exclude_none=True)
            for msg, text in zip(payload["messages"], masked, strict=True):
                msg["content"] = text
            await state.vault.run(
                state.vault.save, subject, policy, purpose, mapping, generation
            )
            for batch in hits:
                for hit in batch:
                    state.audit.record(policy, hit.kind, "masked", start)
        except Exception:
            state.audit.record(policy, None, "blocked", start)
            raise HTTPException(503, "privacy processing unavailable") from None
        try:
            answer = await asyncio.wait_for(state.upstream(policy, payload), 30)
            if not isinstance(answer, str):
                raise ValueError("invalid response")
        except Exception:
            state.audit.record(policy, None, "upstream_error", start)
            raise HTTPException(502, "upstream unavailable") from None
        try:
            if await state.vault.run(state.vault.generation, subject) != generation:
                raise RuntimeError("erased")
            content = restore(answer, mapping)
        except Exception:
            state.audit.record(policy, None, "blocked", start)
            raise HTTPException(503, "privacy state unavailable") from None
        state.audit.record(policy, None, "completed", start)
        return {
            "id": "chatcmpl-" + uuid.uuid4().hex,
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
        }

    if not live:

        @api.post("/demo/{policy}")
        async def demo(policy: str):
            if policy not in SAMPLES:
                raise HTTPException(404, "unknown sample")
            start = time.perf_counter()
            original = SAMPLES[policy]
            try:
                hits = await asyncio.wait_for(detect(policy, [original]), state.timeout)
                masked, mapping = tokenize([original], hits)
                answer = await echo(
                    policy, {"messages": [{"role": "user", "content": masked[0]}]}
                )
                restored = restore(answer, mapping)
            except Exception:
                state.audit.record(policy, None, "blocked", start)
                raise HTTPException(503, "demo unavailable") from None
            state.audit.record(policy, None, "demo", start)
            return dict(
                original=original,
                masked=masked[0],
                restored=restored,
                entities=len(hits[0]),
                mode=state.detector.mode,
            )

    return api


if os.getenv("GATEWAY_MODE", "mock") not in {"live", "mock"}:
    raise RuntimeError("invalid gateway mode")

app = FastAPI(title="LLM Privacy Gateway")
create_app(
    instance=app,
    live=os.getenv("GATEWAY_MODE") == "live",
    redis_url=os.getenv("REDIS_URL"),
    key=os.getenv("GATEWAY_KEY"),
    model=os.getenv("GATEWAY_MODEL", "mock"),
)
