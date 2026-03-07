class AgentManager:
    def __init__(self, bootstrap):
        self.bootstrap = bootstrap

    def list_agents(self):
        return self.bootstrap.get("agents", [])
