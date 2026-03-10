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
    logger.info("Listening on channel: %s", settings.allowed_channel_id)
    logger.info("Authorized users: %s", settings.allowed_user_ids)
    logger.info("Model: %s", settings.anthropic_model)
    logger.info("Display: %dx%d", settings.display_width, settings.display_height)
    logger.info("Max actions per task: %d", settings.max_actions)

    listener.start()


if __name__ == "__main__":
    main()
