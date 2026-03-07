import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime.auth_manager import AuthManager
from runtime.engine import OpenClawEngine

USERS_PATH = os.path.join(ROOT, "config", "users.yaml")
CHAIR_PATH = os.path.join(ROOT, "config", "chairman_profile.yaml")
BOOTSTRAP_PATH = os.path.join(ROOT, "bootstrap", "openclaw_bootstrap.yaml")


@pytest.fixture(autouse=True)
def restore_configs():
    users_backup = open(USERS_PATH, "r", encoding="utf-8").read() if os.path.exists(USERS_PATH) else ""
    chair_backup = open(CHAIR_PATH, "r", encoding="utf-8").read() if os.path.exists(CHAIR_PATH) else ""
    bootstrap_backup = open(BOOTSTRAP_PATH, "r", encoding="utf-8").read() if os.path.exists(BOOTSTRAP_PATH) else ""
    try:
        yield
    finally:
        with open(USERS_PATH, "w", encoding="utf-8") as f:
            f.write(users_backup)
        with open(CHAIR_PATH, "w", encoding="utf-8") as f:
            f.write(chair_backup)
        with open(BOOTSTRAP_PATH, "w", encoding="utf-8") as f:
            f.write(bootstrap_backup)


def _load_json(cmd):
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def _write_secure_test_config():
    auth = AuthManager(ROOT, logger=type("L", (), {"info": lambda *a, **k: None})())
    chairman_hash = auth.hash_password("chair-secret-123")
    operator_hash = auth.hash_password("operator-secret-123")
    viewer_hash = auth.hash_password("viewer-secret-123")

    with open(USERS_PATH, "w", encoding="utf-8") as f:
        f.write("users:\n")
        f.write(f"  - username: chairman\n    password: sha256:{chairman_hash}\n    role: chairman\n")
        f.write(f"  - username: operator\n    password: sha256:{operator_hash}\n    role: operator\n")
        f.write(f"  - username: viewer\n    password: sha256:{viewer_hash}\n    role: viewer\n")

    with open(CHAIR_PATH, "w", encoding="utf-8") as f:
        f.write("chairman_name: Chairman of the Board\n")
        f.write("developer_mode_phrase: alpha-phrase\n")


def test_smoke_bootstrap_and_run():
    _write_secure_test_config()
    engine = OpenClawEngine(ROOT)
    missions = engine.list_missions()
    assert len(missions) >= 1
    run = engine.run_mission(missions[0]["id"], execution_phrase="alpha-phrase")
    assert run["status"] == "ok"
    assert "results" in run


def test_approval_pipeline_blocks_real_world_action_without_chairman_approval():
    engine = OpenClawEngine(ROOT)
    decision = engine.approval_check("send_email", details={"to": "user@example.com"}, chairman_approved=False)
    assert decision["approved"] is False
    assert "requires Chairman approval" in decision["reason"]

def test_approval_pipeline_queues_real_world_action_without_chairman_approval():
    _write_secure_test_config()
    engine = OpenClawEngine(ROOT)
    decision = engine.approval_check("send_whatsapp", details={"to": "123"}, chairman_approved=False)
    assert decision["approved"] is False
    assert decision["request_id"]


def test_mode_change_requires_phrase_for_developer_mode():
    _write_secure_test_config()
    engine = OpenClawEngine(ROOT)
    denied = engine.request_mode_change("developer", phrase="wrong")
    assert denied["ok"] is False
    granted = engine.request_mode_change("developer", phrase="alpha-phrase")
    assert granted["ok"] is True
    back = engine.request_mode_change("production")
    assert back["ok"] is True


def test_bridge_auth_and_approval_queue_flow():
    _write_secure_test_config()
    login = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "login", "chairman", "chair-secret-123"])
    assert login["status"] == "ok"
    token = login["token"]

    send = _load_json([
        sys.executable,
        os.path.join(ROOT, "runtime", "mc_bridge.py"),
        "send_message",
        token,
        "whatsapp",
        "+10000000",
        "hello",
        "false",
        "alpha-phrase",
    ])
    assert send["status"] in {"denied", "sent"}
    if send["status"] == "denied":
        request_id = send["request_id"]
        decision = _load_json([
            sys.executable,
            os.path.join(ROOT, "runtime", "mc_bridge.py"),
            "decide_approval",
            token,
            request_id,
            "approved",
            "approved in test",
        ])
        assert decision["status"] == "ok"
        assert decision["request"]["status"] == "approved"


def test_scheduler_tick_bridge_and_audit_log_written():
    _write_secure_test_config()
    audit_path = os.path.join(ROOT, "logs", "audit.jsonl")
    if os.path.exists(audit_path):
        os.remove(audit_path)

    out = subprocess.check_output([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "tick_scheduler"], text=True)
    payload = json.loads(out)
    login = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "login", "operator", "operator-secret-123"])
    token = login["token"]

    payload = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "tick_scheduler", token, "alpha-phrase"])
    assert "runs" in payload
    assert os.path.exists(audit_path)

    with open(audit_path, "r", encoding="utf-8") as f:
        lines = [json.loads(line) for line in f if line.strip()]
    assert any(item["event_type"] == "scheduler_tick" for item in lines)


