import motor
import runloop

from logger import *
logger = Logger()

class BotArms:
    """
    BotArms encapsulates all arm-related motion.
    Similar in spirit to DriveBot, but focused on arm motors.
    """

    def __init__(self,
                 front_motor_port,
                 rear_motor_port,
                 *,
                 max_dps,
                 verbose=False):
        """
        front_motor_port : hub.port.X
        rear_motor_port  : hub.port.Y
        max_dps          : maximum motor speed in degrees/sec
        logger           : optional logging function (e.g., log)
        """

        self.front_motor_port = front_motor_port
        self.rear_motor_port = rear_motor_port
        self.max_dps = int(max_dps)
        logger.log(Logger.WARNING, self.__init__.__name__, "initialized")

    # ------------------------------------------------------------
    # Low-level helper
    # ------------------------------------------------------------

    async def _move_arm_motor(self,
                              motor_port,
                              angle_deg,
                              velocity_pct=50,
                              *,
                              accel=800,
                              decel=800):
        """
        Core coroutine that moves an arm motor by a relative angle.
        This is the single place where motor.run_for_degrees is used.
        """
        logger.log(Logger.INFO, self._move_arm_motor.__name__)

        # Capture starting position
        start_angle = motor.relative_position(motor_port)

        # Small delay to ensure any prior reset/command settles
        await runloop.sleep_ms(100)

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
            logger.log(Logger.ERROR, self._move_arm_motor.__name__,
                "stalled on port {}".format(motor_port))
        elif status == motor.CANCELLED:
            logger.log(Logger.ERROR, self._move_arm_motor.__name__,
                "cancelled on port {}".format(motor_port))
        elif status == motor.ERROR:
            logger.log(Logger.ERROR, self._move_arm_motor.__name__,
                "error on port {}".format(motor_port))
        elif status == motor.DISCONNECTED:
            logger.log(Logger.ERROR, self._move_arm_motor.__name__,
                "disconnect on port {}".format(motor_port))

        # Capture end position and report actual movement
        end_angle = motor.relative_position(motor_port)
        actual_movement = end_angle - start_angle

        logger.log(Logger.WARNING, self._move_arm_motor.__name__,
            "requested=", angle_deg,
            "actual=", actual_movement,
            "start=", start_angle,
            "end=", end_angle)

        return status

    # ------------------------------------------------------------
    # Public APIs (easy-to-use)
    # ------------------------------------------------------------

    async def move_front_arm(self, angle_deg, velocity_pct=50):
        """
        Move front arm by +angle_deg.
        """
        logger.log(Logger.WARNING, self.move_front_arm.__name__,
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
        logger.log(Logger.WARNING, self.move_rear_arm.__name__,
            "angle={}, velocity_pct={}".format(angle_deg, velocity_pct))

        return await self._move_arm_motor(
            self.rear_motor_port,
            -angle_deg,
            velocity_pct
        )
