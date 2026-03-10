import logging
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

logger = logging.getLogger(__name__)


class SlackListener:
    """
    Listens for Slack messages in Socket Mode and dispatches
    valid commands to a callback function.
    """

    def __init__(
        self,
        bot_token: str,
        app_token: str,
        allowed_channel_id: str,
        allowed_user_ids: list[str],
        on_command: callable,
    ):
        self.allowed_channel_id = allowed_channel_id
        self.allowed_user_ids = allowed_user_ids
        self.on_command = on_command

        self.app = App(token=bot_token)
        self.socket_handler = SocketModeHandler(self.app, app_token)

        # Register the message event handler
        @self.app.event("message")
        def handle_message(event, say):
            # Ignore subtypes (edits, joins, bot messages, etc.)
            if event.get("subtype"):
                return

            channel = event.get("channel")
            user = event.get("user")
            text = event.get("text", "").strip()

            # Only process messages from the correct channel
            if channel != self.allowed_channel_id:
                return

            # Only process messages from authorized users
            if user not in self.allowed_user_ids:
                logger.warning(
                    "Ignored message from unauthorized user %s in channel %s",
                    user,
                    channel,
                )
                return

            # Ignore empty messages
            if not text:
                return

            logger.info(
                "Received command from %s in %s: %s", user, channel, text[:100]
            )
            self.on_command(user, text)

    def start(self) -> None:
        """
        Start the Socket Mode listener. This blocks the current thread.
        """
        logger.info(
            "Slack listener started. Listening on channel %s",
            self.allowed_channel_id,
        )
        self.socket_handler.start()
