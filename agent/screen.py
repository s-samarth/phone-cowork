import subprocess  # nosec B404
import tempfile
import os
import base64
import logging
from PIL import Image
import io

logger = logging.getLogger(__name__)


def capture_screenshot() -> bytes:
    """
    Capture a full-screen screenshot using macOS native screencapture.

    Returns:
        PNG image as bytes.

    Raises:
        RuntimeError: If screencapture fails.
    """
    fd, temp_path = tempfile.mkstemp(suffix=".png")
    os.close(fd)

    try:
        result = subprocess.run(
            ["screencapture", "-x", "-C", temp_path],  # nosec B603 B607
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"screencapture failed (exit {result.returncode}): {result.stderr}"
            )

        with open(temp_path, "rb") as f:
            png_bytes = f.read()

        if not png_bytes:
            raise RuntimeError("screencapture produced an empty file")

        return png_bytes
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def capture_screenshot_base64() -> str:
    """
    Capture a screenshot and return it as a base64-encoded string.
    """
    png_bytes = capture_screenshot()
    return base64.b64encode(png_bytes).decode("utf-8")


def resize_screenshot_for_api(
    png_bytes: bytes, max_width: int, max_height: int
) -> bytes:
    """
    Resize a screenshot if it exceeds the max dimensions, maintaining
    aspect ratio. Returns original bytes if already within bounds.
    """
    img = Image.open(io.BytesIO(png_bytes))
    width, height = img.size

    if width <= max_width and height <= max_height:
        return png_bytes

    scale = min(max_width / width, max_height / height)
    new_width = int(width * scale)
    new_height = int(height * scale)

    resized = img.resize((new_width, new_height), Image.LANCZOS)

    buffer = io.BytesIO()
    resized.save(buffer, format="PNG")
    return buffer.getvalue()
