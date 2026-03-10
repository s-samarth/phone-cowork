import subprocess  # nosec B404
import logging

logger = logging.getLogger(__name__)

# The ONLY acceptable frontmost application names
ALLOWED_APP_NAMES = ["claude", "claude desktop"]


class SandboxViolationError(Exception):
    """Raised when an action would target an app outside the sandbox."""

    def __init__(self, app_name: str):
        self.app_name = app_name
        super().__init__(
            f"Sandbox violation: frontmost app is '{app_name}', "
            f"expected one of {ALLOWED_APP_NAMES}. Action aborted."
        )


def get_frontmost_app_name() -> str:
    """
    Get the name of the frontmost (active) application using AppleScript.

    Returns:
        The application name as a lowercase, stripped string.

    Raises:
        RuntimeError: If the osascript command fails or times out.
    """
    script = (
        'tell application "System Events" to get name of '
        "first application process whose frontmost is true"
    )
    try:
        result = subprocess.run(
            ["osascript", "-e", script],  # nosec B603 B607
            capture_output=True,
            text=True,
            timeout=5,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("osascript timed out while checking frontmost app")

    if result.returncode != 0:
        raise RuntimeError(
            f"osascript failed (exit {result.returncode}): {result.stderr.strip()}"
        )

    return result.stdout.strip().lower()


def validate_sandbox() -> bool:
    """
    Check if the frontmost application is Claude Desktop.

    Returns True only if the frontmost app name is in ALLOWED_APP_NAMES.
    Returns False on any error (fail-closed security posture).
    """
    try:
        frontmost = get_frontmost_app_name()
        return frontmost in ALLOWED_APP_NAMES
    except Exception as e:
        logger.warning("Sandbox validation failed (fail-closed): %s", e)
        return False


def enforce_sandbox() -> None:
    """
    Enforce the sandbox. Raises SandboxViolationError if the frontmost
    app is NOT Claude Desktop. Must be called BEFORE every pyautogui action.
    """
    try:
        frontmost = get_frontmost_app_name()
    except Exception as e:
        # Fail-closed: if we can't determine the app, treat it as a violation
        raise SandboxViolationError(f"unknown (error: {e})")

    if frontmost not in ALLOWED_APP_NAMES:
        raise SandboxViolationError(frontmost)
