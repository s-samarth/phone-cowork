import pytest
from unittest.mock import patch, MagicMock
from agent.security import (
    get_frontmost_app_name,
    validate_sandbox,
    enforce_sandbox,
    SandboxViolationError,
)


def test_get_frontmost_app_name_returns_string():
    with patch("agent.security.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="Claude\n", stderr="")
        result = get_frontmost_app_name()
        assert result == "claude"


def test_validate_sandbox_claude_returns_true():
    with patch("agent.security.get_frontmost_app_name", return_value="claude"):
        assert validate_sandbox() is True


def test_validate_sandbox_safari_returns_false():
    with patch("agent.security.get_frontmost_app_name", return_value="safari"):
        assert validate_sandbox() is False


def test_validate_sandbox_error_returns_false():
    with patch("agent.security.get_frontmost_app_name", side_effect=RuntimeError("fail")):
        assert validate_sandbox() is False


def test_enforce_sandbox_passes_for_claude():
    with patch("agent.security.get_frontmost_app_name", return_value="claude"):
        enforce_sandbox()  # Should not raise


def test_enforce_sandbox_raises_for_finder():
    with patch("agent.security.get_frontmost_app_name", return_value="finder"):
        with pytest.raises(SandboxViolationError) as exc_info:
            enforce_sandbox()
        assert "finder" in str(exc_info.value)
