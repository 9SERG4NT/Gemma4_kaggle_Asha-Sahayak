import logging


def setup_logging(level: int = logging.INFO) -> None:
    """Configure root logging. Call once from the application entry point."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
