"""Image preparation shared by all backends."""
import base64
import io

from PIL import Image

from asha_sahayak import imaging


def test_image_with_alpha_channel_is_encodable():
    """RGBA/palette uploads (e.g. PNG) must not crash the JPEG encoder."""
    assert imaging.image_to_base64(Image.new("RGBA", (8, 8), (255, 0, 0, 128)))
    assert imaging.image_to_base64(Image.new("P", (8, 8)))


def test_encoded_image_round_trips_as_jpeg():
    decoded = Image.open(io.BytesIO(base64.b64decode(imaging.image_to_base64(Image.new("RGB", (8, 8))))))
    assert decoded.format == "JPEG"


def test_resize_leaves_small_images_untouched():
    small = Image.new("RGB", (100, 50))
    assert imaging.resize_image(small) is small


def test_resize_caps_longest_side_and_keeps_aspect_ratio():
    big = Image.new("RGB", (imaging.MAX_IMAGE_DIMENSION * 2, imaging.MAX_IMAGE_DIMENSION))
    out = imaging.resize_image(big)
    assert out.size == (imaging.MAX_IMAGE_DIMENSION, imaging.MAX_IMAGE_DIMENSION // 2)
