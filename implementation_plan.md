# Phone Cowork — Implementation Plan

> **Goal:** Build the complete Phone Cowork system — a Python-based automation bridge that receives natural language commands from Slack, uses the Anthropic `computer_use` API to visually operate the Claude Desktop app on a Mac, and reports results back to Slack with milestone screenshots.

---

## Phase 0: Project Scaffolding

### 0.1. Directory Structure

Create the following directory structure at the project root `/Users/samarthsaraswat/Codebases/phone-cowork/`:

```
phone-cowork/
├── main.py                      # Entry point
├── agent/
│   ├── __init__.py
│   ├── orchestrator.py          # Core task loop
│   ├── anthropic_client.py      # Anthropic API wrapper
│   ├── screen.py                # Screenshot utilities
│   ├── actions.py               # pyautogui action executor
│   └── security.py              # Sandbox enforcement
├── slack_handler/
│   ├── __init__.py
│   ├── listener.py              # Slack Socket Mode listener
│   └── messenger.py             # Slack message/image sender
├── config/
│   ├── __init__.py
│   └── settings.py              # Environment config loader
├── tests/
│   ├── __init__.py
│   ├── test_settings.py
│   ├── test_security.py
│   ├── test_actions.py
│   ├── test_screen.py
│   ├── test_anthropic_client.py
│   ├── test_orchestrator.py
│   ├── test_listener.py
│   └── test_messenger.py
├── .env.example
├── requirements.txt
├── product_overview.md
├── implementation_plan.md
├── README.md
└── docs/
    ├── system_design.md
    └── integration_documentation.md
```

### 0.2. Create `requirements.txt`

#### [NEW] `requirements.txt`

```
slack_bolt>=1.18.0
slack_sdk>=3.27.0
anthropic>=0.40.0
pyautogui>=0.9.54
Pillow>=10.0.0
python-dotenv>=1.0.0
pytest>=8.0.0
pytest-mock>=3.12.0
```

### 0.3. Create `.env.example`

#### [NEW] `.env.example`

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

### 0.4. Create all `__init__.py` files

Create empty `__init__.py` files in: `agent/`, `slack_handler/`, `config/`, `tests/`.

---

## Phase 1: Configuration Module

### 1.1. `config/settings.py`

#### [NEW] `config/settings.py`

**Purpose:** Load, validate, and expose all configuration values as a typed dataclass.

**Exact specification:**

```python
import os
import logging
from dataclasses import dataclass, field
from dotenv import load_dotenv


@dataclass
class Settings:
    # Required
    slack_bot_token: str
    slack_app_token: str
    anthropic_api_key: str
    allowed_channel_id: str
    allowed_user_ids: list[str]

    # Optional with defaults
    display_width: int = 1920
    display_height: int = 1080
    max_actions: int = 50
    anthropic_model: str = "claude-sonnet-4-20250514"
    log_level: str = "INFO"


def load_settings() -> Settings:
    """
    Load settings from environment variables (via .env file).
    
    Behavior:
    1. Call load_dotenv() to load from .env file.
    2. Read each required variable from os.environ.
    3. If any required variable is missing or empty, raise ValueError
       with a message listing ALL missing variables (not just the first one).
    4. Parse ALLOWED_USER_IDS as a comma-separated string into list[str].
       Strip whitespace from each ID. Filter out empty strings.
    5. Parse optional integer variables with int(). If parsing fails,
       raise ValueError with a descriptive message.
    6. Configure logging with the loaded LOG_LEVEL.
    7. Return a Settings instance.
    """
    ...
```

**Validation rules (must be enforced):**

| Variable            | Validation                                                 |
|---------------------|------------------------------------------------------------|
| `SLACK_BOT_TOKEN`   | Must be non-empty. Must start with `xoxb-`.               |
| `SLACK_APP_TOKEN`   | Must be non-empty. Must start with `xapp-`.               |
| `ANTHROPIC_API_KEY` | Must be non-empty. Must start with `sk-ant-`.             |
| `ALLOWED_CHANNEL_ID`| Must be non-empty. Must start with `C`.                   |
| `ALLOWED_USER_IDS`  | Must contain at least one non-empty ID after parsing.     |
| `DISPLAY_WIDTH`     | Must be a positive integer > 0.                            |
| `DISPLAY_HEIGHT`    | Must be a positive integer > 0.                            |
| `MAX_ACTIONS`       | Must be a positive integer > 0.                            |
| `LOG_LEVEL`         | Must be one of: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`. |

### 1.2. `tests/test_settings.py`

#### [NEW] `tests/test_settings.py`

**Test cases to implement:**

1. `test_load_settings_all_required_present` — Set all required env vars, call `load_settings()`, assert all fields match.
2. `test_load_settings_missing_required_raises` — Omit `SLACK_BOT_TOKEN`, assert `ValueError` is raised and the message mentions `SLACK_BOT_TOKEN`.
3. `test_load_settings_multiple_missing_raises` — Omit multiple required vars, assert the error message lists all missing vars.
4. `test_load_settings_allowed_user_ids_parsing` — Set `ALLOWED_USER_IDS=U1,U2, U3 `, assert parsed list is `["U1", "U2", "U3"]`.
5. `test_load_settings_invalid_token_prefix` — Set `SLACK_BOT_TOKEN=invalid`, assert `ValueError`.
6. `test_load_settings_defaults` — Set only required vars, assert optional fields have their default values.
7. `test_load_settings_custom_optionals` — Set custom values for optional fields, assert they are loaded correctly.

---

## Phase 2: Screen Capture Module

### 2.1. `agent/screen.py`

#### [NEW] `agent/screen.py`

**Purpose:** Capture screenshots of the Mac display and return them as bytes and/or save to a temp file.

**Exact specification:**

```python
import subprocess
import tempfile
import os
import logging
from PIL import Image
import io

