import os
from typing import Dict


class ModelManager:
    def __init__(self, settings: Dict):
        self.settings = settings

    def has_provider_key(self, provider: str) -> bool:
        if provider == "openai":
            return bool(os.getenv("OPENAI_API_KEY"))
        if provider == "anthropic":
            return bool(os.getenv("ANTHROPIC_API_KEY"))
        if provider == "gemini":
            return bool(os.getenv("GEMINI_API_KEY"))
        return False

    def default_stub(self, prompt: str, provider: str, model: str) -> Dict:
        return {
            "provider": provider,
            "model": model,
            "stub": True,
            "message": f"Stub response (no API key) for prompt: {prompt[:120]}",
        }
