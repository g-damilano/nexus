# tests/test_wrappers.py

from nexus.wrappers.http_wrapper import HTTPWrapper
from nexus.wrappers.https_wrapper import HTTPSWrapper


def test_wrap_injects_metadata_and_unwrap_bytes():
    wrapper = HTTPWrapper()
    raw = {
        "method": "GET",
        "path": "/test",
        "headers": {"A": "B"},
        "body": b"",
    }

    wrapped = wrapper.wrap(raw, port=8081)

    assert wrapped["request"]["method"] == "GET"
    assert wrapped["proxy_port_route"] == 8081
    assert wrapped["wrap_metadata"]["idempotency"] is True
    assert wrapped["wrap_metadata"]["max_retries"] == 3

    response_bytes = wrapper.unwrap({
        "status": 200,
        "headers": {"Content-Type": "text/plain"},
        "body": b"OK",
    })

    assert response_bytes.startswith(b"HTTP/1.1 200 OK")
    assert response_bytes.endswith(b"OK")


def test_unwrap_uses_status_code_and_handles_non_numeric_status():
    wrapper = HTTPWrapper()
    response_bytes = wrapper.unwrap(
        {
            "status": "success",
            "status_code": 201,
            "headers": {},
            "body": b"",
        }
    )

    assert response_bytes.startswith(b"HTTP/1.1 201 Created")


def test_https_wrapper_sets_protocol_and_metadata_defaults():
    wrapper = HTTPSWrapper()
    raw = {
        "method": "POST",
        "path": "/secure",
        "headers": {"Host": "example.com"},
        "body": b"payload",
        "protocol": "https",
    }

    wrapped = wrapper.wrap(raw, port=8443)

    assert wrapped["protocol"] == "https"
    assert wrapped["wrap_metadata"]["follow_redirect"] is True
    assert wrapped["request"]["method"] == "POST"
