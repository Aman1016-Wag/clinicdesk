import json
import logging
import re
from contextvars import ContextVar
from uuid import uuid4

request_id_var = ContextVar("request_id", default="-")


class RequestIDLogFilter(logging.Filter):
    """Add the current request ID to every log record."""

    def filter(self, record):
        record.request_id = request_id_var.get()
        return True


class JSONLogFormatter(logging.Formatter):
    """Format log records as one JSON object per line."""

    def format(self, record):
        log_data = {
            "time": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", "-"),
            "message": record.getMessage(),
        }
        return json.dumps(log_data)


class RequestIDMiddleware:
    """Attach a validated request ID to each request and response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming_id = request.headers.get("X-Request-ID", "")

        if re.fullmatch(r"[A-Za-z0-9-]{8,64}", incoming_id):
            request_id = incoming_id
        else:
            request_id = uuid4().hex

        token = request_id_var.set(request_id)

        try:
            response = self.get_response(request)
            response["X-Request-ID"] = request_id
            return response
        finally:
            request_id_var.reset(token)
