import hub
import motor_pair
import motor
import runloop
import color_sensor
import color
import math
import time

from logger import *


# -----------------------------------------
# Usage helpers: always produce signed int
# -----------------------------------------
class TurnAngle():
    ANGLE_000D = 0
    ANGLE_005D = 5
    ANGLE_010D = 10
    ANGLE_015D = 15
    ANGLE_030D = 30
    ANGLE_045D = 45
    ANGLE_060D = 60
    ANGLE_090D = 90
    ANGLE_120D = 120
    ANGLE_150D = 150
    ANGLE_179D = 179


class TravelDistance():
    DISTANCE_100MM = 100
    DISTANCE_200MM = 200
    DISTANCE_300MM = 300
    DISTANCE_400MM = 400
    DISTANCE_500MM = 500
    DISTANCE_600MM = 600
    DISTANCE_800MM = 800
    DISTANCE_100CM = 1000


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


def _clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


class Drive:
    def __init__(self, left_motor, right_motor, motors_pair, *, 
                 wheel_diameter_mm=56.0,
                 left_color=None, right_color=None):
        self.logger = Logger()
        self._initialized = True
        self.left_motor = left_motor        # hub.port.A etc
        self.right_motor = right_motor      # hub.port.B etc
        self.motors_pair = motors_pair      # motor_pair.PAIR_1 etc
        self.left_color = left_color        # port.E etc
        self.right_color = right_color      # port.F etc
        self.wheel_diameter_mm = float(wheel_diameter_mm)

        motor_pair.pair(motors_pair, left_motor, right_motor)
        self.logger.log(Logger.INFO, self.__init__.__name__, "initialized")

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
        l = motor.relative_position(self.left_motor)
        r = motor.relative_position(self.right_motor)
        return (abs(l) + abs(r)) * 0.5

    def _reset_odometry(self):
        motor.reset_relative_position(self.left_motor, 0)
        motor.reset_relative_position(self.right_motor, 0)

    def _stop(self):
        motor_pair.stop(self.motors_pair)    

    def _log(self, level, fn_name, msg):
        if self._logger:
            self._logger.log(level, fn_name, msg)

    # ------------------------------------------------
    # Movement: distance with yaw correction + ramps
    # ------------------------------------------------
    async def straight_yaw_correct(self,
            distance_mm,
            *,
            max_speed_dps=450,
            min_speed_dps=140,
            kp_steer=1.2,
            steer_limit=60,
            accel_deg=360,      # how many motor-deg to ramp up (start)
            decel_deg=360,      # how many motor-deg to ramp down (end)
            deg_change_limit=0.1, # degree change for timeout
            loop_ms=10,
            timeout_ms=2000,
            reset_yaw=True):
        """
        Move a distance in mm with:
          - yaw correction using hub.motion_sensor.tilt_angles()[0]
          - acceleration ramp at start (over first accel_deg wheel-deg)
          - deceleration ramp at end (over last decel_deg wheel-deg)

        accel_deg/decel_deg are in *wheel degrees* (motor degrees).
        Bigger => gentler ramp.
        """
        self.logger.log(Logger.WARNING, self.straight_yaw_correct.__name__,
            "distance_mm={}, max_speed_dps={}, min_speed_dps={}, kp_steer={}, steer_limit={}, accel_deg={}, decel_deg={}, loop_ms={}, reset_yaw={}".
            format(distance_mm, max_speed_dps, min_speed_dps, kp_steer, steer_limit, accel_deg, decel_deg, loop_ms, reset_yaw))
        
        travelled_deg = 0.0
        counter = 0
        error = 0.0
        remaining_deg_last = 0
        rem_last_t = 0
        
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

        motor.reset_relative_position(self.left_motor, 0)
        motor.reset_relative_position(self.right_motor, 0)

        target_deg = float(self._mm_to_wheel_deg(float(distance_mm)))

        # For very short moves, ramps must shrink automatically
        accel_deg_eff = min(float(accel_deg), target_deg * 0.5)
        decel_deg_eff = min(float(decel_deg), target_deg * 0.5)

        # Start moving slow (or stopped)
        motor_pair.move(self.motors_pair, 0, velocity=0)
        global bot_shaken

        while True:
            now = time.ticks_ms()
            travelled_deg = self._avg_travelled_deg()
            remaining_deg = target_deg - travelled_deg
            if remaining_deg <= 0:
                break

            if bot_shaken:
                print("Bot is shaken in straight_yaw_correct - exit")
                return
            
            if abs(remaining_deg - remaining_deg_last) < deg_change_limit :
                if time.ticks_diff(now, rem_last_t) > timeout_ms:
                    print("Timeout Occured {} ms, remaining_deg {}, deg_change_limit={}".format(timeout_ms, remaining_deg, deg_change_limit))
                    break                
            else:
                remaining_deg_last = remaining_deg
                rem_last_t = now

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

            motor_pair.move(self.motors_pair, steering, velocity=direction * speed)
            await runloop.sleep_ms(loop_ms)
            counter = counter+1

            self.logger.log(Logger.WARNING, self.straight_yaw_correct.__name__,
                "count={} error={} target_yaw={} distance_mm={:.1f} travelled_mm={:.1f} remaining_deg={}, speed={}, steering={} up={}, down={}, accl={}".
                format(counter, error, target_yaw, distance_mm, self._degrees_to_mm(travelled_deg), remaining_deg, speed, steering, up, down, hub.motion_sensor.acceleration()))

        motor_pair.stop(self.motors_pair)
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

        self.logger.log(Logger.WARNING, self.straight_yaw_correct.__name__,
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

            motor_pair.move(self.motors_pair, steer, velocity=v)
            await runloop.sleep_ms(loop_ms)
            self.logger.log(Logger.WARNING, self.straight_yaw_correct.__name__,
                "turn_to_yaw: target_yaw={} yaw_now={} err={} steer={} scale={} v={}"
                .format(target_yaw, yaw_now, err, steer, scale, v))

        self._stop()
        return


    async def turn_by(self, delta_deg, **kwargs):
        """
        Convenience: relative turn by delta degrees.
          await db.turn_by(+45)
        """
        self.logger.log(Logger.WARNING, self.turn_by.__name__, "turn_by: delta_deg={}".format(delta_deg))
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
                           overall_settle_ms=3000,
                           loop_ms=10,
                           reset_yaw=True):
        """
        (2) Gyro pivot turn around ONE wheel.
        pivot="left"  -> left wheel stopped, right wheel moves
        pivot="right" -> right wheel stopped, left wheel moves

        This uses individual motor speed control (typical hub API).
        """
        self.logger.log(Logger.WARNING, self.pivot_to_yaw.__name__, 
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

        moving_port = self.right_motor if pivot == "left" else self.left_motor
        stopped_port = self.left_motor if pivot == "left" else self.right_motor

        # Ensure stopped wheel is stopped
        try:
            motor.stop(stopped_port)
        except Exception:
            pass  # if stop signature differs on your firmware, tell me

        while True:
            now = time.ticks_ms()
            dt_ms = time.ticks_diff(now, last_t)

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

            if time.ticks_diff(now, last_t) > overall_settle_ms:
                self.logger.log(Logger.WARNING, self.pivot_to_yaw.__name__, "Overall settle timeout exceeded")
                break
            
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
            self.logger.log(Logger.WARNING, self.pivot_to_yaw.__name__, 
                "pivot_to_yaw: counter={} target_yaw={} yaw_now={} err={} tolerance_deg={} scale={} v={} sign={}"
                .format(counter, target_yaw, yaw_now, err, tolerance_deg, scale, v, sign))

        # Stop both
        try:
            motor.stop(self.left_motor)
            motor.stop(self.right_motor)
            self._stop()
        except Exception:
            pass


    async def arc_to_yaw(self,
                         distance_mm,
                         final_yaw,
                         *,
                         max_speed_dps=450,
                         min_speed_dps=140,
                         kp_steer=4.0,
                         steer_limit=70,
                         accel_deg=360,
                         decel_deg=360,
                         loop_ms=10,
                         reset_yaw=True):
        """
        (3) Arc turn while moving forward/backward:
        Drive a distance while continuously steering toward final_yaw.
        Easy call:
          await db.arc_to_yaw(600, 45)   # drive 600mm while curving to face 45°
        """
        if distance_mm <= 0:
            self.logger.log(Logger.ERROR, self.arc_to_yaw.__name__, "unsupported negative distance_mm")
            return

        target_yaw = float(final_yaw) * 10.0  # deci-degrees internally, normalize positive angle as right, negative as left
        target_yaw = -1 * final_yaw            # normalize: positive = right, negative = left

        counter = 0

        self.logger.log(Logger.WARNING, self.arc_to_yaw.__name__, 
            "distance_mm={}, target_yaw={}, max_speed_dps={} min_speed_dps={}, kp_steer={}, steer_limit={} accel_deg={} decel_deg={} loop_ms={} reset_yaw={}".
            format(distance_mm, target_yaw, max_speed_dps, min_speed_dps, kp_steer, steer_limit, accel_deg, decel_deg, loop_ms, reset_yaw))

        # Just reuse straight-distance routine but with a different yaw target.
        # reset_yaw=False by default because arc moves often chain after other moves.
        # If you want a fresh 0-based reference, call db.reset_yaw(0) before this.
        if reset_yaw:
            self._reset_yaw(0)

        # We steer toward target_yaw continuously
        # Internally, move_mm_yaw_correct holds a fixed target_yaw.
        # Here we implement distance loop directly so target yaw is target_yaw.
        direction = 1
        if distance_mm < 0:
            direction = -1
            distance_mm = -distance_mm

        self._reset_odometry()
        target_deg = self._mm_to_wheel_deg(float(distance_mm))

        accel_deg_eff = min(float(accel_deg), target_deg * 0.5)
        decel_deg_eff = min(float(decel_deg), target_deg * 0.5)
        motor_pair.move(self.motors_pair, 0, velocity=0)

        while True:
            travelled = self._avg_travelled_deg()
            remaining = target_deg - travelled
            if remaining <= 0:
                break

            # Steering tries to reduce (target_yaw - current_yaw)
            now_yaw = float(self._yaw())
            err = -1.0 * (float(target_yaw) - float(now_yaw))
            steer = int(_clamp(kp_steer * err, -steer_limit, steer_limit))

            # Ramped speed
            up = travelled / accel_deg_eff if accel_deg_eff > 0 else 1.0
            down = remaining / decel_deg_eff if decel_deg_eff > 0 else 1.0
            scale = _clamp(min(up, down), 0.0, 1.0)

            speed = min_speed_dps + (max_speed_dps - min_speed_dps) * scale
            if remaining < 10:
                speed = (max_speed_dps * remaining) / 10.0
            speed = int(_clamp(speed, 0, max_speed_dps))

            motor_pair.move(self.motors_pair, steer, velocity=direction * speed)
            await runloop.sleep_ms(loop_ms)
            counter = counter+1
            self.logger.log(Logger.ERROR, self.arc_to_yaw.__name__, 
                "counter={} travelled={} remaining={} target_yaw={} now_yaw={} err={} steer={} up={}, down={} scale={} speed={} direction={}".
                format(counter, travelled, remaining, target_yaw, now_yaw, err, steer, up, down, scale, speed, direction))

        self._stop()

        # (4) Optional settle at the end to lock heading
        await self.turn_to_yaw(final_yaw, max_speed_dps=220, min_speed_dps=80, reset_yaw=False)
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
        self.logger.log(Logger.WARNING, self.square_to_wall.__name__, 
            "approach_mm={}, approach_speed_dps={}, push_ms={} push_speed_dps={}, reset_yaw_to={}".
            format(approach_mm, approach_speed_dps, push_ms, push_speed_dps, reset_yaw_to))

        if approach_mm < 0:
            direction = -1
        else:
            direction = 1

        # Approach the wall straight (light yaw correction)
        await self.straight_yaw_correct(
            approach_mm,
            max_speed_dps=approach_speed_dps,
            min_speed_dps=max(120, int(approach_speed_dps * 0.6)),
            kp_steer=1.1,
            steer_limit=50,
            reset_yaw=False
        )

        # Push lightly to square against the wall (time-based)
        motor_pair.move(self.motors_pair, 0, velocity=int(direction * push_speed_dps))
        await runloop.sleep_ms(int(push_ms))
        self._stop()

        # Reset yaw after squaring so your coordinate system is "fresh"
        self._reset_yaw(reset_yaw_to)
        return


    async def reverse_to_yaw(self,
                                  back_mm,
                                  target_yaw,
                                  *,
                                  max_speed_dps=380,
                                  min_speed_dps=140,
                                  kp_steer=1.2,
                                  steer_limit=50,
                                  accel_deg=300,
                                  decel_deg=450,
                                  loop_ms=10):
        """
        (9) Turn while reversing:
        Back up a distance while steering toward target_yaw.

        Easy call:
          await db.reverse_turn_to_yaw(250, 0)  # reverse 250mm while turning to face 0°
        """
        self.logger.log(Logger.WARNING, self.reverse_to_yaw.__name__, 
            "back_mm={}, target_yaw={}, max_speed_dps={} min_speed_dps={}, kp_steer={} steer_limit={}, accel_deg={}, decel_deg={}, loop_ms={}".
            format(back_mm, target_yaw, max_speed_dps, min_speed_dps, kp_steer, steer_limit, accel_deg, decel_deg, loop_ms))

        counter = 0
        target_yaw = float(target_yaw) * 10.0   # deci-degrees internally
        target_yaw = -1 * target_yaw            # normalize: positive = right, negative = left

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

        motor_pair.move(self.motors_pair, 0, velocity=0)
        
        while True:
            travelled = self._avg_travelled_deg()
            remaining = target_deg - travelled
            if remaining <= 0:
                break

            now_yaw = float(self._yaw())
            err = direction * (float(now_yaw) - float(target_yaw))
            steer = int(_clamp(kp_steer * err, -steer_limit, steer_limit))

            up = travelled / accel_deg_eff if accel_deg_eff > 0 else 1.0
            down = remaining / decel_deg_eff if decel_deg_eff > 0 else 1.0
            scale = _clamp(min(up, down), 0.0, 1.0)

            speed = min_speed_dps + (max_speed_dps - min_speed_dps) * scale
            if remaining < 10:
                speed = (max_speed_dps * remaining) / 10.0
            speed = int(_clamp(speed, 0, max_speed_dps))

            motor_pair.move(self.motors_pair, steer, velocity=direction * speed)
            await runloop.sleep_ms(loop_ms)
            counter = counter+1
            self.logger.log(Logger.WARNING, self.reverse_to_yaw.__name__, 
                "counter={} travelled={}, remaining={}, target_yaw={}, now_yaw={}, err={} steer={}, up={} down={}, scale={}, speed={}, direction={}".
                format(counter, travelled, remaining, target_yaw, now_yaw, err, steer, up, down, scale, speed, direction))

        self._stop()


    async def square_to_line(
            self,
            *,
            approach_mm,
            speed_dps=150,
            black_threshold=30,
            timeout_ms=2000,
            settle_ms=80,
            accel_dps=300
        ):
        """
        Square the robot on a BLACK line crossing using two color sensors.

        approach_mm:
        +N  -> approach forward until line is found
        -N  -> approach reverse until line is found

        black_threshold:
        reflection below this value counts as "black"
        """
        if self.left_color is None or self.right_color is None:
            raise ValueError("square_to_line requires left_color and right_color sensors")

        direction = 1
        if approach_mm < 0:
            direction = -1
            approach_mm = -approach_mm  # magnitude only

        fn = "square_to_line"
        self.logger.log(Logger.WARNING, fn, "start dir={} speed={}".format(direction, speed_dps))

        start_t = time.ticks_ms()

        left_done = False
        right_done = False

        # Start both wheels moving
        # NOTE: Adjust these calls if your pair API is different (start_tank, start, etc.)
        motor_pair.move_tank(self.motors_pair, direction * speed_dps, direction * speed_dps) #, acceleration=accel_dps)

        while True:
            l = color_sensor.reflection(self.left_color)
            r = color_sensor.reflection(self.right_color)

            if (not left_done) and (l < black_threshold):  # Left sees black -> stop left side
                motor_pair.move_tank(self.motors_pair, 0, int(direction * speed_dps * 0.50))    # left stop, right keep moving
                left_done = True
                # self.logger.log(Logger.WARNING, fn, 
                #     f"left hit black l={l}, left_speed={motor.velocity(self.left_motor)}, right_speed={motor.velocity(self.right_motor)}")

            if (not right_done) and (r < black_threshold): # Right sees black -> stop right side
                motor_pair.move_tank(self.motors_pair, int(direction * speed_dps * 0.50), 0)    # right stop, left keep moving
                right_done = True
                # self.logger.log(Logger.WARNING, fn, 
                #     f"right hit black r={r}, left_speed={motor.velocity(self.left_motor)}, right_speed={motor.velocity(self.right_motor)}")

            # Both aligned
            if left_done and right_done:
                self.logger.log(Logger.WARNING, fn, f"both sensors hit black r={r} l={l}")
                break

            # Timeout safety
            if time.ticks_diff(time.ticks_ms(), start_t) > timeout_ms:
                self.logger.log(Logger.WARNING, fn, "timeout")
                break

            await runloop.sleep_ms(10)

        if settle_ms:
            await runloop.sleep_ms(settle_ms)
        self._stop()

        self.logger.log(Logger.WARNING, fn, "done")
        return
    
    async def square_to_line2(
        self,
        *,
        approach_mm,
        approach_speed_dps=150,
        sweep_speed_dps=110,

        # Hysteresis thresholds
        black_enter=30,     # reflection < enter => black
        black_exit=36,      # reflection > exit  => white

        # Gentle anchor tuning
        anchor_enable=True,
        anchor_speed_dps=70,
        anchor_pulse_ms=25,
        anchor_deep_margin=8,     # how much darker than black_enter counts as "too deep"
        anchor_back_pulse_ms=15,  # tiny reverse pulse when too deep (set 0 to disable)

        # Safety timeouts
        catch_timeout_ms=2500,
        sweep_timeout_ms=1800,

        # Final alignment tuning
        align_tol=5,
        align_speed_dps=80,
        align_pulse_ms=30,
        align_timeout_ms=600,

        settle_ms=80,
    ):
        """
        Square up on a BLACK line crossing using two color sensors.
        Works when approaching at an angle and includes a gentle anchor.
        """

        if black_exit <= black_enter:
            raise ValueError("black_exit must be greater than black_enter")

        def tank(vl, vr):
            motor_pair.move_tank(self.motors_pair, int(vl), int(vr))

        def stop():
            tank(0, 0)

        # signed approach => direction
        direction = 1
        if approach_mm < 0:
            direction = -1
            approach_mm = -approach_mm

        # --- hysteresis state ---
        left_on_black = False
        right_on_black = False

        def update_black_states(l_ref, r_ref):
            nonlocal left_on_black, right_on_black

            # Left hysteresis
            if (not left_on_black) and (l_ref < black_enter):
                left_on_black = True
            elif left_on_black and (l_ref > black_exit):
                left_on_black = False

            # Right hysteresis
            if (not right_on_black) and (r_ref < black_enter):
                right_on_black = True
            elif right_on_black and (r_ref > black_exit):
                right_on_black = False

            return left_on_black, right_on_black

        def is_too_deep_black(ref):
            # "Too deep" means far into black (very low reflection)
            return ref < (black_enter - anchor_deep_margin)

        # ---------- Phase A: Catch ----------
        t0 = time.ticks_ms()
        tank(direction * approach_speed_dps, direction * approach_speed_dps)

        first = None  # "L" / "R" / "BOTH"
        while True:
            l = color_sensor.reflection(self.left_color)
            r = color_sensor.reflection(self.right_color)
            lb, rb = update_black_states(l, r)

            if lb and rb:
                first = "BOTH"
                break
            if lb:
                first = "L"
                break
            if rb:
                first = "R"
                break

            if time.ticks_diff(time.ticks_ms(), t0) > catch_timeout_ms:
                stop()
                return

            await runloop.sleep_ms(10)
        print("Square to line: Phase A: Catch")

        stop()
        await runloop.sleep_ms(30)
        print("Square to line: Phase A: Catch1")

        if first == "BOTH":
            # Already square-ish; still do alignment phase
            pass

        print("Square to line: Phase A: Catch2")

        # ---------- Phase B: Sweep + Gentle Anchor ----------
        if first != "BOTH":
            t1 = time.ticks_ms()

            while True:
                l = color_sensor.reflection(self.left_color)
                r = color_sensor.reflection(self.right_color)
                lb, rb = update_black_states(l, r)

                if lb and rb:
                    break

                if time.ticks_diff(time.ticks_ms(), t1) > sweep_timeout_ms:
                    stop()
                    return

                # Normal sweep motion: anchor side stopped, other side moves
                if first == "L":
                    # Left is anchor, sweep with right wheel
                    tank(0, direction * sweep_speed_dps)

                    if anchor_enable:
                        # If anchor LOST black, nudge anchor forward briefly
                        if not lb:
                            tank(direction * anchor_speed_dps, direction * sweep_speed_dps)
                            await runloop.sleep_ms(anchor_pulse_ms)
                            tank(0, direction * sweep_speed_dps)

                        # If anchor is too deep in black, tiny reverse pulse (optional)
                        elif anchor_back_pulse_ms and is_too_deep_black(l):
                            tank(-direction * anchor_speed_dps, direction * sweep_speed_dps)
                            await runloop.sleep_ms(anchor_back_pulse_ms)
                            tank(0, direction * sweep_speed_dps)

                else:
                    # Right is anchor, sweep with left wheel
                    tank(direction * sweep_speed_dps, 0)

                    if anchor_enable:
                        if not rb:
                            tank(direction * sweep_speed_dps, direction * anchor_speed_dps)
                            await runloop.sleep_ms(anchor_pulse_ms)
                            tank(direction * sweep_speed_dps, 0)

                        elif anchor_back_pulse_ms and is_too_deep_black(r):
                            tank(direction * sweep_speed_dps, -direction * anchor_speed_dps)
                            await runloop.sleep_ms(anchor_back_pulse_ms)
                            tank(direction * sweep_speed_dps, 0)

                await runloop.sleep_ms(10)

            stop()

        # ---------- Phase C: Final micro-alignment ----------
        t2 = time.ticks_ms()
        while True:
            l = color_sensor.reflection(self.left_color)
            r = color_sensor.reflection(self.right_color)
            lb, rb = update_black_states(l, r)

            if not (lb and rb):
                break

            diff = l - r
            if diff < 0:
                diff = -diff

            if diff <= align_tol:
                break

            if time.ticks_diff(time.ticks_ms(), t2) > align_timeout_ms:
                break

            # Nudge the brighter side forward slightly
            if l > r:
                tank(direction * align_speed_dps, 0)
            else:
                tank(0, direction * align_speed_dps)

            await runloop.sleep_ms(align_pulse_ms)
            stop()
            await runloop.sleep_ms(20)

        stop()
        if settle_ms:
            await runloop.sleep_ms(settle_ms)

        return
        
    async def lateral_move(self,
                           direction,
                           angle_deg,
                           *,
                           cycles=1,
                           max_speed_dps=320,
                           min_speed_dps=120,
                           kp=5.0,
                           tolerance_deg=2.0,
                           settle_ms=150,
                           loop_ms=10,
                           reset_yaw=False):
        """
        True-pivot lateral move using a drift-cancel pivot sequence.

        Assumptions (matches your description):
          • pivot="right" => RIGHT wheel speed = 0, LEFT wheel moves
          • pivot="left"  => LEFT wheel speed = 0, RIGHT wheel moves
          • target_yaw sign selects CW vs CCW (your db_left/db_right helpers)

        Parameters
        ----------
        direction : str
            "left" or "right" lateral direction in field/world sense.
        angle_deg : float
            Pivot angle magnitude used inside the wiggle sequence.
            Typical: 10..45 deg.
        cycles : int
            How many times to repeat the 4-step wiggle.
            More cycles = more lateral shift.
        reset_yaw : bool
            If True, resets yaw at the beginning of the maneuver.
            Default False so we preserve global heading references.
        """
        cycles = int(cycles)
        if cycles <= 0:
            return

        a = abs(float(angle_deg))

        # Capture starting yaw once; every pivot is relative to this reference.
        # If your pivot_to_yaw expects absolute yaw, keep using absolute targets.
        yaw0 = self._yaw()  # adapt to your API

        if reset_yaw:
            # If you have a reset, do it here. Otherwise ignore.
            # self.motion_sensor.reset_yaw(0)
            yaw0 = self.motion_sensor.yaw()

        # Helper to call your pivot_to_yaw with standard tuning
        async def _pivot_to(target_yaw, pivot_side):
            print(f"  lateral_move: pivot_to_yaw {target_yaw} pivot={pivot_side}")
            await self.pivot_to_yaw(
                target_yaw,
                pivot=pivot_side,
                max_speed_dps=max_speed_dps,
                min_speed_dps=min_speed_dps,
                kp=kp,
                tolerance_deg=tolerance_deg,
                settle_ms=settle_ms,
                loop_ms=loop_ms,
                reset_yaw=False   # IMPORTANT: don't reset between steps
            )

        # Define wiggle sequence as (delta_yaw, pivot_side)
        # delta_yaw is relative to yaw0, so we track current target.
        if direction == "left":
            # pivot_left(-a), pivot_right(+a), pivot_left(+a), pivot_right(-a)
            sequence = [(-a, "left"),
                        (0, "right"),
                        (+a, "left"),
                        (0, "right")]
        else:
            # Mirror for right shift:
            # pivot_right(-a), pivot_left(+a), pivot_right(+a), pivot_left(-a)
            sequence = [(-a, "right"),
                        (0, "left"),
                        (+a, "right"),
                        (0, "left")]

        # Execute cycles. Track "current target yaw" as we go.
        current_target = yaw0

        for _ in range(cycles):
            for delta, pivot_side in sequence:
                current_target = yaw0 + delta
                await _pivot_to(current_target, pivot_side)

        # Optional: return to yaw0 at end to guarantee heading unchanged
        await _pivot_to(yaw0, "left")  # pivot side here doesn't matter much; choose one consistent
        return