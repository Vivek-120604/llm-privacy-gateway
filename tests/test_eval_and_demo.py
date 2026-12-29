import sys
from types import SimpleNamespace
from unittest.mock import Mock
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.main import SAMPLES, create_app
from eval import eval_real_datasets as real


def test_demo():
    api = create_app()
    with TestClient(api) as client:
        home = client.get("/")
        assert home.status_code == 200 and "text/html" in home.headers["content-type"]
        assert home.text.count("data-policy=") == 3
        for policy, original in SAMPLES.items():
            assert policy in home.text
            data = client.post("/demo/" + policy).json()
            assert data["original"] == data["restored"] == original
            assert data["entities"] >= 2 and data["masked"] != original
            assert data["masked"].count("<") == data["entities"]
        assert not api.state.vault.memory
        assert client.post("/demo/wrong").status_code == 404
        api.state.detector.detect = Mock(side_effect=RuntimeError())
        assert client.post("/demo/IN-DPDP").status_code == 503


def test_vercel_config():
    config = json.loads(Path("vercel.json").read_text())
    assert config["routes"] == [{"src": "/(.*)", "dest": "app/main.py"}]
    assert config["builds"][0]["use"] == "@vercel/python"
    assert {
        line.split("==")[0].lower()
        for line in Path("requirements.txt").read_text().splitlines()
    } == {"fastapi", "pydantic", "pyyaml", "httpx", "uvicorn"}


@pytest.mark.parametrize("name", ["indic", "nemotron"])
def test_loader(name, monkeypatch):
    loader = Mock()
    monkeypatch.setitem(sys.modules, "datasets", SimpleNamespace(load_dataset=loader))
    real.stream(name)
    assert loader.call_args.args == (real.SOURCES[name][0],)
    assert loader.call_args.kwargs["split"] == "test"
    assert loader.call_args.kwargs["streaming"] is True
    if name == "indic":
        assert loader.call_args.kwargs["data_files"] == {"test": "data/test.jsonl"}


def test_same_slice_and_fpr():
    def rows():
        yield {
            "text": "न xyz",
            "spans": [{"start": 2, "end": 5, "label": "EMAIL_ADDRESS"}],
        }
        yield {"text": "abc", "spans": [], "pii_free": True}
        raise AssertionError("stream overread")

    detector = Mock()
    detector.detect.side_effect = (
        lambda _, text: [(2, 5, "EMAIL")] if len(text) > 3 else [(0, 3, "PHONE")]
    )
    baseline = Mock(return_value=[])
    report = "\n".join(real.evaluate("nemotron", rows(), 2, detector, baseline))
    assert detector.detect.call_count == 4 and baseline.call_count == 2
    for policy in real.SOURCES["nemotron"][1]:
        assert [
            c.args[1] for c in detector.detect.call_args_list if c.args[0] == policy
        ] == [c.args[0] for c in baseline.call_args_list]
    assert report.count("100.00% (1/1)") == 2 and "0.00% (0/1)" in report
    assert "| EMAIL | 1 | 1 | 1 |" in report
    assert "| EMAIL | 1 | 0 | 0 |" in report
    assert "xyz" not in report and "abc" not in report


def test_no_negative_denominator_and_exact_offsets():
    doc = real.parse(
        {"text": "abc", "spans": {"start": [0], "end": [2], "label": ["PHONE"]}}
    )
    score = real.Scores()
    score.add(doc, lambda text: [(0, 3, "PHONE_NUMBER")])
    rendered = "\n".join(score.render("demo"))
    assert "N/A (0/0)" in rendered and "| PHONE | 1 | 1 | 0 |" in rendered
    with pytest.raises(ValueError):
        real.parse({"text": "a", "spans": [{"start": 0, "end": 2, "label": "NAME"}]})


def test_report_both_sources(monkeypatch):
    fake = SimpleNamespace(mode="regex", detect=lambda p, t: [])
    monkeypatch.setattr(real, "Detector", lambda: fake)
    monkeypatch.setattr(real, "baseline", lambda: lambda t: [])
    monkeypatch.setattr(
        real, "stream", lambda name: iter([{"text": "synthetic", "spans": []}])
    )
    result = real.report("all", 500)
    assert result.count("### Gateway") == 3
    assert result.count("### Presidio") == 2
    assert result.count("0.00% (0/1)") == 5
    assert "synthetic" not in result


@pytest.mark.parametrize("serialize", [str, json.dumps])
def test_annotation_serialization(serialize):
    spans = [
        {"start": 0, "end": 3, "text": "a'b", "label": "EMAIL_ADDRESS"},
        {"start": 4, "end": 7, "text": "xyz", "label": "PHONE"},
    ]
    assert real.parse({"text": "a'b xyz", "spans": serialize(spans)})[1] == {
        (0, 3, "EMAIL"),
        (4, 7, "PHONE"),
    }
    assert real.parse({"text": "empty", "spans": "[]"})[2]


def test_bad_annotations_stop_without_leaking():
    rows = [
        {"text": "safe", "spans": []},
        {"text": "private", "spans": "bad_call('private')"},
    ]
    detector = SimpleNamespace(detect=lambda p, t: [])
    with pytest.raises(
        real.EvaluationError, match="nemotron, row 2, annotations"
    ) as err:
        real.evaluate("nemotron", rows, 2, detector, None)
    assert "private" not in str(err.value)
