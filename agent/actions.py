import pyautogui
import logging
import time
from agent.security import enforce_sandbox

logger = logging.getLogger(__name__)

# CRITICAL: Always-on failsafe — move mouse to any corner to kill script
pyautogui.FAILSAFE = True

# Delay after each action to let the UI settle (seconds)
ACTION_DELAY = 0.5

# Key name mapping: Anthropic computer_use names → pyautogui names
KEY_MAP = {
    "Return": "enter",
    "Tab": "tab",
    "Escape": "escape",
    "Backspace": "backspace",
    "Delete": "delete",
    "space": "space",
    "Up": "up",
    "Down": "down",
    "Left": "left",
    "Right": "right",
    "Home": "home",
    "End": "end",
    "Page_Up": "pageup",
    "Page_Down": "pagedown",
}


def execute_action(action: dict) -> None:
    """
    Execute a single GUI action from the Anthropic API response.

    Calls enforce_sandbox() BEFORE every action to verify the frontmost
    app is Claude Desktop.

    Args:
        action: dict with "action" key and action-specific fields.

    Raises:
        SandboxViolationError: If frontmost app is not Claude Desktop.
        pyautogui.FailSafeException: If mouse is in a screen corner.
    """
    action_type = action.get("action")

    if action_type in ("screenshot", "cursor_position"):
        # These are no-ops handled by the orchestrator
        logger.debug("Action '%s' is handled by the orchestrator, skipping.", action_type)
        return

    # Sandbox check BEFORE every physical action
    enforce_sandbox()

    if action_type == "mouse_move":
        x, y = action["coordinate"]
        logger.info("mouse_move → (%d, %d)", x, y)
        pyautogui.moveTo(x, y, duration=0.3)

    elif action_type == "left_click":
        x, y = action["coordinate"]
        logger.info("left_click → (%d, %d)", x, y)
        pyautogui.click(x, y)

    elif action_type == "left_click_drag":
        sx, sy = action.get("startCoordinate", action.get("coordinate"))
        ex, ey = action["coordinate"]
        logger.info("left_click_drag → (%d, %d) to (%d, %d)", sx, sy, ex, ey)
        pyautogui.moveTo(sx, sy)
        pyautogui.drag(ex - sx, ey - sy, duration=0.5)

    elif action_type == "right_click":
        x, y = action["coordinate"]
        logger.info("right_click → (%d, %d)", x, y)
        pyautogui.rightClick(x, y)

    elif action_type == "double_click":
        x, y = action["coordinate"]
        logger.info("double_click → (%d, %d)", x, y)
        pyautogui.doubleClick(x, y)

    elif action_type == "type":
        text = action.get("text", "")
        logger.info("type → '%s'", text[:50])
        # For ASCII text use typewrite; for anything else, use pyperclip paste
        try:
            text.encode("ascii")
            pyautogui.typewrite(text, interval=0.05)
        except UnicodeEncodeError:
            # Non-ASCII: use clipboard paste
            import pyperclip
            pyperclip.copy(text)
            pyautogui.hotkey("command", "v")

    elif action_type == "key":
        raw_key = action.get("text", "")
        logger.info("key → '%s'", raw_key)

        # Handle modifier combos like "ctrl+a"
        if "+" in raw_key:
            parts = [p.strip().lower() for p in raw_key.split("+")]
            pyautogui.hotkey(*parts)
        else:
            mapped = KEY_MAP.get(raw_key, raw_key.lower())
            pyautogui.press(mapped)

    elif action_type == "scroll":
        x, y = action.get("coordinate", [None, None])
        direction = action.get("direction", "down")
        amount = action.get("amount", 3)
        clicks = amount if direction == "down" else -amount
        logger.info("scroll → direction=%s, amount=%d at (%s, %s)", direction, amount, x, y)
        if x is not None and y is not None:
            pyautogui.scroll(clicks, x=x, y=y)
        else:
            pyautogui.scroll(clicks)

    else:
        logger.warning("Unknown action type '%s' — skipping.", action_type)
        return

    # Let the UI settle after every action
    time.sleep(ACTION_DELAY)