logger = logging.getLogger(__name__)


def capture_screenshot() -> bytes:
    """
    Capture a full-screen screenshot using macOS native `screencapture`.
    
    Steps:
    1. Create a temporary file path with .png extension using tempfile.mkstemp().
    2. Run: subprocess.run(["screencapture", "-x", "-C", temp_path],
            capture_output=True, text=True, timeout=10)
       - `-x` = no sound
       - `-C` = capture cursor
    3. Check return code. If non-zero, raise RuntimeError with stderr.
    4. Read the file into bytes.
    5. Delete the temp file.
    6. Return the PNG bytes.
    
    Raises:
        RuntimeError: If screencapture fails.
    """
    ...


def capture_screenshot_base64() -> str:
    """
    Capture a screenshot and return it as a base64-encoded string.
    
    Steps:
    1. Call capture_screenshot() to get PNG bytes.
    2. Encode with base64.b64encode().
    3. Return the base64 string (decoded to UTF-8).
    """
    ...


def resize_screenshot_for_api(png_bytes: bytes, max_width: int, max_height: int) -> bytes:
    """
    Resize a screenshot if it exceeds the max dimensions.
    The Anthropic API has image size limits. This function resizes
    while maintaining aspect ratio.
    
    Steps:
    1. Open the image from bytes using PIL.
    2. If width <= max_width AND height <= max_height, return original bytes.
    3. Calculate scale factor to fit within max dimensions.
    4. Resize using Image.LANCZOS.
    5. Save to bytes buffer as PNG.
    6. Return resized PNG bytes.
    """
    ...
```

### 2.2. `tests/test_screen.py`

#### [NEW] `tests/test_screen.py`

**Test cases:**

1. `test_capture_screenshot_returns_bytes` — Mock `subprocess.run` to simulate successful screencapture. Assert returns non-empty bytes.
2. `test_capture_screenshot_failure_raises` — Mock `subprocess.run` with non-zero returncode. Assert `RuntimeError`.
3. `test_capture_screenshot_base64_returns_string` — Mock `capture_screenshot`. Assert returned string is valid base64.
4. `test_resize_screenshot_no_resize_needed` — Provide a small image. Assert output equals input.
5. `test_resize_screenshot_downsizes` — Provide a large image. Assert output is smaller and within bounds.

---

## Phase 3: Security Module

### 3.1. `agent/security.py`

#### [NEW] `agent/security.py`

**Purpose:** Sandbox enforcement. Validates that every action targets only the Claude Desktop app.

**Exact specification:**

```python
import subprocess
import logging

logger = logging.getLogger(__name__)

# The ONLY acceptable frontmost application names
ALLOWED_APP_NAMES = ["claude", "claude desktop"]


def get_frontmost_app_name() -> str:
    """
    Get the name of the frontmost (active) application using AppleScript.
    
    Runs:
        osascript -e 'tell application "System Events" to get name of 
        first application process whose frontmost is true'
    
    Returns:
        The application name as a lowercase, stripped string.
    
    Raises:
        RuntimeError: If the osascript command fails or times out (5s).
    """
    ...


def validate_sandbox() -> bool:
    """
    Check if the frontmost application is Claude Desktop.
    
    Returns:
        True if the frontmost app name (lowercased) is in ALLOWED_APP_NAMES.
        False otherwise.
    
    Does NOT raise exceptions — returns False on any error
    (fail-closed security posture).
    """
    ...


def enforce_sandbox() -> None:
    """
    Enforce the sandbox. If the frontmost app is NOT Claude Desktop,
    raise a SandboxViolationError.
    
    This function should be called BEFORE every pyautogui action.
    
    Raises:
        SandboxViolationError: If the frontmost app is not Claude Desktop.
    """
    ...


