# Phone Cowork — Deployment Guide

Phone Cowork is a **local-only** application. It runs directly on the Mac it controls. There is no cloud deployment, no Docker, no server infrastructure.

---

## Deployment = Installing on Your Mac

### Prerequisites
- macOS (any recent version — Ventura, Sonoma, Sequoia)
- Python 3.10+
- Claude Desktop app installed
- Slack workspace with a Bot configured (see `tasks/user_setup_tasks.md`)
- Anthropic API key

### Step 1: Clone / Copy the Code
```bash
cd /Users/samarthsaraswat/Codebases
# If from git:
git clone <your-repo-url> phone-cowork
cd phone-cowork
```

### Step 2: Create Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment
```bash
cp .env.example .env
# Edit .env with your real tokens and API keys
```

See `tasks/user_setup_tasks.md` for the full guide on obtaining each credential.

### Step 5: Grant macOS Permissions
1. **Accessibility**: System Settings → Privacy & Security → Accessibility → Add your Terminal
2. **Screen Recording**: System Settings → Privacy & Security → Screen Recording → Add your Terminal
3. **Restart your Terminal** after granting permissions.

### Step 6: Configure Mac for Always-On
- Disable sleep
- Disable screen lock
- Enable Do Not Disturb
- Set Dock to auto-hide
- Clear desktop of all windows except Claude Desktop

(Full checklist in `tasks/user_setup_tasks.md`, Steps 1.)

### Step 7: Verify
```bash
source .venv/bin/activate
python -m pytest tests/ -v   # All 47 tests should pass
```

### Step 8: Start
```bash
python main.py
```

---

## Moving to a Different Mac

1. Copy the entire `phone-cowork/` directory.
2. Recreate the `.venv` and install deps.
3. Update `.env` with the new Mac's display resolution (`DISPLAY_WIDTH`, `DISPLAY_HEIGHT`).
4. Grant Accessibility + Screen Recording permissions on the new Mac.
5. Done — no other changes needed.

---

## There Is No Cloud Deployment

Phone Cowork **must** run on the same Mac it controls. It cannot be deployed to AWS, Heroku, or any cloud provider because:

1. `pyautogui` requires a physical display and input devices.
2. `screencapture` only works on macOS with a real screen.
3. The agent needs to interact with the Claude Desktop GUI directly.

The Slack connection (Socket Mode) handles the "remote access" part — it creates an outbound WebSocket to Slack's servers, so you can control the Mac from anywhere via your phone.
