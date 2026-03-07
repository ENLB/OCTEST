import csv
import os


def run(params: dict, llm, base_path: str):
    rel_path = params.get("path", "data/procurement_options.csv")
    full = os.path.join(base_path, rel_path)
    rows = []
    if os.path.exists(full):
        with open(full, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    else:
        rows = [
            {"supplier": "AlphaMed", "unit_price": "20", "lead_days": "5"},
            {"supplier": "BetaSupply", "unit_price": "18", "lead_days": "8"},
        ]

    ranked = sorted(rows, key=lambda r: (float(r.get("unit_price", 9999)), int(r.get("lead_days", 9999))))
    return {"options": ranked, "recommended": ranked[0] if ranked else None}
