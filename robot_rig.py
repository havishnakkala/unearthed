# =========================
# robot_rig.py  (NEW FILE)
# =========================
import runloop
import motor_pair

from sensors import *
from drive_bot import *
from arms_bot import *
from robot_config import *

class RobotRig:
    """
    RobotRig is the "robot builder".

    It does all the wiring:
      - converts port letters to real ports
      - pairs wheel motors
      - creates Sensors, DriveBot, ArmBot
      - starts background FSM tasks

    Kids can use it like:
      rig = RobotRig.FromConfig(RobotConfig)
      rig.start_background_tasks()
      await MissionRun(rig.drive, rig.arms)
    """

    def __init__(self, *, sensors, drive, arms):
        self.sensors = sensors
        self.drive = drive
        self.arms = arms

        # We save task handles (optional, but nice for debugging)
        self._driveTask = None
        self._armsTask = None

    @staticmethod
    def FromConfig(config):
        """
        Create a RobotRig from RobotConfig dictionary.
        """

        # ---- Convert letters to ports ----
        leftWheelPort = portFromLetter(config["LeftWheelPort"])
        rightWheelPort = portFromLetter(config["RightWheelPort"])

        leftColorPort = portFromLetter(config["LeftColorSensorPort"])
        rightColorPort = portFromLetter(config["RightColorSensorPort"])
        frontDistancePort = portFromLetter(config.get("FrontDistanceSensorPort", None))

        primaryArmPort = portFromLetter(config["PrimaryArmPort"])
        secondaryArmPort = portFromLetter(config["SecondaryArmPort"])

        # ---- Pair wheel motors (PAIR_1) ----
        motor_pair.pair(motor_pair.PAIR_1, leftWheelPort, rightWheelPort)

        # ---- Sensors ----
        sensors = SensorHub(
            leftWheelPort, rightWheelPort, leftColorPort, rightColorPort,
            FrontDistancePort=frontDistancePort,
            SampleIntervalMs=config.get("SensorSampleIntervalMs", SensorHub.DEFAULT_SAMPLE_INTERVAL_MS),
            PrintDebug=config.get("PrintDebug", False)
        )

        # ---- Create DriveBot ----
        drive = DriveBot(
            PairId=motor_pair.PAIR_1,
            Sensors=sensors,
            WheelDiameterMm=config["WheelDiameterMm"],
            MotorType=config["DriveMotorType"],
            BlackThreshold=config["BlackThreshold"],
            WhiteThreshold=config["WhiteThreshold"],
            LeftWheelPolarity=config.get("LeftWheelPolarity", 1),
            RightWheelPolarity=config.get("RightWheelPolarity", 1),
            PrintDebug=config.get("PrintDebug", False)
        )

        # ---- Create ArmBot ----
        arms = ArmBot(
            PrimaryArmPort=primaryArmPort,
            PrimaryArmMotorType=config["PrimaryArmMotorType"],
            PrimaryArmGearRatio=config.get("PrimaryArmGearRatio", 1.0),
            SecondaryArmPort=secondaryArmPort,
            SecondaryArmMotorType=config["SecondaryArmMotorType"],
            SecondaryArmGearRatio=config.get("SecondaryArmGearRatio", 1.0),
            PrintDebug=config.get("PrintDebug", False)
        )

        return RobotRig(sensors=sensors, drive=drive, arms=arms)
