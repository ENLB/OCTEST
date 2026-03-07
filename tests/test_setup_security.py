import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USERS_PATH = os.path.join(ROOT, "config", "users.yaml")
CHAIR_PATH = os.path.join(ROOT, "config", "chairman_profile.yaml")


@pytest.fixture(autouse=True)
def restore_configs():
    users_backup = open(USERS_PATH, "r", encoding="utf-8").read() if os.path.exists(USERS_PATH) else ""
    chair_backup = open(CHAIR_PATH, "r", encoding="utf-8").read() if os.path.exists(CHAIR_PATH) else ""
    try:
        yield
    finally:
        with open(USERS_PATH, "w", encoding="utf-8") as f:
            f.write(users_backup)
        with open(CHAIR_PATH, "w", encoding="utf-8") as f:
            f.write(chair_backup)


def test_setup_security_non_interactive_from_env():
    env = os.environ.copy()
    env.update(
        {
            "OPENCLAW_CHAIRMAN_PASSWORD": "ChairPass123!",
            "OPENCLAW_OPERATOR_PASSWORD": "OperPass123!",
            "OPENCLAW_VIEWER_PASSWORD": "ViewPass123!",
            "OPENCLAW_CHAIRMAN_PHRASE": "delta-phrase",
        }
    )
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "runtime", "setup_security.py"), "--non-interactive"],
        check=True,
        text=True,
        capture_output=True,
        env=env,
    )
    assert "Security setup complete (non-interactive)" in proc.stdout

    users = open(USERS_PATH, "r", encoding="utf-8").read()
    chair = open(CHAIR_PATH, "r", encoding="utf-8").read()

    assert "sha256:" in users
    assert "CHANGE_ME" not in users
    assert "developer_mode_phrase: delta-phrase" in chair


def test_setup_security_non_interactive_rejects_short_secret():
    env = os.environ.copy()
    env.update(
        {
            "OPENCLAW_CHAIRMAN_PASSWORD": "short",
            "OPENCLAW_OPERATOR_PASSWORD": "OperPass123!",
            "OPENCLAW_VIEWER_PASSWORD": "ViewPass123!",
            "OPENCLAW_CHAIRMAN_PHRASE": "okok",
        }
    )
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "runtime", "setup_security.py"), "--non-interactive"],
        text=True,
        capture_output=True,
        env=env,
    )
    assert proc.returncode != 0
    assert "must be at least" in proc.stderr
