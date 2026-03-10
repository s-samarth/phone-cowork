import pytest
from unittest.mock import patch, MagicMock, call
from agent.anthropic_client import AIResponse
from agent.security import SandboxViolationError


def _make_tool_response(tool_id="tool-1", action_input=None):
    return AIResponse(
        tool_use={
            "id": tool_id,
            "name": "computer",
            "input": action_input or {"action": "left_click", "coordinate": [100, 100]},
        },
        text=None,
        stop_reason="tool_use",
    )


def _make_text_response(text, stop_reason="end_turn"):
    return AIResponse(tool_use=None, text=text, stop_reason=stop_reason)


@pytest.fixture
def orchestrator():
    mock_ai = MagicMock()
    mock_slack = MagicMock()
    from agent.orchestrator import TaskOrchestrator
    return TaskOrchestrator(
        anthropic_client=mock_ai,
        slack_messenger=mock_slack,
        max_actions=5,
    )


@patch("agent.orchestrator.capture_screenshot", return_value=b"png")
@patch("agent.orchestrator.resize_screenshot_for_api", return_value=b"png")
@patch("agent.orchestrator.execute_action")
def test_execute_task_full_success(mock_exec, mock_resize, mock_capture, orchestrator):
    """AI returns one tool_use then TASK_COMPLETE."""
    orchestrator.ai.send_screenshot_with_instruction.return_value = _make_tool_response()
    orchestrator.ai.send_screenshot_continuation.return_value = _make_text_response("TASK_COMPLETE")

    orchestrator.execute_task("U001", "Do something")

    # Acknowledgment sent
    orchestrator.slack.send_message.assert_any_call("Received. Starting task...")
    # Action was executed
    mock_exec.assert_called_once()
    # Milestone 1 screenshot sent
    assert orchestrator.slack.send_screenshot.call_count == 2  # milestone 1 + completion
    assert not orchestrator.is_busy


@patch("agent.orchestrator.capture_screenshot", return_value=b"png")
@patch("agent.orchestrator.resize_screenshot_for_api", return_value=b"png")
def test_execute_task_busy_rejects(mock_resize, mock_capture, orchestrator):
    """If already busy, reject with a message."""
    orchestrator._busy = True
    orchestrator.execute_task("U001", "Another task")

    orchestrator.slack.send_message.assert_called_with(
        "I'm currently busy with another task. Please wait."
    )
    orchestrator.ai.send_screenshot_with_instruction.assert_not_called()


@patch("agent.orchestrator.capture_screenshot", return_value=b"png")
@patch("agent.orchestrator.resize_screenshot_for_api", return_value=b"png")
def test_execute_task_sandbox_violation_from_ai_text(mock_resize, mock_capture, orchestrator):
    """AI returns SANDBOX_VIOLATION text."""
    orchestrator.ai.send_screenshot_with_instruction.return_value = _make_text_response(
        "SANDBOX_VIOLATION: This task requires Safari"
    )

    orchestrator.execute_task("U001", "Open Safari")

    # Should send abort message
    calls = [str(c) for c in orchestrator.slack.send_message.call_args_list]
    assert any("SANDBOX_VIOLATION" in c for c in calls)
    assert not orchestrator.is_busy


@patch("agent.orchestrator.capture_screenshot", return_value=b"png")
@patch("agent.orchestrator.resize_screenshot_for_api", return_value=b"png")
@patch("agent.orchestrator.execute_action", side_effect=SandboxViolationError("finder"))
def test_execute_task_sandbox_violation_from_security_module(mock_exec, mock_resize, mock_capture, orchestrator):
    """execute_action raises SandboxViolationError."""
    orchestrator.ai.send_screenshot_with_instruction.return_value = _make_tool_response()

    orchestrator.execute_task("U001", "Do something")

    calls = [str(c) for c in orchestrator.slack.send_message.call_args_list]
    assert any("Sandbox violation" in c for c in calls)
    assert not orchestrator.is_busy


@patch("agent.orchestrator.capture_screenshot", return_value=b"png")
@patch("agent.orchestrator.resize_screenshot_for_api", return_value=b"png")
@patch("agent.orchestrator.execute_action")
def test_execute_task_max_actions_exceeded(mock_exec, mock_resize, mock_capture, orchestrator):
    """AI keeps returning tool_use beyond max_actions."""
    # Always return another tool_use
    orchestrator.ai.send_screenshot_with_instruction.return_value = _make_tool_response("t1")
    orchestrator.ai.send_screenshot_continuation.return_value = _make_tool_response("t2")

    orchestrator.execute_task("U001", "Infinite loop")

    calls = [str(c) for c in orchestrator.slack.send_message.call_args_list]
    assert any("exceeded maximum" in c for c in calls)
    assert not orchestrator.is_busy


@patch("agent.orchestrator.capture_screenshot", return_value=b"png")
@patch("agent.orchestrator.resize_screenshot_for_api", side_effect=Exception("boom"))
def test_execute_task_unhandled_exception(mock_resize, mock_capture, orchestrator):
    """Unhandled exception sends error to Slack and resets busy."""
    orchestrator.execute_task("U001", "Fail")

    calls = [str(c) for c in orchestrator.slack.send_message.call_args_list]
    assert any("Task failed" in c for c in calls)
    assert not orchestrator.is_busy


@patch("agent.orchestrator.capture_screenshot", return_value=b"png")
@patch("agent.orchestrator.resize_screenshot_for_api", return_value=b"png")
@patch("agent.orchestrator.execute_action")
def test_execute_task_milestone_1_sent_only_once(mock_exec, mock_resize, mock_capture, orchestrator):
    """Milestone 1 screenshot is sent exactly once after the first action."""
    orchestrator.max_actions = 5

    # Return tool_use 3 times, then TASK_COMPLETE
    responses = [
        _make_tool_response("t2"),
        _make_tool_response("t3"),
        _make_text_response("TASK_COMPLETE"),
    ]
    orchestrator.ai.send_screenshot_with_instruction.return_value = _make_tool_response("t1")
    orchestrator.ai.send_screenshot_continuation.side_effect = responses

    orchestrator.execute_task("U001", "Multi-step task")

    # send_screenshot called exactly twice: milestone 1 + completion
    assert orchestrator.slack.send_screenshot.call_count == 2
    first_call_msg = orchestrator.slack.send_screenshot.call_args_list[0][0][1]
    assert "Working on your task" in first_call_msg
