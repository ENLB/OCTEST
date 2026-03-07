import argparse
import getpass
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from runtime.auth_manager import AuthManager
from runtime.governance import GovernanceManager


def _prompt_password(label: str) -> str:
    while True:
        p1 = getpass.getpass(f"Enter password for {label}: ").strip()
        p2 = getpass.getpass(f"Confirm password for {label}: ").strip()
        if len(p1) < 8:
            print("Password must be at least 8 characters.")
            continue
        if p1 != p2:
            print("Passwords do not match.")
            continue
        return p1


def _prompt_phrase() -> str:
    while True:
        phrase = input("Enter chairman approval phrase (min 4 chars): ").strip()
        if len(phrase) >= 4:
            return phrase
        print("Phrase too short.")


def _env_or_arg(name: str, arg_value: str) -> str:
    return (arg_value or os.getenv(name, "")).strip()


def _require_min_len(label: str, value: str, minimum: int) -> str:
    if len(value) < minimum:
        raise ValueError(f"{label} must be at least {minimum} characters")
    return value


def parse_args():
    parser = argparse.ArgumentParser(description="Initialize OpenClaw credentials and chairman phrase.")
    parser.add_argument("--non-interactive", action="store_true", help="Read all secrets from args/env and fail if missing.")
    parser.add_argument("--chairman-password", default="")
    parser.add_argument("--operator-password", default="")
    parser.add_argument("--viewer-password", default="")
    parser.add_argument("--chairman-phrase", default="")
    return parser.parse_args()


def main():
    args = parse_args()

    class _DummyLogger:
        def info(self, *_a, **_k):
            return None

    logger = _DummyLogger()
    auth = AuthManager(ROOT, logger)
    governance = GovernanceManager(ROOT, logger)

    if args.non_interactive:
        chairman_password = _require_min_len(
            "chairman password", _env_or_arg("OPENCLAW_CHAIRMAN_PASSWORD", args.chairman_password), 8
        )
        operator_password = _require_min_len(
            "operator password", _env_or_arg("OPENCLAW_OPERATOR_PASSWORD", args.operator_password), 8
        )
        viewer_password = _require_min_len(
            "viewer password", _env_or_arg("OPENCLAW_VIEWER_PASSWORD", args.viewer_password), 8
        )
        phrase = _require_min_len("chairman phrase", _env_or_arg("OPENCLAW_CHAIRMAN_PHRASE", args.chairman_phrase), 4)
    else:
        chairman_password = _prompt_password("chairman")
        operator_password = _prompt_password("operator")
        viewer_password = _prompt_password("viewer")
        phrase = _prompt_phrase()

    lines = ["users:"]
    for username, role, password in [
        ("chairman", "chairman", chairman_password),
        ("operator", "operator", operator_password),
        ("viewer", "viewer", viewer_password),
    ]:
        digest = auth.hash_password(password)
        lines.append(f"  - username: {username}")
        lines.append(f"    password: sha256:{digest}")
        lines.append(f"    role: {role}")

    users_path = os.path.join(ROOT, "config", "users.yaml")
    with open(users_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    with open(governance.chairman_profile_path, "w", encoding="utf-8") as f:
        f.write("chairman_name: Chairman of the Board\n")
        f.write(f"developer_mode_phrase: {phrase}\n")

    mode = "non-interactive" if args.non_interactive else "interactive"
    print(f"Security setup complete ({mode}). Credentials and chairman phrase have been updated.")


if __name__ == "__main__":
    main()
