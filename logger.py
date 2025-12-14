import time

class Logger:
    def __init__(self, name, enabled=True, min_interval_ms=100):
        self.name = name
        self.enabled = enabled
        self.min_interval_ms = min_interval_ms
        self._last = 0

    def log(self, *args):
        if not self.enabled:
            return
        now = time.ticks_ms()
        if time.ticks_diff(now, self._last) < self.min_interval_ms:
            return
        self._last = now
        print("\n[{:>6} ms][{}]".format(now, self.name), *args)
