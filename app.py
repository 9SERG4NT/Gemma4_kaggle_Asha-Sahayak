"""ASHA Sahayak — entry point (Hugging Face Spaces: ``app_file: app.py``).

Run locally with ``python app.py``. The interface lives in ``asha_sahayak.ui``
and model access in ``asha_sahayak.inference``.
"""
import logging

from asha_sahayak.compat import patch_gradio_client

patch_gradio_client()  # must run before Gradio generates its API info

from asha_sahayak.config import GRADIO_SERVER_PORT, GRADIO_SHARE, PROJECT_ROOT  # noqa: E402
from asha_sahayak.logging_setup import setup_logging  # noqa: E402
from asha_sahayak.ui import build_demo  # noqa: E402

logger = logging.getLogger(__name__)

SSL_CERT = PROJECT_ROOT / "cert.pem"
SSL_KEY = PROJECT_ROOT / "key.pem"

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
