import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional


class ApprovalQueue:
    def __init__(self, base_path: str, logger, audit=None):
        self.path = os.path.join(base_path, "config", "approval_queue.json")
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

    def add_request(self, action_type: str, details: Dict) -> Dict:
        req = {
            "id": str(uuid.uuid4()),
            "action_type": action_type,
            "details": details,
            "status": "pending",
            "created_at": datetime.utcnow().isoformat() + "Z",
            "decision_at": None,
            "decided_by": None,
            "decision_reason": None,
        }
        data = self._read()
        data.setdefault("requests", []).append(req)
        self._write(data)
        if self.audit:
            self.audit.log_event("approval_request_created", {"request_id": req["id"], "action_type": action_type})
        return req

    def list_requests(self, status: Optional[str] = None) -> List[Dict]:
        requests = self._read().get("requests", [])
        if status:
            return [r for r in requests if r.get("status") == status]
        return requests

    def decide(self, request_id: str, decision: str, decided_by: str, reason: str = "") -> Dict:
        if decision not in {"approved", "denied"}:
            return {"status": "error", "message": "Decision must be approved or denied"}
        data = self._read()
        for req in data.get("requests", []):
            if req.get("id") == request_id:
                if req.get("status") != "pending":
                    return {"status": "error", "message": "Request already decided"}
                req["status"] = decision
                req["decision_at"] = datetime.utcnow().isoformat() + "Z"
                req["decided_by"] = decided_by
                req["decision_reason"] = reason
                self._write(data)
                if self.audit:
                    self.audit.log_event("approval_request_decided", {
                        "request_id": request_id,
                        "decision": decision,
                        "decided_by": decided_by,
                        "reason": reason,
                    })
                return {"status": "ok", "request": req}
        return {"status": "error", "message": "Request not found"}
