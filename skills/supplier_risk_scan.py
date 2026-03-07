import csv
import os


def run(params: dict, llm, base_path: str):
    rel_path = params.get("path", "data/supplier_risk.csv")
    threshold = float(params.get("risk_threshold", 0.6))
    full_path = os.path.join(base_path, rel_path)

    rows = []
    if os.path.exists(full_path):
        with open(full_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    else:
        rows = [
            {"supplier": "Default MedSupply", "risk_score": "0.72", "note": "delays"},
            {"supplier": "Default BuildCo", "risk_score": "0.33", "note": "stable"},
        ]

    flagged = [r for r in rows if float(r.get("risk_score", 0)) >= threshold]
    advisory = llm(
        "Give mitigation actions for these suppliers: " + ", ".join([f"{r.get('supplier')} ({r.get('risk_score')})" for r in flagged])
    )
    return {
        "threshold": threshold,
        "total_suppliers": len(rows),
        "flagged_suppliers": flagged,
        "mitigation_advisory": advisory,
    }
