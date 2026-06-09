"""验证 trace_id 提取和上游错误提取逻辑"""
import pytest
from ai_test.report.collector import ReportCollector
from ai_test.http.models import HttpResponse


class TestTraceIdExtraction:
    def setup_method(self):
        self.collector = ReportCollector()

    def test_extract_from_x_request_id(self):
        resp = HttpResponse(
            status_code=200,
            headers={"x-request-id": "abc-123-xyz"}
        )
        assert self.collector._extract_trace_id(resp) == "abc-123-xyz"

    def test_extract_from_x_trace_id(self):
        resp = HttpResponse(
            status_code=200,
            headers={"x-trace-id": "trace-456"}
        )
        assert self.collector._extract_trace_id(resp) == "trace-456"

    def test_extract_from_x_b3_traceid(self):
        resp = HttpResponse(
            status_code=200,
            headers={"x-b3-traceid": "b3-trace-789"}
        )
        assert self.collector._extract_trace_id(resp) == "b3-trace-789"

    def test_extract_from_response_body(self):
        resp = HttpResponse(
            status_code=500,
            headers={},
            body={"trace_id": "body-trace-001", "error": "timeout"}
        )
        assert self.collector._extract_trace_id(resp) == "body-trace-001"

    def test_no_trace_id(self):
        resp = HttpResponse(
            status_code=200,
            headers={"content-type": "application/json"}
        )
        assert self.collector._extract_trace_id(resp) == ""

    def test_case_insensitive_header(self):
        resp = HttpResponse(
            status_code=200,
            headers={"X-Request-ID": "Case-Sensitive-123"}
        )
        assert self.collector._extract_trace_id(resp) == "Case-Sensitive-123"


class TestUpstreamErrorExtraction:
    def setup_method(self):
        self.collector = ReportCollector()

    def test_extract_error_string(self):
        resp = HttpResponse(
            status_code=502,
            body={"error": "upstream timeout"}
        )
        assert "upstream timeout" in self.collector._extract_upstream_error(resp)

    def test_extract_error_dict(self):
        resp = HttpResponse(
            status_code=502,
            body={
                "error": {
                    "service": "order-service",
                    "message": "connection refused",
                    "code": "UPSTREAM_UNAVAILABLE"
                }
            }
        )
        result = self.collector._extract_upstream_error(resp)
        assert "order-service" in result
        assert "connection refused" in result

    def test_no_error_field(self):
        resp = HttpResponse(
            status_code=200,
            body={"data": "ok"}
        )
        assert self.collector._extract_upstream_error(resp) == ""

    def test_non_dict_body(self):
        resp = HttpResponse(
            status_code=200,
            body=["item1", "item2"]
        )
        assert self.collector._extract_upstream_error(resp) == ""