class SandboxViolationError(Exception):
    """Raised when an action would target an app outside the sandbox."""
    
    def __init__(self, app_name: str):
        self.app_name = app_name
        super().__init__(
            f"Sandbox violation: frontmost app is '{app_name}', "
            f"expected one of {ALLOWED_APP_NAMES}. Action aborted."
        )
```

### 3.2. `tests/test_security.py`

#### [NEW] `tests/test_security.py`

**Test cases:**

1. `test_get_frontmost_app_name_returns_string` — Mock osascript to return "Claude". Assert returns "claude".
2. `test_validate_sandbox_claude_returns_true` — Mock frontmost app = "Claude". Assert `True`.
3. `test_validate_sandbox_safari_returns_false` — Mock frontmost app = "Safari". Assert `False`.
4. `test_validate_sandbox_error_returns_false` — Mock osascript failure. Assert `False` (fail-closed).
5. `test_enforce_sandbox_passes_for_claude` — Mock frontmost = "Claude". Assert no exception.
6. `test_enforce_sandbox_raises_for_finder` — Mock frontmost = "Finder". Assert `SandboxViolationError`.

---

## Phase 4: Action Executor Module

### 4.1. `agent/actions.py`

#### [NEW] `agent/actions.py`

**Purpose:** Execute GUI actions (mouse, keyboard) via `pyautogui`, with sandbox enforcement before every action.

**Exact specification:**

```python
import pyautogui
import logging
import time
from agent.security import enforce_sandbox

logger = logging.getLogger(__name__)

# CRITICAL: Always-on failsafe
pyautogui.FAILSAFE = True

# Action delay between pyautogui calls (seconds)
ACTION_DELAY = 0.5


def execute_action(action: dict) -> None:
    """
    Execute a single GUI action from the Anthropic API response.
    
    BEFORE executing ANY action, calls enforce_sandbox() to verify
    the frontmost app is Claude Desktop. If not, SandboxViolationError
    is raised and NO action is executed.
    
    Supported action types (from Anthropic computer_use tool):
    
    1. "mouse_move":
       - Input: {"action": "mouse_move", "coordinate": [x, y]}
       - Executes: pyautogui.moveTo(x, y, duration=0.3)
    
    2. "left_click":
       - Input: {"action": "left_click", "coordinate": [x, y]}
       - Executes: pyautogui.click(x, y)
    
    3. "left_click_drag":
       - Input: {"action": "left_click_drag", "coordinate": [x, y], "startCoordinate": [sx, sy]}
       - Executes: pyautogui.moveTo(sx, sy); pyautogui.drag(x-sx, y-sy, duration=0.5)
    
    4. "right_click":
       - Input: {"action": "right_click", "coordinate": [x, y]}
       - Executes: pyautogui.rightClick(x, y)
    
    5. "double_click":
       - Input: {"action": "double_click", "coordinate": [x, y]}
       - Executes: pyautogui.doubleClick(x, y)
    
    6. "type":
       - Input: {"action": "type", "text": "some text"}
       - Executes: pyautogui.typewrite(text, interval=0.05) for ASCII
       - For non-ASCII: Use pyperclip + pyautogui.hotkey('command', 'v')
    
    7. "key":
       - Input: {"action": "key", "text": "Return"}
       - Executes: pyautogui.press(key_name)
       - Must map Anthropic key names to pyautogui key names.
       - Key mapping:
           "Return" -> "enter"
           "Tab" -> "tab"
           "Escape" -> "escape"
           "Backspace" -> "backspace"
           "Delete" -> "delete"
           "space" -> "space"
           "Up" -> "up"
           "Down" -> "down"
           "Left" -> "left"
           "Right" -> "right"
           "Home" -> "home"
           "End" -> "end"
           "Page_Up" -> "pageup"
           "Page_Down" -> "pagedown"
           For modifier combos like "ctrl+a": pyautogui.hotkey('ctrl', 'a')
    
    8. "screenshot":
       - Input: {"action": "screenshot"}
       - This is a no-op in the action executor. The orchestrator
         handles screenshots separately.
    
    9. "cursor_position":
       - Input: {"action": "cursor_position"}
       - Returns current mouse position. This is handled by the
         orchestrator, not the action executor.
    
    If action type is unrecognized, log a warning and skip it.
    
    After executing the action, sleep for ACTION_DELAY seconds
    to allow the UI to update before the next screenshot.
    
    Args:
        action: dict with "action" key and action-specific fields.
    
    Raises:
        SandboxViolationError: If frontmost app is not Claude Desktop.
        pyautogui.FailSafeException: If mouse is in a screen corner.
    """
    ...
