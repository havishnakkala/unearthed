# =========================
# File: sensors.py
# =========================
import hub
import motor
import color_sensor
import distance_sensor
import runloop

from platform.math_utils import *

def portFromLetter(letter):
    """
    Convert a port letter (A..F) to hub.port.A..hub.port.F.
    None means "not attached" and is passed through unchanged.
    """
    if letter is None:
        return None
    if letter == "A": return hub.port.A
    if letter == "B": return hub.port.B
    if letter == "C": return hub.port.C
    if letter == "D": return hub.port.D
    if letter == "E": return hub.port.E
    if letter == "F": return hub.port.F
    return hub.port.A


class SensorSample:
    """One cached reading: value + freshness bookkeeping."""
    __slots__ = ("value", "valid", "sampledAtMs")
    def __init__(self):
        self.value = None
        self.valid = False
        self.sampledAtMs = 0


class SensorHub:
    """
    SensorHub periodically samples all onboard/attached sensors in the
    background (see `task()`) and caches the latest reading for each.

    Mission/algorithm code never touches hardware directly - it reads the
    latest cached value plus a validity flag:
      hub.yawDeg() / hub.yawValid()
      hub.accelMilliG() / hub.accelValid()
      hub.leftLight() / hub.leftLightValid()      (None if not attached)
      hub.rightLight() / hub.rightLightValid()    (None if not attached)
      hub.frontDistanceMm() / hub.frontDistanceValid()  (None if not attached)

    "Attached" (configured with a real port, decided once at mission start)
    is distinct from "valid" (last sample succeeded and isn't stale yet).
    """

    # Compile-time default; override via SampleIntervalMs= if a season needs it.
    DEFAULT_SAMPLE_INTERVAL_MS = 20

    def __init__(self, leftWheelPort, rightWheelPort, leftColorPort, rightColorPort,
                 *,
                 FrontDistancePort=None,
                 SampleIntervalMs=DEFAULT_SAMPLE_INTERVAL_MS,
                 StaleMs=100,
                 AccelRawUnfiltered=True,
                 PrintDebug=False):
        self.leftWheelPort = leftWheelPort
        self.rightWheelPort = rightWheelPort
        self.leftColorPort = leftColorPort
        self.rightColorPort = rightColorPort
        self.frontDistancePort = FrontDistancePort

        # Gyro/accelerometer are built into the hub - always attached.
        self.gyroAttached = True
        self.accelAttached = True
        self.leftLightAttached = leftColorPort is not None
        self.rightLightAttached = rightColorPort is not None
        self.frontDistanceAttached = FrontDistancePort is not None

        self.sampleIntervalMs = int(SampleIntervalMs)
        self.staleMs = int(StaleMs)
        self.accelRawUnfiltered = bool(AccelRawUnfiltered)
        self.printDebug = bool(PrintDebug)

        self._yaw = SensorSample()
        self._accel = SensorSample()
        self._leftLight = SensorSample()
        self._rightLight = SensorSample()
        self._frontDistance = SensorSample()
        self._leftWheelDeg = SensorSample()
        self._rightWheelDeg = SensorSample()

    # ---- background acquisition (register alongside drive/arms/log in main.py) ----
    async def task(self):
        while True:
            self._sampleOnce()
            await runloop.sleep_ms(self.sampleIntervalMs)

    def _sampleOnce(self):
        now = nowMs()
        self._sampleGyro(now)
        self._sampleAccel(now)
        self._sampleWheelEncoders(now)
        if self.leftLightAttached:
            self._sampleLight(self._leftLight, self.leftColorPort, now)
        if self.rightLightAttached:
            self._sampleLight(self._rightLight, self.rightColorPort, now)
        if self.frontDistanceAttached:
            self._sampleDistance(now)

        if self.printDebug:
            log.debug("sns", "yaw=", self._yaw.value, "accel=", self._accel.value,
                      "leftLight=", self._leftLight.value, "rightLight=", self._rightLight.value,
                      "frontDistance=", self._frontDistance.value)

    def _sampleGyro(self, now):
        try:
            # Calibrated on this hub: after inversion, right/clockwise is positive.
            self._yaw.value = hub.motion_sensor.tilt_angles()[0] * -1
            self._yaw.valid = True
            self._yaw.sampledAtMs = now
        except Exception:
            self._yaw.valid = False

    def _sampleAccel(self, now):
        try:
            self._accel.value = hub.motion_sensor.acceleration(self.accelRawUnfiltered)  # (x, y, z) milli-G
            self._accel.valid = True
            self._accel.sampledAtMs = now
        except Exception:
            self._accel.valid = False

    def _sampleWheelEncoders(self, now):
        try:
            self._leftWheelDeg.value = motor.relative_position(self.leftWheelPort)
            self._leftWheelDeg.valid = True
            self._leftWheelDeg.sampledAtMs = now
        except Exception:
            self._leftWheelDeg.valid = False
        try:
            self._rightWheelDeg.value = motor.relative_position(self.rightWheelPort)
            self._rightWheelDeg.valid = True
            self._rightWheelDeg.sampledAtMs = now
        except Exception:
            self._rightWheelDeg.valid = False

    def _sampleLight(self, sample, port, now):
        try:
            v = color_sensor.reflection(port)
            sample.value = v
            sample.valid = v is not None and v >= 0
            sample.sampledAtMs = now
        except Exception:
            sample.valid = False

    def _sampleDistance(self, now):
        try:
            v = distance_sensor.distance(self.frontDistancePort)
            self._frontDistance.value = v
            self._frontDistance.valid = v is not None and v >= 0
            self._frontDistance.sampledAtMs = now
        except Exception:
            self._frontDistance.valid = False

    def _fresh(self, sample):
        return sample.valid and elapsedMs(sample.sampledAtMs) <= self.staleMs

    # ---- gyro (yaw) ----
    def yawDeg(self):
        return self._yaw.value if self._fresh(self._yaw) else 0.0

    def yawValid(self):
        return self._fresh(self._yaw)

    # ---- accelerometer (raw x/y/z, milli-G) ----
    def accelMilliG(self):
        return self._accel.value if self._fresh(self._accel) else (0, 0, 0)

    def accelValid(self):
        return self._fresh(self._accel)

    def accelXMilliG(self):
        return self.accelMilliG()[0]

    def accelYMilliG(self):
        return self.accelMilliG()[1]

    def accelZMilliG(self):
        return self.accelMilliG()[2]

    # ---- light sensors (None if not attached this season) ----
    def leftLight(self):
        return self._leftLight.value if self._fresh(self._leftLight) else None

    def leftLightValid(self):
        return self.leftLightAttached and self._fresh(self._leftLight)

    def rightLight(self):
        return self._rightLight.value if self._fresh(self._rightLight) else None

    def rightLightValid(self):
        return self.rightLightAttached and self._fresh(self._rightLight)

    # ---- front distance sensor (None if not attached this season) ----
    def frontDistanceMm(self, fallback=9999):
        return self._frontDistance.value if self._fresh(self._frontDistance) else fallback

    def frontDistanceValid(self):
        return self.frontDistanceAttached and self._fresh(self._frontDistance)

    # ---- wheel encoders: always attached, sampled each cycle like other sensors ----
    def resetWheelEncoders(self):
        motor.reset_relative_position(self.leftWheelPort, 0)
        motor.reset_relative_position(self.rightWheelPort, 0)
        # Zero the cache immediately - control logic may read it before the
        # next background sample tick runs.
        now = nowMs()
        self._leftWheelDeg.value, self._leftWheelDeg.valid, self._leftWheelDeg.sampledAtMs = 0, True, now
        self._rightWheelDeg.value, self._rightWheelDeg.valid, self._rightWheelDeg.sampledAtMs = 0, True, now

    def leftWheelDeg(self):
        return self._leftWheelDeg.value if self._fresh(self._leftWheelDeg) else 0.0

    def rightWheelDeg(self):
        return self._rightWheelDeg.value if self._fresh(self._rightWheelDeg) else 0.0


print("BOOT PLATFORM sensors.py LOADED | modified __SOURCE_MODIFIED_UTC__")
