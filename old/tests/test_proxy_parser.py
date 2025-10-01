# old/tests/test_proxy_parser.py

import pytest
pytest.importorskip('httptools')
from nexus.proxy.proxy_listener import _HTTPRequestHandler, ProxyListener
import asyncio

def test_handler_parses_basic_request():
    handler = _HTTPRequestHandler()
    parser = __import__('httptools').httptools.HttpRequestParser(handler)
    data = b'GET /path HTTP/1.1\r\nHost: example.local\r\n\r\n'
    parser.feed_data(data)
    assert handler.message_complete
    assert handler.url == '/path'
    assert handler.headers.get('Host') == 'example.local'
