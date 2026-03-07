def run(params: dict, llm, base_path: str):
    limit = int(params.get("limit", 5))
    orders = [
        {"order_id": 1001, "customer": "SEVCURA", "value": 120.0, "status": "processing"},
        {"order_id": 1002, "customer": "SEVCURA", "value": 75.5, "status": "pending"},
        {"order_id": 1003, "customer": "Hospital A", "value": 430.0, "status": "completed"},
    ][:limit]
    return {"orders": orders, "count": len(orders), "note": "Read-only stub orders."}
