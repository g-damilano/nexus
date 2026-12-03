"""Pure harness controls; these tests do not launch a browser or contact a server."""
import importlib.util
import asyncio
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "management_browser_smoke", Path(__file__).parents[1] / "scripts/management_browser_smoke.py")
smoke = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(smoke)


@pytest.mark.parametrize("url", ["https://example.com", "http://localhost:8080",
    "http://127.0.0.1:8080/path", "http://user:secret@127.0.0.1:8080",
    "http://127.0.0.1:8080/?secret=yes", "file:///x", "http://127.0.0.1"])
def test_only_explicit_loopback_origin(url):
    with pytest.raises(ValueError):
        smoke.origin(url)


def test_origin_and_request_isolation():
    base = smoke.origin("http://127.0.0.1:8080/")
    assert base == "http://127.0.0.1:8080"
    assert smoke.allowed_request(base + "/style.css", base)
    for url in ["http://127.0.0.1:9090/", "https://example.com/", "file:///x", "data:text/plain,x"]:
        assert not smoke.allowed_request(url, base)


def test_dimensions_and_no_css_zoom_substitution():
    assert smoke.VIEWPORTS == ((360, 800), (768, 1024), (1440, 900))
    assert "style.zoom" not in smoke.LAYOUT
    assert "getBoundingClientRect" in smoke.LAYOUT
    assert set(smoke.PANELS) == set(smoke.STATES)
    assert smoke.PANELS["editor"] == "editor"
    assert "associated-label" in smoke.LAYOUT


def test_cdp_blocks_foreign_request_and_omits_error_details():
    class Socket:
        def __init__(self):
            self.sent = []
            self.messages = iter([
                {"method": "Fetch.requestPaused", "params": {"requestId": "test",
                 "request": {"url": "https://external.invalid/"}}},
                {"id": 1, "result": {"ok": True}},
                {"id": 2, "error": {"message": "private-value"}},
            ])

        async def send_json(self, value):
            self.sent.append(value)

        async def receive_json(self):
            return next(self.messages)

    async def check():
        socket = Socket()
        client = smoke.CDP(socket, "http://127.0.0.1:8080")
        assert await client.call("Test.command") == {"ok": True}
        assert client.blocked == 1
        assert socket.sent[1]["method"] == "Fetch.failRequest"
        with pytest.raises(RuntimeError, match="^CDP command failed: Test.command$"):
            await client.call("Test.command")
    asyncio.run(check())
