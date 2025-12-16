import hub
import motor_pair
import motor
import runloop
import math
import time

from logger import *
logger = Logger()

def _clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x

class TurnAngle():
    """
    Standard turn angles in degrees.
    Negative = left turn
    Positive = right turn
    """
    LEFT_005 = -5
    LEFT_010 = -10
    LEFT_015 = -15
    LEFT_030 = -30
    LEFT_045 = -45
    LEFT_060 = -60
    LEFT_090 = -90
    LEFT_120 = -120
    LEFT_150 = -150
    LEFT_179 = -179

    RIGHT_005 = 5
    RIGHT_010 = 10
    RIGHT_015 = 15
    RIGHT_030 = 30
    RIGHT_045 = 45
    RIGHT_060 = 60
    RIGHT_090 = 90
    RIGHT_120 = 120
    RIGHT_150 = 150
    RIGHT_179 = 179


class TravelDistance():
    """
    Standard travel distances in millimeters.
    Positive = forward
    Negative = reverse
    """
    FORWARD_100MM = 100
    FORWARD_200MM = 200
    FORWARD_300MM = 300
    FORWARD_400MM = 400
    FORWARD_500MM = 500
    FORWARD_600MM = 600
    FORWARD_800MM = 800

    REVERSE_100MM = -100
    REVERSE_200MM = -200
    REVERSE_300MM = -300
    REVERSE_400MM = -400
    REVERSE_500MM = -500
    REVERSE_600MM = -600
    REVERSE_800MM = -800


