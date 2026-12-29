"""Legacy cached demo is restricted to these three fully masked demo messages."""

import asyncio
import time
from collections import Counter

import httpx

from .vault import TOKEN

MODEL = "openai/gpt-oss-20b"
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
EXPECTED = {
    "IN-DPDP": "Bhai, PAN <PAN_1> aur UPI <UPI_1> verify kar do.",
    "EU-GDPR": "Please confirm IBAN <IBAN_1> for <EMAIL_1>.",
    "US-HIPAA": "Patient <MRN_1>, DOB <DOB_1>. Call <PHONE_1>.",
}
INSTRUCTION = (
    "Rewrite the message as a polite, concise English request for a colleague. "
    "Return just the rewritten request. Include every angle-bracket placeholder "
    "exactly once, verbatim, including underscores, numbers and brackets. "
    "Do not add details, give advice or claim to have completed any action."
)


class GroqDemo:
    def __init__(self, key):
        self.key = key
        self.locks = {policy: asyncio.Lock() for policy in EXPECTED}
        self.cache = {}
        self.retry_after = {}

    async def generate(self, policy, masked):
        if masked != EXPECTED[policy]:
            raise ValueError("incomplete masking")
        async with self.locks[policy]:
            now = time.monotonic()
            expires, cached = self.cache.get(policy, (0, None))
            if now < expires:
                return cached, True
            if now < self.retry_after.get(policy, 0):
                raise RuntimeError("cooldown")
            self.retry_after[policy] = now + 20
            async with httpx.AsyncClient(timeout=8, trust_env=False) as client:
                response = await client.post(
                    ENDPOINT,
                    headers={"Authorization": "Bearer " + self.key},
                    json={
                        "model": MODEL,
                        "messages": [
                            {"role": "system", "content": INSTRUCTION},
                            {"role": "user", "content": masked},
                        ],
                        "reasoning_effort": "low",
                        "max_completion_tokens": 512,
                        "temperature": 0,
                    },
                )
                response.raise_for_status()
                choice = response.json()["choices"][0]
                answer = choice["message"]["content"]
                if (
                    choice["finish_reason"] != "stop"
                    or not isinstance(answer, str)
                    or Counter(TOKEN.findall(answer)) != Counter(TOKEN.findall(masked))
                ):
                    raise ValueError("invalid response")
                self.cache[policy] = (time.monotonic() + 3600, answer)
                return answer, False
