import anthropic
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# System prompt instructs the AI to stay within the Claude Desktop sandbox
SYSTEM_PROMPT = """You are a computer operator. You control a Mac desktop via mouse and keyboard.

CRITICAL RULES:
1. You may ONLY interact with the "Claude" desktop application.
2. You may NOT open, switch to, or interact with any other application.
3. If the task requires interacting with any app other than Claude Desktop, respond with text saying "SANDBOX_VIOLATION: This task requires [app name] which is outside my allowed boundary."
4. Describe what you see and what action you're taking at each step.
5. When the task is complete, respond with text containing "TASK_COMPLETE"."""


@dataclass
class AIResponse:
    """Parsed response from the Anthropic API."""

    # The action to execute (None if text-only response)
    tool_use: dict | None = None
    # Text response from the AI
    text: str | None = None
    # Stop reason from the API
    stop_reason: str | None = None


class AnthropicClient:
    """
    Client for the Anthropic API with computer_use tool support.
    """

    def __init__(
        self,
        api_key: str,
        model: str,
        display_width: int,
        display_height: int,
    ):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.tools = [
            {
                "type": "computer_20241022",
                "name": "computer",
                "display_width_px": display_width,
                "display_height_px": display_height,
            }
        ]
        self.conversation_history: list[dict] = []

    def reset_conversation(self) -> None:
        """Clear the conversation history for a new task."""
        self.conversation_history = []

    def send_screenshot_with_instruction(
        self,
        screenshot_base64: str,
        instruction: str,
    ) -> AIResponse:
        """
        Send a screenshot and instruction to the AI. Used for the FIRST
        message in a task. Resets conversation history.
        """
        self.reset_conversation()

        # Build the user message with image + text
        user_message = {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": screenshot_base64,
                    },
                },
                {
                    "type": "text",
                    "text": instruction,
                },
            ],
        }
        self.conversation_history.append(user_message)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            tools=self.tools,
            system=SYSTEM_PROMPT,
            messages=self.conversation_history,
            extra_headers={"anthropic-beta": "computer-use-2024-10-22"},
        )

        parsed = self._parse_response(response)

        # Append the assistant response to conversation history
        self.conversation_history.append(
            {"role": "assistant", "content": response.content}
        )

        return parsed

    def send_screenshot_continuation(
        self,
        screenshot_base64: str,
        tool_use_id: str,
    ) -> AIResponse:
        """
        Send a follow-up screenshot after executing an action.
        Continues the existing conversation with a tool_result message.
        """
        # Add the tool_result with the new screenshot
        tool_result_message = {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": screenshot_base64,
                            },
                        }
                    ],
                }
            ],
        }
        self.conversation_history.append(tool_result_message)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            tools=self.tools,
            system=SYSTEM_PROMPT,
            messages=self.conversation_history,
            extra_headers={"anthropic-beta": "computer-use-2024-10-22"},
        )

        parsed = self._parse_response(response)

        # Append the assistant response to conversation history
        self.conversation_history.append(
            {"role": "assistant", "content": response.content}
        )

        return parsed

    def _parse_response(self, response) -> AIResponse:
        """
        Parse the raw Anthropic API response into an AIResponse.
        """
        result = AIResponse(stop_reason=response.stop_reason)

        text_parts = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                result.tool_use = {
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                }

        if text_parts:
            result.text = "\n".join(text_parts)

        return result
