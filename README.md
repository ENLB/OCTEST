# OpenClaw v1.2

OpenClaw is a governance-first automation framework where:
- **LLM = CEO** (plans, reasons, drafts, analyzes)
- **Chairman = final authority** for real-world actions
- **Governance first** = auditable mode changes, mission runs, approvals, and role-based controls

---

## TL;DR (new user)

### Windows (fewest clicks)
1. Install **Python 3.11+** and **Node.js LTS**.
2. Clone this repo.
3. Double-click `OpenClaw_Start.bat`.
   - It auto-activates `venv`/`.venv` if present.
   - If credentials are still placeholders, it auto-runs `runtime\setup_security.py`.
   - Then it launches the CLI.

### macOS/Linux (fewest keystrokes)
```bash
make setup
make security
make run
```

If you want Mission Control desktop app:
```bash
make mc-install
make mc-start
```

---

## 1) First-time setup

### Python runtime
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Security bootstrap (required)
```bash
python runtime/setup_security.py
```
This writes:
- secure hashed passwords to `config/users.yaml`
- chairman phrase to `config/chairman_profile.yaml`

Login is blocked until placeholder/default credentials are replaced.

---

## 2) Run OpenClaw CLI

```bash
python runtime/main.py
```

Menu:
1. list missions
2. run mission
3. show current mode
4. request mode change
5. exit

### Mode behavior
- Default mode: **production**
- Switching to **developer** requires chairman phrase
- Switching back to **production** does not

---

## 3) Mission Control (Electron desktop)

From `mission_control/`:
```bash
npm install
npm run start
```

### Optional Windows installer build
```bash
npm run dist:win
```

Output: `mission_control/dist`

---

## 4) Governance + approvals

Real-world actions are approval-gated:
- `send_email`
- `publish_wordpress`
- `submit_web_form`
- `place_order`
- `write_external_crm`
- `change_config`
- `install_skill`
- `send_whatsapp`
- `send_telegram`

If attempted without chairman approval, OpenClaw queues a pending request in `config/approval_queue.json` and logs audit events.

---

## 5) Production readiness checks

Run via bridge:
```bash
python runtime/mc_bridge.py preflight
python runtime/mc_bridge.py llm_healthcheck
python runtime/mc_bridge.py dashboard_summary
```

`preflight` verifies items like:
- credentials hardened
- chairman phrase hardened
- execution phrase enforcement
- LLM provider reachability

---

## 6) Environment variables (optional live connectors)

### LLM
- `OPENAI_API_KEY`
- `ANTHROPIC_API_KEY`

### WhatsApp Cloud API
- `WHATSAPP_ACCESS_TOKEN`
- `WHATSAPP_PHONE_NUMBER_ID`

### Telegram Bot API
- `TELEGRAM_BOT_TOKEN`

Without keys, safe stub/fallback behavior is used for demos/tests.

---

## 7) Add a mission

Edit `bootstrap/openclaw_bootstrap.yaml`:
```yaml
- id: my_mission
  agent: ceo_agent
  description: My mission
  steps:
    - skill: stock_scan
      params:
        low_stock_threshold: 5
```

Optional governance fields at step level:
```yaml
- skill: some_skill
  action_type: send_email
  chairman_approved: false
  params: {}
```

---

## 8) Add a skill

Create `skills/my_skill.py`:
```python
def run(params: dict, llm, base_path: str):
    return {"ok": True}
```

Reference that skill in mission steps.

---

## 9) Noob deploy checklist

1. `make setup`
2. `make security`
3. `make test`
4. `make preflight`
5. (Desktop app) `make mc-install` then `make mc-dist-win` on Windows

If all pass, the repo is in deployable shape for runtime + Mission Control packaging.

---

## Troubleshooting

- **`npm install` fails with JSON parse error in `mission_control/package.json`**  
  Ensure you are on latest repo version (the manifest is fixed in v1.1 metadata).

- **Electron fails in headless Linux container (`libatk-1.0.so.0` missing)**  
  This is an OS package issue, not an OpenClaw code issue. Install required desktop libs or run on Windows/macOS desktop.

- **Login denied with setup warning**  
  Run `python runtime/setup_security.py` and set non-default credentials.
