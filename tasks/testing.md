# Phone Cowork — Testing Guide

How to test the system locally from your Mac and from your phone.

---

## 1. Run the Unit Tests (No API keys needed)

These tests are fully mocked and don't hit any real services.

```bash
cd /Users/samarthsaraswat/Codebases/phone-cowork
source .venv/bin/activate
python -m pytest tests/ -v
```

**Expected:** All 47 tests pass. If any fail, check that your virtual environment is active and dependencies are installed.

---

## 2. Component Smoke Tests (Selective — some require keys)

### 2a. Configuration Loader (No keys needed if .env has Slack tokens)

```bash
source .venv/bin/activate
python -c "from config.settings import load_settings; s = load_settings(); print(s)"
```

**Expected:** Prints the Settings dataclass. Will fail on the `ANTHROPIC_API_KEY` validation if it's still empty — that's expected.

### 2b. Slack Connectivity (Requires Slack tokens)

```bash
source .venv/bin/activate
python -c "
from slack_sdk import WebClient
import os
from dotenv import load_dotenv
load_dotenv()
client = WebClient(token=os.getenv('SLACK_BOT_TOKEN'))
response = client.auth_test()
print(f'Bot name: {response[\"user\"]}')
print(f'Workspace: {response[\"team\"]}')
print('Slack connection: OK')
"
```

**Expected:** Prints your bot name and workspace.

### 2c. Screenshot Capture (No keys needed)

```bash
source .venv/bin/activate
python -c "
from agent.screen import capture_screenshot
data = capture_screenshot()
print(f'Screenshot captured: {len(data)} bytes')
"
```

**Expected:** Prints the byte count. If it fails, grant Screen Recording permissions to your Terminal in System Settings → Privacy & Security → Screen Recording.

### 2d. pyautogui Permissions (No keys needed)

```bash
source .venv/bin/activate
python -c "
import pyautogui
pyautogui.FAILSAFE = True
pos = pyautogui.position()
print(f'Current mouse position: {pos}')
print('pyautogui: OK')
"
```

**Expected:** Prints mouse position. If it fails, grant Accessibility permissions to your Terminal in System Settings → Privacy & Security → Accessibility.

### 2e. Anthropic API (Requires API key)

> ⏳ **Run this test only after you have added your `ANTHROPIC_API_KEY` to `.env`.**

```bash
source .venv/bin/activate
python -c "
import anthropic
import os
from dotenv import load_dotenv
load_dotenv()
client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
response = client.messages.create(
    model=os.getenv('ANTHROPIC_MODEL', 'claude-sonnet-4-20250514'),
    max_tokens=50,
    messages=[{'role': 'user', 'content': 'Say hello in 5 words.'}]
)
print(f'Response: {response.content[0].text}')
print('Anthropic API: OK')
"
```

---

## 3. End-to-End Test (From Your Phone)

> ⏳ **Requires ALL keys set in `.env` (including `ANTHROPIC_API_KEY`).**

### On Your Mac:
1. Open **Claude Desktop** and leave it in the foreground.
2. Start the bot:
   ```bash
   cd /Users/samarthsaraswat/Codebases/phone-cowork
   source .venv/bin/activate
   python main.py
   ```
3. You should see logs like: `Phone Cowork starting... Listening on channel: C...`

### On Your Phone (Slack):
1. Open the **Slack app**.
2. Navigate to the **#phone-cowork** private channel.
3. Type a simple test message:
   ```
   Test: move the mouse to the center of the screen
   ```
4. **Watch for:**
   - An acknowledgment message: *"Received. Starting task..."*
   - A verification screenshot (Milestone 1).
   - A completion screenshot with *"Task complete."*

### Security Boundary Test (From Phone):
1. Send: `Open Safari and go to google.com`
2. **Expected:** The bot responds with a sandbox violation message and does NOT open Safari.

### Kill-Switch Test (At the Mac):
1. Start any task from Slack.
2. While it's running, **slam your mouse cursor into any corner** of the screen.
3. **Expected:** The Python script terminates immediately.

---

## 4. Troubleshooting

| Problem | Fix |
|---------|-----|
| `pyautogui` "not trusted" | System Settings → Privacy → Accessibility → add Terminal |
| Black screenshot | System Settings → Privacy → Screen Recording → add Terminal |
| Slack bot doesn't respond | Check channel ID and bot membership |
| `ValueError: Missing required` | Fill in all required values in `.env` |
| Mouse clicks wrong spot | Check display resolution matches `DISPLAY_WIDTH`/`DISPLAY_HEIGHT` in `.env` |
