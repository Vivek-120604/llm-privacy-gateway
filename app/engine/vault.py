import asyncio
import secrets
import hashlib
import json
import re
import threading
from collections import Counter
from copy import deepcopy

TOKEN = re.compile(r"<[A-Z_]+_\d+>")


def tokenize(texts, batches):
    values = {}
    counts = Counter()
    masked = []
    for text, hits in zip(texts, batches, strict=True):
        cursor = 0
        pieces = []
        for start, end, kind in hits:
            if not cursor <= start < end <= len(text):
                raise ValueError("invalid span")
            key = (kind, text[start:end])
            if key not in values:
                counts[kind] += 1
                values[key] = f"<{kind}_{counts[kind]}>"
            pieces.extend([text[cursor:start], values[key]])
            cursor = end
        masked.append("".join(pieces) + text[cursor:])
    return masked, {token: value for (_, value), token in values.items()}


def restore(text, mapping):
    return TOKEN.sub(lambda m: mapping.get(m[0], m[0]), text)


class Vault:
    """One aggregate per subject. Only the latest mapping is retained."""

    def __init__(self, url=None):
        self.memory = {}
        self.lock = threading.Lock()
        self.client = None
        if url:
            import redis

            self.client = redis.Redis.from_url(
                url, socket_timeout=2, socket_connect_timeout=2
            )
            self.client.ping()

    @staticmethod
    def key(user):
        return "gateway:v1:" + hashlib.sha256(user.encode()).hexdigest()

    def read(self, user):
        key = self.key(user)
        if self.client is not None:
            return json.loads(self.client.get(key) or "{}")
        with self.lock:
            return deepcopy(self.memory.get(key, {}))

    async def run(self, operation, *args):
        # Only network operations need a thread handoff.
        if self.client is not None:
            return await asyncio.to_thread(operation, *args)
        return operation(*args)

    def generation(self, user):
        if self.client is not None:
            return self.read(user).get("generation")
        with self.lock:
            return self.memory.get(self.key(user), {}).get("generation")

    def begin(self, user):
        """Bind pending work to a generation that DEL invalidates."""
        key = self.key(user)
        seed = {"generation": secrets.token_hex(16)}
        if self.client is not None:
            self.client.set(key, json.dumps(seed), nx=True, ex=3600)
            return self.read(user)["generation"]
        with self.lock:
            return self.memory.setdefault(key, seed)["generation"]

    def save(self, user, policy, purpose, mapping, generation, scope=None):
        key = self.key(user)

        def update(state):
            if state.get("generation") != generation:
                raise RuntimeError("subject erased or expired")
            history = state.get("history", [])
            history.append({"policy": policy, "entities": len(mapping)})
            return {
                "generation": generation,
                "history": history[-100:],
                "consent": purpose,
                "mappings": mapping,
                "scope": scope,
                "policy": policy,
            }

        if self.client is None:
            with self.lock:
                self.memory[key] = update(self.memory.get(key, {}))
            return
        from redis.exceptions import WatchError

        with self.client.pipeline() as pipe:
            for _ in range(5):
                try:
                    pipe.watch(key)
                    state = update(json.loads(pipe.get(key) or "{}"))
                    pipe.multi()
                    pipe.set(key, json.dumps(state), ex=3600)
                    pipe.execute()
                    return
                except WatchError:
                    continue
        raise RuntimeError("state contention")

    def delete(self, user):
        key = self.key(user)
        if self.client is not None:
            self.client.delete(key)
        else:
            with self.lock:
                self.memory.pop(key, None)
