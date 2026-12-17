"""Structured logging via structlog with a lightweight stdlib fallback."""

from __future__ import annotations

import logging
import sys
from typing import Any

try:
    import structlog
except ImportError:
    structlog = None


class _StdlibLogger(logging.LoggerAdapter):
    """Accept structlog-style event fields using standard library logging."""

    def __init__(
        self,
        logger: logging.Logger,
        context: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(logger, context or {})

    def bind(self, **kwargs: Any) -> _StdlibLogger:
        """Return a new logger with additional context fields."""
        return _StdlibLogger(self.logger, {**(self.extra or {}), **kwargs})

    def unbind(self, *keys: str) -> _StdlibLogger:
        """Return a new logger without the specified context fields."""
        context = dict(self.extra or {})
        for key in keys:
            context.pop(key, None)
        return _StdlibLogger(self.logger, context)

    def new(self, **kwargs: Any) -> _StdlibLogger:
        """Return a new logger with replacement context fields."""
        return _StdlibLogger(self.logger, kwargs)

    def process(
        self,
        msg: Any,
        kwargs: dict[str, Any],
    ) -> tuple[Any, dict[str, Any]]:
        """Render structured fields while preserving standard logging options."""
        fields = dict(self.extra or {})
        options = {}
        for key, value in kwargs.items():
            if key in {"exc_info", "stack_info", "stacklevel", "extra"}:
                options[key] = value
            else:
                fields[key] = value

        if fields:
            rendered = " ".join(f"{key}={value!r}" for key, value in fields.items())
            msg = f"{msg} {rendered}"

        return msg, options


def configure_logging() -> None:
    """Configure structured or standard library logging to stdout."""
    from app.core.config import settings

    if structlog is not None:
        timestamper = structlog.processors.TimeStamper(fmt="iso", utc=True)

        shared_processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            timestamper,
            structlog.processors.StackInfoRenderer(),
        ]

        structlog.configure(
            processors=[
                *shared_processors,
                structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

        formatter = structlog.stdlib.ProcessorFormatter(
            processor=structlog.processors.JSONRenderer()
            if settings.env != "development"
            else structlog.dev.ConsoleRenderer(colors=True),
            foreign_pre_chain=shared_processors,
        )
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(settings.log_level.upper())

    for noisy in ("uvicorn.access", "sqlalchemy.engine.Engine"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str | None = None) -> Any:
    """Return a structlog bound logger or a compatible stdlib adapter."""
    if structlog is not None:
        return structlog.get_logger(name)
    return _StdlibLogger(logging.getLogger(name))
