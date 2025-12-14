import time

class Logger:
    # Class-level storage for the single instance
    _instance = None

    def __new__(cls, *args, **kwargs):
        """
        __new__ is called BEFORE __init__.
        We use it to enforce the singleton:
        - If no instance exists, create one
        - Otherwise, return the existing instance
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, name, enabled=True, min_interval_ms=100):
        if getattr(self, "_initialized", False):
            # Already initialized → do nothing
            return

        self._initialized = True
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
