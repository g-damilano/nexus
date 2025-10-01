# wrappers/base_wrapper.py

class BaseWrapper:
    def wrap(self, raw_request):
        raise NotImplementedError()
    def unwrap(self, response):
        raise NotImplementedError()
