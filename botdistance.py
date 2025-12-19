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

    def __init__(self, sensor_port):
        """
        sensor_port: hub.port.A/B/C/D/E/F
        """
        self._port = sensor_port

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

    def average_distance_mm(self, duration_ms=5000):
        """
        Measure distance every 100 ms for duration_ms and return the average.

        - Invalid readings (-1) are ignored
        - Returns -1 if no valid samples were captured

        Example:
            avg = sensor.average_distance_mm(500)   # ~5 samples
        """
        SAMPLE_INTERVAL_MS = 100

        start_ms = time.ticks_ms()
        next_sample_ms = start_ms

        total = 0
        count = 0

        while time.ticks_diff(time.ticks_ms(), start_ms) < duration_ms:
            now = time.ticks_ms()

            if time.ticks_diff(now, next_sample_ms) >= 0:
                d = self.distance_mm()
                if self.is_valid(d):
                    total += d
                    count += 1

                next_sample_ms = time.ticks_add(
                    next_sample_ms, SAMPLE_INTERVAL_MS
                )

        if count == 0:
            return -1

        return total // count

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
