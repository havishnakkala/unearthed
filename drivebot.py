import hub
import motor_pair
import runloop
import math

from logger import *

def _clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


class DriveBot:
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

    def __init__(self, leftMotor, rightMotor, motorPair, *, wheel_diameter_mm=56.0, verbose=False):
        """
        __init__ may be called multiple times when using a singleton.
        This guard ensures initialization logic runs ONLY once.
        """
        if getattr(self, "_initialized", False):
            # Already initialized → do nothing
            return

        self._initialized = True
        self.leftMotor = leftMotor        # hub.port.A etc
        self.rightMotor = rightMotor      # hub.port.B etc
        self.motorPair = motorPair        # motor_pair.PAIR_1 etc
        self.wheel_diameter_mm = float(wheel_diameter_mm)

        motor_pair.pair(motorPair, leftMotor, rightMotor)
        self.logger = Logger("DriveBot", min_interval_ms=100, enabled=verbose)
        self.logger.log("DriveBot initialized")

    # ------------------------------------------------
    # Helper functions
    # ------------------------------------------------
    def _yaw(self):
        return hub.motion_sensor.tilt_angles()[0]  # yaw, deg

    def _mm_to_wheel_deg(self, mm):
        circumference_mm = math.pi * self.wheel_diameter_mm
        return (mm / circumference_mm) * 360.0

    def _degrees_to_mm(self, deg):
        circ_mm = math.pi * self.wheel_diameter_mm
        return (deg / 360.0) * circ_mm

    def _avg_travelled_deg(self):
        l = motor.relative_position(self.leftMotor)
        r = motor.relative_position(self.rightMotor)
        return (abs(l) + abs(r)) * 0.5

    # ------------------------------------------------
    # Movement: distance with yaw correction + ramps
    # ------------------------------------------------
    async def drive_straight_yaw_correct(self,
            distance_mm,
            *,
            max_speed_dps=450,
            min_speed_dps=140,
            kp_steer=1.2,
            steer_limit=60,
            accel_deg=360,      # how many motor-deg to ramp up (start)
            decel_deg=360,      # how many motor-deg to ramp down (end)
            loop_ms=10,
            reset_yaw=True):
        """
        Move a distance in mm with:
          - yaw correction using hub.motion_sensor.tilt_angles()[0]
          - acceleration ramp at start (over first accel_deg wheel-deg)
          - deceleration ramp at end (over last decel_deg wheel-deg)

        accel_deg/decel_deg are in *wheel degrees* (motor degrees).
        Bigger => gentler ramp.
        """
        travelled_deg = 0.0
        counter = 0
        error = 0.0

        # Direction
        direction = 1
        if distance_mm < 0:
            direction = -1
            distance_mm = -distance_mm

        # Reset references
        if reset_yaw:
            hub.motion_sensor.reset_yaw(0)
            target_yaw = 0.0
        else:
            target_yaw = float(self._yaw())

        motor.reset_relative_position(self.leftMotor, 0)
        motor.reset_relative_position(self.rightMotor, 0)

        target_deg = float(self._mm_to_wheel_deg(float(distance_mm)))

        # For very short moves, ramps must shrink automatically
        accel_deg_eff = min(float(accel_deg), target_deg * 0.5)
        decel_deg_eff = min(float(decel_deg), target_deg * 0.5)

        # Start moving slow (or stopped)
        motor_pair.move(self.motorPair, 0, velocity=0)

        while True:
            travelled_deg = self._avg_travelled_deg()
            remaining_deg = target_deg - travelled_deg
            if remaining_deg <= 0:
                break

            # --- yaw P-correction ---
            yaw = float(self._yaw())
            error = yaw - target_yaw
            steering = int(_clamp(kp_steer * error, -steer_limit, steer_limit))

            # --- speed profile: ramp up then ramp down ---
            # Ramp-up factor: 0 -> 1 over accel_deg_eff
            if accel_deg_eff > 0:
                up = _clamp(travelled_deg / accel_deg_eff, 0.0, 1.0)
            else:
                up = 1.0

            # Ramp-down factor: 1 -> 0 over decel_deg_eff
            if decel_deg_eff > 0:
                down = _clamp(remaining_deg / decel_deg_eff, 0.0, 1.0)
            else:
                down = 1.0

            # Use the stricter of the two limits (prevents overshoot)
            scale = min(up, down)

            # Compute commanded speed
            speed = min_speed_dps + (max_speed_dps - min_speed_dps) * scale

            # When we’re extremely close, allow speed to drop below min to avoid overshoot
            if remaining_deg < 10:
                speed = (max_speed_dps * remaining_deg) / 10.0

            speed = int(_clamp(speed, 0, max_speed_dps))

            motor_pair.move(self.motorPair, steering, velocity=direction * speed)
            await runloop.sleep_ms(loop_ms)
            counter = counter+1
            self.logger.log("drive_straight_yaw_correct: counter={} error={} target_yaw={} distance_mm={:.1f} travelled_mm={:.1f} speed={}, steering={} up={}, down={}".
                format(counter, error, target_yaw, distance_mm, self._degrees_to_mm(travelled_deg), speed, steering, up, down))

        motor_pair.stop(self.motorPair)
        return