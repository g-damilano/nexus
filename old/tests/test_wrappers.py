# old/tests/test_wrappers.py

import pytest
from nexus.wrappers.http_wrapper import HTTPWrapper

def test_http_wrap_unwrap():
    wrapper = HTTPWrapper()
    raw = {'method':'GET','target':'http://example.local/','headers':{'Host':'example.local'},'body':None}
    schema = wrapper.wrap(raw, metadata={'transaction_id':'tx1','options':{}})
    assert schema['protocol'] == 'HTTP'
    response_schema = {'transaction_id':'tx1','status':'success','result':{'status_code':200,'headers':{'Content-Type':'text/plain'},'body':'ok'}, 'error':None}
    raw_resp = wrapper.unwrap(response_schema)
    assert b'HTTP/1.1 200' in raw_resp
    assert b'ok' in raw_resp
