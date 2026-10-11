"""Minimal operational logging; never log profile content or provider credentials."""

import logging


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
