from __future__ import annotations

import json
import logging
import sys
import traceback
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings


class _JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON, suitable for log aggregators."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)
        extra_skip = {
            "name", "msg", "args", "levelname", "levelno", "pathname",
            "filename", "module", "exc_info", "exc_text", "stack_info",
            "lineno", "funcName", "created", "msecs", "relativeCreated",
            "thread", "threadName", "processName", "process", "taskName",
            "message",
        }
        for key, val in record.__dict__.items():
            if key not in extra_skip:
                payload[key] = val
        return json.dumps(payload, default=str)


class _ConsoleFormatter(logging.Formatter):
    """Human-readable formatter for console output."""

    _LEVEL_COLORS = {
        "DEBUG":    "\033[36m",   # cyan
        "INFO":     "\033[32m",   # green
        "WARNING":  "\033[33m",   # yellow
        "ERROR":    "\033[31m",   # red
        "CRITICAL": "\033[35m",   # magenta
        "TRACE":    "\033[37m",   # white
    }
    _RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        ts = datetime.fromtimestamp(record.created, tz=timezone.utc).strftime("%H:%M:%S.%f")[:-3]
        color = self._LEVEL_COLORS.get(record.levelname, "")
        level = f"{color}{record.levelname:<8}{self._RESET}"
        line = f"{ts} {level} [{record.name}] {record.getMessage()}"
        if record.exc_info:
            line += "\n" + "".join(traceback.format_exception(*record.exc_info)).rstrip()
        return line


TRACE = 5
logging.addLevelName(TRACE, "TRACE")


def _add_trace_method() -> None:
    def trace(self: logging.Logger, message: str, *args: Any, **kwargs: Any) -> None:
        if self.isEnabledFor(TRACE):
            self._log(TRACE, message, args, **kwargs)

    logging.Logger.trace = trace  # type: ignore[attr-defined]


def configure_logging() -> None:
    """
    Wire up root logger from Settings. Call once at application startup,
    before any logger is used. Safe to call multiple times (idempotent via
    force=True on basicConfig).
    """
    _add_trace_method()

    level_name = settings.log_level.upper()
    numeric_level = logging.getLevelName(level_name)
    if not isinstance(numeric_level, int):
        numeric_level = logging.INFO

    handlers: list[logging.Handler] = []

    if settings.log_json:
        json_handler = logging.StreamHandler(sys.stdout)
        json_handler.setFormatter(_JsonFormatter())
        handlers.append(json_handler)

    if settings.log_console:
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setFormatter(_ConsoleFormatter())
        handlers.append(console_handler)

    if not handlers:
        handlers.append(logging.StreamHandler(sys.stdout))

    logging.basicConfig(
        level=numeric_level,
        handlers=handlers,
        force=True,
    )

    # Quiet noisy third-party loggers unless we're in DEBUG/TRACE
    if numeric_level > logging.DEBUG:
        for noisy in ("sqlalchemy.engine", "alembic", "httpx", "httpcore", "asyncio"):
            logging.getLogger(noisy).setLevel(logging.WARNING)
