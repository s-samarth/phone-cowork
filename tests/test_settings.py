import os
import pytest
from unittest.mock import patch


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """Remove all Phone Cowork env vars before each test and prevent load_dotenv from re-reading .env."""
    monkeypatch.setattr("config.settings.load_dotenv", lambda *a, **kw: None)
    for var in [
        "SLACK_BOT_TOKEN", "SLACK_APP_TOKEN", "ANTHROPIC_API_KEY",
        "ALLOWED_CHANNEL_ID", "ALLOWED_USER_IDS",
        "DISPLAY_WIDTH", "DISPLAY_HEIGHT", "MAX_ACTIONS",
        "ANTHROPIC_MODEL", "LOG_LEVEL",
    ]:
        monkeypatch.delenv(var, raising=False)


def _set_required_env(monkeypatch, overrides=None):
    """Helper to set all required env vars with valid defaults."""
    defaults = {
        "SLACK_BOT_TOKEN": "xoxb-test-token",
        "SLACK_APP_TOKEN": "xapp-test-token",
        "ANTHROPIC_API_KEY": "sk-ant-test-key",
        "ALLOWED_CHANNEL_ID": "C1234567890",
        "ALLOWED_USER_IDS": "U0001",
    }
    if overrides:
        defaults.update(overrides)
    for k, v in defaults.items():
        monkeypatch.setenv(k, v)


def test_load_settings_all_required_present(monkeypatch):
    _set_required_env(monkeypatch)
    from config.settings import load_settings
    s = load_settings()
    assert s.slack_bot_token == "xoxb-test-token"
    assert s.slack_app_token == "xapp-test-token"
    assert s.anthropic_api_key == "sk-ant-test-key"
    assert s.allowed_channel_id == "C1234567890"
    assert s.allowed_user_ids == ["U0001"]


def test_load_settings_missing_required_raises(monkeypatch):
    _set_required_env(monkeypatch)
    monkeypatch.delenv("SLACK_BOT_TOKEN")
    from config.settings import load_settings
    with pytest.raises(ValueError, match="SLACK_BOT_TOKEN"):
        load_settings()


def test_load_settings_multiple_missing_raises(monkeypatch):
    # Don't set any required vars
    from config.settings import load_settings
    with pytest.raises(ValueError) as exc_info:
        load_settings()
    msg = str(exc_info.value)
    assert "SLACK_BOT_TOKEN" in msg
    assert "SLACK_APP_TOKEN" in msg


def test_load_settings_allowed_user_ids_parsing(monkeypatch):
    _set_required_env(monkeypatch, {"ALLOWED_USER_IDS": "U1,U2, U3 "})
    from config.settings import load_settings
    s = load_settings()
    assert s.allowed_user_ids == ["U1", "U2", "U3"]


def test_load_settings_invalid_token_prefix(monkeypatch):
    _set_required_env(monkeypatch, {"SLACK_BOT_TOKEN": "invalid-token"})
    from config.settings import load_settings
    with pytest.raises(ValueError, match="xoxb-"):
        load_settings()


def test_load_settings_defaults(monkeypatch):
    _set_required_env(monkeypatch)
    from config.settings import load_settings
    s = load_settings()
    assert s.display_width == 1920
    assert s.display_height == 1080
    assert s.max_actions == 50
    assert s.log_level == "INFO"


def test_load_settings_custom_optionals(monkeypatch):
    _set_required_env(monkeypatch)
    monkeypatch.setenv("DISPLAY_WIDTH", "2560")
    monkeypatch.setenv("DISPLAY_HEIGHT", "1440")
    monkeypatch.setenv("MAX_ACTIONS", "100")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    from config.settings import load_settings
    s = load_settings()
    assert s.display_width == 2560
    assert s.display_height == 1440
    assert s.max_actions == 100
    assert s.log_level == "DEBUG"
