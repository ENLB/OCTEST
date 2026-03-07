import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Tuple

from runtime.config_loader import load_structured_text


REAL_WORLD_ACTIONS = {
    "send_email",
    "publish_wordpress",
    "submit_web_form",
    "place_order",
    "write_external_crm",
    "change_config",
    "install_skill",
    "send_whatsapp",
    "send_telegram",
}


@dataclass
class GovernanceDecision:
    allowed: bool
    reason: str


class GovernanceManager:
    def __init__(self, base_path: str, logger, audit=None):
        self.base_path = base_path
        self.logger = logger
        self.config_dir = os.path.join(base_path, "config")
        self.audit = audit
        self.mode_state_path = os.path.join(self.config_dir, "mode_state.json")
        self.chairman_profile_path = os.path.join(self.config_dir, "chairman_profile.yaml")
        self._ensure_mode_file()

    def _ensure_mode_file(self):
        if not os.path.exists(self.mode_state_path):
            with open(self.mode_state_path, "w", encoding="utf-8") as f:
                json.dump({"mode": "production"}, f, indent=2)

    def get_mode(self) -> str:
        with open(self.mode_state_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("mode", "production")

    def _set_mode(self, mode: str):
        with open(self.mode_state_path, "w", encoding="utf-8") as f:
            json.dump({"mode": mode}, f, indent=2)
        self.logger.info("Mode changed to %s", mode)
        if self.audit:
            self.audit.log_event("mode_changed", {"mode": mode})

    def get_approval_phrase(self) -> str:
        if not os.path.exists(self.chairman_profile_path):
            return "yahoo"
        data = load_structured_text(self.chairman_profile_path)
        return data.get("developer_mode_phrase", "yahoo")

    def request_mode_change(self, target_mode: str, phrase: str = "") -> Tuple[bool, str]:
        current = self.get_mode()
        if target_mode == current:
            return True, f"Already in {target_mode} mode."

        if target_mode == "developer":
            needed = self.get_approval_phrase()
            if phrase != needed:
                self.logger.warning("Developer mode request denied: invalid phrase")
                if self.audit:
                    self.audit.log_event("mode_change_denied", {"target_mode": "developer", "reason": "invalid_phrase"})
                return False, "Approval phrase incorrect."
            self._set_mode("developer")
            return True, "Developer mode enabled."

        if target_mode == "production":
            self._set_mode("production")
            return True, "Production mode enabled."

        return False, "Unknown mode requested."



    def validate_chairman_phrase(self, phrase: str) -> bool:
        return phrase == self.get_approval_phrase()

    def assess_action(self, action_type: str) -> GovernanceDecision:
        if action_type in REAL_WORLD_ACTIONS:
            return GovernanceDecision(False, f"{action_type} requires Chairman approval.")
        return GovernanceDecision(True, "Action is safe and can proceed.")

    def serialize(self) -> Dict[str, Any]:
        return {
            "mode": self.get_mode(),
            "approval_phrase_hint": "configured" if os.path.exists(self.chairman_profile_path) else "default",
        }
