# Phone Cowork

> Control Claude Desktop's Cowork feature from your phone via Slack — powered by Anthropic's `computer_use` vision API.

---

## What Is This?

**Phone Cowork** is a lightweight Python automation bridge that lets you send natural language commands from your phone's Slack app to your Mac, where a local agent physically operates the Claude Desktop application on your behalf — clicking, typing, and navigating the GUI using AI-driven computer vision.

## How It Works

```
┌──────────────┐     WebSocket      ┌──────────────────┐     API Call     ┌─────────────────┐
│  Slack App   │ ──────────────────► │  Python Script   │ ──────────────► │  Anthropic API  │
│  (Phone)     │ ◄────────────────── │  (Mac, local)    │ ◄────────────── │  (computer_use) │
│              │   Screenshots +     │                  │   Action coords │                 │
│              │   Status msgs       │  pyautogui       │   + reasoning   │                 │
└──────────────┘                     │  screencapture   │                 └─────────────────┘
                                     └──────────────────┘
```

1. **You** text a command to a private Slack channel from your phone.
2. The **Python script** on your Mac receives it via Slack Socket Mode.
3. The script sends a screenshot to the **Anthropic API**, which analyzes the screen and returns the next GUI action.
4. The script executes the action (mouse move, click, type) via **pyautogui**.
5. Steps 3–4 repeat until the task is complete.
6. You receive **two screenshots** back in Slack: one after the app opens, one when the task finishes.

## Key Features

- 🔒 **Sandboxed** — The agent can ONLY interact with Claude Desktop. No other apps, no shell commands.
- 📱 **Phone-native** — Uses your existing Slack app. Nothing new to install on your phone.
- 🌐 **Zero-config networking** — Slack Socket Mode = outbound WebSocket only. No open ports, no VPN.
- 🛑 **Physical kill-switch** — Move mouse to any corner to instantly terminate the script.
- 📸 **Minimal clutter** — Only two screenshots per task (verification + completion).

## Requirements

- **macOS** (the host machine)
- **Python 3.10+**
- **Claude Desktop** installed with Cowork feature
- **Slack workspace** with a Bot Token (Socket Mode enabled)
- **Anthropic API key** (with `computer_use` tool access)

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/your-org/phone-cowork.git
cd phone-cowork

# 2. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env with your Slack and Anthropic API keys

# 5. Run the agent
python main.py
```

## Configuration

Create a `.env` file with the following variables:

```env
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_APP_TOKEN=xapp-your-app-token
ANTHROPIC_API_KEY=sk-ant-your-api-key
ALLOWED_CHANNEL_ID=C0123456789
ALLOWED_USER_IDS=U0123456789,U9876543210
```

## Security

- **Application sandbox**: Agent is hardcoded to only interact with Claude Desktop.
- **No shell access**: `os.system`, `subprocess`, etc. are never imported (expect for one locked-down `osascript` window check).
- **Kill-switch**: `pyautogui.FAILSAFE = True` — mouse to corner = instant termination.
- **User whitelist**: Only messages from authorized Slack user IDs are processed.
- **Verified Clean Code**: The entire codebase has been scanned with `bandit` (Zero security vulnerabilities) and `flake8` (Zero PEP8 issues/code hygiene flaws). No secrets are hardcoded in the repository.

## Documentation

| Document                                                          | Description                                 |
|-------------------------------------------------------------------|---------------------------------------------|
| [Product Overview](product_overview.md)                           | Full product vision and specification       |
| [System Design](docs/system_design.md)                            | Architecture, data flow, component design   |
| [Integration Documentation](docs/integration_documentation.md)    | Setup guides for Slack, Anthropic, macOS    |
| [Implementation Plan](implementation_plan.md)                     | Step-by-step build plan for the system      |

## Project Structure

```
phone-cowork/
├── main.py                  # Entry point — starts the Slack listener
├── agent/
│   ├── __init__.py
│   ├── orchestrator.py      # Core task loop (screenshot → AI → action → repeat)
│   ├── anthropic_client.py  # Anthropic API wrapper (computer_use)
│   ├── screen.py            # Screenshot capture utilities
│   ├── actions.py           # pyautogui action executor
│   └── security.py          # Sandbox enforcement & validation
├── slack_handler/
│   ├── __init__.py
│   ├── listener.py          # Slack Socket Mode listener
│   └── messenger.py         # Slack message/image sender
├── config/
│   ├── __init__.py
│   └── settings.py          # Environment variable loading & validation
├── docs/
│   ├── system_design.md
│   └── integration_documentation.md
├── tests/
│   └── ...
├── .env.example
├── requirements.txt
├── product_overview.md
├── implementation_plan.md
└── README.md
```

## License

Private / Proprietary — Not for redistribution.
