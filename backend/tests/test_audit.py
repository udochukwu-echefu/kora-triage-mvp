"""Regression checks for inbox ingestion, human actions and audit integrity."""

import asyncio

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api import deps
from app.api.routers import case_actions, cases, policies, proof_runs
from app.auth import Principal
from app.config import Settings
from app.database import Database
from app.demo_seed import DEMO_TICKETS, seed_demo_data
from app.main import app
from app.schemas import (
    ActionRequest,
    AutomationSettings,
    CaseAssignmentRequest,
    InboundMessageRequest,
    KnowledgePolicyRequest,
    PolicyStateRequest,
)
from app.workflow import SupportWorkflow

MANAGER = Principal("tenant-demo", "manager", "Test Manager", "support_manager")


@pytest.fixture
def database(tmp_path, monkeypatch):
    database = Database(tmp_path / "audit.db")
    database.initialize()
    monkeypatch.setattr(deps, "database", database)
    monkeypatch.setattr(deps, "workflow", SupportWorkflow(database))
    monkeypatch.setattr(deps, "settings", Settings(
        auth_mode="demo", channel_mode="demo", whatsapp_app_secret=None, allow_unsigned_webhooks=True,
    ))
    return database


def inbound(event="first", body="My transfer is pending"):
    return deps.workflow.ingest(
        InboundMessageRequest(
            event_id=event, provider_message_id="message-1", channel="email",
            sender="sender@example.com", message=body, external_thread_id="thread",
        ),
        provider="postmark", tenant_id=MANAGER.tenant_id,
    )


def test_rewrapped_message_cannot_reopen_a_case_or_enqueue_another_job(database):
    case_id = inbound()["case_id"]
    database.set_lifecycle(case_id, "resolved")

    assert inbound("retry", "Changed payload") == {"duplicate": True, "event_id": "retry"}

    assert database.lifecycle(case_id)["state"] == "resolved"
    assert database.support_ticket(case_id)["message"] == "My transfer is pending"
    assert len(database.conversation(case_id)) == 1
    assert database.job_counts()["queued"] == 1
    assert len(database.audits()) == 1


def test_whatsapp_malformed_siblings_do_not_hide_valid_messages(database):
    message = {"type": "text", "id": "wa-good", "from": "2348001234567", "text": {"body": "Hi"}}
    value = {
        "statuses": [None, {"id": "bad", "status": []}],
        "contacts": [{"profile": "bad"}],
        "messages": [None, {**message, "text": "bad"}, {**message, "text": {"body": []}}, message],
    }
    payload = {"entry": [1, {"changes": [{"value": True}, {"value": value}]}]}

    response = TestClient(app).post("/api/webhooks/whatsapp", json=payload)

    assert response.status_code == 202
    assert response.json()["accepted"] == 1
    assert database.support_tickets()[0]["message"] == "Hi"


def test_audit_records_implicit_claim_check(database):
    case_id = inbound()["case_id"]
    cases.assign_case(case_id, CaseAssignmentRequest(assignee="me"), MANAGER)

    assert database.audits()[0]["guardrails"]["collision_checked"] is True
    with pytest.raises(HTTPException) as error:
        cases.assign_case(case_id, CaseAssignmentRequest(assignee="me"), MANAGER)
    assert error.value.status_code == 409


def test_cleared_draft_cannot_approve_the_original_response(database):
    case = inbound()
    database.add_audit(
        case_id=case["case_id"], customer_id=case["customer_id"], event_type="triage",
        model="test", request={}, decision={"response": "Original reply"}, guardrails={},
    )
    action = ActionRequest(customer_id=case["customer_id"], response="  ")
    with pytest.raises(HTTPException) as error:
        case_actions.approve(case["case_id"], action, MANAGER)
    assert error.value.status_code == 422
    assert not database.audit_event_exists(case["case_id"], "human_approved")


@pytest.mark.parametrize("change", ["create", "pause", "automation", "claim"])
def test_audit_failure_rolls_back_workspace_change(database, monkeypatch, change):
    tenant = MANAGER.tenant_id
    policy = KnowledgePolicyRequest(title="Returns", content="Return requests require review.")
    original = policies.create_policy(policy, MANAGER)
    case_id = inbound()["case_id"]

    def fail(**kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(database, "add_audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        if change == "create":
            policies.create_policy(policy, MANAGER)
        elif change == "pause":
            policies.update_policy_state(original["id"], PolicyStateRequest(active=False), MANAGER)
        elif change == "automation":
            policies.update_automation_settings(AutomationSettings(auto_approve_threshold=90), MANAGER)
        else:
            cases.assign_case(case_id, CaseAssignmentRequest(assignee="me"), MANAGER)

    assert database.policies(tenant) == [original]
    assert database.get_setting("automation", {}, tenant) == {}
    assert database.lifecycle(case_id)["assigned_to"] is None
    assert not database.support_ticket(case_id).get("assignee")


def test_live_case_numbers_skip_demo_range_even_with_old_sequence(database):
    demo_ids = {ticket["id"] for ticket in DEMO_TICKETS}
    assert database.next_case_id() not in demo_ids
    with database.connect() as connection:
        connection.execute("UPDATE case_sequence SET next_value = 2402")
    assert database.next_case_id() not in demo_ids


def test_reseed_never_adds_synthetic_decisions_to_legacy_live_case(database, monkeypatch):
    monkeypatch.setattr(database, "next_case_id", lambda tenant: "KOR-2401")
    case_id = inbound()["case_id"]

    seed_demo_data(database)

    assert database.support_ticket(case_id)["message"] == "My transfer is pending"
    assert database.lifecycle(case_id)["state"] == "new"
    assert [row["event_type"] for row in database.audits() if row["case_id"] == case_id] == ["message_received"]
    assert database.support_ticket("KOR-2402")


@pytest.mark.asyncio
async def test_proof_endpoint_returns_202_while_worker_is_blocked(database, monkeypatch):
    started = asyncio.Event()
    release = asyncio.Event()

    async def blocked(*args):
        started.set()
        await release.wait()

    monkeypatch.setattr(deps, "get_service", lambda: object())
    monkeypatch.setattr(proof_runs, "execute_proof_run", blocked)
    monkeypatch.setattr(deps, "proof_tasks", set())
    body = {"cases": [{"case_id": "H1", "channel": "email", "message": "Help"}]}
    try:
        async with asyncio.timeout(5), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post("/api/proof-runs", json=body)
            assert response.status_code == 202
            await started.wait()
            assert response.json()["status"] == "running"
    finally:
        release.set()
        await asyncio.gather(*deps.proof_tasks)
