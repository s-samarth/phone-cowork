import pytest
from unittest.mock import patch, MagicMock
from agent.security import SandboxViolationError


def test_execute_action_mouse_move():
    with patch("agent.actions.enforce_sandbox"), \
         patch("agent.actions.pyautogui") as mock_gui, \
         patch("agent.actions.time"):
        from agent.actions import execute_action
        execute_action({"action": "mouse_move", "coordinate": [100, 200]})
        mock_gui.moveTo.assert_called_once_with(100, 200, duration=0.3)


def test_execute_action_left_click():
    with patch("agent.actions.enforce_sandbox"), \
         patch("agent.actions.pyautogui") as mock_gui, \
         patch("agent.actions.time"):
        from agent.actions import execute_action
        execute_action({"action": "left_click", "coordinate": [300, 400]})
        mock_gui.click.assert_called_once_with(300, 400)


def test_execute_action_type():
    with patch("agent.actions.enforce_sandbox"), \
         patch("agent.actions.pyautogui") as mock_gui, \
         patch("agent.actions.time"):
        from agent.actions import execute_action
        execute_action({"action": "type", "text": "hello"})
        mock_gui.typewrite.assert_called_once_with("hello", interval=0.05)


def test_execute_action_key_return():
    with patch("agent.actions.enforce_sandbox"), \
         patch("agent.actions.pyautogui") as mock_gui, \
         patch("agent.actions.time"):
        from agent.actions import execute_action
        execute_action({"action": "key", "text": "Return"})
        mock_gui.press.assert_called_once_with("enter")


def test_execute_action_sandbox_violation():
    with patch("agent.actions.enforce_sandbox", side_effect=SandboxViolationError("safari")):
        from agent.actions import execute_action
        with pytest.raises(SandboxViolationError):
            execute_action({"action": "left_click", "coordinate": [100, 100]})


def test_execute_action_unknown_type():
    with patch("agent.actions.enforce_sandbox"), \
         patch("agent.actions.time"):
        from agent.actions import execute_action
        # Should not raise, just log a warning
        execute_action({"action": "totally_unknown"})


def test_failsafe_is_true():
    import agent.actions
    import pyautogui
    assert pyautogui.FAILSAFE is True
