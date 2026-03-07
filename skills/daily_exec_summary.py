from datetime import datetime


def run(params: dict, llm, base_path: str):
    context = params.get("context", "operations")
    prompt = (
        "Create a concise executive summary with priorities, risks, and next actions "
        f"for the following context: {context}."
    )
    summary = llm(prompt)
    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "context": context,
        "summary": summary,
    }
