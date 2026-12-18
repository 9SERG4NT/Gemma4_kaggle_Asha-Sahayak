"""Image preparation shared by every inference backend."""
import base64
import io
import logging

from PIL import Image

from asha_sahayak.config import IMAGE_JPEG_QUALITY, MAX_IMAGE_DIMENSION

logger = logging.getLogger(__name__)


def resize_image(image: Image.Image) -> Image.Image:
    """
    Resize image so neither dimension exceeds MAX_IMAGE_DIMENSION.
    Preserves aspect ratio. Returns the original if already within limits.
    No PII or image data is logged.
    """
    w, h = image.size
    if w <= MAX_IMAGE_DIMENSION and h <= MAX_IMAGE_DIMENSION:
        return image

    scale = MAX_IMAGE_DIMENSION / max(w, h)
    new_w, new_h = int(w * scale), int(h * scale)
    logger.info("Resizing image from %dx%d to %dx%d", w, h, new_w, new_h)
    return image.resize((new_w, new_h), Image.LANCZOS)


def image_to_base64(image: Image.Image) -> str:
    """Encode as base64 JPEG. Converts to RGB first so RGBA/palette PNGs don't crash."""
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="JPEG", quality=IMAGE_JPEG_QUALITY)
    return base64.b64encode(buf.getvalue()).decode("utf-8")
