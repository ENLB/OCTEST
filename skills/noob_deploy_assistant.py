from datetime import datetime


def run(params: dict, llm, base_path: str):
    target = params.get("target", "full deployment validation")
    prompt = (
        "Draft a noob-friendly deployment plan with minimal keystrokes, explicit rollback, "
        f"and verification checkpoints. Target: {target}."
    )
    plan = llm(prompt)
    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "target": target,
        "recommended_command_chain": [
            "make full-load",
            "make deploy-ready",
            "make mc-start-eco",
        ],
        "plan": plan,
    }
