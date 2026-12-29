"""Held-out streaming evaluation. No raw documents, IDs or examples are written."""

import argparse
import ast
import contextlib
import json
import logging
import math
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from importlib.util import find_spec
from itertools import islice
from pathlib import Path
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.engine.detector import Detector  # noqa: E402

OUT = ROOT / "eval" / "REAL_BENCHMARK.md"
SOURCES = {
    "indic": ("CobuildX-AI/IndicPIIDetX", ("IN-DPDP",)),
    "nemotron": ("nvidia/Nemotron-PII", ("EU-GDPR", "US-HIPAA")),
}
# Map equivalent names only. Every other category remains in the score.
ALIASES = {
    "EMAIL_ADDRESS": "EMAIL",
    "E_MAIL": "EMAIL",
    "PHONE_NUMBER": "PHONE",
    "TELEPHONE_NUMBER": "PHONE",
    "MOBILE_NUMBER": "PHONE",
    "IP_ADDRESS": "IP",
    "IBAN_CODE": "IBAN",
    "IBAN_NUMBER": "IBAN",
    "VAT_NUMBER": "VAT",
    "US_SSN": "SSN",
    "SOCIAL_SECURITY_NUMBER": "SSN",
    "US_SOCIAL_SECURITY_NUMBER": "SSN",
    "MEDICAL_RECORD_NUMBER": "MRN",
    "DATE_OF_BIRTH": "DOB",
    "BIRTH_DATE": "DOB",
    "BANK": "BANK_ACCOUNT",
    "BANK_ACCOUNT_NUMBER": "BANK_ACCOUNT",
    "US_BANK_NUMBER": "BANK_ACCOUNT",
    "UPI": "UPI_ID",
    "IN_AADHAAR": "AADHAAR",
    "IN_PAN": "PAN",
    "IN_VEHICLE_REGISTRATION": "VEHICLE_REG",
    "IN_PASSPORT": "PASSPORT",
    "IN_VOTER": "VOTER_ID",
    "CREDIT_CARD": "PAYMENT_CARD",
    "PERSON_NAME": "PERSON",
    "FULL_NAME": "PERSON",
    "CREDIT_CARD_NUMBER": "PAYMENT_CARD",
}


def label(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z][A-Za-z0-9 ._/-]{0,90}", value
    ):
        raise ValueError("unexpected label format")
    token = re.sub("[^A-Z0-9]+", "_", value.upper()).strip("_")
    return ALIASES.get(token, token)


def stream(name):
    from datasets import load_dataset

    opts = {"data_files": {"test": "data/test.jsonl"}} if name == "indic" else {}
    return load_dataset(SOURCES[name][0], split="test", streaming=True, **opts)


def decode_spans(value):
    """Accept JSON or a bounded Python literal list, never executable code."""
    if not isinstance(value, str):
        return value
    if len(value) > 2_000_000:
        raise ValueError("annotation too large")
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        # Some Parquet exports store repr(list[dict]) with single quotes.
        # Do not rewrite quotes inside strings or silently skip broken rows.
        return ast.literal_eval(value.strip())


def parse(row):
    text = row["text"]
    spans = decode_spans(row["spans"])
    if isinstance(spans, dict):
        spans = [
            dict(start=a, end=b, label=c)
            for a, b, c in zip(
                spans["start"], spans["end"], spans["label"], strict=True
            )
        ]
    if not isinstance(text, str) or not isinstance(spans, list):
        raise ValueError("unexpected row schema")
    gold = set()
    for span in spans:
        a, b = span["start"], span["end"]
        if type(a) is not int or type(b) is not int or not 0 <= a < b <= len(text):
            raise ValueError("invalid offsets")
        gold.add((a, b, label(span["label"])))
    free = row.get("pii_free", not gold)
    if not isinstance(free, bool) or (free and gold):
        raise ValueError("inconsistent annotation")
    return text, gold, free


def baseline():
    if find_spec("presidio_analyzer") is None:
        return None
    if find_spec("en_core_web_sm") is None:
        raise RuntimeError("missing English model")
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider

    nlp = NlpEngineProvider(
        nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
        }
    ).create_engine()
    engine = AnalyzerEngine(nlp_engine=nlp)

    def predict(text):
        return [
            (s.start, s.end, s.entity_type)
            for s in engine.analyze(text=text, language="en")
        ]

    return predict


def pct(n, d):
    return f"{n / d:.2%}" if d else "N/A"


