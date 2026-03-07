import os
import time
from typing import Dict

try:
    import requests
except Exception:
    requests = None

from runtime.config_loader import load_structured_text
from runtime.model_manager import ModelManager


class LLMRouter:
    def __init__(self, base_path: str, bootstrap: Dict, logger):
        self.base_path = base_path
        self.bootstrap = bootstrap
        self.logger = logger
        self.routing_path = os.path.join(base_path, "config", "llm_routing.yaml")
        self.settings_path = os.path.join(base_path, "config", "system_settings.yaml")

        self.routing = self._load_routing()
        self.settings = self._load_settings()
        self.model_manager = ModelManager(self.routing)

    def _load_settings(self) -> Dict:
        if os.path.exists(self.settings_path):
            return load_structured_text(self.settings_path) or {}
        return {}

    def _load_routing(self) -> Dict:
        default = {
            "default_provider": "openai",
            "default_model": "gpt-4o-mini",
            "fallback_provider": "anthropic",
            "fallback_model": "claude-3-5-sonnet-latest",
            "request_timeout_s": 30,
            "retries": 2,
            "agents": {},
            "providers": {
                "openai": {"enabled": True},
                "anthropic": {"enabled": True},
                "gemini": {"enabled": True},
            },
        }
        if os.path.exists(self.routing_path):
            loaded = load_structured_text(self.routing_path) or {}
            default.update(loaded)
        return default

    def route_for_agent(self, agent: str) -> Dict:
        bootstrap_routing = (self.bootstrap.get("llm_routing") or {}).get("agents", {})
        if agent in bootstrap_routing:
            return bootstrap_routing[agent]
        return self.routing.get("agents", {}).get(
            agent,
            {"provider": self.routing["default_provider"], "model": self.routing["default_model"]},
        )

    def _request_openai(self, model: str, prompt: str) -> Dict:
        key = os.getenv("OPENAI_API_KEY") or self.settings.get("openai_api_key", "")
        if not key:
            raise RuntimeError("OPENAI_API_KEY missing")

        if requests is None:
            raise RuntimeError("requests dependency missing")

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        }
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=payload,
            timeout=self.routing.get("request_timeout_s", 30),
        )
        resp.raise_for_status()
        data = resp.json()
        message = data["choices"][0]["message"]["content"]
        return {"provider": "openai", "model": model, "stub": False, "message": message}

    def _request_anthropic(self, model: str, prompt: str) -> Dict:
        key = os.getenv("ANTHROPIC_API_KEY") or self.settings.get("anthropic_api_key", "")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY missing")

        if requests is None:
            raise RuntimeError("requests dependency missing")

        payload = {
            "model": model,
            "max_tokens": 500,
            "messages": [{"role": "user", "content": prompt}],
        }
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self.routing.get("request_timeout_s", 30),
        )
        resp.raise_for_status()
        data = resp.json()
        content = data.get("content", [])
        text = content[0].get("text", "") if content else ""
        return {"provider": "anthropic", "model": model, "stub": False, "message": text}

    def _request_gemini(self, model: str, prompt: str) -> Dict:
        key = os.getenv("GEMINI_API_KEY") or self.settings.get("gemini_api_key", "")
        if not key:
            raise RuntimeError("GEMINI_API_KEY missing")

        if requests is None:
            raise RuntimeError("requests dependency missing")

        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        resp = requests.post(
            f"{endpoint}?key={key}",
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=self.routing.get("request_timeout_s", 30),
        )
        resp.raise_for_status()
        data = resp.json()
        candidates = data.get("candidates", [])
        text = ""
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            if parts:
                text = parts[0].get("text", "")
        return {"provider": "gemini", "model": model, "stub": False, "message": text}

    def _ask_live(self, provider: str, model: str, prompt: str) -> Dict:
        retries = int(self.routing.get("retries", 2))
        for attempt in range(retries + 1):
            try:
                if provider == "openai":
                    return self._request_openai(model, prompt)
                if provider == "anthropic":
                    return self._request_anthropic(model, prompt)
                if provider == "gemini":
                    return self._request_gemini(model, prompt)
                raise RuntimeError(f"Unsupported provider: {provider}")
            except Exception as exc:
                self.logger.warning(
                    "LLM request failed provider=%s model=%s attempt=%s error=%s",
                    provider,
                    model,
                    attempt + 1,
                    exc,
                )
                if attempt < retries:
                    time.sleep(0.5 * (attempt + 1))
                else:
                    raise
        raise RuntimeError("Unreachable retry state")

    def ask(self, agent: str, prompt: str) -> Dict:
        route = self.route_for_agent(agent)
        primary_provider = route.get("provider", self.routing["default_provider"])
        primary_model = route.get("model", self.routing["default_model"])
        fallback_provider = self.routing.get("fallback_provider", "anthropic")
        fallback_model = self.routing.get("fallback_model", "claude-3-5-sonnet-latest")

        try:
            return self._ask_live(primary_provider, primary_model, prompt)
        except Exception:
            self.logger.warning("Primary provider failed, attempting fallback provider=%s", fallback_provider)

        try:
            return self._ask_live(fallback_provider, fallback_model, prompt)
        except Exception:
            self.logger.warning("Fallback provider failed, returning stub response")
            return self.model_manager.default_stub(prompt, primary_provider, primary_model)
