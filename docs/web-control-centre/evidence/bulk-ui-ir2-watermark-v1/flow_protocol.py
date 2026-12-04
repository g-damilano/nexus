"""Socket-free transport-flow stub for predecoded StreamReader fixtures only."""
class FlowProtocol:
    connected=True
    def __init__(self):
        self._reading_paused=False
        self.pause_calls=0
        self.resume_calls=0
    def pause_reading(self):
        self.pause_calls+=1
        self._reading_paused=True
    def resume_reading(self, *, resume_parser=True):
        self.resume_calls+=1
        self._reading_paused=False
