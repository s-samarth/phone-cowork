import os
import logging
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass
class Settings:
    """Typed configuration container for all Phone Cowork settings."""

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

    Raises ValueError if any required variable is missing/empty or
    if token prefixes are wrong.
    """
    load_dotenv()

    # --- Required variables ---
    required_vars = {
        "SLACK_BOT_TOKEN": "xoxb-",  # nosec B105
        "SLACK_APP_TOKEN": "xapp-",  # nosec B105
        "ANTHROPIC_API_KEY": "sk-ant-",
        "ALLOWED_CHANNEL_ID": "C",
    }

    missing = []
    values: dict[str, str] = {}

    for var, prefix in required_vars.items():
        val = os.environ.get(var, "").strip()
        if not val:
            missing.append(var)
        else:
            values[var] = val

    # ALLOWED_USER_IDS is required but has no single-character prefix rule
    raw_user_ids = os.environ.get("ALLOWED_USER_IDS", "").strip()
    if not raw_user_ids:
        missing.append("ALLOWED_USER_IDS")

    if missing:
        raise ValueError(
            f"Missing required environment variables: {', '.join(missing)}"
        )

    # --- Prefix validation ---
    prefix_errors = []
    for var, prefix in required_vars.items():
        if not values[var].startswith(prefix):
            prefix_errors.append(
                f"{var} must start with '{prefix}' (got '{values[var][:10]}...')"
            )
    if prefix_errors:
        raise ValueError(
            "Invalid environment variable format: " + "; ".join(prefix_errors)
        )

    # --- Parse ALLOWED_USER_IDS ---
    allowed_user_ids = [
        uid.strip() for uid in raw_user_ids.split(",") if uid.strip()
    ]
    if not allowed_user_ids:
        raise ValueError(
            "ALLOWED_USER_IDS must contain at least one non-empty user ID."
        )

    # --- Optional variables ---
    def _parse_positive_int(var_name: str, default: int) -> int:
        raw = os.environ.get(var_name, "").strip()
        if not raw:
            return default
        try:
            val = int(raw)
        except ValueError:
            raise ValueError(f"{var_name} must be an integer (got '{raw}')")
        if val <= 0:
            raise ValueError(f"{var_name} must be a positive integer > 0 (got {val})")
        return val

    display_width = _parse_positive_int("DISPLAY_WIDTH", 1920)
    display_height = _parse_positive_int("DISPLAY_HEIGHT", 1080)
    max_actions = _parse_positive_int("MAX_ACTIONS", 50)

    anthropic_model = os.environ.get("ANTHROPIC_MODEL", "").strip() or "claude-sonnet-4-20250514"

    valid_log_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
    log_level = os.environ.get("LOG_LEVEL", "").strip().upper() or "INFO"
    if log_level not in valid_log_levels:
        raise ValueError(
            f"LOG_LEVEL must be one of {valid_log_levels} (got '{log_level}')"
        )

    # --- Configure logging ---
    logging.basicConfig(
        level=getattr(logging, log_level),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    return Settings(
        slack_bot_token=values["SLACK_BOT_TOKEN"],
        slack_app_token=values["SLACK_APP_TOKEN"],
        anthropic_api_key=values["ANTHROPIC_API_KEY"],
        allowed_channel_id=values["ALLOWED_CHANNEL_ID"],
        allowed_user_ids=allowed_user_ids,
        display_width=display_width,
        display_height=display_height,
        max_actions=max_actions,
        anthropic_model=anthropic_model,
        log_level=log_level,
    )
