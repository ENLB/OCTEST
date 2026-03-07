import importlib
from typing import Any, Dict


class SkillExecutor:
    def __init__(self, base_path: str, llm_router, logger, audit=None):
        self.base_path = base_path
        self.llm_router = llm_router
        self.logger = logger
        self.audit = audit

    def execute(self, agent: str, skill_name: str, params: Dict[str, Any]):
        module = importlib.import_module(f"skills.{skill_name}")
        self.logger.info("Executing skill=%s params=%s", skill_name, params)
        if self.audit:
            self.audit.log_event("skill_execute", {"agent": agent, "skill": skill_name, "params": params})
        result = module.run(params=params, llm=lambda p: self.llm_router.ask(agent, p), base_path=self.base_path)
        return result
