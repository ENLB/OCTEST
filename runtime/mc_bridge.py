import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime.engine import OpenClawEngine


def _ok(payload):
    payload.setdefault("status", "ok")
    return payload


def _error(message):
    return {"status": "error", "message": message}


def _require_role(engine, token, roles):
    result = engine.auth.require_role(token, roles)
    if not result.get("ok"):
        return _error(result.get("message", "Unauthorized"))
    return result


def main():
    engine = OpenClawEngine(ROOT)
    argv = sys.argv[1:]
    cmd = argv[0] if argv else "status"

    if cmd == "login":
        if len(argv) < 3:
            print(json.dumps(_error("usage: login <username> <password>")))
            return
        print(json.dumps(engine.login(argv[1], argv[2])))
        return

    if cmd == "llm_healthcheck":
        print(json.dumps(engine.llm_healthcheck()))
        return

    if cmd == "preflight":
        print(json.dumps(engine.preflight_check()))
        return

    if cmd == "dashboard_summary":
        print(json.dumps(engine.dashboard_summary()))
        return

    if cmd == "list_agents":
        print(json.dumps(engine.list_agents()))
        return

    if cmd == "list_tenants":
        print(json.dumps(engine.list_tenants()))
        return

    if cmd == "set_tenant":
        if len(argv) < 3:
            print(json.dumps(_error("usage: set_tenant <token> <tenant_id>")))
            return
        auth = _require_role(engine, argv[1], ["chairman", "operator"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        print(json.dumps(engine.set_tenant(argv[2])))
        return

    if cmd == "ingest_inbound":
        if len(argv) < 5:
            print(json.dumps(_error("usage: ingest_inbound <token> <channel> <sender> <message>")))
            return
        auth = _require_role(engine, argv[1], ["chairman", "operator"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        print(json.dumps(engine.ingest_inbound(argv[2], argv[3], argv[4])))
        return

    if cmd == "list_inbound":
        if len(argv) < 2:
            print(json.dumps(_error("usage: list_inbound <token> [status]")))
            return
        auth = _require_role(engine, argv[1], ["chairman", "operator", "viewer"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        status = argv[2] if len(argv) > 2 else ""
        print(json.dumps(engine.list_inbound(status)))
        return

    if cmd == "set_inbound_status":
        if len(argv) < 4:
            print(json.dumps(_error("usage: set_inbound_status <token> <request_id> <status>")))
            return
        auth = _require_role(engine, argv[1], ["chairman", "operator"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        print(json.dumps(engine.set_inbound_status(argv[2], argv[3])))
        return


    if cmd == "chairman_instruction":
        if len(argv) < 5:
            print(json.dumps(_error("usage: chairman_instruction <token> <channel> <sender> <instruction_text>")))
            return
        auth = _require_role(engine, argv[1], ["chairman"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        print(json.dumps(engine.process_chairman_instruction(argv[2], argv[3], argv[4])))
        return

    if cmd == "export_compliance":
        if len(argv) < 2:
            print(json.dumps(_error("usage: export_compliance <token>")))
            return
        auth = _require_role(engine, argv[1], ["chairman"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        print(json.dumps(engine.export_compliance_snapshot()))
        return

    if cmd == "list_missions":
        print(json.dumps(_ok({"missions": engine.list_missions()})))
        return

    if cmd == "run_mission":
        if len(argv) < 3:
            print(json.dumps(_error("usage: run_mission <token> <mission_id> [execution_phrase]")))
            return
        auth = _require_role(engine, argv[1], ["operator", "chairman"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        execution_phrase = argv[3] if len(argv) > 3 else ""
        print(json.dumps(engine.run_mission(argv[2], execution_phrase=execution_phrase)))
        return

    if cmd == "get_mode":
        print(json.dumps(_ok({"mode": engine.get_mode()})))
        return

    if cmd == "tick_scheduler":
        if len(argv) < 2:
            print(json.dumps(_error("usage: tick_scheduler <token> [execution_phrase]")))
            return
        auth = _require_role(engine, argv[1], ["operator", "chairman"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        execution_phrase = argv[2] if len(argv) > 2 else ""
        runs = engine.run_scheduler_tick(execution_phrase=execution_phrase)
        if isinstance(runs, dict) and runs.get("status") == "denied":
            print(json.dumps(runs))
            return
        print(json.dumps(_ok({"runs": runs})))
        return

    if cmd == "set_mode":
        if len(argv) < 3:
            print(json.dumps(_error("usage: set_mode <token> <mode> [phrase]")))
            return
        auth = _require_role(engine, argv[1], ["chairman"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        phrase = argv[3] if len(argv) > 3 else ""
        print(json.dumps(engine.request_mode_change(argv[2], phrase)))
        return

    if cmd == "list_approvals":
        if len(argv) < 2:
            print(json.dumps(_error("usage: list_approvals <token> [status]")))
            return
        auth = _require_role(engine, argv[1], ["chairman", "operator"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        status_filter = argv[2] if len(argv) > 2 else ""
        print(json.dumps(engine.list_approval_requests(status_filter)))
        return

    if cmd == "decide_approval":
        if len(argv) < 5:
            print(json.dumps(_error("usage: decide_approval <token> <request_id> <approved|denied> <reason>")))
            return
        auth = _require_role(engine, argv[1], ["chairman"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        session = auth["session"]
        print(json.dumps(engine.decide_approval_request(argv[2], argv[3], session.get("username", "chairman"), argv[4])))
        return

    if cmd == "draft_message":
        if len(argv) < 5:
            print(json.dumps(_error("usage: draft_message <token> <whatsapp|telegram> <recipient> <message>")))
            return
        auth = _require_role(engine, argv[1], ["operator", "chairman"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        print(json.dumps(engine.draft_message(argv[2], argv[3], argv[4])))
        return

    if cmd == "send_message":
        if len(argv) < 5:
            print(json.dumps(_error("usage: send_message <token> <whatsapp|telegram> <recipient> <message> [chairman_approved] [execution_phrase]")))
            return
        auth = _require_role(engine, argv[1], ["operator", "chairman"])
        if auth.get("status") == "error":
            print(json.dumps(auth))
            return
        chairman_approved = argv[5].lower() == "true" if len(argv) > 5 else False
        execution_phrase = argv[6] if len(argv) > 6 else ""
        print(json.dumps(engine.send_message(argv[2], argv[3], argv[4], chairman_approved=chairman_approved, execution_phrase=execution_phrase)))
        return

    print(json.dumps(_ok({"mode": engine.get_mode(), "missions": engine.list_missions()})))


if __name__ == "__main__":
    main()
