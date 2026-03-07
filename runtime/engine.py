import json
import logging
import os
from typing import Dict

from runtime.agent_manager import AgentManager
from runtime.approval_pipeline import ApprovalPipeline
from runtime.approval_queue import ApprovalQueue
from runtime.audit_logger import AuditLogger
from runtime.auth_manager import AuthManager
from runtime.compliance_exporter import ComplianceExporter
from runtime.config_loader import load_structured_text
from runtime.gateway_manager import GatewayManager
from runtime.governance import GovernanceManager
from runtime.inbound_manager import InboundManager
from runtime.llm_router import LLMRouter
from runtime.mission_manager import MissionManager
from runtime.policy_engine import PolicyEngine
from runtime.scheduler import Scheduler
from runtime.skill_executor import SkillExecutor
from runtime.tenant_manager import TenantManager


class OpenClawEngine:
    def __init__(self, base_path: str):
        self.base_path = base_path
        self.logger = self._setup_logging()
        self.audit = AuditLogger(base_path)
        self.settings = self._load_settings()

        self.logger.info("Engine start")
        self.audit.log_event("engine_start", {"base_path": base_path})

        self.bootstrap = self._load_bootstrap()
        self.governance = GovernanceManager(base_path, self.logger, self.audit)
        self.auth = AuthManager(base_path, self.logger, self.audit)
        self.tenant_manager = TenantManager(base_path, self.logger, self.audit)
        self.policy_engine = PolicyEngine(base_path, self.logger, self.audit)
        self.approval_queue = ApprovalQueue(base_path, self.logger, self.audit)
        self.inbound_manager = InboundManager(base_path, self.logger, self.audit)
        self.compliance_exporter = ComplianceExporter(base_path, self.logger)

        self.approval = ApprovalPipeline(
            self.governance,
            self.logger,
            self.audit,
            self.approval_queue,
            self.policy_engine,
            self.tenant_manager,
        )
        self.llm_router = LLMRouter(base_path, self.bootstrap, self.logger)
        self.gateways = GatewayManager(base_path, self.logger)
        self.skill_executor = SkillExecutor(base_path, self.llm_router, self.logger, self.audit)
        self.agent_manager = AgentManager(self.bootstrap)
        self.mission_manager = MissionManager(self.bootstrap, self.skill_executor, self.approval, self.logger, self.audit)
        self.scheduler = Scheduler(self.mission_manager, self.logger, self.audit)

    def _setup_logging(self):
        logs_dir = os.path.join(self.base_path, "logs")
        os.makedirs(logs_dir, exist_ok=True)
        logger = logging.getLogger("openclaw")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            fh = logging.FileHandler(os.path.join(logs_dir, "openclaw.log"), encoding="utf-8")
            fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            logger.addHandler(fh)
        return logger

    def _load_settings(self) -> Dict:
        path = os.path.join(self.base_path, "config", "system_settings.yaml")
        return load_structured_text(path) if os.path.exists(path) else {}

    def _load_bootstrap(self) -> Dict:
        path = os.path.join(self.base_path, "bootstrap", "openclaw_bootstrap.yaml")
        data = load_structured_text(path)
        self.logger.info("Bootstrap loaded from %s", path)
        self.audit.log_event("bootstrap_loaded", {"path": path})
        return data

    def _requires_execution_phrase(self) -> bool:
        return bool(self.settings.get("require_chairman_phrase_for_execution", False))

    def _check_execution_phrase(self, phrase: str) -> Dict:
        if not self._requires_execution_phrase() or self.governance.validate_chairman_phrase(phrase):
            return {"ok": True}
        return {
            "ok": False,
            "status": "denied",
            "message": "Chairman approval phrase required before execution.",
        }

    def list_missions(self):
        return self.mission_manager.list_missions()

    def run_mission(self, mission_id: str, execution_phrase: str = ""):
        gate = self._check_execution_phrase(execution_phrase)
        if not gate.get("ok"):
            return gate
        return self.mission_manager.run_mission(mission_id)

    def get_mode(self):
        return self.governance.get_mode()

    def login(self, username: str, password: str):
        return self.auth.login(username, password)

    def list_approval_requests(self, status: str = ""):
        return {"status": "ok", "requests": self.approval_queue.list_requests(status=status or None)}

    def decide_approval_request(self, request_id: str, decision: str, decided_by: str, reason: str = ""):
        return self.approval_queue.decide(request_id, decision, decided_by, reason)

    def request_mode_change(self, target_mode: str, phrase: str = ""):
        ok, message = self.governance.request_mode_change(target_mode, phrase)
        self.audit.log_event("mode_change_request", {"target_mode": target_mode, "ok": ok, "message": message})
        return {"ok": ok, "message": message, "mode": self.get_mode()}

    def approval_check(self, action_type: str, details=None, chairman_approved=False):
        result = self.approval.evaluate(action_type, details=details, chairman_approved=chairman_approved)
        decision = {"approved": result.approved, "reason": result.reason, "request_id": result.request_id}
        self.audit.log_event("approval_check", {"action_type": action_type, "decision": decision, "details": details or {}})
        return decision

    def draft_message(self, channel: str, recipient: str, message: str):
        if channel == "whatsapp":
            return self.gateways.get("whatsapp").draft_message(recipient, message)
        if channel == "telegram":
            return self.gateways.get("telegram").draft_message(recipient, message)
        return {"status": "error", "message": f"Unsupported channel: {channel}"}

    def send_message(self, channel: str, recipient: str, message: str, chairman_approved: bool = False, execution_phrase: str = ""):
        gate = self._check_execution_phrase(execution_phrase)
        if not gate.get("ok"):
            return gate

        action_type = "send_whatsapp" if channel == "whatsapp" else "send_telegram"
        decision = self.approval.evaluate(
            action_type=action_type,
            details={"channel": channel, "recipient": recipient},
            chairman_approved=chairman_approved,
        )
        if not decision.approved:
            return {"status": "denied", "reason": decision.reason, "request_id": decision.request_id}

        if channel == "whatsapp":
            return self.gateways.get("whatsapp").send_message(recipient, message)
        if channel == "telegram":
            return self.gateways.get("telegram").send_message(recipient, message)
        return {"status": "error", "message": f"Unsupported channel: {channel}"}

    def run_scheduler_tick(self, execution_phrase: str = ""):
        gate = self._check_execution_phrase(execution_phrase)
        if not gate.get("ok"):
            return gate
        ran = self.scheduler.tick()
        self.audit.log_event("scheduler_tick", {"missions_run": len(ran)})
        return ran

    def llm_healthcheck(self):
        providers = []
        route = self.llm_router.routing
        checks = [
            (route.get("default_provider", "openai"), route.get("default_model", "gpt-4o-mini")),
            (route.get("fallback_provider", "anthropic"), route.get("fallback_model", "claude-3-5-sonnet-latest")),
        ]

        gemini_default = ("gemini", "gemini-1.5-flash")
        provider_cfg = route.get("providers", {})
        if provider_cfg.get("gemini", {}).get("enabled", True):
            checks.append(gemini_default)

        unique_checks = []
        seen = set()
        for item in checks:
            if item not in seen:
                seen.add(item)
                unique_checks.append(item)

        for provider, model in unique_checks:
            try:
                result = self.llm_router._ask_live(provider, model, "Respond with OK")
                providers.append({"provider": provider, "model": model, "ok": True, "stub": result.get("stub", False)})
            except Exception as exc:
                providers.append({"provider": provider, "model": model, "ok": False, "error": str(exc)})
        return {"status": "ok", "providers": providers}

    def preflight_check(self):
        checks = []
        insecure_creds = self.auth.has_insecure_defaults()
        checks.append(
            {
                "name": "credentials_configured",
                "ok": not insecure_creds,
                "severity": "critical",
                "message": "Credentials are configured" if not insecure_creds else "Insecure/default credentials detected. Run runtime/setup_security.py",
            }
        )

        phrase_is_default = self.governance.get_approval_phrase() == "yahoo"
        checks.append(
            {
                "name": "chairman_phrase_hardened",
                "ok": not phrase_is_default,
                "severity": "high",
                "message": "Chairman phrase customized" if not phrase_is_default else "Chairman phrase still default ('yahoo'). Change it via runtime/setup_security.py",
            }
        )

        exec_phrase_enabled = bool(self.settings.get("require_chairman_phrase_for_execution", False))
        checks.append(
            {
                "name": "execution_phrase_enforced",
                "ok": exec_phrase_enabled,
                "severity": "high",
                "message": "Execution phrase gate enabled" if exec_phrase_enabled else "Execution phrase gate disabled",
            }
        )

        llm = self.llm_healthcheck()
        llm_ok = any(item.get("ok") for item in llm.get("providers", []))
        checks.append(
            {
                "name": "llm_provider_reachable",
                "ok": llm_ok,
                "severity": "medium",
                "message": "At least one LLM provider responded" if llm_ok else "No LLM providers reachable with current keys/config",
            }
        )

        overall_ok = all(item["ok"] for item in checks if item["severity"] in {"critical", "high"})
        return {"status": "ok", "ready_for_external_production": overall_ok, "checks": checks}

    def dashboard_summary(self):
        pending = len(self.approval_queue.list_requests(status="pending"))
        preflight = self.preflight_check()
        return {
            "status": "ok",
            "mode": self.get_mode(),
            "active_tenant": self.tenant_manager.get_active_tenant(),
            "mission_count": len(self.list_missions()),
            "pending_approvals": pending,
            "ready_for_external_production": preflight.get("ready_for_external_production", False),
        }

    def list_tenants(self):
        return {
            "status": "ok",
            "tenants": self.tenant_manager.list_tenants(),
            "active_tenant": self.tenant_manager.get_active_tenant(),
        }

    def set_tenant(self, tenant_id: str):
        return self.tenant_manager.set_active_tenant(tenant_id)

    def ingest_inbound(self, channel: str, sender: str, message: str):
        tenant = self.tenant_manager.get_active_tenant()
        record = self.inbound_manager.ingest(channel=channel, sender=sender, message=message, tenant=tenant)
        return {"status": "ok", "request": record}

    def list_inbound(self, status: str = ""):
        return {"status": "ok", "requests": self.inbound_manager.list_requests(status)}

    def set_inbound_status(self, request_id: str, status: str):
        return self.inbound_manager.update_status(request_id, status)

    def export_compliance_snapshot(self):
        return self.compliance_exporter.export_soc_snapshot(
            self.dashboard_summary(),
            self.preflight_check(),
            self.list_approval_requests(),
            self.list_inbound(),
            self.tenant_manager.get_active_tenant(),
        )

    def to_json(self):
        return json.dumps({"mode": self.get_mode(), "mission_count": len(self.list_missions())})
