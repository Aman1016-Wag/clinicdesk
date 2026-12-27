import logging
import re

import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from config.middleware import (
    RequestIDLogFilter,
    RequestIDMiddleware,
    request_id_var,
)


def test_valid_request_id_is_preserved():
    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID="valid-id-123",
    )

    middleware = RequestIDMiddleware(lambda request: HttpResponse("OK"))
    response = middleware(request)

    assert response["X-Request-ID"] == "valid-id-123"
    assert request_id_var.get() == "-"


def test_invalid_request_id_is_replaced():
    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID="invalid id!",
    )

    middleware = RequestIDMiddleware(lambda request: HttpResponse("OK"))
    response = middleware(request)

    generated_id = response["X-Request-ID"]

    assert re.fullmatch(r"[A-Za-z0-9-]{8,64}", generated_id)
    assert generated_id != "invalid id!"


def test_too_long_request_id_is_replaced():
    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID="a" * 65,
    )

    middleware = RequestIDMiddleware(lambda request: HttpResponse("OK"))
    response = middleware(request)

    assert response["X-Request-ID"] != "a" * 65
    assert re.fullmatch(r"[A-Za-z0-9-]{8,64}", response["X-Request-ID"])


def test_response_includes_request_id_when_header_is_missing():
    request = RequestFactory().get("/")

    middleware = RequestIDMiddleware(lambda request: HttpResponse("OK"))
    response = middleware(request)

    assert "X-Request-ID" in response
    assert re.fullmatch(r"[A-Za-z0-9-]{8,64}", response["X-Request-ID"])


def test_request_id_is_added_to_log_record(caplog):
    request_id = "logging-test-123"
    logger = logging.getLogger("tests.request_id")

    caplog.set_level(logging.INFO)
    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID=request_id,
    )

    def view(request):
        logger.info("Request ID logging test")
        return HttpResponse("OK")

    middleware = RequestIDMiddleware(view)
    caplog.handler.addFilter(RequestIDLogFilter())

    try:
        middleware(request)
    finally:
        caplog.handler.removeFilter(
            next(
                filter_
                for filter_ in caplog.handler.filters
                if isinstance(filter_, RequestIDLogFilter)
            )
        )

    matching_records = [
        record for record in caplog.records if record.getMessage() == "Request ID logging test"
    ]

    assert matching_records
    assert matching_records[0].request_id == request_id


def test_request_id_context_resets_after_exception():
    request = RequestFactory().get(
        "/",
        HTTP_X_REQUEST_ID="exception-test-123",
    )

    def failing_view(request):
        raise RuntimeError("Test exception")

    middleware = RequestIDMiddleware(failing_view)

    with pytest.raises(RuntimeError, match="Test exception"):
        middleware(request)

    assert request_id_var.get() == "-"
