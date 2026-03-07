from datetime import datetime
from typing import Dict, List


class MissionManager:
    def __init__(self, bootstrap: Dict, skill_executor, approval_pipeline, logger, audit=None):
        self.bootstrap = bootstrap
        self.skill_executor = skill_executor
        self.approval_pipeline = approval_pipeline
        self.logger = logger
        self.audit = audit

    def list_missions(self) -> List[Dict]:
        return self.bootstrap.get("missions", [])

    def run_mission(self, mission_id: str) -> Dict:
        mission = next((m for m in self.list_missions() if m["id"] == mission_id), None)
        if not mission:
            return {"status": "error", "message": f"Mission {mission_id} not found"}

        self.logger.info("Mission started id=%s", mission_id)
        if self.audit:
            self.audit.log_event("mission_started", {"mission_id": mission_id})
        results = []
        for index, step in enumerate(mission.get("steps", []), start=1):
            skill = step["skill"]
            params = step.get("params", {})
            action_type = step.get("action_type")
            chairman_approved = bool(step.get("chairman_approved", False))

            if action_type:
                decision = self.approval_pipeline.evaluate(
                    action_type=action_type,
                    details={"mission_id": mission_id, "step": index, "skill": skill},
                    chairman_approved=chairman_approved,
                )
                if not decision.approved:
                    self.logger.warning(
                        "Mission step blocked mission=%s step=%s skill=%s reason=%s",
                        mission_id,
                        index,
                        skill,
                        decision.reason,
                    )
                    results.append({
                        "step": index,
                        "skill": skill,
                        "status": "blocked",
                        "reason": decision.reason,
                    })
                    if self.audit:
                        self.audit.log_event("mission_step_blocked", {"mission_id": mission_id, "step": index, "skill": skill, "reason": decision.reason})
                    continue

            out = self.skill_executor.execute(mission.get("agent", "default"), skill, params)
            results.append({"step": index, "skill": skill, "status": "ok", "output": out})

        response = {
            "status": "ok",
            "mission_id": mission_id,
            "run_at": datetime.utcnow().isoformat() + "Z",
            "results": results,
        }
        self.logger.info("Mission completed id=%s", mission_id)
        if self.audit:
            self.audit.log_event("mission_completed", {"mission_id": mission_id, "result_count": len(results)})
        return response
