from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class ApprovalResult:
    approved: bool
    reason: str
    request_id: Optional[str] = None


class ApprovalPipeline:
    def __init__(self, governance, logger, audit=None, approval_queue=None, policy_engine=None, tenant_manager=None):
        self.governance = governance
        self.logger = logger
        self.audit = audit
        self.approval_queue = approval_queue
        self.policy_engine = policy_engine
        self.tenant_manager = tenant_manager

    def evaluate(self, action_type: str, details: Optional[Dict] = None, chairman_approved: bool = False) -> ApprovalResult:
        details = details or {}
        mode = self.governance.get_mode()

        if self.tenant_manager:
            details = {**details, "tenant": self.tenant_manager.get_active_tenant()}

        if self.policy_engine:
            policy = self.policy_engine.evaluate(action_type=action_type, mode=mode, details=details)
            effect = policy.get("effect", "allow")
            if effect == "block":
                msg = policy.get("reason", "Blocked by policy")
                return ApprovalResult(False, msg)
            # For allow/require_approval, continue through governance checks.

        decision = self.governance.assess_action(action_type)
        if decision.allowed:
            self.logger.info("Approval pipeline auto-approved safe action: %s", action_type)
            if self.audit:
                self.audit.log_event("approval_auto_approved", {"action_type": action_type, "details": details})
            return ApprovalResult(True, decision.reason)

        if chairman_approved:
            self.logger.info("Chairman approved real-world action: %s details=%s", action_type, details)
            if self.audit:
                self.audit.log_event("approval_chairman_approved", {"action_type": action_type, "details": details})
            return ApprovalResult(True, "Chairman approval received.")

        request_id = None
        if self.approval_queue:
            request = self.approval_queue.add_request(action_type=action_type, details=details)
            request_id = request.get("id")

        denial_reason = decision.reason
        if request_id:
            denial_reason = f"{denial_reason} Approval request queued: {request_id}"
        self.logger.warning("Approval denied for action=%s details=%s", action_type, details)
        if self.audit:
            self.audit.log_event(
                "approval_denied",
                {
                    "action_type": action_type,
                    "details": details,
                    "reason": decision.reason,
                    "request_id": request_id,
                },
            )
        return ApprovalResult(False, denial_reason, request_id=request_id)
