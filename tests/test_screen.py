import io
import base64
import pytest
from unittest.mock import patch, MagicMock
from PIL import Image


def _make_png(width=100, height=100) -> bytes:
    """Create a minimal PNG image in memory."""
    img = Image.new("RGB", (width, height), color="red")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_capture_screenshot_returns_bytes():
    """Mock subprocess to simulate successful screencapture."""
    png_data = _make_png()

    with patch("agent.screen.subprocess.run") as mock_run, \
         patch("agent.screen.tempfile.mkstemp") as mock_mkstemp, \
         patch("builtins.open", create=True) as mock_open, \
         patch("agent.screen.os.path.exists", return_value=True), \
         patch("agent.screen.os.remove"), \
         patch("agent.screen.os.close"):

        mock_mkstemp.return_value = (5, "/tmp/test.png")
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        mock_open.return_value.__enter__ = lambda s: io.BytesIO(png_data)
        mock_open.return_value.__exit__ = MagicMock(return_value=False)

        from agent.screen import capture_screenshot
        result = capture_screenshot()
        assert isinstance(result, bytes)
        assert len(result) > 0


def test_capture_screenshot_failure_raises():
    with patch("agent.screen.subprocess.run") as mock_run, \
         patch("agent.screen.tempfile.mkstemp") as mock_mkstemp, \
         patch("agent.screen.os.path.exists", return_value=False), \
         patch("agent.screen.os.close"):

        mock_mkstemp.return_value = (5, "/tmp/test.png")
        mock_run.return_value = MagicMock(returncode=1, stderr="error")

        from agent.screen import capture_screenshot
        with pytest.raises(RuntimeError, match="screencapture failed"):
            capture_screenshot()


def test_capture_screenshot_base64_returns_string():
    png_data = _make_png()

    with patch("agent.screen.capture_screenshot", return_value=png_data):
        from agent.screen import capture_screenshot_base64
        result = capture_screenshot_base64()
        assert isinstance(result, str)
        # Verify it decodes back to the original
        decoded = base64.b64decode(result)
        assert decoded == png_data


def test_resize_screenshot_no_resize_needed():
    from agent.screen import resize_screenshot_for_api
    small_png = _make_png(100, 100)
    result = resize_screenshot_for_api(small_png, 1920, 1080)
    assert result == small_png  # no change


def test_resize_screenshot_downsizes():
    from agent.screen import resize_screenshot_for_api
    large_png = _make_png(3840, 2160)
    result = resize_screenshot_for_api(large_png, 1920, 1080)

    # Verify it's smaller and within bounds
    img = Image.open(io.BytesIO(result))
    assert img.width <= 1920
    assert img.height <= 1080