```

### 4.2. `tests/test_actions.py`

#### [NEW] `tests/test_actions.py`

**Test cases:**

1. `test_execute_action_mouse_move` — Mock `enforce_sandbox` (pass) and `pyautogui.moveTo`. Call with `{"action": "mouse_move", "coordinate": [100, 200]}`. Assert `moveTo(100, 200, duration=0.3)` called.
2. `test_execute_action_left_click` — Similar, assert `pyautogui.click(x, y)` called.
3. `test_execute_action_type` — Assert `pyautogui.typewrite(text, interval=0.05)` called.
4. `test_execute_action_key_return` — Assert `pyautogui.press("enter")` called for `{"action": "key", "text": "Return"}`.
5. `test_execute_action_sandbox_violation` — Mock `enforce_sandbox` to raise `SandboxViolationError`. Assert it propagates.
6. `test_execute_action_unknown_type` — Call with `{"action": "unknown"}`. Assert no exception, just a warning log.
7. `test_failsafe_is_true` — Assert `pyautogui.FAILSAFE is True` (module-level check).

---

## Phase 5: Anthropic Client Module

### 5.1. `agent/anthropic_client.py`

#### [NEW] `agent/anthropic_client.py`

**Purpose:** Wrap the Anthropic API for the `computer_use` tool. Handle request construction, response parsing, and error handling.

**Exact specification:**

```python
import anthropic
import logging
import base64
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class AIResponse:
    """Parsed response from the Anthropic API."""
    # The action to execute (None if the AI wants to send a text response)
    tool_use: dict | None = None
    # Text response from the AI (status updates, reasoning, etc.)
    text: str | None = None
    # Whether the AI considers the task complete
    stop_reason: str | None = None


class AnthropicClient:
    """
    Client for the Anthropic API with computer_use tool support.
    """
    
    def __init__(self, api_key: str, model: str, display_width: int, display_height: int):
        """
        Initialize the client.
        
        Args:
            api_key: Anthropic API key.
            model: Model name (e.g., "claude-sonnet-4-20250514").
            display_width: Screen width in pixels.
            display_height: Screen height in pixels.
        
        Creates:
            - self.client: anthropic.Anthropic instance
            - self.model: model name
            - self.tools: list containing the computer_use tool definition:
                [{
                    "type": "computer_20241022",
                    "name": "computer",
                    "display_width_px": display_width,
                    "display_height_px": display_height
                }]
            - self.conversation_history: list[dict] — the rolling message history
              for the current task. Reset at the start of each new task.
        """
        ...
    
    def reset_conversation(self) -> None:
        """Clear the conversation history. Called at the start of each new task."""
        ...
    
    def send_screenshot_with_instruction(
        self, 
        screenshot_base64: str, 
        instruction: str
    ) -> AIResponse:
        """
        Send a screenshot and instruction to the AI. Used for the FIRST
        message in a task.
        
        Steps:
        1. Reset the conversation history.
        2. Construct the system prompt (see below).
        3. Add a user message containing:
           a. An image content block (base64 PNG).
           b. A text content block with the user's instruction.
        4. Call self.client.messages.create() with:
           - model=self.model
           - max_tokens=4096
           - tools=self.tools
           - system=system_prompt
           - messages=self.conversation_history
           - Extra header: "anthropic-beta": "computer-use-2024-10-22"
        5. Parse the response into an AIResponse.
        6. Append the assistant's response to conversation_history.
        7. Return the AIResponse.
        
        System prompt (EXACT TEXT):
        '''
        You are a computer operator. You control a Mac desktop via mouse and keyboard.
        
        CRITICAL RULES:
        1. You may ONLY interact with the "Claude" desktop application.
        2. You may NOT open, switch to, or interact with any other application.
        3. If the task requires interacting with any app other than Claude Desktop,
           respond with text saying "SANDBOX_VIOLATION: This task requires [app name]
           which is outside my allowed boundary."
        4. Describe what you see and what action you're taking at each step.
        5. When the task is complete, respond with text containing "TASK_COMPLETE".
        '''
        """
        ...
    
    def send_screenshot_continuation(
        self, 
        screenshot_base64: str,
        tool_use_id: str,
    ) -> AIResponse:
        """
        Send a follow-up screenshot after executing an action.
        This continues the existing conversation.
        
        Steps:
        1. Add a "tool_result" message to conversation_history:
           {
               "role": "user",
               "content": [{
                   "type": "tool_result",
                   "tool_use_id": tool_use_id,
                   "content": [{
                       "type": "image",
                       "source": {
                           "type": "base64",
                           "media_type": "image/png",
                           "data": screenshot_base64
                       }
                   }]
               }]
           }
        2. Call self.client.messages.create() with the full conversation_history.
        3. Parse the response into an AIResponse.
        4. Append the assistant's response to conversation_history.
        5. Return the AIResponse.
        """
        ...
    
    def _parse_response(self, response) -> AIResponse:
        """
        Parse the raw Anthropic API response into an AIResponse.
        
        The response.content is a list of content blocks. Each block has a "type":
        - "text": Extract the text.
        - "tool_use": Extract the tool_use dict (contains "id", "name", "input").
        
        Returns:
            AIResponse with tool_use, text, and stop_reason populated.
        """
        ...
