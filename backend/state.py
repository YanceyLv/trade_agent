from threading import Lock


class LatestSignalsStore:
    def __init__(self):
        self._lock = Lock()
        self._latest = None

    def get(self):
        with self._lock:
            return self._latest

    def set(self, payload):
        with self._lock:
            self._latest = payload


latest_signals_store = LatestSignalsStore()
