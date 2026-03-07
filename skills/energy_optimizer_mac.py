from datetime import datetime


def run(params: dict, llm, base_path: str):
    current_load = params.get("current_load", "mixed")
    prompt = (
        "Provide a low-energy macOS operations plan for an Electron + Python automation stack. "
        f"Current load: {current_load}. Focus on reducing CPU wakeups and GPU usage."
    )
    recommendations = llm(prompt)
    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "quick_actions": [
            "Use Mission Control eco mode: npm run start:eco",
            "Avoid unnecessary polling; run scheduled checks at coarse intervals",
            "Run preflight/tour checks on demand rather than continuously",
            "Prefer CLI workflows over GUI when possible",
        ],
        "recommendations": recommendations,
    }
