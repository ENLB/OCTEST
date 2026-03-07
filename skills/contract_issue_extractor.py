import os


KEYWORDS = ["liability", "termination", "indemnity", "penalty", "breach", "exclusive"]


def run(params: dict, llm, base_path: str):
    rel_path = params.get("path", "data/example_contract.txt")
    full = os.path.join(base_path, rel_path)
    if not os.path.exists(full):
        return {"status": "error", "message": f"File not found: {rel_path}"}

    with open(full, "r", encoding="utf-8") as f:
        text = f.read()

    lines = text.splitlines()
    findings = []
    for idx, line in enumerate(lines, start=1):
        low = line.lower()
        for kw in KEYWORDS:
            if kw in low:
                findings.append({"line": idx, "keyword": kw, "text": line.strip()})
    summary = llm(f"Summarize legal risk findings: {findings[:10]}")
    return {
        "source": rel_path,
        "issues_found": findings,
        "count": len(findings),
        "llm_summary": summary,
        "todo": "DOCX/PDF parsing can be added later behind governance controls.",
    }
