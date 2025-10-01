# old/wrappers/base_wrapper.py
from abc import ABC, abstractmethod

class BaseWrapper(ABC):
    """
    Base interface for wrappers that convert raw protocol messages into internal
    transaction schemas and vice-versa.
    """
    @abstractmethod
    def wrap(self, raw_request, metadata=None):
        """Return a dict transaction schema from raw_request (bytes or parsed)"""
        raise NotImplementedError

    @abstractmethod
    def unwrap(self, transaction_response):
        """Return raw response bytes (or structure) from internal schema"""
        raise NotImplementedError
