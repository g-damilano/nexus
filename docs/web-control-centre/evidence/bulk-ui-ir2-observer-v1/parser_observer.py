"""Fixture-only passive delegated parse observer. Never reads a body itself."""
import copy
from contextvars import ContextVar
import json

class ParserObserver:
    def __init__(self, original):
        self.original=original
        self.current=ContextVar("review_parser_entry",default=None)

    @staticmethod
    def record(entry, **values):
        if entry is None:return
        try:
            for key,value in values.items():entry[key]=value
        except Exception as error:
            # Observation failure must never turn handler success into failure.
            # This only catches recorder errors, NEVER original-parser errors.
            try:
                entry["observation_failed"]=True
                entry["observation_error_type"]=type(error).__name__
                entry["body_status"]="NOT_OBTAINED"
            except Exception:
                pass

    def enter(self, entry):
        self.record(entry,body_status="NOT_OBTAINED",parser_calls=0)
        return self.current.set(entry)

    def exit(self, token):
        self.current.reset(token)

    async def parse(self, request, *args, **kwargs):
        entry=self.current.get()
        if entry is not None:
            try:self.record(entry,parser_calls=entry.get("parser_calls",0)+1)
            except Exception:pass
        try:
            # EXACT same request (including clone), arguments and strict flags.
            # No pre-read, cache alteration, duplicate parse or changed return.
            result=await self.original(request,*args,**kwargs)
        except BaseException as error:
            self.record(entry,body_status="NOT_OBTAINED",parser_error_type=type(error).__name__)
            raise
        try:
            captured=copy.deepcopy(result)
        except Exception as error:
            self.record(entry,observation_failed=True,observation_error_type=type(error).__name__,body_status="NOT_OBTAINED")
        else:
            self.record(entry,body=captured,body_status="PARSED")
        return result

    def response(self, entry, response, *, profile_route=False):
        self.record(entry,handler_return_status=response.status,status=response.status)
        if profile_route:
            try:value=json.loads(response.text)
            except Exception as error:
                self.record(entry,response_status="NOT_OBTAINED",observation_failed=True,
                            observation_error_type=type(error).__name__)
            else:self.record(entry,response=value,response_status="PARSED")
