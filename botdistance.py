# distance_sensor_wrapper.py
from hub import port
import distance_sensor
import time

class DistanceSensor:
    """
    Wrapper around SPIKE Prime 3 `distance_sensor` module for a single sensor on one port.

    Supports:
      - distance() reading (mm)
      - clear() to turn off sensor LEDs
      - get_pixel()/set_pixel() for per-LED control
      - show() to update all LEDs at once
      - convenience helpers for common robot use cases
    """

    # Distance Sensor LED matrix is 2x2 => x,y in [0..1] and total 4 pixels
    # The docs say x,y range 0-3, but the example shows 4 pixels total.
    # We treat it as 2x2 (4 pixels). If LEGO expands it later, you can change GRID_*.
    GRID_W = 2
    GRID_H = 2
    PIXEL_COUNT = 4
    
    def __init__(self, sensor_port, *, acc_window=10, acc_interval_ms=100, acc_timeout_ms=1000):
        """
        sensor_port      : hub.port.A/B/C/...
        acc_window       : number of samples to average (default 10)
        acc_interval_ms  : minimum time between samples (default 100 ms)
        acc_timeout_ms   : invalidate buffer if no VALID sample for this long (default 1000 ms)
        """
        self._port = sensor_port

        # Rolling accumulator configuration
        self._acc_window = acc_window
        self._acc_interval_ms = acc_interval_ms
        self._acc_timeout_ms = acc_timeout_ms

        # Accumulator state
        self._acc_samples = []
        self._acc_last_attempt_ms = 0        # last time we attempted to sample (valid or invalid)
        self._acc_last_valid_ms = 0          # last time we got a valid sample

    # ---------------------------
    # Raw API wrappers (1:1)
    # ---------------------------

    def clear(self):
        """Turns off all lights on the distance sensor."""
        distance_sensor.clear(self._port)

    def distance_mm(self):
        """
        Returns distance in millimeters, or -1 if no valid reading.
        """
        return distance_sensor.distance(self._port)

    def get_pixel(self, x, y):
        """
        Returns intensity of pixel at (x,y).
        For a 2x2 layout: x,y in [0..1].
        """
        return distance_sensor.get_pixel(self._port, x, y)

    def set_pixel(self, x, y, intensity):
        """
        Sets intensity of pixel at (x,y).
        """
        intensity = self._clamp_intensity(intensity)
        distance_sensor.set_pixel(self._port, x, y, intensity)

    def show(self, pixels):
        """
        Updates all pixels at once.

        pixels: list[int] of length 4 (2x2) in the order LEGO expects.
        Example from docs uses 4 values.
        """
        if not isinstance(pixels, list) or len(pixels) != self.PIXEL_COUNT:
            raise ValueError("pixels must be a list of 4 intensity values")
        pixels = [self._clamp_intensity(v) for v in pixels]
        distance_sensor.show(self._port, pixels)

    # ---------------------------
    # Practical helpers
    # ---------------------------

    def is_valid(self, d_mm=None):
        """True if distance reading is valid (not -1)."""
        if d_mm is None:
            d_mm = self.distance_mm()
        return d_mm is not None and d_mm >= 0

    def distance_mm_or(self, fallback_mm=9999):
        """Returns distance in mm, or fallback if invalid."""
        d = self.distance_mm()
        return d if self.is_valid(d) else fallback_mm

    def is_closer_than(self, threshold_mm):
        """True if valid reading and distance < threshold_mm."""
        d = self.distance_mm()
        return self.is_valid(d) and d < threshold_mm

    def is_farther_than(self, threshold_mm):
        """True if valid reading and distance > threshold_mm."""
        d = self.distance_mm()
        return self.is_valid(d) and d > threshold_mm

    def _rolling_average(self):
        """Return average of current buffer, or None if empty."""
        if not self._acc_samples:
            return None
        total = 0
        for v in self._acc_samples:
            total += v
        return total // len(self._acc_samples)

    def _invalidate_accumulator(self):
        """Clear sample buffer (used by timeout invalidation)."""
        self._acc_samples.clear()


    # ---------------------------
    # LED patterns / UI helpers
    # ---------------------------

    def set_all(self, intensity):
        """Set all 4 LEDs to the same intensity."""
        intensity = self._clamp_intensity(intensity)
        self.show([intensity] * self.PIXEL_COUNT)

    def led_off(self):
        """Alias for clear()."""
        self.clear()

    def led_warn_close(self, intensity=100):
        """
        Simple 'warning' pattern: turn on all LEDs bright.
        Good for "too close" alert.
        """
        self.set_all(intensity)

    def led_ok(self, intensity=30):
        """
        Soft 'OK' indicator: dim all LEDs.
        """
        self.set_all(intensity)

    def led_bar_from_distance(self, d_mm, near_mm=50, far_mm=400):
        """
        Visualizes distance as a 4-step bar on the sensor LEDs.
        Near => more LEDs on bright, Far => fewer LEDs on.

        near_mm: distances <= this show FULL bar
        far_mm : distances >= this show EMPTY bar
        """
        if not self.is_valid(d_mm):
            # invalid reading: show a simple "X" like pattern (diagonal)
            # For 2x2, diagonal = pixels [top-left, top-right, bottom-left, bottom-right]
            # We'll light opposite corners.
            self.show([100, 0, 0, 100])
            return

        # Clamp and map to 0..4 steps
        if d_mm <= near_mm:
            steps = 4
        elif d_mm >= far_mm:
            steps = 0
        else:
            # Linear map: near->4, far->0
            span = (far_mm - near_mm)
            steps = int((far_mm - d_mm) * 4 / span)

        # Build bar: first N pixels on
        on = 100
        off = 0
        pixels = [off] * 4
        for i in range(steps):
            pixels[i] = on
        self.show(pixels)

    def update_leds_from_live_distance(self, near_mm=50, far_mm=400):
        """
        Read distance and update LEDs using led_bar_from_distance().
        """
        d = self.distance_mm()
        self.led_bar_from_distance(d, near_mm=near_mm, far_mm=far_mm)
        return d

    # ---------------------------
    # Internal utility
    # ---------------------------

    def _clamp_intensity(self, v):
        """
        Intensity scale in docs looks like 0..100 (example uses 100).
        We'll clamp to 0..100.
        """
        if v is None:
            return 0
        if v < 0:
            return 0
        if v > 100:
            return 100
        return int(v)


    def accumulate_and_average_mm(self, *, reset=False):
        """
        Time-aware rolling accumulator.

        Behavior:
          - If called too early (< interval): returns current rolling average (if any), else None
          - Attempts a new sample only when interval elapsed
          - Ignores invalid readings (-1)
          - Timeout invalidation: if no VALID sample within acc_timeout_ms => clears buffer and returns None
          - Once buffer reaches acc_window, continues returning rolling average on early calls too

        Returns:
          int  -> rolling average distance in mm (partial or full window)
          None -> if no samples yet OR buffer invalidated by timeout OR reset requested
        """
        now_ms = time.ticks_ms()

        # Optional reset clears history immediately
        if reset:
            self._invalidate_accumulator()
            self._acc_last_attempt_ms = now_ms
            self._acc_last_valid_ms = now_ms
            return None

        # Timeout invalidation (only meaningful after we had at least one valid sample)
        if self._acc_samples and time.ticks_diff(now_ms, self._acc_last_valid_ms) > self._acc_timeout_ms:
            self._invalidate_accumulator()
            return None

        # If called too early, return current average instead of None
        if time.ticks_diff(now_ms, self._acc_last_attempt_ms) < self._acc_interval_ms:
            return self._rolling_average()

        # Time to attempt a new sample
        self._acc_last_attempt_ms = now_ms

        d = distance_sensor.distance(self._port)  # or self.distance_mm() if you already have wrapper

        # Ignore invalid samples
        if d < 0:
            return self._rolling_average()

        # Valid sample
        self._acc_last_valid_ms = now_ms
        self._acc_samples.append(d)

        # Keep last N samples
        if len(self._acc_samples) > self._acc_window:
            self._acc_samples.pop(0)

        # Return rolling average (partial until full window is reached)
        return self._rolling_average()
    