```

### 5.2. `tests/test_anthropic_client.py`

#### [NEW] `tests/test_anthropic_client.py`

**Test cases:**

1. `test_init_creates_client_and_tools` — Instantiate with valid params. Assert `self.tools` has correct shape.
2. `test_reset_conversation_clears_history` — Add items to history, call reset, assert empty.
3. `test_send_screenshot_with_instruction_constructs_correct_payload` — Mock `client.messages.create`. Capture the call args. Assert system prompt, image block, text block, and tools are present and correct.
4. `test_send_screenshot_continuation_appends_tool_result` — Mock API. Assert `tool_result` message is added to conversation history.
5. `test_parse_response_text_only` — Construct a mock response with text content. Assert `AIResponse.text` is set, `tool_use` is None.
6. `test_parse_response_tool_use` — Construct a mock response with tool_use content. Assert `AIResponse.tool_use` is set.
7. `test_parse_response_end_turn` — Construct a mock response with `stop_reason="end_turn"`. Assert `AIResponse.stop_reason` is correct.

---

## Phase 6: Slack Handler Module

### 6.1. `slack_handler/messenger.py`

#### [NEW] `slack_handler/messenger.py`

**Purpose:** Send text messages and upload images to Slack.

**Exact specification:**

```python
import logging
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

logger = logging.getLogger(__name__)


class SlackMessenger:
    """Send messages and images to a Slack channel."""
    
    def __init__(self, bot_token: str, channel_id: str):
        """
        Args:
            bot_token: Slack Bot User OAuth Token (xoxb-...).
            channel_id: The target Slack channel ID.
        """
        self.client = WebClient(token=bot_token)
        self.channel_id = channel_id
    
    def send_message(self, text: str) -> None:
        """
        Send a text message to the channel.
        
        Uses: self.client.chat_postMessage(channel=self.channel_id, text=text)
        
        Catches SlackApiError and logs it. Does NOT raise — messaging
        failures should not crash the agent.
        """
        ...
    
    def send_screenshot(self, image_bytes: bytes, message: str = "") -> None:
        """
        Upload a screenshot image to the channel with an optional message.
        
        Steps:
        1. Call self.client.files_upload_v2(
               channel=self.channel_id,
               file=image_bytes,
               filename="screenshot.png",
               title=message or "Screenshot",
               initial_comment=message
           )
        2. Catch SlackApiError and log. Do NOT raise.
        """
        ...
```

### 6.2. `slack_handler/listener.py`

#### [NEW] `slack_handler/listener.py`

**Purpose:** Listen for incoming Slack messages via Socket Mode, validate them, and dispatch to the orchestrator.

**Exact specification:**

```python
import logging
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

logger = logging.getLogger(__name__)


class SlackListener:
    """
    Listens for Slack messages in Socket Mode and dispatches
    valid commands to a callback function.
    """
    
    def __init__(
        self, 
        bot_token: str, 
        app_token: str, 
        allowed_channel_id: str,
        allowed_user_ids: list[str],
        on_command: callable
    ):
        """
        Args:
            bot_token: Slack Bot User OAuth Token.
            app_token: Slack App-Level Token for Socket Mode.
            allowed_channel_id: The only channel to listen on.
            allowed_user_ids: List of authorized user IDs.
            on_command: Callback function invoked when a valid command is received.
                        Signature: on_command(user_id: str, text: str) -> None
        """
        self.allowed_channel_id = allowed_channel_id
        self.allowed_user_ids = allowed_user_ids
        self.on_command = on_command
        
        self.app = App(token=bot_token)
        self.socket_handler = SocketModeHandler(self.app, app_token)
        
        # Register the message event handler
        @self.app.event("message")
        def handle_message(event, say):
            """
            Message event handler.
            
            Steps:
            1. Extract channel, user, text from the event dict.
            2. Ignore if the event has a "subtype" (edits, joins, etc.) —
               only process plain user messages.
            3. Ignore if channel != self.allowed_channel_id.
            4. Ignore if user not in self.allowed_user_ids.
            5. Ignore if text is empty or None.
            6. Log: "Received command from {user} in {channel}: {text}"
            7. Call self.on_command(user, text).
            """
            ...
    
    def start(self) -> None:
        """
        Start the Socket Mode listener. This blocks the current thread.
        
        Calls: self.socket_handler.start()
        
        Log: "Slack listener started. Listening on channel {self.allowed_channel_id}"
        """
        ...
