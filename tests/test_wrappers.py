# tests/test_wrappers.py

from nexus.wrappers.http_wrapper import HTTPWrapper

def test_wrap_unwrap():
    wrapper = HTTPWrapper()
    raw = {'method':'GET','path':'/test','headers':{'A':'B'},'body':b''}
    wrapped = wrapper.wrap(raw)
    status, headers, body = wrapper.unwrap({'status':200,'headers':wrapped['headers'],'body':b'OK'})
    assert status == 200
    assert headers == wrapped['headers']
    assert body == b'OK'
