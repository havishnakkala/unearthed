# =========================
# math_utils.py
# =========================
import math
import time

def clamp(value, minValue, maxValue):
    """Keep a number inside a range."""
    if value < minValue:
        return minValue
    if value > maxValue:
        return maxValue
    return value

def nowMs():
    """Time now in milliseconds."""
    return time.ticks_ms()


def elapsedMs(startMs):
    """How many milliseconds passed since startMs."""
    return time.ticks_diff(time.ticks_ms(), startMs)


def wrapDeg(angleDeciDeg):
    """
    Wrap angle to -180..+180 degrees.
    Helps the robot turn the shortest way.
    """
    while angleDeciDeg > 1800:
        angleDeciDeg -= 3600
    while angleDeciDeg < -1800:
        angleDeciDeg += 3600
    return angleDeciDeg


def mmToMotorDeg(distanceMm, wheelDiameterMm):
    """
    Convert millimeters to motor degrees.

    wheel circumference = pi * diameter
    rotations = distance / circumference
    degrees = rotations * 360
    """
    # distanceMm -> wheel rotations -> motor degrees
    # motorDeg = distanceMm * 360 / (pi * wheelDiameterMm)
    circumferenceMm = math.pi * float(wheelDiameterMm)
    return (float(distanceMm) * 360.0) / circumferenceMm


print("BOOT 021 PLATFORM math_utils.py LOADED | modified __SOURCE_MODIFIED_UTC__")
