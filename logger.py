import time

class Logger:
    """
    SPIKE Prime compatible singleton logger with:
      - timestamp (HH:MM:SS.mmm)
      - file name
      - class name
      - function name
      - log levels
      - rate limiting
    """

    # log levels (numeric for comparison)
    DEBUG   = 10
    INFO    = 20
    WARNING = 30
    ERROR   = 40

    _LEVEL_NAMES = {
        DEBUG:   "DEBUG",
        INFO:    "INFO",
        WARNING: "WARN",
        ERROR:   "ERROR",
    }

    _instance = None

    def __new__(cls, min_interval_s=0.0, level=INFO):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, min_interval_s=0.0, level=INFO):
        if self._initialized:
            return

        self.min_interval_s = min_interval_s
        self.level = level
        self._last_log_ms = 0
        self._initialized = True

    # -----------------------------
    # core logging
    # -----------------------------
    def _emit(self, level, section, *args):
        if level < self.level:
            return

        now_ms = time.ticks_ms()
        
        if self.min_interval_s > 0:
            if time.ticks_diff(now_ms, self._last_log_ms) < int(self.min_interval_s * 1000):
                return
            
            self._last_log_ms = now_ms

        print("[{:>6} s] {} {} ".format(
                now_ms/10000, self._LEVEL_NAMES[level], section), 
                *args)

    # -----------------------------
    # public APIs
    # -----------------------------
    # public API used by decorator
    def log(self, level, section, *args):
        self._emit(level, section, *args)

    def set_level(self, level):
        self.level = level