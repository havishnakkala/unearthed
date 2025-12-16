import motor
import runloop
import hub

from logger import *

def da_clock(angle_deg):
    """
    Clockwise command (positive by convention).
    """
    return +abs(angle_deg)


def da_counterclock(angle_deg):
    """
    Counterclockwise command (negative by convention).
    """
    return -abs(angle_deg)


class Arm:
    """
    Arm interface that applies:
      - motor port
      - gear ratio
      - optional invert (mounting direction)
    """
    def __init__(self, arms, motor_port, *, gear_ratio=1.0, invert=False, name="arm"):
        self._parent = arms
        self.port = motor_port
        self.gear_ratio = float(gear_ratio)
        self.invert = bool(invert)
        self.name = name

    async def move(self, angle, velocity_pct=50):
        """
        angle can be:
          - int (interpreted as "arm degrees", converted by gear_ratio)
          - AngleCmd (already in motor degrees)
        """
        motor_deg = int(angle * self.gear_ratio) 

        if self.invert:
            motor_deg = -motor_deg

        return await self._parent._move_arm_motor(self.port, motor_deg, velocity_pct)
    

class Arms:
    """
    BotArms encapsulates all arm-related motion.
    Similar in spirit to DriveBot, but focused on arm motors.
    """

    def __init__(self,
                 front_motor_port,
                 rear_motor_port,
                 *,
                 max_dps=1110,
                 front_gear_ratio=1.0, rear_gear_ratio=1.0,
                 front_invert=False, rear_invert=False):
        """
        front_motor_port : hub.port.X
        rear_motor_port  : hub.port.Y
        max_dps          : maximum motor speed in degrees/sec
        logger           : optional logging function (e.g., log)
        """
        self.logger = Logger()
        self.front_motor_port = front_motor_port
        self.rear_motor_port = rear_motor_port
        self.max_dps = int(max_dps)

        # High-level readable interfaces
        self.front = Arm(self, self.front_motor_port,
                         gear_ratio=front_gear_ratio, invert=front_invert, name="front")
        self.rear = Arm(self, self.rear_motor_port,
                        gear_ratio=rear_gear_ratio, invert=rear_invert, name="rear")
        
        self.logger.log(Logger.WARNING, self.__init__.__name__, "initialized")


    # ------------------------------------------------------------
    # Low-level helper
    # ------------------------------------------------------------
    async def _move_arm_motor(self,
                              motor_port,
                              angle_deg,
                              velocity_pct=20,
                              *,
                              accel=900,
                              decel=900,
                              tolerance_deg=1.0,
                              correction_velocity_pct=10):
        """
        Core coroutine that moves an arm motor by a relative angle.
        This is the single place where motor.run_for_degrees is used.
        """
        self.logger.log(Logger.WARNING, self._move_arm_motor.__name__)

        # Capture starting position
        start_angle = motor.relative_position(motor_port)

        # Small delay to ensure any prior reset/command settles
        await runloop.sleep_ms(10)

        # Clamp velocity percentage and convert to deg/sec
        velocity_pct = max(0, min(100, velocity_pct))
        velocity_dps = int(velocity_pct * self.max_dps / 100)

        # Execute movement
        status = await motor.run_for_degrees(
            motor_port,
            int(angle_deg),
            velocity_dps,
            stop=motor.BRAKE,
            acceleration=accel,
            deceleration=decel
        )

        # Error / status handling
        if status == motor.STALLED:
            self.logger.log(Logger.ERROR, self._move_arm_motor.__name__,
                "stalled on port {}".format(motor_port))
        elif status == motor.CANCELLED:
            self.logger.log(Logger.ERROR, self._move_arm_motor.__name__,
                "cancelled on port {}".format(motor_port))
        elif status == motor.ERROR:
            self.logger.log(Logger.ERROR, self._move_arm_motor.__name__,
                "error on port {}".format(motor_port))
        elif status == motor.DISCONNECTED:
            self.logger.log(Logger.ERROR, self._move_arm_motor.__name__,
                "disconnect on port {}".format(motor_port))

        # Capture end position and report actual movement
        end_angle = motor.relative_position(motor_port)
        actual_movement = end_angle - start_angle
        error = int(angle_deg - actual_movement)

        self.logger.log(Logger.WARNING, self._move_arm_motor.__name__,
            "requested={} actual={} start={} end={} error={}"
            .format(angle_deg, actual_movement, start_angle, end_angle, error))

        # Micro-correction if we're off by more than tolerance
        if abs(error) > int(tolerance_deg):
            corr_pct = max(5, min(40, int(correction_velocity_pct)))
            corr_dps = int(corr_pct * self.max_dps / 100)

            self.logger.log(Logger.WARNING, self._move_arm_motor.__name__,
                "micro-correct port={} corr_deg={} corr_pct={}".format(motor_port, error, corr_pct))

            await motor.run_for_degrees(
                motor_port,
                int(error),
                corr_dps,
                stop=motor.BRAKE,
                acceleration=300,
                deceleration=300
            )

        return

    # ------------------------------------------------------------
    # Public APIs (easy-to-use)
    # ------------------------------------------------------------

    async def move_front_arm(self, angle_deg, velocity_pct=50):
        """
        Move front arm by +angle_deg.
        """
        self.logger.log(Logger.WARNING, self.move_front_arm.__name__,
            "angle={}, velocity_pct={}".format(angle_deg, velocity_pct))

        return await self._move_arm_motor(
            self.front_motor_port,
            angle_deg,
            velocity_pct
        )

    async def move_rear_arm(self, angle_deg, velocity_pct=50):
        """
        Move rear arm.
        Note: rear arm direction is inverted (matches your reference).
        """
        self.logger.log(Logger.WARNING, self.move_rear_arm.__name__,
            "angle={}, velocity_pct={}".format(angle_deg, velocity_pct))

        return await self._move_arm_motor(
            self.rear_motor_port,
            -angle_deg,
            velocity_pct
        )
    
    async def _home_arm_by_stall(self,
                                motor_port,
                                *,
                                direction=1,
                                velocity_pct=10,
                                set_position=0,
                                backoff_deg=10,
                                accel=300,
                                decel=300):
        """
        Calibrate (home) an arm by rotating until the motor stalls.

        motor_port   : FRONT_MOTOR_PORT / REAR_MOTOR_PORT
        direction    : +1 or -1 (choose which way hits the mechanical stop)
        velocity_pct : slow speed to find stop gently
        timeout_ms   : safety timeout so we never spin forever
        set_position : relative position to assign at the hard stop (usually 0)
        backoff_deg  : move away from the stop after homing (reduces stress)
        """

        fn = self._home_arm_by_stall.__name__

        # Clamp direction
        direction = 1 if direction >= 0 else -1

        # Convert percent to dps
        velocity_pct = max(0, min(100, int(velocity_pct)))
        velocity_dps = int(velocity_pct * self.max_dps / 100)

        # Start moving "open-loop" toward the stop
        self.logger.log(Logger.WARNING, fn,
                   "homing start port={} dir={} vel_pct={}".format(
                       motor_port, direction, velocity_pct))

        # motor.run(motor_port, direction * velocity_dps)
        motor.run_for_degrees(self.motor_port, 360, direction * velocity_dps)
        count = 0
        while True:
            speed = motor.velocity(self.motor_port)
            if( abs(speed) < abs(direction * velocity_dps) * 0.8):
                count += 1
            else: 
                count = 0

            self.logger.log(Logger.WARNING, fn,
                    "stalled detected port={} velocity_msrd={} velocity_set={}, count={}"
                    .format(motor_port, speed, direction * velocity_dps, count))
            if count >=3:
                self.logger.log(Logger.WARNING, fn,
                        "stalled detected port={} velocity_msrd={} velocity_set={}, count={}"
                        .format(motor_port, speed, direction * velocity_dps, count))
                motor.stop(motor_port, motor.BRAKE)
                break
            await runloop.sleep_ms(10)

        motor.reset_relative_position(motor_port, int(set_position))

        # Back off slightly so we’re not pushing the hard stop
        if backoff_deg and int(backoff_deg) != 0:
            await motor.run_for_degrees(
                motor_port,
                int(-direction * abs(int(backoff_deg))),
                int(0.25 * self.max_dps),
                stop=motor.BRAKE,
                acceleration=int(accel),
                deceleration=int(decel)
            )
            motor.reset_relative_position(motor_port, int(set_position))

        return
    
    async def home_front_arm(self, *, direction=1, set_position=0):
        return await self._home_arm_by_stall(
            self.front_motor_port,
            direction=direction,
            set_position=set_position,
            backoff_deg=10
        )

    async def home_rear_arm(self, *, direction=1, set_position=0):
        return await self._home_arm_by_stall(
            self.rear_motor_port,
            direction=direction,
            set_position=set_position,
            backoff_deg=10
        )
