# old/executors/connection_executor.py
class ConnectionExecutor:
    def __init__(self, connection):
        self.connection = connection
    async def connect(self):
        return True
    async def disconnect(self):
        return True
