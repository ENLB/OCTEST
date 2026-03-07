import csv
import os


def run(params: dict, llm, base_path: str):
    rel_path = params.get("path", "data/qs_input.csv")
    full = os.path.join(base_path, rel_path)

    if not os.path.exists(full):
        return {"status": "error", "message": f"CSV not found: {rel_path}"}

    subtotal = 0.0
    items = []
    with open(full, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            qty = float(row.get("qty", 0))
            rate = float(row.get("rate", 0))
            amount = qty * rate
            subtotal += amount
            items.append({**row, "amount": round(amount, 2)})

    return {
        "items": items,
        "subtotal": round(subtotal, 2),
        "vat_20": round(subtotal * 0.2, 2),
        "total": round(subtotal * 1.2, 2),
    }
