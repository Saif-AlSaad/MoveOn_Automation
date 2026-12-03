"""Structured rotating file and console logger for test execution traceability."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from config.settings import settings

_LOG_FILE_PATH: Path | None = None


def _get_session_log_file() -> Path:
    global _LOG_FILE_PATH
    if _LOG_FILE_PATH is None:
        settings.logs_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        _LOG_FILE_PATH = settings.logs_dir / f"execution_{timestamp}.log"
    return _LOG_FILE_PATH


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger writing to both console and session log file."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    level = getattr(logging, settings.log_level, logging.INFO)
    logger.setLevel(level)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(_get_session_log_file(), encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False
    return logger
