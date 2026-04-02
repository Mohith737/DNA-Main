from __future__ import annotations

import json
import sys
import threading
import traceback
from collections.abc import Mapping
from datetime import UTC, date, datetime
from typing import Any, TextIO

from loguru import logger

from app.core.config import get_settings


def _coerce_json(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Mapping):
        return {str(k): _coerce_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_coerce_json(v) for v in value]
    return str(value)


def _format_time(record_time: datetime) -> str:
    if getattr(record_time, "tzinfo", None) is None:
        timestamp = record_time.replace(tzinfo=UTC)
    else:
        timestamp = record_time.astimezone(UTC)
    return timestamp.isoformat().replace("+00:00", "Z")


def _serialize_record(record: dict[str, Any]) -> str:
    payload: dict[str, Any] = {
        "severity": record["level"].name,
        "message": record["message"],
        "time": _format_time(record["time"]),
        "logger": record["name"],
        "module": record["module"],
        "function": record["function"],
        "line": record["line"],
        "process": {"id": record["process"].id, "name": record["process"].name},
        "thread": {"id": record["thread"].id, "name": record["thread"].name},
        "logging.googleapis.com/sourceLocation": {
            "file": record["file"].path,
            "line": record["line"],
            "function": record["function"],
        },
    }

    extra = dict(record["extra"]) if record.get("extra") else {}

    http_request = extra.pop("httpRequest", None)
    if http_request is not None:
        payload["httpRequest"] = _coerce_json(http_request)

    for key in list(extra.keys()):
        if key.startswith("logging.googleapis.com/"):
            payload[key] = _coerce_json(extra.pop(key))

    if extra:
        payload["extra"] = _coerce_json(extra)

    exception = record.get("exception")
    if exception is not None:
        stacktrace = "".join(
            traceback.format_exception(exception.type, exception.value, exception.traceback)
        )
        payload["exception"] = {
            "type": exception.type.__name__ if exception.type else None,
            "message": str(exception.value) if exception.value else None,
            "stacktrace": stacktrace,
        }
        payload["message"] = f"{payload['message']}\n{stacktrace}"

    return json.dumps(payload, ensure_ascii=True)


def _json_sink_stdout(message: Any) -> None:
    record = getattr(message, "record", None)
    if record is None:
        return
    sys.stdout.write(_serialize_record(record))
    sys.stdout.write("\n")
    sys.stdout.flush()


class DailyTruncatingJsonFileSink:
    def __init__(self, path: str) -> None:
        self._path = path
        self._current_date: date | None = None
        self._file: TextIO | None = None
        self._lock = threading.Lock()

    def __call__(self, message: Any) -> None:
        record = getattr(message, "record", None)
        if record is None:
            return
        text = _serialize_record(record)

        today = datetime.now().date()
        with self._lock:
            if self._current_date != today or self._file is None:
                if self._file is not None:
                    self._file.close()
                self._file = open(self._path, "w", encoding="utf-8")
                self._current_date = today
            self._file.write(text)
            self._file.write("\n")
            self._file.flush()

    def stop(self) -> None:
        with self._lock:
            if self._file is not None:
                self._file.close()
                self._file = None


def setup_logging() -> None:
    settings = get_settings()
    logger.remove()
    logger.add(
        sink=_json_sink_stdout,
        format="{message}",
    )
    if settings.env == "development":
        logger.add(
            sink=DailyTruncatingJsonFileSink("server.log"),
            format="{message}",
        )
