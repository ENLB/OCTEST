from datetime import datetime
from typing import Dict, List


class Scheduler:
    def __init__(self, mission_manager, logger, audit=None):
        self.mission_manager = mission_manager
        self.logger = logger
        self.audit = audit

    def _matches_daily_cron(self, cron_expr: str, now: datetime) -> bool:
        # Supports only "M H * * *"
        parts = cron_expr.split()
        if len(parts) != 5:
            return False
        minute, hour, d, m, w = parts
        if d != "*" or m != "*" or w != "*":
            return False
        if not minute.isdigit() or not hour.isdigit():
            return False
        return int(minute) == now.minute and int(hour) == now.hour

    def tick(self, now: datetime = None) -> List[Dict]:
        now = now or datetime.now()
        ran = []
        for mission in self.mission_manager.list_missions():
            schedule = mission.get("schedule")
            if schedule and self._matches_daily_cron(schedule, now):
                self.logger.info("Scheduler running mission=%s", mission["id"])
                if self.audit:
                    self.audit.log_event("scheduler_mission_triggered", {"mission_id": mission["id"]})
                ran.append(self.mission_manager.run_mission(mission["id"]))
        return ran