class BotDrive:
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

    def __init__(self, leftMotor, rightMotor, motorPair, *, wheel_diameter_mm=56.0):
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
        logger.log(Logger.INFO, self.__init__.__name__, "initialized")

    # ------------------------------------------------
    # Helper functions
    # ------------------------------------------------
    def _yaw(self):
        return hub.motion_sensor.tilt_angles()[0]  # yaw, deg

    def _reset_yaw(self, value=0):
        hub.motion_sensor.reset_yaw(int(value))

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

    def _reset_odometry(self):
        motor.reset_relative_position(self.leftMotor, 0)
        motor.reset_relative_position(self.rightMotor, 0)

    def _stop(self):
        motor_pair.stop(self.motorPair)    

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
        logger.log(Logger.WARNING, self.drive_straight_yaw_correct.__name__,
            "distance_mm={}, max_speed_dps={}, min_speed_dps={}, kp_steer={}, steer_limit={}, accel_deg={}, decel_deg={}, loop_ms={}, reset_yaw={}".
            format(distance_mm, max_speed_dps, min_speed_dps, kp_steer, steer_limit, accel_deg, decel_deg, loop_ms, reset_yaw))
        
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
            steering = int(_clamp(kp_steer * error * direction, -steer_limit, steer_limit))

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

            logger.log(Logger.WARNING, self.drive_straight_yaw_correct.__name__,
                "count={} error={} target_yaw={} distance_mm={:.1f} travelled_mm={:.1f} speed={}, steering={} up={}, down={}".
                format(counter, error, target_yaw, distance_mm, self._degrees_to_mm(travelled_deg), speed, steering, up, down))

        motor_pair.stop(self.motorPair)
        return
    

    async def turn_to_yaw(self,
                          target_yaw,
                          *,
                          max_speed_dps=260,
                          min_speed_dps=90,
                          kp=3.0,
                          steer_limit=100,
                          tolerance_deg=1.5,
                          settle_ms=150,
                          loop_ms=10,
                          reset_yaw=True):
        """
        (1) Gyro absolute turn to target yaw.
        (4) Includes settle window: must stay within tolerance for settle_ms.
        Uses motor_pair.move() to do an in-place steering turn.

        Easy call:
          await db.turn_to_yaw(90)
        If turn_to_yaw() overshoots: lower max_speed_dps or kp, increase settle_ms
        """
        target_yaw = target_yaw * 10.0          # deci-degrees internally
        target_yaw = -1 * target_yaw            # normalize: positive = right, negative = left
        tolerance_deg = tolerance_deg * 10.0    # deci-degrees internally

        if reset_yaw:
            self._reset_yaw(0)

        logger.log(Logger.INFO, self.drive_straight_yaw_correct.__name__)
        logger.log(Logger.WARNING, self.drive_straight_yaw_correct.__name__,
            "turn_to_yaw: target_yaw={}".format(target_yaw))

        within_since = None
        last_t = time.ticks_ms()

        while True:
            now = time.ticks_ms()
            dt_ms = time.ticks_diff(now, last_t)
            last_t = now

            yaw_now = float(self._yaw())
            err = yaw_now - float(target_yaw)

            # Settling logic (offer #4)
            if abs(err) <= tolerance_deg:
                if within_since is None:
                    within_since = now
                elif time.ticks_diff(now, within_since) >= settle_ms:
                    break
            else:
                within_since = None

            # Steering command from P only (simple, reliable)
            steer = int(_clamp(kp * err, -steer_limit, steer_limit))

            # Speed scales with error magnitude (fast far, slow near)
            # 45 deg error => near max speed
            scale = _clamp(abs(err) / 45.0, 0.0, 1.0)
            v = int(min_speed_dps + (max_speed_dps - min_speed_dps) * scale)

            motor_pair.move(self.motorPair, steer, velocity=v)
            await runloop.sleep_ms(loop_ms)
            logger.log(Logger.WARNING, self.drive_straight_yaw_correct.__name__,
                "turn_to_yaw: target_yaw={} yaw_now={} err={} steer={} scale={} v={}"
                .format(target_yaw, yaw_now, err, steer, scale, v))

        self._stop()
        return


    async def turn_by(self, delta_deg, **kwargs):
        """
        Convenience: relative turn by delta degrees.
          await db.turn_by(+45)
        """
        logger.log(Logger.WARNING, self.turn_by.__name__, "turn_by: delta_deg={}".format(delta_deg))
        target = ( float(self._yaw() + float(delta_deg) * 10.0) * 0.10)  # deci-degrees internally
        await self.turn_to_yaw(target, **kwargs, reset_yaw=False)

    
    async def pivot_to_yaw(self,
                           target_yaw,
                           *,
                           pivot="left",
                           max_speed_dps=320,
                           min_speed_dps=120,
                           kp=5.0,
                           tolerance_deg=2.0,
                           settle_ms=150,
                           loop_ms=10,
                           reset_yaw=True):
        """
        (2) Gyro pivot turn around ONE wheel.
        pivot="left"  -> left wheel stopped, right wheel moves
        pivot="right" -> right wheel stopped, left wheel moves

        This uses individual motor speed control (typical hub API).
        """
        logger.log(Logger.WARNING, self.pivot_to_yaw.__name__, 
            "pivot_to_yaw: target_yaw={}, pivot={}, max_speed_dps={} min_speed_dps={}, kp={}, tolerance_deg={} settle_ms={}".
            format(target_yaw, pivot, max_speed_dps, min_speed_dps, kp, tolerance_deg, settle_ms))

        target_yaw = target_yaw * 10.0          # deci-degrees internally
        target_yaw = -1 * target_yaw            # normalize: positive = right, negative = left
        tolerance_deg = tolerance_deg * 10.0    # deci-degrees internally
        counter = 0

        if reset_yaw:
            self._reset_yaw(0)

        within_since = None
        last_t = time.ticks_ms()

        # Pick which motor moves
        pivot = pivot.lower().strip()
        if pivot not in ("left", "right"):
            pivot = "left"

        moving_port = self.rightMotor if pivot == "left" else self.leftMotor
        stopped_port = self.leftMotor if pivot == "left" else self.rightMotor

        # Ensure stopped wheel is stopped
        try:
            motor.stop(stopped_port)
        except Exception:
            pass  # if stop signature differs on your firmware, tell me

        while True:
            now = time.ticks_ms()
            dt_ms = time.ticks_diff(now, last_t)
            last_t = now

            yaw_now = float(self._yaw())
            err = float(target_yaw) - yaw_now

            # Settle window (offer #4)
            if abs(err) <= tolerance_deg:
                if within_since is None:
                    within_since = now
                elif time.ticks_diff(now, within_since) >= settle_ms:
                    break
            else:
                within_since = None

            # Determine direction to spin the moving wheel
            # Positive err -> turn toward increasing target; sign conventions depend on your build
            sign = 1 if err > 0 else -1

            # Speed scaling (fast far, slow near)
            scale = _clamp(abs(err) / 60.0, 0.0, 1.0)
            v = int(min_speed_dps + (max_speed_dps - min_speed_dps) * scale)

            # Run one wheel, keep the other stopped
            # If your yaw direction is opposite, flip sign here once.
            try:
                motor.run(moving_port, sign * v)
                motor.stop(stopped_port)
            except Exception:
                # If your hub API doesn't expose run_at_speed, tell me what exists and I'll adapt.
                break

            await runloop.sleep_ms(loop_ms)
            counter += 1
            logger.log(Logger.WARNING, self.pivot_to_yaw.__name__, 
                "pivot_to_yaw: counter={} target_yaw={} yaw_now={} err={} tolerance_deg={} scale={} v={} sign={}"
                .format(counter, target_yaw, yaw_now, err, tolerance_deg, scale, v, sign))

        # Stop both
        try:
            motor.stop(self.leftMotor)
            motor.stop(self.rightMotor)
            self.stop()
        except Exception:
            pass


    async def arc_to_yaw(self,
                         distance_mm,
                         final_yaw,
                         *,
                         max_speed_dps=450,
                         min_speed_dps=140,
                         kp_steer=1.2,
                         steer_limit=70,
                         accel_deg=360,
                         decel_deg=360,
                         loop_ms=10,
                         reset_yaw=False):
        """
        (3) Arc turn while moving forward/backward:
        Drive a distance while continuously steering toward final_yaw.
        Easy call:
          await db.arc_to_yaw(600, 45)   # drive 600mm while curving to face 45°
        """
        if distance_mm <= 0:
            logger.log(Logger.ERROR, self.arc_to_yaw.__name__, "unsupported negative distance_mm")
            return

        final_yaw = float(final_yaw) * 10.0  # deci-degrees internally, normalize positive angle as right, negative as left
        final_yaw = -1 * final_yaw            # normalize: positive = right, negative = left

        counter = 0

        logger.log(Logger.WARNING, self.arc_to_yaw.__name__, 
            "distance_mm={}, final_yaw={}, max_speed_dps={} min_speed_dps={}, kp_steer={}, steer_limit={} accel_deg={} decel_deg={} loop_ms={} reset_yaw={}".
            format(distance_mm, final_yaw, max_speed_dps, min_speed_dps, kp_steer, steer_limit, accel_deg, decel_deg, loop_ms, reset_yaw))

        # Just reuse straight-distance routine but with a different yaw target.
        # reset_yaw=False by default because arc moves often chain after other moves.
        # If you want a fresh 0-based reference, call db.reset_yaw(0) before this.
        if reset_yaw:
            self._reset_yaw(0)

        # We steer toward final_yaw continuously
        # Internally, move_mm_yaw_correct holds a fixed target_yaw.
        # Here we implement distance loop directly so target yaw is final_yaw.
        direction = 1
        if distance_mm < 0:
            direction = -1
            distance_mm = -distance_mm

        self._reset_odometry()
        target_deg = self._mm_to_wheel_deg(float(distance_mm))

        accel_deg_eff = min(float(accel_deg), target_deg * 0.5)
        decel_deg_eff = min(float(decel_deg), target_deg * 0.5)
        motor_pair.move(self.motorPair, 0, velocity=0)

        while True:
            travelled = self._avg_travelled_deg()
            remaining = target_deg - travelled
            if remaining <= 0:
                break

            # Steering tries to reduce (final_yaw - current_yaw)
            now_yaw = float(self._yaw())
            err = float(now_yaw) - float(final_yaw)
            steer = int(_clamp(kp_steer * err, -steer_limit, steer_limit))

            # Ramped speed
            up = travelled / accel_deg_eff if accel_deg_eff > 0 else 1.0
            down = remaining / decel_deg_eff if decel_deg_eff > 0 else 1.0
            scale = _clamp(min(up, down), 0.0, 1.0)

            speed = min_speed_dps + (max_speed_dps - min_speed_dps) * scale
            if remaining < 10:
                speed = (max_speed_dps * remaining) / 10.0
            speed = int(_clamp(speed, 0, max_speed_dps))

            motor_pair.move(self.motorPair, steer, velocity=direction * speed)
            await runloop.sleep_ms(loop_ms)
            counter = counter+1
            logger.log(Logger.ERROR, self.arc_to_yaw.__name__, 
                "counter={} travelled={} remaining={} final_yaw={} now_yaw={} err={} steer={} up={}, down={} scale={} speed={} direction={}".
                format(counter, travelled, remaining, final_yaw, now_yaw, err, steer, up, down, scale, speed, direction))

        self.stop()

        # (4) Optional settle at the end to lock heading
        await self.turn_to_yaw(final_yaw, max_speed_dps=220, min_speed_dps=80)
        return


    async def square_to_wall(self,
                             *,
                             approach_mm=120,
                             approach_speed_dps=250,
                             push_ms=250,
                             push_speed_dps=180,
                             reset_yaw_to=0):
        """
        (5) Wall-assisted squaring:
        - drive gently into a wall for repeatable alignment
        - optional short "push" to fully square
        - reset yaw after squaring (common FLL technique)

        This assumes there's a wall in front of the robot.
        """
        logger.log(Logger.WARNING, self.square_to_wall.__name__, 
            "approach_mm={}, approach_speed_dps={}, push_ms={} push_speed_dps={}, reset_yaw_to={}".
            format(approach_mm, approach_speed_dps, push_ms, push_speed_dps, reset_yaw_to))

        if approach_mm < 0:
            direction = -1
        else:
            direction = 1

        # Approach the wall straight (light yaw correction)
        await self.drive_straight_yaw_correct(
            approach_mm,
            max_speed_dps=approach_speed_dps,
            min_speed_dps=max(120, int(approach_speed_dps * 0.6)),
            kp_steer=1.1,
            steer_limit=50,
            reset_yaw=False
        )

        # Push lightly to square against the wall (time-based)
        motor_pair.move(self.motorPair, 0, velocity=int(direction * push_speed_dps))
        await runloop.sleep_ms(int(push_ms))
        self.stop()

        # Reset yaw after squaring so your coordinate system is "fresh"
        self.reset_yaw(reset_yaw_to)
        return


    async def reverse_turn_to_yaw(self,
                                  back_mm,
                                  target_yaw,
                                  *,
                                  max_speed_dps=380,
                                  min_speed_dps=140,
                                  kp_steer=1.2,
                                  steer_limit=70,
                                  accel_deg=300,
                                  decel_deg=450,
                                  loop_ms=10):
        """
        (9) Turn while reversing:
        Back up a distance while steering toward target_yaw.

        Easy call:
          await db.reverse_turn_to_yaw(250, 0)  # reverse 250mm while turning to face 0°
        """
        logger.log(Logger.WARNING, self.reverse_turn_to_yaw.__name__, 
            "back_mm={}, target_yaw={}, max_speed_dps={} min_speed_dps={}, kp_steer={} steer_limit={}, accel_deg={}, decel_deg={}, loop_ms={}".
            format(back_mm, target_yaw, max_speed_dps, min_speed_dps, kp_steer, steer_limit, accel_deg, decel_deg, loop_ms))

        counter = 0
        target_yaw = float(target_yaw) * 10.0  # deci-degrees internally

        # back_mm should be positive distance to reverse
        back_mm = abs(float(back_mm))

        # Drive backward while holding target_yaw
        # (Internally, move_mm_yaw_correct uses a fixed target yaw)
        # We implement directly so target is target_yaw without resetting.
        direction = -1

        self._reset_odometry()
        target_deg = self._mm_to_wheel_deg(back_mm)

        accel_deg_eff = min(float(accel_deg), target_deg * 0.5)
        decel_deg_eff = min(float(decel_deg), target_deg * 0.5)

        motor_pair.move(self.motorPair, 0, velocity=0)

        while True:
            travelled = self._avg_travelled_deg()
            remaining = target_deg - travelled
            if remaining <= 0:
                break

            err = float(self._yaw()) - float(target_yaw)
            steer = int(_clamp(kp_steer * err, -steer_limit, steer_limit))

            up = travelled / accel_deg_eff if accel_deg_eff > 0 else 1.0
            down = remaining / decel_deg_eff if decel_deg_eff > 0 else 1.0
            scale = _clamp(min(up, down), 0.0, 1.0)

            speed = min_speed_dps + (max_speed_dps - min_speed_dps) * scale
            if remaining < 10:
                speed = (max_speed_dps * remaining) / 10.0
            speed = int(_clamp(speed, 0, max_speed_dps))

            motor_pair.move(self.motorPair, steer, velocity=direction * speed)
            await runloop.sleep_ms(loop_ms)
            counter = counter+1
            logger.log(Logger.WARNING, self.reverse_turn_to_yaw.__name__, 
                "counter={} travelled={}, remaining={}, err={} steer={}, up={} down={}, scale={}, speed={}, direction={}".
                format(counter, travelled, remaining, err, steer, up, down, scale, speed, direction))

        self.stop()



# -----------------------------------------
# Usage helpers: always produce signed int
# -----------------------------------------

def db_left(angle):
    """
    Return signed degrees for a LEFT turn.
    Usage accepts:
      - positive int (e.g., left(30))
      - TurnAngle enum (e.g., left(TurnAngle.LEFT_30))
    Output:
      - negative int (e.g., -30)
    """
    return -abs(int(angle))


def db_right(angle):
    """
    Return signed degrees for a RIGHT turn.
    Output is positive.
    """
    return abs(int(angle))


def db_forward(distance):
    """
    Return signed mm for FORWARD travel.
    Output is positive.
    """
    return abs(int(distance))


def db_reverse(distance):
    """
    Return signed mm for REVERSE travel.
    Output is negative.
    """
    return -abs(int(distance))        