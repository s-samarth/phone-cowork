import logging
import time
import base64
from agent.anthropic_client import AnthropicClient, AIResponse
from agent.screen import capture_screenshot, resize_screenshot_for_api
from agent.actions import execute_action
from agent.security import SandboxViolationError
from slack_handler.messenger import SlackMessenger

logger = logging.getLogger(__name__)


class TaskOrchestrator:
    """
    Orchestrates a single task from Slack command to completion.

    Lifecycle:
    1. Receive text command from Slack.
    2. Send acknowledgment.
    3. Capture screenshot → send to AI → execute action → repeat.
    4. Post milestone screenshots at verification and completion.
    """

    def __init__(
        self,
        anthropic_client: AnthropicClient,
        slack_messenger: SlackMessenger,
        max_actions: int = 50,
    ):
        self.ai = anthropic_client
        self.slack = slack_messenger
        self.max_actions = max_actions
        self._busy = False

    @property
    def is_busy(self) -> bool:
        return self._busy

    def execute_task(self, user_id: str, command: str) -> None:
        """
        Execute a full task from a Slack command. Only one task at a time.
        """
        if self._busy:
            self.slack.send_message(
                "I'm currently busy with another task. Please wait."
            )
            return

        self._busy = True

        try:
            # Step 1: Acknowledge
            self.slack.send_message(f"Received. Starting task...")
            logger.info("Task started for user %s: %s", user_id, command[:100])

            # Step 2: Initial screenshot
            screenshot_bytes = capture_screenshot()
            resized = resize_screenshot_for_api(screenshot_bytes, 1920, 1080)
            screenshot_b64 = base64.b64encode(resized).decode("utf-8")

            # Step 3: Send to AI
            response = self.ai.send_screenshot_with_instruction(
                screenshot_b64, command
            )

            # Step 4: Action loop
            action_count = 0
            milestone_1_sent = False

            while action_count < self.max_actions:
                # --- Check for text signals ---
                if response.text:
                    if "TASK_COMPLETE" in response.text:
                        screenshot_bytes = capture_screenshot()
                        self.slack.send_screenshot(
                            screenshot_bytes, "Task complete."
                        )
                        logger.info("Task completed successfully.")
                        break

                    if "SANDBOX_VIOLATION" in response.text:
                        self.slack.send_message(
                            f"⚠️ Task aborted: {response.text}"
                        )
                        logger.warning("Task aborted — sandbox violation from AI.")
                        break

                # --- Check for tool_use ---
                if response.tool_use:
                    tool_use_id = response.tool_use["id"]
                    action_input = response.tool_use["input"]

                    # Execute the action
                    try:
                        execute_action(action_input)
                    except SandboxViolationError as e:
                        self.slack.send_message(
                            f"⚠️ Sandbox violation: {e}"
                        )
                        logger.warning("Task aborted — sandbox violation: %s", e)
                        break

                    action_count += 1

                    # Milestone 1: verification screenshot after first action
                    if not milestone_1_sent and action_count == 1:
                        time.sleep(1)  # let UI settle
                        ms1_screenshot = capture_screenshot()
                        self.slack.send_screenshot(
                            ms1_screenshot,
                            "Cowork UI interaction started. Working on your task...",
                        )
                        milestone_1_sent = True

                    # Wait for UI to update
                    time.sleep(0.5)

                    # Capture new screenshot and continue
                    screenshot_bytes = capture_screenshot()
                    resized = resize_screenshot_for_api(
                        screenshot_bytes, 1920, 1080
                    )
                    screenshot_b64 = base64.b64encode(resized).decode("utf-8")
                    response = self.ai.send_screenshot_continuation(
                        screenshot_b64, tool_use_id
                    )

                elif response.stop_reason == "end_turn":
                    # AI finished without explicit TASK_COMPLETE
                    screenshot_bytes = capture_screenshot()
                    self.slack.send_screenshot(
                        screenshot_bytes,
                        "Task complete (AI finished reasoning).",
                    )
                    logger.info("Task completed (end_turn).")
                    break

                else:
                    # Unexpected response
                    logger.warning("Unexpected AI response: %s", response)
                    self.slack.send_message(
                        "⚠️ Unexpected AI response. Task ended."
                    )
                    break
            else:
                # Loop exhausted — max actions reached
                self.slack.send_message(
                    f"⚠️ Task aborted: exceeded maximum of "
                    f"{self.max_actions} actions."
                )
                logger.warning("Task aborted — max actions (%d) exceeded.", self.max_actions)

        except Exception as e:
            logger.exception("Task failed with unhandled exception: %s", e)
            self.slack.send_message(f"❌ Task failed: {e}")

        finally:
            self._busy = False
