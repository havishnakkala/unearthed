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

        Arm1Port = portFromLetter(config["Arm1Port"])
        Arm2Port = portFromLetter(config["Arm2Port"])

        # ---- Pair wheel motors (PAIR_1) ----
        motor_pair.pair(motor_pair.PAIR_1, leftWheelPort, rightWheelPort)

        # ---- Sensors ----
        sensors = RobotSensors(leftWheelPort, rightWheelPort, leftColorPort, rightColorPort)

        # ---- Create DriveBot ----
        drive = DriveBot(
            PairId=motor_pair.PAIR_1,
            Sensors=sensors,
            WheelDiameterMm=config["WheelDiameterMm"],
            MotorType=config["DriveMotorType"],
            BlackThreshold=config["BlackThreshold"],
            WhiteThreshold=config["WhiteThreshold"],
            PrintDebug=config.get("PrintDebug", False)
        )

        # ---- Create ArmBot ----
        arms = ArmBot(
            Arm1Port=Arm1Port,
            Arm1MotorType=config["Arm1MotorType"],
            Arm1GearRatio=config.get("Arm1GearRatio", 1.0),
            Arm2Port=Arm2Port,
            Arm2MotorType=config["Arm2MotorType"],
            Arm2GearRatio=config.get("Arm2GearRatio", 1.0),
            PrintDebug=config.get("PrintDebug", False)
        )

        return RobotRig(sensors=sensors, drive=drive, arms=arms)

    def start_background_tasks(self):
        pass
        """
        Start both FSM loops.
        Must be called once before missions post actions.
        """
        # self._driveTask = runloop.create_task(self.drive.UpdateForever())
        # self._armsTask = runloop.create_task(self.arms.UpdateForever())
