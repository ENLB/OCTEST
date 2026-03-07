import json
import os
from datetime import datetime
from typing import Any, Dict


class AuditLogger:
    """Structured JSONL audit trail for governance-critical events."""

    def __init__(self, base_path: str):
        self.audit_path = os.path.join(base_path, "logs", "audit.jsonl")
        os.makedirs(os.path.dirname(self.audit_path), exist_ok=True)

    def log_event(self, event_type: str, payload: Dict[str, Any]):
        record = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": event_type,
            "payload": payload,
        }
        with open(self.audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
