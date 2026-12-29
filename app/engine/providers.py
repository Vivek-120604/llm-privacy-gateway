"""Provider adapters take already-tokenized chat messages only."""

import os

import httpx

from .groq import ENDPOINT, MODEL

GEMINI_MODEL = "gemini-3.1-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
MODELS = {"gemini": GEMINI_MODEL, "groq": MODEL}
RULE = (
    "Keep all placeholders like <EMAIL_1> exactly as written. "
    "Use them in your response. Never guess their original values."
)


class ProviderError(Exception):
    def __init__(self, status):
        self.status = status


def gemini_payload(payload):
    instructions = [{"text": RULE}]
    contents = []
    for msg in payload["messages"]:
        part = {"text": msg["content"]}
        if msg["role"] in {"system", "developer"}:
            instructions.append(part)
        else:
            role = "model" if msg["role"] == "assistant" else "user"
            if contents and contents[-1]["role"] == role:
                contents[-1]["parts"].append(part)
            else:
                contents.append({"role": role, "parts": [part]})
    if not contents or contents[0]["role"] != "user":
        raise ProviderError(400)
    return {
        "systemInstruction": {"parts": instructions},
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": payload.get("max_tokens", 768),
            "temperature": payload.get("temperature", 1),
        },
    }


async def generate(name, payload, byok, *, allow_env=True):
    key = byok or (os.getenv(name.upper() + "_API_KEY", "") if allow_env else "")
    if not key or not key.isascii() or not key.isprintable() or len(key) > 1024:
        raise ProviderError(400)
    if name == "gemini":
        url = GEMINI_URL
        headers = {"x-goog-api-key": key}
        body = gemini_payload(payload)
    elif name == "groq":
        url = ENDPOINT
        headers = {"Authorization": "Bearer " + key}
        body = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": RULE},
                *[
                    {
                        "role": "system" if m["role"] == "developer" else m["role"],
                        "content": m["content"],
                    }
                    for m in payload["messages"]
                ],
            ],
            "temperature": payload.get("temperature", 0.2),
            "reasoning_effort": "low",
            "max_completion_tokens": payload.get("max_tokens", 768),
        }
    else:
        raise ProviderError(400)
    async with httpx.AsyncClient(
        timeout=8, trust_env=False, follow_redirects=False
    ) as client:
        response = await client.post(url, headers=headers, json=body)
    if response.status_code == 429:
        raise ProviderError(429)
    if response.status_code in {401, 403}:
        raise ProviderError(401)
    if response.status_code != 200:
        raise ProviderError(503)
    data = response.json()
    if name == "gemini":
        candidate = data["candidates"][0]
        if candidate.get("finishReason", "STOP") != "STOP":
            raise ProviderError(503)
        answer = "".join(
            p["text"] for p in candidate["content"]["parts"] if not p.get("thought")
        )
    else:
        choice = data["choices"][0]
        if choice.get("finish_reason", "stop") != "stop":
            raise ProviderError(503)
        answer = choice["message"]["content"]
    if not isinstance(answer, str) or not answer.strip() or key in answer:
        raise ProviderError(503)
    return answer
