import time
import runloop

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

    # ANSI colors (may or may not render in SPIKE console)
    _LEVEL_COLORS = {
        DEBUG:   "\x1b[90m",
        INFO:    "\x1b[32m",
        WARNING: "\x1b[33m",
        ERROR:   "\x1b[31m",
    }
    _ANSI_RESET = "\x1b[0m"
    
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(
            self, 
            level=INFO,
            buffer_size=64,
            flush_batch=8,
            flush_interval_ms=20,
            min_interval_s=0.0,
            enable_color=True,
            drop_below_level=WARNING,       # when full, try to drop DEBUG/INFO first
            drop_report_level=ERROR,        # how loud the “drops happened” message is
            drop_report_interval_ms=1000,   # rate-limit for the drop report
        ):
        
        if self._initialized:
            return

        self.level = level
        self.min_interval_s = float(min_interval_s)
        self.enable_color = bool(enable_color)

        self.buffer_size = int(buffer_size)
        self.flush_batch = int(flush_batch)
        self.flush_interval_ms = int(flush_interval_ms)

        self.drop_below_level = drop_below_level
        self.drop_report_level = drop_report_level
        self.drop_report_interval_ms = int(drop_report_interval_ms)

        # Ring buffer: stores tuples (level, section, now_ms, args)
        self._buf = [None] * self.buffer_size
        self._head = 0
        self._tail = 0
        self._count = 0

        # Rate limit (normal logs)
        self._last_log_ms = 0

        # Drop stats
        self._dropped_debug = 0
        self._dropped_info = 0
        self._dropped_warn = 0
        self._dropped_error = 0
        self._last_drop_report_ms = 0

        # Emitter task control
        self._emitter_running = False

        self._initialized = True

    # -----------------------------
    # formatting / emitting
    # -----------------------------
    def _format_line(self, level, section, now_ms, args):
        sec = now_ms / 1000.0
        lvl = self._LEVEL_NAMES.get(level, "LVL?")
        prefix = "[{:7.3f} s] {:<5} {}".format(sec, lvl, section)

        if self.enable_color:
            color = self._LEVEL_COLORS.get(level)
            if color:
                prefix = color + prefix + self._ANSI_RESET

        if args:
            return prefix + " " + " ".join(str(a) for a in args)
        return prefix

    def _emit_line(self, line):
        print(line)


    # -----------------------------
    # ring buffer helpers
    # -----------------------------
    def _push_direct(self, item):
        """Push without overflow logic (caller must ensure space)."""
        self._buf[self._head] = item
        self._head = (self._head + 1) % self.buffer_size
        self._count += 1

    def _pop(self):
        if self._count == 0:
            return None
        item = self._buf[self._tail]
        self._buf[self._tail] = None
        self._tail = (self._tail + 1) % self.buffer_size
        self._count -= 1
        return item

    def _inc_drop_counter(self, lvl):
        if lvl == self.DEBUG:
            self._dropped_debug += 1
        elif lvl == self.INFO:
            self._dropped_info += 1
        elif lvl == self.WARNING:
            self._dropped_warn += 1
        else:
            self._dropped_error += 1

    def _maybe_report_drops(self):
        """
        Rate-limited “mass drop” indicator. Bypasses the buffer so it’s always visible.
        """
        now_ms = time.ticks_ms()
        if time.ticks_diff(now_ms, self._last_drop_report_ms) < self.drop_report_interval_ms:
            return
        self._last_drop_report_ms = now_ms

        total = self._dropped_debug + self._dropped_info + self._dropped_warn + self._dropped_error
        # Keep it compact but informative
        msg = (
            "Log drops detected:",
            "total=", total,
            "DEBUG=", self._dropped_debug,
            "INFO=", self._dropped_info,
            "WARN=", self._dropped_warn,
            "ERROR=", self._dropped_error,
            "(buffer_size=", self.buffer_size, ")",
        )
        line = self._format_line(self.drop_report_level, "Logger", now_ms, msg)
        self._emit_line(line)

    def _evict_one_prefer_low(self):
        """
        Make room for one new item by evicting:
          1) the oldest entry with level < drop_below_level (DEBUG/INFO typically)
          2) otherwise, evict the absolute oldest (even WARN/ERROR)
        Returns True if something was evicted, False if buffer somehow not full.
        """
        if self._count < self.buffer_size:
            return False

        # Scan from tail forward through the buffer contents to find an evictable low-priority log.
        idx = self._tail
        found_idx = -1
        for _ in range(self._count):
            item = self._buf[idx]
            if item is not None:
                lvl = item[0]
                if lvl < self.drop_below_level:
                    found_idx = idx
                    break
            idx = (idx + 1) % self.buffer_size

        if found_idx >= 0:
            # Drop that low-priority item in-place by setting it None.
            dropped = self._buf[found_idx]
            self._buf[found_idx] = None
            self._inc_drop_counter(dropped[0])

            # We created a hole. We'll compact later during pop by skipping Nones.
            # But we must keep accounting consistent: count decreases by 1.
            self._count -= 1

            self._maybe_report_drops()
            return True

        # No low-priority item found: drop the oldest no matter what.
        dropped = self._buf[self._tail]
        self._buf[self._tail] = None
        self._tail = (self._tail + 1) % self.buffer_size
        self._inc_drop_counter(dropped[0] if dropped else self.ERROR)
        self._count -= 1

        self._maybe_report_drops()
        return True

    def _push(self, item):
        """
        Push with priority-aware eviction:
        - If full, evict DEBUG/INFO first (prefer_low).
        """
        if self._count >= self.buffer_size:
            self._evict_one_prefer_low()

        self._push_direct(item)
        return True

    def _pop_skip_holes(self):
        """
        Pop, skipping None holes created by mid-buffer evictions.
        """
        while self._count > 0:
            item = self._buf[self._tail]
            self._buf[self._tail] = None
            self._tail = (self._tail + 1) % self.buffer_size
            self._count -= 1
            if item is not None:
                return item
        return None

    def set_level(self, level):
        self.level = level

    def set_color(self, enabled):
        self.enable_color = bool(enabled)

    def log(self, level, section, *args):
        if level < self.level:
            return

        now_ms = time.ticks_ms()

        # Rate limit (applies to ALL levels here; if you want only INFO/DEBUG rate-limited, say so)
        if self.min_interval_s > 0:
            if time.ticks_diff(now_ms, self._last_log_ms) < int(self.min_interval_s * 1000):
                return
            self._last_log_ms = now_ms

        self._push((level, section, now_ms, args))

    def debug(self, section, *args): self.log(self.DEBUG, section, *args)
    def info(self, section, *args):  self.log(self.INFO, section, *args)
    def warn(self, section, *args):  self.log(self.WARNING, section, *args)
    def error(self, section, *args): self.log(self.ERROR, section, *args)

    def exception(self, section, exc):
        """
        Log a caught exception with its full traceback. Bypasses the ring
        buffer (like drop reports) so it is never lost/delayed by a crash.
        """
        now_ms = time.ticks_ms()
        line = self._format_line(self.ERROR, section, now_ms, ("Exception:", repr(exc)))
        self._emit_line(line)
        try:
            import sys
            sys.print_exception(exc)  # full traceback, MicroPython builtin
        except Exception:
            pass

    def flush_once(self, max_lines=None):
        if max_lines is None:
            max_lines = self.flush_batch

        n = 0
        while n < max_lines:
            item = self._pop_skip_holes()
            if item is None:
                break
            level, section, now_ms, args = item
            self._emit_line(self._format_line(level, section, now_ms, args))
            n += 1
        return n

    async def task(self):
        while True:
            self.flush_once(self.flush_batch)
            await runloop.sleep_ms(self.flush_interval_ms)


print("BOOT 015 PLATFORM logger.py LOADED | modified __SOURCE_MODIFIED_UTC__")
        
