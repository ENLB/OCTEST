from datetime import datetime


def run(params: dict, llm, base_path: str):
    incident = params.get("incident", "Unspecified incident")
    severity = params.get("severity", "medium")
    prompt = (
        "Produce an incident response brief with containment, communications, legal/compliance, "
        f"and next-24h actions. Incident: {incident}. Severity: {severity}."
    )
    brief = llm(prompt)
    return {
        "incident": incident,
        "severity": severity,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "brief": brief,
    }
