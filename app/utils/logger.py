"""Centralised logging configuration using loguru."""

import sys

from loguru import logger

# Remove default loguru handler so we can set our own format
logger.remove()

# Console handler – human-friendly, coloured output
logger.add(
    sys.stderr,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    ),
    level="DEBUG",
    colorize=True,
)

# File handler – JSON-structured logs for production debugging
logger.add(
    "logs/resume_parser.log",
    rotation="10 MB",
    retention="7 days",
    compression="zip",
    level="INFO",
    serialize=True,
)

__all__ = ["logger"]