@dataclass
class Scores:
    hits: Counter = field(default_factory=Counter)
    gold: Counter = field(default_factory=Counter)
    pred: Counter = field(default_factory=Counter)
    times: list = field(default_factory=list)
    negatives: int = 0
    flagged: int = 0

    def add(self, doc, predict):
        text, gold, free = doc
        start = perf_counter_ns()
        raw = list(predict(text))
        self.times.append((perf_counter_ns() - start) / 1e6)
        pred = {(a, b, label(kind)) for a, b, kind in raw}
        for counter, items in [
            (self.gold, gold),
            (self.pred, pred),
            (self.hits, gold & pred),
        ]:
            counter.update(kind for _, _, kind in items)
        self.negatives += int(free)
        self.flagged += int(free and bool(pred))

    def render(self, title):
        times = sorted(self.times)
        n = len(times)
        lines = [
            f"### {title}",
            "",
            f"{n} documents · p50 {times[math.ceil(n * 0.5) - 1]:.3f} ms · p95 {times[math.ceil(n * 0.95) - 1]:.3f} ms · PII-free flag rate {pct(self.flagged, self.negatives)} ({self.flagged}/{self.negatives})",
            "",
            "| Entity | Gold | Predicted | TP | Recall | Precision | F1 |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for kind in [*sorted(set(self.gold) | set(self.pred)), None]:
            g, p, t = (
                c[kind] if kind else sum(c.values())
                for c in (self.gold, self.pred, self.hits)
            )
            lines.append(
                f"| {kind or 'Micro'} | {g} | {p} | {t} | {pct(t, g)} | {pct(t, p)} | {pct(2 * t, g + p)} |"
            )
        return lines + [""]


class EvaluationError(Exception):
    """Safe diagnostics generated exclusively from local stage names and counts."""


def evaluate(name, rows, limit, detector, presidio):
    repo, policies = SOURCES[name]
    methods = {
        f"Gateway · {policy}": lambda text, p=policy: detector.detect(p, text)
        for policy in policies
    }
    if presidio is not None:
        methods["Presidio · default recognizers"] = presidio
    scores = {k: Scores() for k in methods}
    stage = "stream"
    number = 1
    try:
        for number, row in enumerate(islice(rows, limit), 1):
            stage = "annotations"
            doc = parse(row)
            for key, fn in methods.items():
                stage = key
                scores[key].add(doc, fn)
            stage = "stream"
            number += 1
    except Exception as exc:
        raise EvaluationError(
            f"{name}, row {number}, {stage} ({type(exc).__name__})"
        ) from None
    if not all(s.times for s in scores.values()):
        raise ValueError("empty split")
    lines = [f"## [{repo}](https://huggingface.co/datasets/{repo})", ""]
    for key, stats in scores.items():
        lines.extend(stats.render(key))
    return lines


def report(selection, limit):
    detector = Detector()
    presidio = baseline()
    lines = [
        "# Held-out Hugging Face evaluation",
        "",
        f"First up to {limit} test rows per dataset, in stream order. Gateway mode — {detector.mode}.",
        "Baseline uses unmodified Presidio recognizers and thresholds with English en_core_web_sm."
        if presidio
        else "Baseline unavailable — presidio-analyzer is absent.",
        "Both Nemotron policies use the same rows and share one baseline. Exact Unicode offsets and canonical label must match. All gold labels count, including unsupported types. N/A indicates an empty denominator.",
        "PII-free flag rate counts negative documents with any prediction, including look-alikes. Uses pii_free when available, otherwise empty annotations. Detector-only wall time uses nearest ranks and excludes loading, network, tokenization and scoring.",
        "",
    ]
    for name in SOURCES if selection == "all" else [selection]:
        try:
            rows = stream(name)
        except Exception as exc:
            raise EvaluationError(
                f"{name}, opening stream ({type(exc).__name__})"
            ) from None
        lines += evaluate(name, rows, limit, detector, presidio)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=[*SOURCES, "all"], default="all")
    parser.add_argument("--limit", type=int, default=500)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("limit must be positive")
    if find_spec("datasets") is None:
        sys.exit("Install requirements-eval.txt before streaming. No report updated.")
    logging.disable(logging.CRITICAL)
    os.environ["HF_DATASETS_DISABLE_PROGRESS_BARS"] = "1"
    try:
        with (
            open(os.devnull, "w") as sink,
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            content = report(args.dataset, args.limit)
        tmp = OUT.with_suffix(".tmp")
        tmp.write_text(content, encoding="utf-8")
        tmp.replace(OUT)
    except EvaluationError as exc:
        sys.exit(f"Evaluation stopped at {exc}. No report updated.")
    except Exception as exc:
        sys.exit(
            f"Evaluation stopped ({type(exc).__name__}). Check model, network, access and schema. No report updated."
        )
    print("Wrote eval/REAL_BENCHMARK.md")


if __name__ == "__main__":
    main()
