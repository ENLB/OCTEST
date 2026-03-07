def run(params: dict, llm, base_path: str):
    threshold = int(params.get("low_stock_threshold", 10))
    inventory = [
        {"sku": "SV-GLV-001", "name": "Sterile Gloves", "stock": 8},
        {"sku": "SV-MSK-002", "name": "Masks", "stock": 35},
        {"sku": "SV-SAN-003", "name": "Sanitizer", "stock": 4},
    ]
    low = [i for i in inventory if i["stock"] <= threshold]
    return {"threshold": threshold, "low_stock_items": low, "inventory_count": len(inventory)}
