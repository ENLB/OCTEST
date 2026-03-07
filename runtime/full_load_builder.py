import argparse
import os
import sys
from copy import deepcopy

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime.engine import OpenClawEngine

BOOTSTRAP_PATH = os.path.join(ROOT, "bootstrap", "openclaw_bootstrap.yaml")

EXTRA_AGENTS = [
    {"id": "ops_agent", "description": "Operations-focused mission agent for approvals, routing and execution controls."},
    {"id": "compliance_agent", "description": "Compliance and audit assistant for export, policy and governance checks."},
    {"id": "growth_agent", "description": "Commercial and customer communications planning agent."},
]

EXTRA_AGENT_ROUTING = {
    "ops_agent": {"provider": "openai", "model": "gpt-4o-mini"},
    "compliance_agent": {"provider": "openai", "model": "gpt-4o-mini"},
    "growth_agent": {"provider": "openai", "model": "gpt-4o-mini"},
}

EXTRA_MISSIONS = [
    {
        "id": "chairman_instruction_readiness",
        "agent": "compliance_agent",
        "description": "Generate chairman command pack for WhatsApp/Telegram approval decisions.",
        "steps": [
            {
                "skill": "chairman_instruction_pack",
                "params": {"request_id": "sample-request-id", "objective": "mobile-first governance control"},
            }
        ],
    },
    {
        "id": "mac_energy_optimization",
        "agent": "ops_agent",
        "description": "Generate low-power operational guidance for macOS deployments.",
        "steps": [{"skill": "energy_optimizer_mac", "params": {"current_load": "full feature deployment"}}],
    },
    {
        "id": "noob_full_deploy_playbook",
        "agent": "ops_agent",
        "description": "Create a noob-oriented deployment and rollback playbook.",
        "steps": [{"skill": "noob_deploy_assistant", "params": {"target": "fully loaded deployment"}}],
    },
    {
        "id": "governed_customer_ping",
        "agent": "growth_agent",
        "description": "Draft then approval-gate a customer WhatsApp update.",
        "steps": [
            {"skill": "daily_exec_summary", "params": {"context": "customer delivery update and mitigation actions"}},
            {
                "skill": "chairman_instruction_pack",
                "action_type": "send_whatsapp",
                "chairman_approved": False,
                "params": {"request_id": "requires-runtime-request-id", "objective": "governed outbound communications"},
            },
        ],
    },
]


def _upsert_by_id(rows, additions):
    by_id = {row.get("id"): row for row in rows}
    changed = False
    for item in additions:
        existing = by_id.get(item["id"])
        if existing != item:
            by_id[item["id"]] = deepcopy(item)
            changed = True
    ordered = list(by_id.values())
    return ordered, changed


def build_full_load(execution_phrase: str, run_tour: bool = False):
    engine = OpenClawEngine(ROOT)
    gate = engine.request_mode_change("developer", execution_phrase)
    if not gate.get("ok"):
        raise RuntimeError("Chairman phrase validation failed. Run with --execution-phrase <current phrase>.")

    with open(BOOTSTRAP_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    agents, agents_changed = _upsert_by_id(data.get("agents", []), EXTRA_AGENTS)
    data["agents"] = agents

    llm_routing = data.setdefault("llm_routing", {}).setdefault("agents", {})
    routing_changed = False
    for agent_id, route in EXTRA_AGENT_ROUTING.items():
        if llm_routing.get(agent_id) != route:
            llm_routing[agent_id] = route
            routing_changed = True

    missions, missions_changed = _upsert_by_id(data.get("missions", []), EXTRA_MISSIONS)
    data["missions"] = missions

    changed = agents_changed or routing_changed or missions_changed
    if changed:
        with open(BOOTSTRAP_PATH, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, sort_keys=False)

    if run_tour:
        from runtime.noob_full_tour import run_full_tour

        run_full_tour(
            chairman_password=os.getenv("OPENCLAW_CHAIRMAN_PASSWORD", "ChangeChairman123!"),
            operator_password=os.getenv("OPENCLAW_OPERATOR_PASSWORD", "ChangeOperator123!"),
            viewer_password=os.getenv("OPENCLAW_VIEWER_PASSWORD", "ChangeViewer123!"),
            execution_phrase=execution_phrase,
        )

    engine.request_mode_change("production")

    return {
        "status": "ok",
        "updated": changed,
        "agents_added": [a["id"] for a in EXTRA_AGENTS],
        "missions_added": [m["id"] for m in EXTRA_MISSIONS],
        "tour_executed": bool(run_tour),
        "bootstrap_path": BOOTSTRAP_PATH,
    }


def main():
    parser = argparse.ArgumentParser(description="Build a fully loaded OpenClaw mission/agent pack with chairman-phrase gate.")
    parser.add_argument("--execution-phrase", required=True)
    parser.add_argument("--run-tour", action="store_true", help="Run noob full tour after loading features")
    args = parser.parse_args()

    result = build_full_load(args.execution_phrase, run_tour=args.run_tour)
    print(result)


if __name__ == "__main__":
    main()
