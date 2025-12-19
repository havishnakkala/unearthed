from botarms import *
from botdistance import *
from botdrive import *
from logger import *

# -----------------------------
# Bot: owns ports + subsystems
# -----------------------------
class Bot:
    """
    Bot is the single "hardware map" + subsystem owner.
    It wires ports into bot.drive and bot.arms so missions never hardcode ports.
    """

    def __init__(self, config):
        self.logger = Logger()
        self.cfg = dict(config)  # keep a copy

        # Validate required keys (fail early, fail loud)
        required = [
            "DRIVE_LEFT_PORT", "DRIVE_RIGHT_PORT", "DRIVE_PAIR_ID", "WHEEL_DIAM_MM",
            "FRONT_ARM_PORT", "REAR_ARM_PORT", "ARM_MAX_DPS",
            "FRONT_GEAR_RATIO", "REAR_GEAR_RATIO", "FRONT_ARM_INVERT", "REAR_ARM_INVERT",
            "LEFT_COLOR_SENSOR_PORT"
        ]
        missing = [k for k in required if k not in self.cfg]
        if missing:
            raise ValueError("Bot config missing keys: {}".format(", ".join(missing)))

        # Create subsystems
        self.drive = Drive( 
            self.cfg["DRIVE_LEFT_PORT"], 
            self.cfg["DRIVE_RIGHT_PORT"], 
            self.cfg["DRIVE_PAIR_ID"],
            wheel_diameter_mm=self.cfg["WHEEL_DIAM_MM"],
            left_color=self.cfg["LEFT_COLOR_SENSOR_PORT"],
            right_color=self.cfg["RIGHT_COLOR_SENSOR_PORT"]
        )

        self.arms = Arms( 
            self.cfg["FRONT_ARM_PORT"], 
            self.cfg["REAR_ARM_PORT"],
            max_dps=self.cfg["ARM_MAX_DPS"],
            front_gear_ratio=self.cfg["FRONT_GEAR_RATIO"], 
            rear_gear_ratio=self.cfg["REAR_GEAR_RATIO"],
            front_invert=self.cfg["FRONT_ARM_INVERT"],
            rear_invert=self.cfg["REAR_ARM_INVERT"]
        )

        self.rear_clearance = DistanceSensor(self.cfg["DISTANCE_SENSOR_PORT"],
            acc_window=20, acc_interval_ms=50, acc_timeout_ms=1000)

        self.logger.log(Logger.INFO, self.__init__.__name__, "initialized")

    def reset_yaw(self, value=0):
        hub.motion_sensor.reset_yaw(int(value))
        self.logger.log(Logger.WARN, self.reset_yaw.__name__, "yaw reset {}".format(value))

    async def reset_for_run(self):
        self.reset_yaw(0)

    def dump_config(self):
        keys = sorted(self.cfg.keys())
        for k in keys:
            self.logger.log(Logger.INFO, self.dump_config.__name__, "{}={}".format(k, self.cfg[k]))