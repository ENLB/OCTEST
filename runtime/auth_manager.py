import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta
from typing import Dict, Optional

from runtime.config_loader import load_structured_text


DEFAULT_CREDENTIALS = {
    "chairman": "chairman123",
    "operator": "operator123",
    "viewer": "viewer123",
}


class AuthManager:
    def __init__(self, base_path: str, logger, audit=None):
        self.base_path = base_path
        self.logger = logger
        self.audit = audit
        self.config_path = os.path.join(base_path, "config", "users.yaml")
        self.sessions_path = os.path.join(base_path, "config", "sessions.json")
        self._ensure_session_file()

    def _ensure_session_file(self):
        os.makedirs(os.path.dirname(self.sessions_path), exist_ok=True)
        if not os.path.exists(self.sessions_path):
            with open(self.sessions_path, "w", encoding="utf-8") as f:
                json.dump({"sessions": {}}, f, indent=2)

    def _default_users_payload(self) -> Dict:
        return {
            "users": [
                {"username": "chairman", "password": "sha256:CHANGE_ME", "role": "chairman"},
                {"username": "operator", "password": "sha256:CHANGE_ME", "role": "operator"},
                {"username": "viewer", "password": "sha256:CHANGE_ME", "role": "viewer"},
            ]
        }

    def _load_users(self) -> Dict:
        if os.path.exists(self.config_path):
            return load_structured_text(self.config_path) or {}
        return self._default_users_payload()

    def _load_sessions(self) -> Dict:
        with open(self.sessions_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_sessions(self, data: Dict):
        with open(self.sessions_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def hash_password(self, raw_password: str) -> str:
        return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()

    def _password_matches(self, provided: str, stored: str) -> bool:
        if stored.startswith("sha256:"):
            digest = stored.split(":", 1)[1]
            if digest == "CHANGE_ME":
                return False
            return self.hash_password(provided) == digest
        return provided == stored

    def has_insecure_defaults(self) -> bool:
        users = self._load_users().get("users", [])
        for user in users:
            username = str(user.get("username", ""))
            stored = str(user.get("password", ""))
            if stored in {"", "sha256:CHANGE_ME", "CHANGE_ME"}:
                return True
            default_plain = DEFAULT_CREDENTIALS.get(username)
            if default_plain and stored == default_plain:
                return True
            if default_plain and stored == f"sha256:{self.hash_password(default_plain)}":
                return True
        return False

    def login(self, username: str, password: str) -> Dict:
        if self.has_insecure_defaults():
            return {
                "status": "error",
                "message": "Insecure default credentials detected. Run setup: python runtime/setup_security.py",
            }

        users = self._load_users().get("users", [])
        user = next((u for u in users if u.get("username") == username), None)
        if not user or not self._password_matches(password, str(user.get("password", ""))):
            if self.audit:
                self.audit.log_event("login_failed", {"username": username})
            return {"status": "error", "message": "Invalid credentials"}

        token = secrets.token_hex(16)
        sessions = self._load_sessions()
        sessions.setdefault("sessions", {})[token] = {
            "username": username,
            "role": user.get("role", "viewer"),
            "expires_at": (datetime.utcnow() + timedelta(hours=12)).isoformat() + "Z",
        }
        self._save_sessions(sessions)
        if self.audit:
            self.audit.log_event("login_success", {"username": username, "role": user.get("role", "viewer")})
        return {"status": "ok", "token": token, "username": username, "role": user.get("role", "viewer")}

    def get_session(self, token: str) -> Optional[Dict]:
        if not token:
            return None
        sessions = self._load_sessions().get("sessions", {})
        session = sessions.get(token)
        if not session:
            return None
        try:
            expires = datetime.fromisoformat(session["expires_at"].replace("Z", ""))
            if expires < datetime.utcnow():
                self.logout(token)
                return None
        except Exception:
            self.logout(token)
            return None
        return session

    def require_role(self, token: str, roles) -> Dict:
        session = self.get_session(token)
        if not session:
            return {"ok": False, "message": "Authentication required"}
        if session.get("role") not in roles:
            return {"ok": False, "message": f"Insufficient role. Required: {', '.join(roles)}"}
        return {"ok": True, "session": session}

    def logout(self, token: str):
        sessions = self._load_sessions()
        if token in sessions.get("sessions", {}):
            removed = sessions["sessions"].pop(token)
            self._save_sessions(sessions)
            if self.audit:
                self.audit.log_event("logout", {"username": removed.get("username")})