```

### 6.3. `tests/test_listener.py` and `tests/test_messenger.py`

#### [NEW] `tests/test_listener.py`

**Test cases:**

1. `test_handle_message_valid_command` — Simulate a message event with correct channel, user, and text. Assert `on_command` is called with the correct args.
2. `test_handle_message_wrong_channel_ignored` — Simulate message from wrong channel. Assert `on_command` not called.
3. `test_handle_message_wrong_user_ignored` — Simulate message from unauthorized user. Assert `on_command` not called.
4. `test_handle_message_subtype_ignored` — Simulate message with `subtype: "channel_join"`. Assert `on_command` not called.
5. `test_handle_message_empty_text_ignored` — Simulate message with empty text. Assert `on_command` not called.

#### [NEW] `tests/test_messenger.py`

**Test cases:**

1. `test_send_message_calls_slack_api` — Mock `WebClient.chat_postMessage`. Assert it is called with correct channel and text.
2. `test_send_message_api_error_does_not_raise` — Mock API to raise `SlackApiError`. Assert no exception propagates.
3. `test_send_screenshot_calls_files_upload` — Mock `WebClient.files_upload_v2`. Assert called with correct args.

---

## Phase 7: Orchestrator (Core Task Loop)

### 7.1. `agent/orchestrator.py`

#### [NEW] `agent/orchestrator.py`

**Purpose:** The core brain. Coordinates the full lifecycle of a task: receive command → screenshot → AI → action → repeat → report.

**This is the most complex module.** Implement it carefully.

**Exact specification:**

```python
import logging
import time
import base64
from agent.anthropic_client import AnthropicClient, AIResponse
from agent.screen import capture_screenshot, capture_screenshot_base64, resize_screenshot_for_api
from agent.actions import execute_action
from agent.security import SandboxViolationError
from slack_handler.messenger import SlackMessenger

logger = logging.getLogger(__name__)


class TaskOrchestrator:
    """
    Orchestrates a single task from Slack command to completion.
    
    Lifecycle:
    1. Receive a text command from Slack.
    2. Send acknowledgment to Slack.
    3. Capture initial screenshot.
    4. Send screenshot + instruction to Anthropic API.
    5. Loop:
       a. Parse AI response for tool_use action.
       b. If AI says TASK_COMPLETE → capture final screenshot, send to Slack, done.
       c. If AI says SANDBOX_VIOLATION → abort, notify Slack.
       d. If tool_use action → execute it via actions.py.
       e. Capture new screenshot.
       f. Send screenshot as tool_result to Anthropic API.
       g. If this is the FIRST successful action and we haven't sent
          Milestone 1 yet → capture screenshot, send to Slack as
          "verification screenshot".
       h. Increment action counter. If counter >= MAX_ACTIONS → abort.
    6. On any unhandled exception → notify Slack with error message.
    """
    
    def __init__(
        self,
        anthropic_client: AnthropicClient,
        slack_messenger: SlackMessenger,
        max_actions: int = 50,
    ):
        """
        Args:
            anthropic_client: Initialized AnthropicClient.
            slack_messenger: Initialized SlackMessenger.
            max_actions: Maximum number of actions per task.
        """
        self.ai = anthropic_client
        self.slack = slack_messenger
        self.max_actions = max_actions
        self._busy = False  # True while a task is running
    
    @property
    def is_busy(self) -> bool:
        """Returns True if a task is currently executing."""
        return self._busy
    
    def execute_task(self, user_id: str, command: str) -> None:
        """
        Execute a full task from a Slack command.
        
        This method is the main entry point, called by the Slack listener.
        
        IMPORTANT: Only one task can run at a time. If is_busy is True,
        send a Slack message: "I'm currently busy with another task.
        Please wait." and return immediately.
        
        Detailed steps:
        
        1. Check self._busy. If True, send busy message, return.
        2. Set self._busy = True.
        3. Try:
            a. Send Slack acknowledgment: "Received. Starting task..."
            b. Capture initial screenshot.
            c. Resize screenshot for API if needed (max 1920x1080).
            d. Encode screenshot to base64.
            e. Call self.ai.send_screenshot_with_instruction(base64, command).
            f. Initialize: action_count = 0, milestone_1_sent = False.
            g. Enter the action loop:
               
               while action_count < self.max_actions:
                   response = <the latest AIResponse>
                   
                   # Check for text responses
                   if response.text:
                       if "TASK_COMPLETE" in response.text:
                           → Capture final screenshot
                           → Send to Slack: screenshot + "Task complete."
                           → Break loop
                       if "SANDBOX_VIOLATION" in response.text:
                           → Send to Slack: "⚠️ Task aborted: " + response.text
                           → Break loop
                   
                   # Check for tool_use
                   if response.tool_use:
                       tool_use_id = response.tool_use["id"]
                       action_input = response.tool_use["input"]
                       
                       # Execute the action
                       try:
                           execute_action(action_input)
                       except SandboxViolationError as e:
                           → Send to Slack: "⚠️ Sandbox violation: " + str(e)
                           → Break loop
                       
                       action_count += 1
                       
                       # Milestone 1: Send verification screenshot after first action
                       if not milestone_1_sent and action_count == 1:
                           time.sleep(1)  # Wait for UI to settle
                           screenshot_bytes = capture_screenshot()
                           self.slack.send_screenshot(
                               screenshot_bytes, 
                               "Cowork UI interaction started. Working on your task..."
                           )
                           milestone_1_sent = True
                       
                       # Wait for UI to update
                       time.sleep(0.5)
                       
                       # Capture new screenshot and continue conversation
                       screenshot_bytes = capture_screenshot()
                       resized = resize_screenshot_for_api(screenshot_bytes, 1920, 1080)
                       screenshot_b64 = base64.b64encode(resized).decode("utf-8")
                       response = self.ai.send_screenshot_continuation(
                           screenshot_b64, tool_use_id
                       )
                   
                   elif response.stop_reason == "end_turn":
                       # AI finished without explicit TASK_COMPLETE
                       screenshot_bytes = capture_screenshot()
                       self.slack.send_screenshot(
                           screenshot_bytes,
                           "Task complete (AI finished reasoning)."
                       )
                       break
                   
                   else:
                       # No tool_use and no completion signal — unexpected
                       logger.warning("Unexpected AI response: %s", response)
                       break
               
               else:
                   # Loop ended because action_count >= max_actions
                   self.slack.send_message(
                       f"⚠️ Task aborted: exceeded maximum of "
                       f"{self.max_actions} actions."
                   )
        
        4. Except Exception as e:
            → Log the exception.
            → Send to Slack: "❌ Task failed: " + str(e)
        
        5. Finally:
            → Set self._busy = False.
        """
        ...
