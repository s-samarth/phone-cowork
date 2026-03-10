# Phone Cowork — Running Guide

How to start, stop, and keep Phone Cowork running on your Mac.

---

## Quick Start

```bash
cd /Users/samarthsaraswat/Codebases/phone-cowork
source .venv/bin/activate
python main.py
```

You'll see output like:
```
2026-03-11 03:40:00 [INFO] phone_cowork: Phone Cowork starting...
2026-03-11 03:40:00 [INFO] phone_cowork: Listening on channel: C0123456789
2026-03-11 03:40:00 [INFO] phone_cowork: Authorized users: ['U0123456789']
2026-03-11 03:40:01 [INFO] slack_handler.listener: Slack listener started.
```

The script now listens for messages. Open Slack on your phone and send a command to the `#phone-cowork` channel.

---

## Stopping the Bot

### Option 1: Keyboard (at the Mac)
Press `Ctrl+C` in the terminal where the script is running.

### Option 2: Kill-Switch (physical)
Move your mouse to any corner of the screen. The `pyautogui.FAILSAFE` will immediately terminate the script.

### Option 3: Remote (from phone)
There is no built-in remote stop command. If needed, SSH into the Mac and kill the process:
```bash
ssh your-mac
pkill -f "python main.py"
```

---

## Running in the Background

### Option A: `nohup` (simple)

```bash
cd /Users/samarthsaraswat/Codebases/phone-cowork
source .venv/bin/activate
nohup python main.py > phone_cowork.log 2>&1 &
echo $! > .pid
```

To stop:
```bash
kill $(cat .pid)
```

To view logs:
```bash
tail -f phone_cowork.log
```

### Option B: `tmux` / `screen` (recommended)

```bash
# Start a tmux session
tmux new -s cowork

# Inside tmux:
cd /Users/samarthsaraswat/Codebases/phone-cowork
source .venv/bin/activate
python main.py

# Detach: press Ctrl+B, then D
# Re-attach later:
tmux attach -t cowork
```

### Option C: macOS `launchd` (auto-start on boot)

Create `~/Library/LaunchAgents/com.phonecowork.agent.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.phonecowork.agent</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/samarthsaraswat/Codebases/phone-cowork/.venv/bin/python</string>
        <string>/Users/samarthsaraswat/Codebases/phone-cowork/main.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/samarthsaraswat/Codebases/phone-cowork</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/Users/samarthsaraswat/Codebases/phone-cowork/phone_cowork.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/samarthsaraswat/Codebases/phone-cowork/phone_cowork_error.log</string>
</dict>
</plist>
```

Load it:
```bash
launchctl load ~/Library/LaunchAgents/com.phonecowork.agent.plist
```

Unload:
```bash
launchctl unload ~/Library/LaunchAgents/com.phonecowork.agent.plist
```

---

## Before Each Run — Checklist

- [ ] Claude Desktop is open and in the foreground
- [ ] No other windows are covering the Claude Desktop window
- [ ] Do Not Disturb is enabled
- [ ] Mac will not sleep (Energy Saver set to Never)
- [ ] Display resolution hasn't changed since last run
- [ ] `.env` has all required tokens filled in

---

## Log Levels

Change the `LOG_LEVEL` in `.env` to control verbosity:

| Level   | What you'll see                                   |
|---------|---------------------------------------------------|
| `DEBUG` | Everything, including each action and API payload |
| `INFO`  | Task start/end, milestones, warnings (default)    |
| `WARNING` | Only warnings and errors                        |
| `ERROR` | Only errors                                       |

---

## Common Issues While Running

| Issue | Solution |
|-------|----------|
| Bot stops responding after a while | Check if the Mac went to sleep. Verify Energy Saver settings. |
| Slack shows "Task failed" with auth error | Your `ANTHROPIC_API_KEY` may be invalid or expired. |
| Mouse moves to wrong location | Display resolution changed. Update `DISPLAY_WIDTH`/`DISPLAY_HEIGHT` in `.env`. |
| Script crashes with `FailSafeException` | Someone moved the mouse to a screen corner. Just restart: `python main.py` |
| Multiple tasks queued up | The bot only handles one task at a time. Wait for the current one to finish. |
