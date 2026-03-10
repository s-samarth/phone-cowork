# Phone Cowork — Setup Tasks

This document clearly outlines what **you (the user)** need to configure manually and what **I (the AI Agent)** will handle automatically.

---

## 🤖 What I (The AI Agent) Will Do
*You do not need to interfere with these steps. I will handle them entirely.*

1. **Scaffolding**: Create the complete Python project structure (`agent/`, `slack_handler/`, `config/`, `tests/`).
2. **Code Implementation**: Write all the Python modules exactly as described in the implementation plan:
   - Config loading (`config/settings.py`)
   - Screen capture (`agent/screen.py`)
   - Security sandbox (`agent/security.py`)
   - Action execution (`agent/actions.py`)
   - Anthropic API Client (`agent/anthropic_client.py`)
   - Slack WebSocket Handler (`slack_handler/listener.py`, `slack_handler/messenger.py`)
   - The Core Orchestrator (`agent/orchestrator.py`)
   - The Main Entry Point (`main.py`)
3. **Testing**: Write all 38 unit tests and verify the code functionally.
4. **Git Setup**: I have already initialized `.gitignore` and `.env` files.

---

## 👤 What You (The User) Need to Do
*Please follow these steps in order to set up the environment and credentials. When you're done, let me know, and I will start coding the system.*

### ✅ Step 1: Set up the Mac Environment (COMPLETED)
1. **Prevent Sleep**: Go to **System Settings → Energy Saver** (or Battery on laptops). Set "Turn display off after" to **Never** and check "Prevent your Mac from automatically sleeping when the display is off".
2. **Disable Screen Lock**: Go to **System Settings → Lock Screen**. Set "Require password after screen saver begins or display is turned off" to **Never**.
3. **Do Not Disturb**: Turn on Do Not Disturb permanently (or for the duration of the bot's runtime) to prevent notifications from blocking the Claude Desktop UI.
4. **Desktop Cleared**: Keep the desktop mostly clear. Avoid changing your screen resolution (scaling) while the bot is running.

### ✅ Step 2: Set up Slack and get Tokens (COMPLETED)
1. Go to [https://api.slack.com/apps](https://api.slack.com/apps) and click **Create New App** → **From scratch**. Name it "Phone Cowork" and select your workspace.
2. In the left menu, go to **Settings → Socket Mode**. Turn it **On**. Create an App-Level Token named `phone-cowork-socket` with the `connections:write` scope. 
   - 🔑 **Copy this token (starts with `xapp-`) into the `.env` file as `SLACK_APP_TOKEN`.**
3. In the left menu, go to **Features → OAuth & Permissions**. Scroll down to "Bot Token Scopes" and add:
   - `chat:write`
   - `files:write`
   - `channels:history`
   - `groups:history`
   - `channels:read`
   - `groups:read`
4. Scroll up to the top of the OAuth page and click **Install to Workspace**.
   - 🔑 **Copy the "Bot User OAuth Token" (starts with `xoxb-`) into the `.env` file as `SLACK_BOT_TOKEN`.**
5. In the left menu, go to **Features → Event Subscriptions**. Turn it **On**. Under "Subscribe to bot events", add:
   - `message.channels`
   - `message.groups`
   Save changes.

### ✅ Step 3: Set up your Slack Channel (COMPLETED)
1. In your Slack app, create a new private channel (e.g., `#phone-cowork`).
2. Add your new bot to the channel by typing `/invite @Phone Cowork`.
3. Right-click the channel name in the sidebar → **View channel details** → scroll to the bottom.
   - 🔑 **Copy the Channel ID (starts with `C`) into the `.env` file as `ALLOWED_CHANNEL_ID`.**
4. Click your own profile picture in Slack → **Profile** → Click the three dots (⋮) → **Copy member ID**.
   - 🔑 **Copy your Member ID (starts with `U`) into the `.env` file as `ALLOWED_USER_IDS`.**

### ⏳ Step 4: Get your Anthropic API Key (PENDING - DO AT THE VERY END)
*Note: We are intentionally leaving this empty for now to prevent any accidental API calls and token burn while the agent is building and testing the system.*
1. Go to [https://console.anthropic.com/](https://console.anthropic.com/). Make sure you have billing enabled.
2. Go to **API Keys** and click **Create Key**.
   - 🔑 **At the very end of the project, copy the Key (starts with `sk-ant-`) into the `.env` file as `ANTHROPIC_API_KEY`.**
   - 🔑 **Also at the end, verify your `ANTHROPIC_MODEL` string is correct inside `.env`.**

### Step 5: Final Check
Open the `.env` file located at `/Users/samarthsaraswat/Codebases/phone-cowork/.env`. It should look like this:

```env
SLACK_BOT_TOKEN=xoxb-xxxxxxxxxx
SLACK_APP_TOKEN=xapp-xxxxxxxxxx
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxx
ALLOWED_CHANNEL_ID=C0123456789
ALLOWED_USER_IDS=U0123456789
DISPLAY_WIDTH=1920
DISPLAY_HEIGHT=1080
MAX_ACTIONS=50
ANTHROPIC_MODEL=claude-sonnet-4-20250514
LOG_LEVEL=INFO
```

---

**Next Steps**: Once you have completed all of your tasks in the `.env` file, please reply to me and say "Credentials are set up," and I will begin the automated implementation phase (Phase 0 -> 8 of the implementation plan).
