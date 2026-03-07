import json
import os
import uuid
from datetime import datetime
from typing import Dict, List


class InboundManager:
    def __init__(self, base_path: str, logger, audit=None):
        self.path = os.path.join(base_path, "config", "inbound_queue.json")
        self.logger = logger
        self.audit = audit
        self._ensure_file()

    def _ensure_file(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        if not os.path.exists(self.path):
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"requests": []}, f, indent=2)

    def _read(self) -> Dict:
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: Dict):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def ingest(self, channel: str, sender: str, message: str, tenant: str = "default") -> Dict:
        record = {
            "id": str(uuid.uuid4()),
            "channel": channel,
            "sender": sender,
            "message": message,
            "tenant": tenant,
            "status": "triage_pending",
            "created_at": datetime.utcnow().isoformat() + "Z",
        }
        data = self._read()
        data.setdefault("requests", []).append(record)
        self._write(data)
        if self.audit:
            self.audit.log_event("inbound_ingested", {"id": record["id"], "channel": channel, "tenant": tenant})
        return record

    def list_requests(self, status: str = "") -> List[Dict]:
        rows = self._read().get("requests", [])
        if status:
            return [r for r in rows if r.get("status") == status]
        return rows

    def update_status(self, request_id: str, status: str) -> Dict:
        data = self._read()
        for req in data.get("requests", []):
            if req.get("id") == request_id:
                req["status"] = status
                req["updated_at"] = datetime.utcnow().isoformat() + "Z"
                self._write(data)
                if self.audit:
                    self.audit.log_event("inbound_status_updated", {"id": request_id, "status": status})
                return {"status": "ok", "request": req}
        return {"status": "error", "message": "Request not found"}
