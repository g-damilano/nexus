# executors/transaction_executor.py
import asyncio
from urllib.parse import urlparse
from ..log_compat import log

class TransactionExecutor:
    def __init__(self, connection):
        # connection is a dict with 'id' and 'region'
        self.connection = connection

    async def execute(self, transaction_schema):
        # For the prototype, perform a naive HTTP request to the target using asyncio open_connection.
        payload = transaction_schema.get('payload', {})
        target = transaction_schema.get('target')
        log.debug(f'Executor connecting to target={target} via connection={self.connection}')\n        parsed = urlparse(target)
        host = parsed.hostname or parsed.path
        port = parsed.port or (80 if parsed.scheme in ('http','') else 443)
        path = parsed.path or '/'
        try:
            reader, writer = await asyncio.open_connection(host, port)
            req = f"{payload.get('method','GET')} {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n"
            writer.write(req.encode())
            await writer.drain()
            data = await reader.read(65536)
            writer.close()
            await writer.wait_closed()
            text = data.decode('utf-8', errors='ignore')
            # naive split into headers/body
            parts = text.split('\r\n\r\n',1)
            headers = parts[0] if parts else ''
            body = parts[1] if len(parts)>1 else ''
            return {'status_code':200, 'headers': {'X-Executed-By': self.connection['id']}, 'body': body}
        except Exception as e:
            log.exception("Executor failed")
            return {'status_code':502, 'headers':{}, 'body': str(e)}
