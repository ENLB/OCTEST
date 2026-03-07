import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime.engine import OpenClawEngine
from runtime.full_load_builder import build_full_load
from runtime.noob_full_tour import run_full_tour


def run_ceo_autoload(execution_phrase: str, chairman_approved: bool = False, run_tour: bool = True):
    engine = OpenClawEngine(ROOT)

    phrase_gate = engine._check_execution_phrase(execution_phrase)
    if not phrase_gate.get("ok"):
        return phrase_gate

    mode_change = engine.request_mode_change("developer", execution_phrase)
    if not mode_change.get("ok"):
        return {"status": "denied", "message": mode_change.get("message", "Failed to enter developer mode") }

    approval = engine.approval_check(
        "change_config",
        details={"task": "ceo_autoload", "target": "bootstrap/openclaw_bootstrap.yaml"},
        chairman_approved=chairman_approved,
    )
    if not approval.get("approved"):
        engine.request_mode_change("production")
        return {
            "status": "denied",
            "message": "CEO autoload requires explicit Chairman approval.",
            "request_id": approval.get("request_id"),
            "reason": approval.get("reason"),
        }

    load_result = build_full_load(execution_phrase=execution_phrase, run_tour=False)

    tour_result = None
    if run_tour:
        tour_result = run_full_tour(
            chairman_password=os.getenv("OPENCLAW_CHAIRMAN_PASSWORD", "ChangeChairman123!"),
            operator_password=os.getenv("OPENCLAW_OPERATOR_PASSWORD", "ChangeOperator123!"),
            viewer_password=os.getenv("OPENCLAW_VIEWER_PASSWORD", "ChangeViewer123!"),
            execution_phrase=execution_phrase,
        )

    return {
        "status": "ok",
        "message": "CEO autoload completed.",
        "load": load_result,
        "tour": tour_result,
        "dashboard": engine.dashboard_summary(),
    }


def main():
    parser = argparse.ArgumentParser(description="Chairman-approved CEO autoload: full-load + optional tour.")
    parser.add_argument("--execution-phrase", required=True)
    parser.add_argument("--chairman-approved", action="store_true")
    parser.add_argument("--skip-tour", action="store_true")
    args = parser.parse_args()

    result = run_ceo_autoload(
        execution_phrase=args.execution_phrase,
        chairman_approved=args.chairman_approved,
        run_tour=not args.skip_tour,
    )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