```

### 7.2. `tests/test_orchestrator.py`

#### [NEW] `tests/test_orchestrator.py`

**Test cases:**

1. `test_execute_task_full_success` — Mock the AI to return one tool_use then TASK_COMPLETE. Assert: acknowledgment sent, action executed, Milestone 1 screenshot sent, completion screenshot sent.
2. `test_execute_task_busy_rejects` — Set `_busy = True`. Call `execute_task`. Assert busy message sent, no AI calls made.
3. `test_execute_task_sandbox_violation_from_ai_text` — AI returns "SANDBOX_VIOLATION: Safari". Assert: abort message sent, no actions executed.
4. `test_execute_task_sandbox_violation_from_security_module` — `execute_action` raises `SandboxViolationError`. Assert: abort message sent.
5. `test_execute_task_max_actions_exceeded` — AI returns tool_use 50+ times. Assert: abort with max-actions message.
6. `test_execute_task_unhandled_exception` — Mock AI to raise an unexpected error. Assert: error message sent to Slack, `_busy` reset to False.
7. `test_execute_task_milestone_1_sent_only_once` — AI returns 5 tool_use actions. Assert: Milestone 1 screenshot sent exactly once (after action 1).

---

## Phase 8: Entry Point

### 8.1. `main.py`

#### [NEW] `main.py`

**Purpose:** Application entry point. Wires all components together and starts the Slack listener.

**Exact specification:**

```python
#!/usr/bin/env python3
"""
Phone Cowork — Entry Point

Wires together all components and starts the Slack Socket Mode listener.
"""

import logging
import sys
from config.settings import load_settings
from agent.anthropic_client import AnthropicClient
from agent.orchestrator import TaskOrchestrator
from slack_handler.listener import SlackListener
from slack_handler.messenger import SlackMessenger


