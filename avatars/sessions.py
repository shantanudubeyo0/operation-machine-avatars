"""Per-session message counter, shared by every request thread."""

import threading
import time


class SessionCounter:
    def __init__(self):
        self.counts = {}
        self._lock = threading.Lock()

    def incr(self, session_id):
        with self._lock:
            current = self.counts.get(session_id, 0)
            time.sleep(0.0001)
            new_value = current + 1
            self.counts[session_id] = new_value
            return new_value