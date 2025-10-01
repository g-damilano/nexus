# old/wrappers/http_wrapper.py
import json
from .base_wrapper import BaseWrapper

class HTTPWrapper(BaseWrapper):
    """
    Extremely small HTTP wrapper for our prototype:
    - wrap: expects raw text of an HTTP request (only supports simple GET/POST lines)
    - unwrap: expects a schema with result.status_code, headers, body
    """
    def wrap(self, raw_request, metadata=None):
        # raw_request: dict with keys 'method','target','headers','body' or raw text
        if isinstance(raw_request, dict):
            return {
                'transaction_id': metadata.get('transaction_id') if metadata else 'tx-unknown',
                'protocol': 'HTTP',
                'target': raw_request.get('target'),
                'payload': {
                    'method': raw_request.get('method'),
                    'headers': raw_request.get('headers', {}),
                    'body': raw_request.get('body', None)
                },
                'options': metadata.get('options', {}) if metadata else {}
            }
        # naive parsing for text form (not used in tests)
        lines = raw_request.splitlines()
        first = lines[0].split()
        method, path = first[0], first[1]
        headers = {}
        return {'transaction_id':'tx-raw','protocol':'HTTP','target':path,'payload':{'method':method,'headers':headers,'body':None},'options':{}}

    def unwrap(self, transaction_response):
        # Expecting transaction_response = {'status': 'success', 'result': {...}}
        res = transaction_response.get('result', {})
        status_code = res.get('status_code', 200)
        headers = res.get('headers', {})
        body = res.get('body', '')
        # Build a minimal HTTP response bytes
        status_line = f"HTTP/1.1 {status_code} OK\r\n"
        header_lines = ''.join(f"{k}: {v}\r\n" for k,v in headers.items())
        return (status_line + header_lines + "\r\n" + body).encode('utf-8')
