# Phone Cowork — Product Overview

## 1. Executive Summary

**Phone Cowork** is a secure, private, micro-niche automation bridge that allows a user to control their local Mac — specifically the **Claude Desktop "Cowork"** application — entirely from their mobile phone using a native chat interface (**Slack**).

Instead of relying on clunky mobile remote-desktop apps, Phone Cowork leverages Anthropic's `computer_use` vision API. It acts as a **"ghost operator,"** physically moving the mouse, clicking UI elements, and typing on the keyboard of the host Mac based on **natural language text commands** sent from the user's phone.

### The Problem It Solves

When away from their desk, a user may want to kick off tasks inside Claude Desktop's Cowork feature — research, code generation, document summarization, etc. — without walking back to the computer. Phone Cowork lets them do exactly that from any phone, anywhere, over the internet, with zero port-forwarding or VPN setup.

### Key Value Propositions

| Value                    | Description                                                                                  |
|--------------------------|----------------------------------------------------------------------------------------------|
| **Zero-config networking** | Uses Slack Socket Mode — outbound WebSocket only; no firewall changes, no open ports.      |
| **Native mobile UX**     | Uses the user's existing Slack app on iOS/Android; no new app to install.                    |
| **Security-first**       | Hardcoded sandbox: the agent may ONLY interact with the Claude Desktop "Cowork" app window. |
| **Visual confirmation**  | Screenshots posted back to Slack at two milestones (verification + completion).              |
| **Physical kill-switch** | `pyautogui.FAILSAFE` = True — move mouse to any corner to instantly terminate the script.    |

---

## 2. Core Architecture — The Four Pillars

Phone Cowork operates on a **four-pillar architecture**. Each pillar is independent, loosely coupled, and can be understood in isolation.

### Pillar 1 — The Interface (Mobile)

- **What:** The native iOS / Android **Slack App**.
- **How it's used:** The user interacts exclusively via a **dedicated private Slack channel**.
- **Why Slack:**
  - Already installed on virtually every professional's phone.
  - Natively handles text, images, and notifications.
  - Provides a familiar, low-friction interface — no new app to learn.
  - Supports rich message formatting for status updates and screenshots.

### Pillar 2 — The Network Bridge (Secure Transit)

- **What:** **Slack Socket Mode** via the `slack_bolt` Python library.
- **How it works:** Establishes a **persistent, secure, outbound WebSocket connection** from the Mac to Slack's servers.
- **Why it matters:**
  - **Zero firewall changes** — no inbound ports need to be opened.
  - **No VPN or tunneling required** — works over any internet connection.
  - **Always-on** — the WebSocket connection is maintained indefinitely; Slack handles reconnection automatically.
  - **End-to-end encrypted** — all traffic is encrypted via TLS.

### Pillar 3 — The Brain (Reasoning & Vision)

- **What:** The **Anthropic API** — specifically a model that supports the `computer_use` tool (e.g., Claude 3.5 Sonnet or newer).
- **How it works:**
  1. Receives a screenshot of the current Mac desktop (or the Claude Desktop window).
  2. Analyzes the screenshot visually to understand the current state of the UI.
  3. Determines the next action (click, type, scroll, etc.) and calculates **precise pixel coordinates**.
  4. Returns a structured action payload to the local Python script for execution.
- **Why this model:**
  - Native `computer_use` tool support — purpose-built for GUI interaction.
  - High visual reasoning accuracy — can parse complex UI layouts, read text in screenshots, and navigate multi-step workflows.

### Pillar 4 — The Hands (Local Execution)

- **What:** A **lightweight Python script** running locally on the Mac.
- **Key dependencies:**
  - `slack_bolt` — Listens for incoming Slack messages and sends responses (text + images) back to the channel.
  - `pyautogui` — Executes physical mouse movements, clicks, scrolls, and keystrokes on the Mac's display.
  - `Pillow` / native macOS `screencapture` — Captures the current desktop or window state as a PNG screenshot for the AI's vision loop.
- **Why local:**
  - `pyautogui` requires access to the physical display and input devices.
  - Screenshots must be captured from the actual screen, not a virtual buffer.
  - The script must run on the same machine it controls.