def test_login_blocked_when_default_credentials_present():
    with open(USERS_PATH, "w", encoding="utf-8") as f:
        f.write("users:\n")
        f.write("  - username: chairman\n")
        f.write("    password: chairman123\n")
        f.write("    role: chairman\n")
    payload = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "login", "chairman", "chairman123"])
    assert payload["status"] == "error"
    assert "setup_security" in payload["message"]


def test_preflight_reports_ready_with_secure_config():
    _write_secure_test_config()
    payload = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "preflight"])
    assert payload["status"] == "ok"
    assert payload["ready_for_external_production"] is True
    assert any(item["name"] == "execution_phrase_enforced" and item["ok"] for item in payload["checks"])


def test_preflight_reports_not_ready_with_default_phrase():
    _write_secure_test_config()
    with open(CHAIR_PATH, "w", encoding="utf-8") as f:
        f.write("chairman_name: Chairman of the Board\n")
        f.write("developer_mode_phrase: yahoo\n")

    payload = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "preflight"])
    assert payload["status"] == "ok"
    assert payload["ready_for_external_production"] is False
    phrase_check = next(item for item in payload["checks"] if item["name"] == "chairman_phrase_hardened")
    assert phrase_check["ok"] is False


def test_new_missions_registered():
    _write_secure_test_config()
    payload = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "list_missions"])
    mission_ids = {m["id"] for m in payload.get("missions", [])}
    assert "executive_daily_summary" in mission_ids
    assert "supplier_risk_watch" in mission_ids
    assert "incident_response_briefing" in mission_ids


def test_dashboard_summary_command():
    _write_secure_test_config()
    payload = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "dashboard_summary"])
    assert payload["status"] == "ok"
    assert "mission_count" in payload
    assert "pending_approvals" in payload


def test_multi_tenant_and_inbound_flow_and_compliance_export():
    _write_secure_test_config()
    login = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "login", "chairman", "chair-secret-123"])
    token = login["token"]

    tenants = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "list_tenants"])
    assert tenants["status"] == "ok"
    assert any(t["id"] == "sevcura" for t in tenants["tenants"])

    switched = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "set_tenant", token, "sevcura"])
    assert switched["status"] == "ok"

    ingested = _load_json([
        sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "ingest_inbound", token, "telegram", "@ops_user", "Need urgent quote"
    ])
    assert ingested["status"] == "ok"
    request_id = ingested["request"]["id"]

    listed = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "list_inbound", token])
    assert listed["status"] == "ok"
    assert any(r["id"] == request_id for r in listed["requests"])

    updated = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "set_inbound_status", token, request_id, "triaged"])
    assert updated["status"] == "ok"

    exported = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "export_compliance", token])
    assert exported["status"] == "ok"
    assert os.path.exists(exported["path"])

def test_list_agents_and_chairman_instruction_approval_flow():
    _write_secure_test_config()
    chair_login = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "login", "chairman", "chair-secret-123"])
    op_login = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "login", "operator", "operator-secret-123"])
    chair_token = chair_login["token"]
    op_token = op_login["token"]

    agents = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "list_agents"])
    assert agents["status"] == "ok"
    assert any(a["id"] == "ceo_agent" for a in agents["agents"])

    denied = _load_json([
        sys.executable,
        os.path.join(ROOT, "runtime", "mc_bridge.py"),
        "send_message",
        op_token,
        "telegram",
        "@customer",
        "status update",
        "false",
        "alpha-phrase",
    ])
    assert denied["status"] == "denied"

    request_id = denied["request_id"]
    instructed = _load_json([
        sys.executable,
        os.path.join(ROOT, "runtime", "mc_bridge.py"),
        "chairman_instruction",
        chair_token,
        "whatsapp",
        "chairman",
        f"APPROVE {request_id} approved_from_mobile",
    ])
    assert instructed["status"] == "ok"


def test_full_load_builder_adds_expected_missions_and_agents():
    _write_secure_test_config()
    before = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "list_missions"])
    before_ids = {m["id"] for m in before["missions"]}

    subprocess.check_call([
        sys.executable,
        os.path.join(ROOT, "runtime", "full_load_builder.py"),
        "--execution-phrase",
        "alpha-phrase",
    ])

    after = _load_json([sys.executable, os.path.join(ROOT, "runtime", "mc_bridge.py"), "list_missions"])
    after_ids = {m["id"] for m in after["missions"]}
    assert "chairman_instruction_readiness" in after_ids
    assert "mac_energy_optimization" in after_ids
    assert len(after_ids) >= len(before_ids)
