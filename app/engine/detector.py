import re
from pathlib import Path
from typing import NamedTuple

import yaml


class Span(NamedTuple):
    start: int
    end: int
    kind: str


def load_packs(directory=Path(__file__).parents[1] / "policies"):
    packs = {}
    for path in sorted(directory.glob("*.yaml")):
        data = yaml.safe_load(path.read_text())
        name = data["policy"]
        if (
            name in packs
            or not re.fullmatch("[A-Z]{2}-[A-Z]+", name)
            or not data["entities"]
        ):
            raise ValueError("invalid policy")
        rules = {}
        for kind, expression in data["entities"].items():
            pattern = re.compile(expression, re.I)
            if not re.fullmatch("[A-Z_]+", kind) or pattern.search(""):
                raise ValueError("invalid rule")
            rules[kind] = pattern
        packs[name] = rules
    if not packs:
        raise ValueError("missing policies")
    return packs


class Detector:
    def __init__(self, mode="auto"):
        self.packs = load_packs()
        self.recognizers = {}
        if mode == "regex":
            return
        if mode not in {"auto", "hybrid"}:
            raise ValueError("invalid detector mode")
        try:
            from presidio_analyzer import Pattern, PatternRecognizer
        except ModuleNotFoundError as exc:
            if exc.name == "presidio_analyzer" and mode == "auto":
                return
            raise
        for policy, rules in self.packs.items():
            self.recognizers[policy] = [
                PatternRecognizer(
                    supported_entity=kind, patterns=[Pattern(kind, rx.pattern, 0.85)]
                )
                for kind, rx in rules.items()
            ]

    @property
    def mode(self):
        return "hybrid" if self.recognizers else "regex"

    def detect(self, policy, text):
        # Preserve original offsets while normalizing noisy punctuation.
        clean = text.translate(str.maketrans("–—‑−\u00a0", "---- "))
        candidates = set()
        for recognizer in self.recognizers.get(policy, ()):
            for hit in recognizer.analyze(text=text, entities=list(self.packs[policy])):
                candidates.add(Span(hit.start, hit.end, hit.entity_type))
        for kind, rx in self.packs[policy].items():
            candidates.update(
                Span(m.start(), m.end(), kind) for m in rx.finditer(clean)
            )
        # Union partial overlaps. Dropping a shorter hit can leak its suffix.
        result = []
        for span in sorted(candidates, key=lambda s: (s.start, -s.end, s.kind)):
            if result and span.start < result[-1].end:
                prev = result[-1]
                if span.end > prev.end:
                    result[-1] = Span(prev.start, span.end, "PII")
            else:
                result.append(span)
        return result
