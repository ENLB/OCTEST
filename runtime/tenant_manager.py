import json
import os
from typing import Dict, List

from runtime.config_loader import load_structured_text


class TenantManager:
    def __init__(self, base_path: str, logger, audit=None):
        self.base_path = base_path
        self.logger = logger
        self.audit = audit
        self.tenants_path = os.path.join(base_path, "config", "tenants.yaml")
        self.state_path = os.path.join(base_path, "config", "tenant_state.json")
        self._ensure_state()

    def _ensure_state(self):
        if not os.path.exists(self.state_path):
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump({"active_tenant": "default"}, f, indent=2)

    def list_tenants(self) -> List[Dict]:
        if os.path.exists(self.tenants_path):
            data = load_structured_text(self.tenants_path) or {}
            return data.get("tenants", [])
        return [{"id": "default", "name": "Default Tenant", "status": "active"}]

    def get_active_tenant(self) -> str:
        with open(self.state_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("active_tenant", "default")

    def set_active_tenant(self, tenant_id: str) -> Dict:
        tenant_ids = {t.get("id") for t in self.list_tenants()}
        if tenant_id not in tenant_ids:
            return {"status": "error", "message": f"Unknown tenant: {tenant_id}"}
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump({"active_tenant": tenant_id}, f, indent=2)
        if self.audit:
            self.audit.log_event("tenant_switched", {"tenant_id": tenant_id})
        return {"status": "ok", "active_tenant": tenant_id}
