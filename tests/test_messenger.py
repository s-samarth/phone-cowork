import pytest
from unittest.mock import patch, MagicMock
from slack_sdk.errors import SlackApiError


def test_send_message_calls_slack_api():
    with patch("slack_handler.messenger.WebClient") as MockClient:
        mock_instance = MockClient.return_value
        from slack_handler.messenger import SlackMessenger
        m = SlackMessenger(bot_token="xoxb-test", channel_id="C123")
        m.send_message("Hello!")
        mock_instance.chat_postMessage.assert_called_once_with(
            channel="C123", text="Hello!"
        )


def test_send_message_api_error_does_not_raise():
    with patch("slack_handler.messenger.WebClient") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.chat_postMessage.side_effect = SlackApiError(
            message="error", response=MagicMock(status_code=500)
        )
        from slack_handler.messenger import SlackMessenger
        m = SlackMessenger(bot_token="xoxb-test", channel_id="C123")
        # Should NOT raise
        m.send_message("Hello!")


def test_send_screenshot_calls_files_upload():
    with patch("slack_handler.messenger.WebClient") as MockClient:
        mock_instance = MockClient.return_value
        from slack_handler.messenger import SlackMessenger
        m = SlackMessenger(bot_token="xoxb-test", channel_id="C123")
        m.send_screenshot(b"png-bytes", "caption")
        mock_instance.files_upload_v2.assert_called_once_with(
            channel="C123",
            file=b"png-bytes",
            filename="screenshot.png",
            title="caption",
            initial_comment="caption",
        )
