"""Minimal operational logging; never log profile content or provider credentials."""

import logging


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # Keep provider transports out of application logs, including request URLs.
    for name in ("google.genai", "google_genai", "httpx", "httpx2", "httpcore"):
        logging.getLogger(name).setLevel(logging.CRITICAL + 1)
