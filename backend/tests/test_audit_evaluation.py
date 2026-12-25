import json
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from app import run_evaluation
from app.benchmark import score_predictions
from app.evaluation_dataset import GOLD_CASES
from app.launch_features import PaystackVerifier, proof_report
from app.schemas import Intent, Urgency
from app.triage_policy import _policy_urgency


@pytest.mark.parametrize("amount, score", [("NGN 45,000.00", 1), ("45k", 1), ("450.00", 0)])
def test_amount_scoring_compares_naira_values(amount, score):
    case = GOLD_CASES[0]
    prediction = {"entities": {**case.entities, "amount": amount}}
    assert score_predictions([case], {case.case_id: prediction})["entity_required_accuracy"] == score


@pytest.mark.parametrize("age, expected", [("1 day", "low"), ("one day", "low"), ("3 days", "medium")])
def test_refund_timeline_uses_three_day_threshold(age, expected):
    request = SimpleNamespace(subject=None, message=f"When will my refund approved {age} ago arrive?")
    assert _policy_urgency(request, SimpleNamespace(intent=Intent.refund_pending)) == Urgency(expected)


def test_partial_labels_count_once_per_supplied_dimension():
    report = proof_report(
        [
            {"expected": {"intent": "A"}, "predicted": {"escalated": False, "intent": "A"}},
            {
                "expected": {"intent": "B", "urgency": "low"},
                "predicted": {"escalated": False, "intent": "A", "urgency": "low"},
            },
        ]
    )
    assert report["label_accuracy"] == 2 / 3
    assert report["intent_accuracy"] == 0.5
    assert report["routing_accuracy"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [[], {"status": True, "data": ["invalid"]}, {"status": True}])
async def test_malformed_verification_payload_is_an_upstream_error(payload):
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
    with pytest.raises(RuntimeError, match="invalid response"):
        await PaystackVerifier("test", transport=transport).verify("TRX-123")


@pytest.mark.parametrize("limit", ["0", "-1"])
def test_nonpositive_cli_limit_prevents_live_run(monkeypatch, limit):
    monkeypatch.setattr(sys, "argv", ["evaluate", "--limit", limit])
    monkeypatch.setattr(run_evaluation, "run", lambda *_args, **_kwargs: pytest.fail("unexpected live run"))
    with pytest.raises(SystemExit) as error:
        run_evaluation.main()
    assert error.value.code == 2


@pytest.mark.asyncio
async def test_resume_preserves_other_cases_but_reports_only_the_selection(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_evaluation, "settings", SimpleNamespace(groq_api_key="test", groq_model="test"))
    model = AsyncMock()
    model.classify_with_metadata.side_effect = RuntimeError("quota exhausted")
    monkeypatch.setattr(run_evaluation, "GroqTriageModel", lambda *_: model)
    path = tmp_path / "checkpoint.json"
    first, other = (case.case_id for case in GOLD_CASES[:2])
    checkpoint = {
        "model": "test",
        "predictions": {first: {}, other: {}},
        "measurements": {first: {"latency_ms": 1}, other: {"latency_ms": 500}},
    }
    path.write_text(json.dumps(checkpoint))
    subset = await run_evaluation.run(1, 0, checkpoint_path=path, resume=True)
    assert subset["run"]["complete"]
    assert subset["measurement_summary"]["latency_ms"]["max"] == 1
    missing = await run_evaluation.run(4, 0, checkpoint_path=path, resume=True)
    assert not missing["run"]["complete"]
    model.classify_with_metadata.assert_awaited_once()
    assert "checkpoint saved" in capsys.readouterr().out
    assert json.loads(path.read_text())["predictions"] == checkpoint["predictions"]
