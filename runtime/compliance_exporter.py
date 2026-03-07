import json
import os
from datetime import datetime
from typing import Dict


class ComplianceExporter:
    def __init__(self, base_path: str, logger):
        self.base_path = base_path
        self.logger = logger

    def export_soc_snapshot(self, summary: Dict, preflight: Dict, approvals: Dict, inbound: Dict, tenant: str) -> Dict:
        out_dir = os.path.join(self.base_path, "logs", "compliance_exports")
        os.makedirs(out_dir, exist_ok=True)
        ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        path = os.path.join(out_dir, f"soc_snapshot_{tenant}_{ts}.json")
        payload = {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "tenant": tenant,
            "dashboard_summary": summary,
            "preflight": preflight,
            "approval_queue": approvals,
            "inbound_queue": inbound,
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        return {"status": "ok", "path": path, "snapshot": payload}
