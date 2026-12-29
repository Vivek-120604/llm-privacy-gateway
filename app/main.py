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
from fastapi import FastAPI, HTTPException, Header
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.engine.audit import Audit
from app.engine.providers import MODELS, ProviderError, generate
from app.engine.resolver import ToolCall, resolve

from app.engine.groq import EXPECTED, MODEL, GroqDemo
from app.engine.detector import Detector
from app.engine.erasure import erase
from app.engine.vault import TOKEN, Vault, restore, tokenize

TITLE = "ShieldProxy — Zero-PII LLM Privacy Gateway"
TAGLINE = "Fail-closed, multi-region LLM privacy gateway (`US-HIPAA` · `UK/EU-GDPR` · `IN-DPDP`)"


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
    async with httpx.AsyncClient(timeout=8, trust_env=False) as client:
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
    *,
    live=False,
    redis_url=None,
    key=None,
    mode="auto",
    model="mock",
    instance=None,
    groq_key=None,
):
    if live and (not redis_url or not key or len(key) < 32 or model == "mock"):
        raise RuntimeError("live mode requires Redis, gateway credential and model")
    if live and not redis_url.startswith("rediss://"):
        raise RuntimeError("live Redis requires TLS")
    api = instance if instance is not None else FastAPI()
    api.title = TITLE
    api.description = TAGLINE
    state = api.state
    state.detector = Detector("hybrid" if live else mode)
    state.vault = Vault(redis_url)
    state.audit = Audit()
    state.upstream = provider if live else echo
    state.groq = GroqDemo(groq_key) if groq_key and not live else None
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
            async with asyncio.timeout(9):
                response = await call_next(request)
                response.headers["Cache-Control"] = "no-store"
                response.headers["Referrer-Policy"] = "no-referrer"
                return response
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
            "demo": "disabled" if live else "mock",
            "providers": ["regional"] if live else ["mock", "gemini", "groq"],
        }

    @api.get("/v1/audit/summary")
    async def summary():
        return state.audit.summary()

    @api.get("/v1/audit/logs")
    async def audit_logs():
        return {"events": state.audit.recent()}

    @api.post("/v1/tools/resolve")
    async def resolve_tool(call: ToolCall, subject: str = Header(alias="X-User-Id")):
        if not valid_id(subject):
            raise HTTPException(400, "invalid subject")
        start = time.perf_counter()
        try:
            record = await state.vault.run(state.vault.read, subject)
            receipt = resolve(record, call)
            if (
                receipt
                and await state.vault.run(state.vault.generation, subject)
                != record["generation"]
            ):
                receipt = None
        except Exception:
            state.audit.record("IN-DPDP", "PAN", "blocked", start)
            raise HTTPException(503, "resolution unavailable") from None
        if not receipt:
            raise HTTPException(404, "mapping unavailable or expired")
        state.audit.record("IN-DPDP", "PAN", "resolved", start)
        return {"receipt": receipt}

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
    async def chat(
        body: Chat,
        selected: Literal["mock", "gemini", "groq"] | None = Header(
            None, alias="X-Upstream-Provider"
        ),
        upstream_key: str | None = Header(
            None, alias="X-Upstream-Api-Key", include_in_schema=False
        ),
        region: str | None = Header(None, alias="X-Region-Policy"),
        user: str | None = Header(None, alias="X-User-Id"),
        consent: str | None = Header(None, alias="X-Consent-Purpose"),
    ):
        """Route text chat. Optional X-Upstream-Api-Key is used for this request only."""
        route = selected or (
            body.model if body.model in MODELS else ("regional" if live else "mock")
        )
        if live and route != "regional":
            raise HTTPException(400, "regional routing required")
        if upstream_key and route not in MODELS:
            raise HTTPException(400, "select Gemini or Groq before supplying a key")
        scope = "chatcmpl-" + uuid.uuid4().hex
        start = time.perf_counter()
        policy = region or ""
        subject = user or ""
        purpose = consent or ""
        if (
            policy not in state.detector.packs
            or not valid_id(subject)
            or not valid_id(purpose)
        ):
            raise HTTPException(400, "invalid policy, subject or purpose")
        texts = [m.content for m in body.messages]
        if (
            body.model not in {model, route, MODELS.get(route)}
            or sum(map(len, texts)) > 32000
            or any(TOKEN.search(t) for t in texts)
        ):
            raise HTTPException(400, "unsupported input")
        try:
            generation = await state.vault.run(state.vault.begin, subject)
            hits = await asyncio.wait_for(detect(policy, texts), state.timeout)
            masked, mapping = tokenize(texts, hits)
            verified = len(texts) == 1 and texts[0] == SAMPLES.get(policy)
            if verified and masked[0] != EXPECTED[policy]:
                raise ValueError("incomplete masking")
            payload = body.model_dump(exclude_none=True)
            for msg, text in zip(payload["messages"], masked, strict=True):
                msg["content"] = text
            await state.vault.run(
                state.vault.save, subject, policy, purpose, mapping, generation, scope
            )
            for batch in hits:
                for hit in batch:
                    state.audit.record(policy, hit.kind, "masked", start)
        except Exception:
            state.audit.record(policy, None, "blocked", start)
            raise HTTPException(503, "privacy processing unavailable") from None
        try:
            if route in MODELS:
                # Keep unauthenticated public deployments from spending server quota on arbitrary text.
                allow_env = bool(
                    key
                    or not os.getenv("VERCEL")
                    or (verified and body.messages[0].role == "user")
                )
                answer = await asyncio.wait_for(
                    generate(route, payload, upstream_key, allow_env=allow_env), 8
                )
            else:
                answer = await asyncio.wait_for(state.upstream(policy, payload), 8)
            if not isinstance(answer, str):
                raise ValueError("invalid response")
        except ProviderError as exc:
            state.audit.record(policy, None, "upstream_error", start)
            details = {
                400: "Check provider key or message format. Custom public prompts require BYOK.",
                401: "Provider rejected the key.",
                429: "Provider quota reached. Retry later or use Mock.",
                503: "Provider unavailable. Please retry.",
            }
            raise HTTPException(exc.status, details[exc.status]) from None
        except (TimeoutError, httpx.TimeoutException):
            state.audit.record(policy, None, "upstream_error", start)
            raise HTTPException(503, "provider timed out") from None
        except Exception:
            state.audit.record(policy, None, "upstream_error", start)
            raise HTTPException(
                503 if route in MODELS else 502, "upstream unavailable"
            ) from None
        try:
            if await state.vault.run(state.vault.generation, subject) != generation:
                raise RuntimeError("erased")
            content = restore(answer, mapping)
        except Exception:
            state.audit.record(policy, None, "blocked", start)
            raise HTTPException(503, "privacy state unavailable") from None
        state.audit.record(policy, None, "completed", start)
        return {
            "id": scope,
            "object": "chat.completion",
            "created": int(time.time()),
            "model": MODELS.get(route, model),
            "shieldproxy": {
                "provider": route,
                "policy": policy,
                "masked": masked,
                "verified_sample": verified,
                "entities": sum(map(len, hits)),
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            },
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
        async def demo(policy: str, preview: bool = False):
            if policy not in SAMPLES:
                raise HTTPException(404, "unknown sample")
            start = time.perf_counter()
            original = SAMPLES[policy]
            try:
                hits = await asyncio.wait_for(detect(policy, [original]), state.timeout)
                masked, mapping = tokenize([original], hits)
                if masked[0] != EXPECTED[policy]:
                    raise ValueError("incomplete masking")
            except Exception:
                state.audit.record(policy, None, "blocked", start)
                raise HTTPException(503, "demo unavailable") from None
            cached = False
            use_groq = bool(state.groq and not preview)
            answer = masked[0]
            if use_groq:
                try:
                    answer, cached = await asyncio.wait_for(
                        state.groq.generate(policy, masked[0]), 8
                    )
                except Exception:
                    state.audit.record(policy, None, "upstream_error", start)
                    raise HTTPException(502, "Groq reply unavailable") from None
            restored = restore(answer, mapping)
            state.audit.record(policy, None, "demo", start)
            return dict(
                provider="groq" if use_groq else "mock",
                groq_enabled=bool(state.groq),
                model=MODEL if use_groq else None,
                cached=cached,
                reply=answer,
                original=original,
                masked=masked[0],
                restored=restored,
                entities=len(hits[0]),
                mode=state.detector.mode,
            )

    return api


if os.getenv("GATEWAY_MODE", "mock") not in {"live", "mock"}:
    raise RuntimeError("invalid gateway mode")

app = FastAPI(title=TITLE, description=TAGLINE)
create_app(
    instance=app,
    groq_key=os.getenv("GROQ_API_KEY", "").strip(),
    live=os.getenv("GATEWAY_MODE") == "live",
    redis_url=os.getenv("REDIS_URL"),
    key=os.getenv("GATEWAY_KEY"),
    model=os.getenv("GATEWAY_MODEL", "mock"),
)
