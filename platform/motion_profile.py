# =========================
# motion_profile.py
# =========================
import math

class TrapezoidProfile:
    """
    Trapezoid speed profile:
      - ramp up (acceleration)
      - cruise
      - ramp down (deceleration)

    This helps:
      - smoother starts
      - smoother stops
      - better accuracy
    """


    def __init__(self, maxSpeedDegPerSec, minSpeedDegPerSec, accelDegPerSec2, decelDegPerSec2):
        self.maxSpeed = abs(float(maxSpeedDegPerSec))
        self.minSpeed = abs(float(minSpeedDegPerSec))
        self.accel = max(1.0, float(accelDegPerSec2))
        self.decel = max(1.0, float(decelDegPerSec2))
        self.currentSpeed = 0.0

    def reset(self):
        self.currentSpeed = 0.0

    def nextSpeed(self, remainingDistanceDeg, dtSec):
        """
        Choose the next speed based on how far we still need to go.
        - stopCap: speed limit so we can stop in time
        - rampCap: speed limit so we don't accelerate too fast
        """
        remaining = max(0.0, float(remainingDistanceDeg))

        # maximum speed allowed so we can stop
        stopCap = math.sqrt(max(0.0, 2.0 * self.decel * remaining))

        # maximum speed allowed based on acceleration ramp
        rampCap = self.currentSpeed + self.accel * float(dtSec)

        target = min(self.maxSpeed, stopCap, rampCap)

        if remaining > 0:
            target = clamp(target, self.minSpeed, self.maxSpeed)
        else:
            target = 0.0

        self.currentSpeed = target
        return target


print("BOOT PLATFORM motion_profile.py LOADED | modified __SOURCE_MODIFIED_UTC__")