---

## 3. The User Journey & Visual Feedback Loop

Phone Cowork is designed around a **minimal-clutter, two-milestone feedback loop**. This design minimizes both Slack channel noise and Anthropic API token consumption.

### 3.1. Trigger (User → Slack)

The user texts the dedicated Slack channel with a natural language instruction:

> *"Open Claude Cowork, point it to my Desktop 'Q1 Finances' folder, and ask it to generate a summary PDF."*

The Python script receives this message in real-time via the Socket Mode WebSocket.

### 3.2. Milestone 1 — Verification Screenshot

1. The Python script sends the user's instruction to the Anthropic API along with a screenshot of the current desktop.
2. The AI begins its action loop: it locates the Claude Desktop app icon, clicks it, navigates to the Cowork UI.
3. **Once the Cowork UI is successfully opened and visible on the screen**, the script captures a screenshot.
4. This screenshot is **posted back to the Slack channel** with a status message (e.g., *"Cowork UI opened. Beginning task…"*).
5. **Purpose:** Gives the user visual confirmation that the agent has successfully located and opened the target application before proceeding.

### 3.3. Silent Execution Phase

- The AI continues its action loop — reading the screen, calculating coordinates, clicking, typing.
- **Intermediate screenshots are NOT sent to Slack.** They are only used internally by the AI to determine the next action.
- This design choice drastically reduces Slack clutter and API cost (no unnecessary image uploads).

### 3.4. Milestone 2 — Completion Screenshot

1. The AI visually confirms that the Cowork task is complete (e.g., the output file has been generated, a success message is displayed).
2. The script captures a **final screenshot** of the completed state.
3. This screenshot is **posted back to Slack** with the message: *"Task complete."*
4. **Purpose:** Gives the user a visual proof-of-completion so they know the task finished successfully.

### 3.5. Summary of Feedback Points

| Event            | Screenshot Sent? | Slack Message?      | Tokens Used?             |
|------------------|------------------|---------------------|--------------------------|
| Task received    | No               | Acknowledgment only | Minimal                  |
| App opened       | **Yes**          | Status update       | Yes (one API call)       |
| Mid-execution    | No               | No                  | Yes (internal loop only) |
| Task complete    | **Yes**          | "Task complete."    | Yes (one API call)       |

---

## 4. Security Posture & Sandbox Constraints

> **This is the most critical section.** Because Phone Cowork controls the physical mouse and keyboard, security is the highest priority. The system enforces strict, **hardcoded** boundaries that cannot be overridden by user prompts or AI reasoning.

### 4.1. Strict Application Boundary

- The agent is **sandboxed exclusively to the official Claude Desktop app**.
- Before every action, the AI must verify that the target window belongs to Claude Desktop.
- **If a prompt requires opening Safari, Finder, Apple Mail, Terminal, or any other application**, the script must:
  1. **Immediately abort** the current task.
  2. **Post a notification to Slack** informing the user that the action violates its operational boundary.
  3. **Take no further action** until a new, valid command is received.

### 4.2. No Arbitrary Shell Execution

- The script does **NOT** have access to:
  - `os.system()`
  - `subprocess.run()` / `subprocess.Popen()`
  - `os.exec*()`
  - Any bash/terminal/shell execution mechanism.
- The agent can **only** interact with the Mac via the GUI (mouse moves, clicks, and keystrokes through `pyautogui`).
- This constraint is enforced at the code level — these modules/functions are never imported or invoked.

### 4.3. The Physical Kill-Switch

- `pyautogui.FAILSAFE` is **permanently set to `True`**.
- This means: if the user is physically at their Mac and the agent goes rogue, **slamming the physical mouse into any corner of the screen instantly terminates the Python script** with a `pyautogui.FailSafeException`.
- This is a last-resort emergency stop and is always active.

### 4.4. Slack Channel Isolation

- The bot only listens to messages in **one specific, private Slack channel**.
- Messages from other channels, DMs, or public channels are ignored entirely.
- Only messages from **authorized user IDs** (hardcoded) are processed.

