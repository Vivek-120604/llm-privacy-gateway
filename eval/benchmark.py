import sys
import json
import math
import platform
import logging
from collections import defaultdict
from pathlib import Path
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from fastapi.testclient import TestClient  # noqa: E402
from app.main import create_app  # noqa: E402
from eval.generate_dataset import generate  # noqa: E402


def percentile(times, p):
    return sorted(times)[math.ceil(len(times) * p) - 1]


def main():
    rows = [
        json.loads(line) for line in (HERE / "dataset.jsonl").read_text().splitlines()
    ]
    if rows != generate():
        raise ValueError("regenerate synthetic data first")
    app = create_app()
    state = app.state
    detector = state.detector.detect
    seen = []

    def observe(policy, text):
        spans = detector(policy, text)
        seen.append(set(spans))
        return spans

    state.detector.detect = observe
    logger = logging.getLogger("privacy.audit")
    logger.handlers = [logging.NullHandler()]
    logger.propagate = False
    scores = defaultdict(lambda: [0, 0, 0])
    times = defaultdict(list)
    errors = {"False positives": [], "False negatives": []}
    with TestClient(app) as client:
        for i, row in enumerate(rows):
            region, text = row["policy"], row["text"]
            gold = set(map(tuple, row["labels"]))
            headers = {
                "X-User-Id": "bench",
                "X-Consent-Purpose": "evaluation",
                "X-Region-Policy": region,
            }
            payload = {"messages": [{"role": "user", "content": text}]}
            start = perf_counter_ns()
            response = client.post(
                "/v1/chat/completions", headers=headers, json=payload
            )
            ms = (perf_counter_ns() - start) / 1e6
            response.raise_for_status()
            if (
                response.json()["choices"][0]["message"]["content"] != text
                or len(seen) != 1
            ):
                raise ValueError("round trip failed")
            predicted = seen.pop()
            times[region].append(ms)
            times["All"].append(ms)
            for idx, items in enumerate(
                [gold & predicted, predicted - gold, gold - predicted]
            ):
                for a, b, kind in sorted(items):
                    scores[region, kind][idx] += 1
                    if idx:
                        errors[
                            "False positives" if idx == 1 else "False negatives"
                        ].append(f"- Row {i + 1}, {region} / {kind} · {text[a:b]}")
    lines = [
        "## Verified synthetic evaluation",
        "",
        f"Python {platform.python_version()} · {platform.machine()} · {state.detector.mode} detector · memory vault · mock echo.",
        "Exact type and start/end offsets. Serial TestClient round trips include ASGI, validation, detection, vault, audit formatting, mock and restoration. Nearest-rank latency excludes network, provider inference and log I/O. No warm-up discarded.",
        "",
        "| Policy | Entity | TP | FP | FN | Recall | Precision | F1 |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    total = tuple(map(sum, zip(*scores.values())))
    for (region, kind), (tp, fp, fn) in [
        *sorted(scores.items()),
        (("All", "Micro"), total),
    ]:
        recall = tp / max(tp + fn, 1)
        precision = tp / max(tp + fp, 1)
        f1 = 2 * tp / max(2 * tp + fp + fn, 1)
        lines.append(
            f"| {region} | {kind} | {tp} | {fp} | {fn} | {recall:.2%} | {precision:.2%} | {f1:.2%} |"
        )
    lines += ["", "| Policy | Messages | p50 ms | p95 ms |", "|---|---:|---:|---:|"]
    for region in sorted(times, key=lambda r: r == "All"):
        t = times[region]
        lines.append(
            f"| {region} | {len(t)} | {percentile(t, 0.5):.3f} | {percentile(t, 0.95):.3f} |"
        )
    lines += [
        "",
        "### Resume bullet",
        "",
        f"- Built a FastAPI privacy gateway for {len(times) - 1} regional policies and measured {recall:.2%} micro recall, {precision:.2%} precision and {f1:.2%} F1 across {len(rows)} synthetic messages, with {percentile(t, 0.95):.3f} ms p95 local latency using {state.detector.mode} detection and a mock upstream.",
    ]
    table = "\n".join(lines) + "\n"
    for label, examples in errors.items():
        lines.extend(["", "### " + label, "", *(examples or ["None observed."])])
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n")
    readme = HERE.parent / "README.md"
    if readme.exists():
        readme.write_text(
            readme.read_text().split("## Verified synthetic evaluation")[0] + table
        )
    print(table)


if __name__ == "__main__":
    main()
