import argparse
import json
import os
import sys
from typing import Dict, List

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime.engine import OpenClawEngine


def _ensure_ok(result: Dict, step: str):
    status = result.get("status")
    if status in {"error", "denied"}:
        raise RuntimeError(f"{step} failed: {json.dumps(result)}")


def run_full_tour(chairman_password: str, operator_password: str, viewer_password: str, execution_phrase: str):
    engine = OpenClawEngine(ROOT)
    report: List[Dict] = []

    chairman = engine.login("chairman", chairman_password)
    _ensure_ok(chairman, "chairman login")
    operator = engine.login("operator", operator_password)
    _ensure_ok(operator, "operator login")
    viewer = engine.login("viewer", viewer_password)
    _ensure_ok(viewer, "viewer login")

    report.append({"step": "login", "status": "ok", "users": ["chairman", "operator", "viewer"]})

    report.append({"step": "list_missions", "status": "ok", "count": len(engine.list_missions())})

    mode_to_restore = engine.get_mode()
    mode_change = engine.request_mode_change("developer", execution_phrase)
    if not mode_change.get("ok"):
        raise RuntimeError(f"set developer mode failed: {json.dumps(mode_change)}")
    report.append({"step": "mode_change", "status": "ok", "mode": engine.get_mode()})

    mission = engine.run_mission("executive_daily_summary", execution_phrase)
    _ensure_ok(mission, "run mission")
    report.append({"step": "run_mission", "status": "ok", "mission_id": mission.get("mission_id")})

    draft = engine.draft_message("whatsapp", "+15550001111", "Noob walkthrough draft message")
    _ensure_ok(draft, "draft message")

    denied_send = engine.send_message("whatsapp", "+15550001111", "Noob walkthrough live message", chairman_approved=False, execution_phrase=execution_phrase)
    if denied_send.get("status") != "denied":
        raise RuntimeError(f"expected denied send without chairman approval: {json.dumps(denied_send)}")

    approval_id = denied_send.get("request_id")
    if not approval_id:
        raise RuntimeError("approval request id missing for denied send")

    approved = engine.decide_approval_request(approval_id, "approved", "chairman", "Noob walkthrough approval")
    _ensure_ok(approved, "approval decision")

    sent = engine.send_message("whatsapp", "+15550001111", "Noob walkthrough approved message", chairman_approved=True, execution_phrase=execution_phrase)
    _ensure_ok(sent, "approved send")
    report.append({"step": "messaging_and_approvals", "status": "ok", "approval_id": approval_id})

    inbound = engine.ingest_inbound("whatsapp", "demo-user", "Need help with order ETA")
    _ensure_ok(inbound, "inbound ingest")
    inbound_id = inbound.get("request", {}).get("id")

    inbound_list = engine.list_inbound("new")
    _ensure_ok(inbound_list, "inbound list")

    if inbound_id:
        inbound_status = engine.set_inbound_status(inbound_id, "triaged")
        _ensure_ok(inbound_status, "set inbound status")
    report.append({"step": "inbound", "status": "ok", "request_id": inbound_id})

    tenants = engine.list_tenants()
    _ensure_ok(tenants, "list tenants")
    active_tenant = tenants.get("active_tenant")
    if active_tenant:
        tenant_set = engine.set_tenant(active_tenant)
        _ensure_ok(tenant_set, "set tenant")
    report.append({"step": "tenants", "status": "ok", "active_tenant": active_tenant})

    scheduler = engine.run_scheduler_tick(execution_phrase)
    if isinstance(scheduler, dict) and scheduler.get("status") == "denied":
        raise RuntimeError(f"scheduler denied: {json.dumps(scheduler)}")
    report.append({"step": "scheduler", "status": "ok", "runs": len(scheduler)})

    preflight = engine.preflight_check()
    _ensure_ok(preflight, "preflight")
    report.append({"step": "preflight", "status": "ok", "ready_for_external_production": preflight.get("ready_for_external_production")})

    compliance = engine.export_compliance_snapshot()
    _ensure_ok(compliance, "compliance export")
    report.append({"step": "compliance", "status": "ok", "path": compliance.get("path")})

    summary = engine.dashboard_summary()
    _ensure_ok(summary, "dashboard summary")
    report.append({"step": "dashboard", "status": "ok", "pending_approvals": summary.get("pending_approvals")})

    restore = engine.request_mode_change(mode_to_restore, execution_phrase if mode_to_restore == "developer" else "")
    if not restore.get("ok"):
        raise RuntimeError(f"failed to restore mode: {json.dumps(restore)}")

    return {
        "status": "ok",
        "message": "Noob full-feature tour completed successfully.",
        "final_mode": engine.get_mode(),
        "steps": report,
    }


def main():
    parser = argparse.ArgumentParser(description="Run an end-to-end noob walkthrough of OpenClaw features.")
    parser.add_argument("--chairman-password", default=os.getenv("OPENCLAW_CHAIRMAN_PASSWORD", "ChangeChairman123!"))
    parser.add_argument("--operator-password", default=os.getenv("OPENCLAW_OPERATOR_PASSWORD", "ChangeOperator123!"))
    parser.add_argument("--viewer-password", default=os.getenv("OPENCLAW_VIEWER_PASSWORD", "ChangeViewer123!"))
    parser.add_argument("--execution-phrase", default=os.getenv("OPENCLAW_CHAIRMAN_PHRASE", "alpha-phrase"))
    args = parser.parse_args()

    result = run_full_tour(
        chairman_password=args.chairman_password,
        operator_password=args.operator_password,
        viewer_password=args.viewer_password,
        execution_phrase=args.execution_phrase,
    )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
