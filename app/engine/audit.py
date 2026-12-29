import json
import logging
import threading
from collections import Counter, deque
from datetime import datetime, timezone
from time import perf_counter

logger = logging.getLogger("privacy.audit")
logger.setLevel(logging.INFO)
if not logger.hasHandlers():
    logger.addHandler(logging.StreamHandler())


class Audit:
    def __init__(self):
        self.counts = Counter()
        self.events = deque(maxlen=100)
        self.lock = threading.Lock()

    def record(self, policy, kind, action, start):
        event = dict(
            policy=policy,
            entity_type=kind,
            action=action,
            latency_ms=round((perf_counter() - start) * 1000, 4),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        with self.lock:
            self.counts[action] += 1
            self.events.appendleft(event)
        logger.info(json.dumps(event))

    def summary(self):
        with self.lock:
            return dict(self.counts)

    def recent(self):
        with self.lock:
            return list(self.events)
