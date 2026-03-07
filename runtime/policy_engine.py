import os
from typing import Dict, List

from runtime.config_loader import load_structured_text


class PolicyEngine:
    def __init__(self, base_path: str, logger, audit=None):
        self.base_path = base_path
        self.logger = logger
        self.audit = audit
        self.path = os.path.join(base_path, "config", "policies.yaml")
        self.policies = self._load_policies()

    def _load_policies(self) -> Dict:
        default = {
            "rules": [
                {
                    "id": "block_prod_config_changes",
                    "action_type": "change_config",
                    "mode": "production",
                    "effect": "block",
                    "reason": "Config changes are blocked in production by policy.",
                }
            ]
        }
        if os.path.exists(self.path):
            loaded = load_structured_text(self.path) or {}
            default.update(loaded)
        return default

    def evaluate(self, action_type: str, mode: str, details: Dict = None) -> Dict:
        details = details or {}
        rules: List[Dict] = self.policies.get("rules", [])
        for rule in rules:
            if rule.get("action_type") not in {action_type, "*"}:
                continue
            rule_mode = rule.get("mode")
            if rule_mode and rule_mode != mode:
                continue

            effect = rule.get("effect", "allow")
            reason = rule.get("reason", f"Policy {rule.get('id', 'unnamed')} applied")
            result = {"effect": effect, "reason": reason, "rule_id": rule.get("id")}
            if self.audit:
                self.audit.log_event("policy_evaluated", {
                    "action_type": action_type,
                    "mode": mode,
                    "details": details,
                    "result": result,
                })
            return result
        return {"effect": "allow", "reason": "No matching policy rule."}
