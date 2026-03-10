# Phone Cowork — Integration Documentation

This document provides step-by-step setup guides for each external service and system component that Phone Cowork integrates with.

---

## Table of Contents

1. [Slack Integration](#1-slack-integration)
2. [Anthropic API Integration](#2-anthropic-api-integration)
3. [macOS System Configuration](#3-macos-system-configuration)
4. [Python Environment Setup](#4-python-environment-setup)
5. [End-to-End Verification](#5-end-to-end-verification)

---

## 1. Slack Integration

Phone Cowork uses **Slack Socket Mode** for bi-directional communication between the user's phone and the Mac.

### 1.1. Create a Slack App

1. Go to [https://api.slack.com/apps](https://api.slack.com/apps).
2. Click **"Create New App"** → **"From scratch"**.
3. Name the app `Phone Cowork` (or any name you prefer).
4. Select your target Slack workspace.
5. Click **"Create App"**.

### 1.2. Enable Socket Mode

1. In the app settings, navigate to **Settings → Socket Mode**.
2. Toggle **"Enable Socket Mode"** to **On**.
3. You will be prompted to create an **App-Level Token**:
   - Name it `phone-cowork-socket` (or any descriptive name).
   - Add the scope: `connections:write`.
   - Click **"Generate"**.
4. **Copy the token** — it starts with `xapp-`. This is your `SLACK_APP_TOKEN`.

### 1.3. Configure Bot Token Scopes

1. Navigate to **Features → OAuth & Permissions**.
2. Under **"Bot Token Scopes"**, add the following scopes:

| Scope                  | Purpose                                           |
|------------------------|---------------------------------------------------|
| `chat:write`           | Send messages to channels                         |
| `files:write`          | Upload screenshot images to channels              |
| `channels:history`     | Read messages in public channels (if applicable)  |
| `groups:history`       | Read messages in private channels                 |
| `im:history`           | Read direct messages (optional, not recommended)  |
| `channels:read`        | List channels to validate channel ID              |
| `groups:read`          | List private channels                             |

3. Click **"Install to Workspace"** (or **"Reinstall"** if already installed).
4. **Copy the Bot User OAuth Token** — it starts with `xoxb-`. This is your `SLACK_BOT_TOKEN`.

### 1.4. Enable Event Subscriptions

1. Navigate to **Features → Event Subscriptions**.
2. Toggle **"Enable Events"** to **On**.
3. Under **"Subscribe to bot events"**, add:

| Event Name         | Description                              |
|--------------------|------------------------------------------|
| `message.channels` | Messages posted in public channels       |
| `message.groups`   | Messages posted in private channels      |

4. Click **"Save Changes"**.

### 1.5. Create the Dedicated Channel

1. In your Slack workspace, create a **private channel** (e.g., `#phone-cowork`).
2. **Add the Phone Cowork bot** to this channel (type `/invite @Phone Cowork` in the channel).
3. **Get the channel ID:**
   - Right-click the channel name → "View channel details" → scroll to the bottom.
   - The Channel ID looks like `C0123456789`.
4. This is your `ALLOWED_CHANNEL_ID`.

### 1.6. Get Your User ID

1. In Slack, click your profile picture → **"Profile"**.
2. Click the **three-dot menu (⋮)** → **"Copy member ID"**.
3. This is your Slack User ID (e.g., `U0123456789`).
4. Add it to `ALLOWED_USER_IDS` in your `.env` file.

---

## 2. Anthropic API Integration

Phone Cowork uses the Anthropic API with the `computer_use` tool for visual reasoning and GUI interaction.

### 2.1. Obtain an API Key

1. Go to [https://console.anthropic.com/](https://console.anthropic.com/).
2. Sign in or create an account.
3. Navigate to **API Keys**.
4. Click **"Create Key"**.
5. Name the key `phone-cowork`.
6. **Copy the key** — it starts with `sk-ant-`. This is your `ANTHROPIC_API_KEY`.

### 2.2. Verify `computer_use` Access

The `computer_use` tool requires specific model access. Verify:

1. Check that your account has access to models supporting `computer_use` (e.g., `claude-sonnet-4-20250514` or newer).
2. The `computer_use` tool is included as a beta feature — ensure your API key has the required permissions.
3. Test with a simple API call:

```bash
curl https://api.anthropic.com/v1/messages \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "content-type: application/json" \
  -H "anthropic-version: 2023-06-01" \
  -H "anthropic-beta: computer-use-2024-10-22" \
  -d '{
    "model": "claude-sonnet-4-20250514",
    "max_tokens": 100,
    "tools": [
      {
        "type": "computer_20241022",
        "name": "computer",
        "display_width_px": 1920,
        "display_height_px": 1080
      }
    ],
    "messages": [
      {"role": "user", "content": "What do you see? (This is a test call.)"}
    ]
  }'
```

4. A successful response confirms your API key supports `computer_use`.

### 2.3. API Usage & Cost Considerations

| Metric                          | Approximate Value                     |
|---------------------------------|---------------------------------------|
| Cost per screenshot analysis    | ~$0.01–0.03 (depends on resolution)  |
| Cost per simple task (5 actions)| ~$0.10–0.20                           |
| Cost per complex task (20+ actions)| ~$0.50–1.00                        |
| Rate limit (requests/min)       | Varies by tier (check console)       |

> **Tip:** The two-milestone screenshot design (only 2 images sent to Slack) is specifically optimized to reduce API costs. Intermediate screenshots are used internally only.

### 2.4. Model Selection

| Model                         | `computer_use` Support | Recommended? |
|-------------------------------|------------------------|--------------|
| `claude-sonnet-4-20250514`   | Yes                    | **Yes** — best balance of speed/accuracy |
| Newer models (as released)    | Check release notes    | Use if better `computer_use` support     |

Set the model in your `.env` file:

```env
ANTHROPIC_MODEL=claude-sonnet-4-20250514
```

---

## 3. macOS System Configuration

The host Mac must be configured as an "always-on, always-unlocked" dedicated terminal.

### 3.1. Prevent Sleep

1. Open **System Settings → Energy Saver** (or **Battery → Power Adapter** on laptops).
2. Set **"Turn display off after"** to **Never**.
3. Uncheck **"Put hard disks to sleep when possible"**.
4. Check **"Prevent your Mac from automatically sleeping when the display is off"**.

### 3.2. Disable Screen Lock

1. Open **System Settings → Lock Screen**.
2. Set **"Require password after screen saver begins or display is turned off"** to **Never**.
3. Alternatively, disable the screen saver entirely: **System Settings → Screen Saver → Off**.

### 3.3. Enable Do Not Disturb

1. Open **Control Center** (click the clock/date in the menu bar, or swipe from the top right on trackpad).
2. Enable **Focus → Do Not Disturb**.
3. For permanent DND: **System Settings → Focus → Do Not Disturb → Schedule** → set to "All Day" or enable it indefinitely.

### 3.4. Grant Accessibility Permissions

`pyautogui` requires Accessibility permissions to control the mouse and keyboard.

1. Open **System Settings → Privacy & Security → Accessibility**.
2. Click the **lock icon** to unlock changes.
3. Click **"+"** and add:
   - **Terminal** (or your terminal emulator: iTerm2, Warp, etc.)
   - **Python** (the Python binary — typically `/usr/local/bin/python3` or the venv binary)
4. Ensure the checkbox is **enabled** for each entry.

> **If permissions are not granted**, `pyautogui` will raise a "This process is not trusted" error and cannot move the mouse or type.

### 3.5. Grant Screen Recording Permissions

The `screencapture` command may require Screen Recording permissions.

1. Open **System Settings → Privacy & Security → Screen Recording**.
2. Add your **Terminal** application.
3. Restart the terminal after granting permissions.

### 3.6. Configure Desktop Cleanliness

For optimal AI vision accuracy:

1. **Close all windows** except Claude Desktop.
2. **Set Dock to auto-hide:** System Settings → Desktop & Dock → "Automatically hide and show the Dock" → On.
3. **Minimize menu bar items** where possible.
4. **Set a solid, neutral desktop background** (e.g., solid dark gray) — avoid complex wallpapers that could confuse the AI's visual analysis.

### 3.7. Display Scaling

1. Open **System Settings → Displays**.
2. Note the current resolution and scaling setting.
3. **Do not change this setting** while Phone Cowork is running — coordinate calculations depend on consistent resolution.
4. Record your display resolution in the `.env` file:

```env
DISPLAY_WIDTH=1920
DISPLAY_HEIGHT=1080
```

---

## 4. Python Environment Setup

### 4.1. Python Version

Phone Cowork requires **Python 3.10 or higher**.

```bash
python3 --version
# Should output: Python 3.10.x or higher
```

If not installed, use [Homebrew](https://brew.sh/):

```bash
brew install python@3.12
```

### 4.2. Virtual Environment

```bash
cd /path/to/phone-cowork
python3 -m venv .venv
source .venv/bin/activate
```

### 4.3. Install Dependencies

```bash
pip install -r requirements.txt
```

The `requirements.txt` includes:

```
slack_bolt>=1.18.0
slack_sdk>=3.27.0
anthropic>=0.40.0
pyautogui>=0.9.54
Pillow>=10.0.0
python-dotenv>=1.0.0
```

### 4.4. Environment Variables

Create a `.env` file in the project root:

```env
# === Required ===
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_APP_TOKEN=xapp-your-app-token-here
ANTHROPIC_API_KEY=sk-ant-your-api-key-here
ALLOWED_CHANNEL_ID=C0123456789
ALLOWED_USER_IDS=U0123456789

# === Optional ===
DISPLAY_WIDTH=1920
DISPLAY_HEIGHT=1080
MAX_ACTIONS=50
ANTHROPIC_MODEL=claude-sonnet-4-20250514
LOG_LEVEL=INFO
```

### 4.5. Verify Installation

```bash
# Verify all imports work
python3 -c "
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
import anthropic
import pyautogui
from PIL import Image
from dotenv import load_dotenv
print('All dependencies OK')
"
```

---

## 5. End-to-End Verification

After completing all setup steps, run through this checklist to verify the entire integration:

### 5.1. Slack Connectivity Test

```bash
python3 -c "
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

### 5.2. Anthropic API Test

```bash
python3 -c "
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

### 5.3. Screenshot Capture Test

```bash
python3 -c "
import subprocess
import os

output_path = '/tmp/phone_cowork_test_screenshot.png'
result = subprocess.run(
    ['screencapture', '-x', '-C', output_path],
    capture_output=True, text=True, timeout=10
)
if result.returncode == 0 and os.path.exists(output_path):
    size = os.path.getsize(output_path)
    print(f'Screenshot saved: {output_path} ({size} bytes)')
    print('Screen capture: OK')
    os.remove(output_path)
else:
    print(f'Screen capture FAILED: {result.stderr}')
"
```

### 5.4. pyautogui Permissions Test

```bash
python3 -c "
import pyautogui
pyautogui.FAILSAFE = True
pos = pyautogui.position()
print(f'Current mouse position: {pos}')
print('pyautogui: OK')
"
```

### 5.5. Full Integration Test

1. Start the Phone Cowork script: `python main.py`
2. Open Claude Desktop on the Mac.
3. From your phone, send a message to the `#phone-cowork` Slack channel: `"Test: Move the mouse to the center of the screen."`
4. Verify:
   - The script logs the incoming message.
   - The mouse moves to the center of the screen.
   - A verification screenshot is posted back to Slack.

---

## 6. Troubleshooting

| Problem                                      | Likely Cause                                | Solution                                                      |
|----------------------------------------------|---------------------------------------------|---------------------------------------------------------------|
| `pyautogui` raises "not trusted" error       | Missing Accessibility permissions           | Grant permissions in System Settings → Privacy → Accessibility |
| Screenshot is black or captures wrong screen  | Missing Screen Recording permissions        | Grant permissions in System Settings → Privacy → Screen Recording |
| Slack bot doesn't respond to messages         | Bot not added to channel, or wrong channel ID | Verify channel ID and bot membership                         |
| `slack_bolt` connection timeout               | Invalid `SLACK_APP_TOKEN`                   | Regenerate App-Level Token in Slack app settings              |
| Anthropic API returns 401                     | Invalid or expired API key                  | Regenerate key at console.anthropic.com                       |
| Anthropic API returns 400 for `computer_use`  | Model doesn't support `computer_use`        | Use a supported model (check release notes)                   |
| Mouse clicks the wrong location               | Display scaling changed                     | Verify display resolution matches `DISPLAY_WIDTH`/`DISPLAY_HEIGHT` |
| Script terminates unexpectedly                | `pyautogui.FAILSAFE` triggered (mouse in corner) | Ensure mouse stays away from screen corners during operation |
