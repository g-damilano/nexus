# tests/test_wrappers.py

from nexus.wrappers.http_wrapper import HTTPWrapper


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
