# wrappers/http_wrapper.py

from .base_wrapper import BaseWrapper

class HTTPWrapper(BaseWrapper):
    def wrap(self, raw_request):
        # simple example: wrap dict with method, path, headers
        return {
            'method': raw_request.get('method', 'GET'),
            'path': raw_request.get('path', '/'),
            'headers': raw_request.get('headers', {}),
            'body': raw_request.get('body', b'')
        }

    def unwrap(self, response):
        # simple: expect dict with status, headers, body
        return response.get('status', 200), response.get('headers', {}), response.get('body', b'')
