import logging
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

logger = logging.getLogger(__name__)


class SlackMessenger:
    """Send messages and images to a Slack channel."""

    def __init__(self, bot_token: str, channel_id: str):
        self.client = WebClient(token=bot_token)
        self.channel_id = channel_id

    def send_message(self, text: str) -> None:
        """
        Send a text message to the channel.
        Catches SlackApiError and logs — does NOT raise.
        """
        try:
            self.client.chat_postMessage(channel=self.channel_id, text=text)
            logger.info("Sent message to Slack: %s", text[:80])
        except SlackApiError as e:
            logger.error("Failed to send Slack message: %s", e)

    def send_screenshot(self, image_bytes: bytes, message: str = "") -> None:
        """
        Upload a screenshot image to the channel with an optional message.
        Catches SlackApiError and logs — does NOT raise.
        """
        try:
            self.client.files_upload_v2(
                channel=self.channel_id,
                file=image_bytes,
                filename="screenshot.png",
                title=message or "Screenshot",
                initial_comment=message,
            )
            logger.info("Sent screenshot to Slack: %s", message[:80] if message else "(no caption)")
        except SlackApiError as e:
            logger.error("Failed to upload screenshot to Slack: %s", e)
