"""ASHA Sahayak — entry point (Hugging Face Spaces: ``app_file: app.py``).

Run locally with ``python app.py``. See ``ui.py`` for the interface and
``model.py`` for inference.
"""
import logging
from pathlib import Path

from compat import patch_gradio_client

patch_gradio_client()  # must run before Gradio generates its API info

from config import GRADIO_SERVER_PORT, GRADIO_SHARE  # noqa: E402
from ui import build_demo  # noqa: E402
from utils import setup_logging  # noqa: E402

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent
SSL_CERT = BASE_DIR / "cert.pem"
SSL_KEY = BASE_DIR / "key.pem"

setup_logging()
demo = build_demo()


def _ssl_launch_kwargs() -> dict:
    """HTTPS kwargs when a self-signed cert/key pair sits next to this file.

    Browsers only allow webcam access on https:// or http://localhost, so the
    pair lets the webcam work from other devices on the LAN.
    """
    if not (SSL_CERT.is_file() and SSL_KEY.is_file()):
        logger.info("HTTP only — webcam requires http://localhost:%d (not a LAN IP)", GRADIO_SERVER_PORT)
        return {}
    logger.info("HTTPS enabled — webcam will work on LAN: https://localhost:%d", GRADIO_SERVER_PORT)
    return {
        "ssl_certfile": str(SSL_CERT),
        "ssl_keyfile": str(SSL_KEY),
        "ssl_verify": False,  # skip chain verification for the self-signed cert
    }


if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=GRADIO_SERVER_PORT,
        share=GRADIO_SHARE,
        show_error=True,
        show_api=False,
        **_ssl_launch_kwargs(),
    )