def main():
    """
    Application entry point.
    
    Steps:
    1. Call load_settings(). If it raises ValueError, print the error
       message to stderr and exit with code 1.
    2. Configure logging with the loaded log level.
    3. Create AnthropicClient with settings.
    4. Create SlackMessenger with settings.
    5. Create TaskOrchestrator with anthropic_client, slack_messenger, max_actions.
    6. Create SlackListener with:
       - bot_token
       - app_token
       - allowed_channel_id
       - allowed_user_ids
       - on_command = orchestrator.execute_task
    7. Log: "Phone Cowork starting..."
    8. Call listener.start() — this blocks.
    """
    try:
        settings = load_settings()
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)
    
    logging.basicConfig(
        level=getattr(logging, settings.log_level),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger = logging.getLogger("phone_cowork")
    
    anthropic_client = AnthropicClient(
        api_key=settings.anthropic_api_key,
        model=settings.anthropic_model,
        display_width=settings.display_width,
        display_height=settings.display_height,
    )
    
    slack_messenger = SlackMessenger(
        bot_token=settings.slack_bot_token,
        channel_id=settings.allowed_channel_id,
    )
    
    orchestrator = TaskOrchestrator(
        anthropic_client=anthropic_client,
        slack_messenger=slack_messenger,
        max_actions=settings.max_actions,
    )
    
    listener = SlackListener(
        bot_token=settings.slack_bot_token,
        app_token=settings.slack_app_token,
        allowed_channel_id=settings.allowed_channel_id,
        allowed_user_ids=settings.allowed_user_ids,
        on_command=orchestrator.execute_task,
    )
    
    logger.info("Phone Cowork starting...")
    logger.info(f"Listening on channel: {settings.allowed_channel_id}")
    logger.info(f"Authorized users: {settings.allowed_user_ids}")
    logger.info(f"Model: {settings.anthropic_model}")
    logger.info(f"Display: {settings.display_width}x{settings.display_height}")
    logger.info(f"Max actions per task: {settings.max_actions}")
    
    listener.start()


if __name__ == "__main__":
    main()
```

---

## Phase 9: Integration Testing & Verification

### 9.1. Unit Test Execution

Run all unit tests:

```bash
cd /Users/samarthsaraswat/Codebases/phone-cowork
python -m pytest tests/ -v
```

**Expected:** All tests pass.

### 9.2. Configuration Validation Test

```bash
# Copy .env.example to .env and fill in real values, then:
python -c "from config.settings import load_settings; s = load_settings(); print(s)"
```

**Expected:** Prints the Settings dataclass with all values populated correctly.

### 9.3. Component Integration Tests

Run each verification test from the integration documentation:

1. **Slack connectivity test** — verify bot can authenticate.
2. **Anthropic API test** — verify API key works and model responds.
3. **Screenshot capture test** — verify screencapture works and returns non-empty PNG.
4. **pyautogui permissions test** — verify mouse position can be read.

### 9.4. End-to-End Test

1. Start the application: `python main.py`
2. Open Claude Desktop on the Mac.
3. From the phone, send a simple command to the Slack channel: `"Test: move the mouse to the center of the screen."`
4. Verify:
   - Script logs the command.
   - Acknowledgment message appears in Slack.
   - Milestone 1 screenshot appears in Slack.
   - Completion screenshot appears in Slack with "Task complete."

### 9.5. Security Boundary Test

1. From Slack, send: `"Open Safari and go to google.com."`
2. Verify:
   - The AI responds with a SANDBOX_VIOLATION message.
   - The abort message appears in Slack.
   - Safari is NOT opened.

### 9.6. Kill-Switch Test

1. Start a task from Slack.
2. While the task is executing, move the physical mouse to a corner of the screen.
3. Verify:
   - The Python script terminates immediately with `FailSafeException`.

---

## Build Order Summary

The phases should be built in the order listed above. Each phase depends on the ones before it:

| Phase | Module                    | Dependencies                          |
|-------|---------------------------|---------------------------------------|
| 0     | Scaffolding               | None                                  |
| 1     | `config/settings.py`      | None                                  |
| 2     | `agent/screen.py`         | None                                  |
| 3     | `agent/security.py`       | None                                  |
| 4     | `agent/actions.py`        | Phase 3 (`security.py`)              |
| 5     | `agent/anthropic_client.py` | None                                |
| 6     | `slack_handler/`          | None                                  |
| 7     | `agent/orchestrator.py`   | Phases 2, 3, 4, 5, 6                 |
| 8     | `main.py`                 | All above                             |
| 9     | Integration testing       | All above                             |

---

## Appendix: Key Design Decisions for the AI Agent

1. **`subprocess` exception:** `subprocess` is used ONLY in `agent/security.py` for the `osascript` call and in `agent/screen.py` for `screencapture`. It is NEVER used for arbitrary command execution.

2. **Conversation statefulness:** The Anthropic API requires the full conversation history for multi-turn interactions. The `AnthropicClient` maintains this state per task. It is reset at the start of each new task via `reset_conversation()`.

3. **Milestone 1 timing:** The first verification screenshot is captured AFTER the first successful action (not immediately on task start). This ensures the screenshot shows meaningful progress.

4. **Error resilience in Slack messaging:** `SlackMessenger` methods catch `SlackApiError` and log it, but never raise. This prevents Slack API failures from crashing the agent mid-task.

5. **Single-task concurrency:** Only one task runs at a time. The `_busy` flag in the orchestrator prevents concurrent execution. If a second command arrives while busy, the user is notified.

6. **Module-level `pyautogui.FAILSAFE = True`:** This is set at import time in `agent/actions.py` and must NEVER be overridden anywhere in the codebase.