### 4.5. Security Summary Table

| Threat Vector               | Mitigation                                                |
|-----------------------------|-----------------------------------------------------------|
| Agent opens wrong app       | Strict application boundary — abort + notify              |
| Agent runs shell commands   | No `subprocess`/`os.system` — only GUI interaction        |
| Agent goes rogue on screen  | `pyautogui.FAILSAFE = True` — corner mouse = instant kill |
| Unauthorized Slack user     | Hardcoded authorized user ID whitelist                    |
| Network eavesdropping       | Slack Socket Mode (TLS-encrypted outbound WebSocket)      |
| Prompt injection via Slack  | Application sandbox prevents escaping Claude Desktop      |

---

## 5. Environmental & Performance Baselines

### 5.1. Always-On Environment

- The host Mac is configured as an **"always-on, always-unlocked" dedicated terminal**.
- The Python script does **not** need to include logic for:
  - Waking the display from sleep.
  - Entering a login/unlock password.
  - Bypassing the lock screen.
  - Handling macOS system dialogs (e.g., "Are you sure you want to…").
- **Assumption:** The Mac is a dedicated machine for this purpose, not a shared daily-driver.

### 5.2. Stateful UI Brittleness

Phone Cowork relies on **visual coordinates** determined by the AI's analysis of screenshots. This means:

- **Display scaling changes** (e.g., switching from "Default" to "More Space" in System Preferences) will break coordinate calculations.
- **Overlapping windows** may occlude the Claude Desktop UI, causing the AI to misidentify or miss click targets.
- **Unexpected push notifications** (e.g., iMessage popups, macOS update banners) can cover parts of the screen and disrupt the action loop.
- **Desktop resolution** must remain constant between sessions.

### 5.3. Recommended Mac Configuration

| Setting                       | Recommended Value                                     |
|-------------------------------|-------------------------------------------------------|
| Display scaling               | Fixed / "Default" — do not change between sessions    |
| Sleep                         | Never (Energy Saver → Prevent sleep)                  |
| Screen lock                   | Disabled                                              |
| Notifications                 | Do Not Disturb enabled permanently                    |
| Desktop                       | Clear of all windows except Claude Desktop            |
| Dock                          | Auto-hide enabled (minimize screen obstruction)       |
| Menu bar                      | Minimal items (reduce visual clutter for the AI)      |

### 5.4. Performance Expectations

| Metric                        | Expected Range                                        |
|-------------------------------|-------------------------------------------------------|
| Slack message → script receipt | < 1 second (Socket Mode latency)                     |
| Screenshot capture             | < 500 ms (native macOS `screencapture`)              |
| Anthropic API round-trip       | 2–8 seconds per action (depends on model load)       |
| Full simple task (e.g., open app, type prompt) | 30–90 seconds                    |
| Full complex task (multi-step) | 2–5 minutes                                          |

---

## 6. Scope & Limitations

### 6.1. What Phone Cowork IS

- A remote-control bridge for the **Claude Desktop Cowork application only**.
- A natural-language-to-GUI-action translator.
- A minimal, two-screenshot feedback system.
- A security-first automation tool with hardcoded boundaries.

### 6.2. What Phone Cowork IS NOT

- A general-purpose remote desktop solution.
- A tool that can interact with arbitrary Mac applications.
- A tool that can run shell commands or scripts.
- A replacement for SSH, Screen Sharing, or TeamViewer.
- A multi-user system — it is designed for a **single user** controlling a **single Mac**.

### 6.3. Known Limitations

| Limitation                           | Impact                                                  |
|--------------------------------------|----------------------------------------------------------|
| Single-app sandbox                   | Cannot interact with any app other than Claude Desktop   |
| Visual coordinate dependency         | UI changes/scaling break the agent                       |
| No audio/video interaction           | Cannot play media or respond to audio prompts            |
| API latency                          | Each action takes 2–8 seconds; not suitable for real-time interaction |
| Single-user, single-Mac              | No multi-user or multi-machine support                   |
| Always-unlocked requirement          | The Mac must never lock or sleep                         |
