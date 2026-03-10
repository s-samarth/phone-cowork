import pytest
from unittest.mock import patch, MagicMock
from agent.anthropic_client import AnthropicClient, AIResponse


@pytest.fixture
def client():
    with patch("agent.anthropic_client.anthropic.Anthropic"):
        return AnthropicClient(
            api_key="sk-ant-test",
            model="claude-sonnet-4-20250514",
            display_width=1920,
            display_height=1080,
        )


def test_init_creates_client_and_tools(client):
    assert len(client.tools) == 1
    assert client.tools[0]["type"] == "computer_20241022"
    assert client.tools[0]["name"] == "computer"
    assert client.tools[0]["display_width_px"] == 1920
    assert client.tools[0]["display_height_px"] == 1080


def test_reset_conversation_clears_history(client):
    client.conversation_history = [{"role": "user", "content": "test"}]
    client.reset_conversation()
    assert client.conversation_history == []


def _make_mock_response(content_blocks, stop_reason="end_turn"):
    """Build a mock Anthropic response."""
    response = MagicMock()
    response.stop_reason = stop_reason
    response.content = content_blocks
    return response


def _text_block(text):
    block = MagicMock()
    block.type = "text"
    block.text = text
    return block


def _tool_use_block(tool_id="tool-1", name="computer", input_data=None):
    block = MagicMock()
    block.type = "tool_use"
    block.id = tool_id
    block.name = name
    block.input = input_data or {"action": "left_click", "coordinate": [100, 200]}
    return block


def test_send_screenshot_with_instruction_constructs_correct_payload(client):
    mock_response = _make_mock_response([_text_block("I see the desktop.")])
    client.client.messages.create.return_value = mock_response

    result = client.send_screenshot_with_instruction("base64data", "Click the button")

    call_kwargs = client.client.messages.create.call_args
    assert call_kwargs.kwargs["model"] == "claude-sonnet-4-20250514"
    assert call_kwargs.kwargs["tools"] == client.tools
    assert "computer-use" in call_kwargs.kwargs["extra_headers"]["anthropic-beta"]
    assert isinstance(result, AIResponse)


def test_send_screenshot_continuation_appends_tool_result(client):
    # Set up initial conversation
    client.conversation_history = [
        {"role": "user", "content": "initial"},
        {"role": "assistant", "content": "response"},
    ]
    mock_response = _make_mock_response([_text_block("Next step.")])
    client.client.messages.create.return_value = mock_response

    client.send_screenshot_continuation("base64data", "tool-123")

    # Verify tool_result was added before the API call
    messages = client.client.messages.create.call_args.kwargs["messages"]
    tool_result_msg = messages[2]  # third message
    assert tool_result_msg["role"] == "user"
    assert tool_result_msg["content"][0]["type"] == "tool_result"
    assert tool_result_msg["content"][0]["tool_use_id"] == "tool-123"


def test_parse_response_text_only(client):
    response = _make_mock_response([_text_block("Hello world")])
    result = client._parse_response(response)
    assert result.text == "Hello world"
    assert result.tool_use is None


def test_parse_response_tool_use(client):
    action_input = {"action": "left_click", "coordinate": [500, 300]}
    response = _make_mock_response([_tool_use_block(input_data=action_input)])
    result = client._parse_response(response)
    assert result.tool_use is not None
    assert result.tool_use["input"] == action_input


def test_parse_response_end_turn(client):
    response = _make_mock_response([_text_block("Done")], stop_reason="end_turn")
    result = client._parse_response(response)
    assert result.stop_reason == "end_turn"
