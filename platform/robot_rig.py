# =========================
# robot_rig.py  (NEW FILE)
# =========================
import runloop
import motor_pair
import motor

from platform.sensors import *
from platform.drive_bot import *
from platform.arms_bot import *
from platform.robot_config import *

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

    def emergencyStop(self):
        """Best-effort fail-safe stop; safe to call during partial failures."""
        errors = []
        try:
            self.drive.emergencyStop()
        except Exception as exc:
            errors.append(("drive", exc))
        try:
            self.arms.emergencyStop()
        except Exception as exc:
            errors.append(("arms", exc))
        return errors

    @staticmethod
    def _validateConfig(config):
        leftWheelPolarity = int(config.get("LeftWheelPolarity", 1))
        rightWheelPolarity = int(config.get("RightWheelPolarity", 1))
        if leftWheelPolarity not in (-1, 1) or rightWheelPolarity not in (-1, 1):
            raise ValueError("wheel polarities must be -1 or 1")
        if leftWheelPolarity != rightWheelPolarity:
            raise ValueError("motor_pair wheel polarities must match for straight motion")

        rightTurnYawSign = int(config.get("RightTurnYawSign", 1))
        if rightTurnYawSign not in (-1, 1):
            raise ValueError("RightTurnYawSign must be -1 or 1")

        roles = (
            ("LeftWheelPort", "motor", True),
            ("RightWheelPort", "motor", True),
            ("PrimaryArmPort", "motor", True),
            ("SecondaryArmPort", "motor", True),
            ("LeftColorSensorPort", "color", False),
            ("RightColorSensorPort", "color", False),
            ("FrontDistanceSensorPort", "distance", False),
        )
        used = {}
        validLetters = ("A", "B", "C", "D", "E", "F")

        for key, expectedType, required in roles:
            letter = config.get(key, None)
            if letter is None:
                if required:
                    raise ValueError("{} is required".format(key))
                continue
            if letter not in validLetters:
                raise ValueError("{} has invalid port {}".format(key, repr(letter)))
            if letter in used:
                raise ValueError("port {} assigned to {} and {}".format(
                    letter, used[letter], key))
            used[letter] = key

            port = portFromLetter(letter)
            try:
                if expectedType == "motor":
                    motor.relative_position(port)
                elif expectedType == "color":
                    color_sensor.reflection(port)
                else:
                    distance_sensor.distance(port)
            except Exception as exc:
                raise ValueError("{} port {} expected {}: {}".format(
                    key, letter, expectedType, repr(exc)))

    @staticmethod
    def FromConfig(config):
        """
        Create a RobotRig from RobotConfig dictionary.
        """

        print("RIG 010 VALIDATE BEGIN")
        RobotRig._validateConfig(config)
        print("RIG 015 VALIDATE OK")

        # ---- Convert letters to ports ----
        print("RIG 016 PORTS BEGIN")
        leftWheelPort = portFromLetter(config["LeftWheelPort"])
        rightWheelPort = portFromLetter(config["RightWheelPort"])

        leftColorPort = portFromLetter(config["LeftColorSensorPort"])
        rightColorPort = portFromLetter(config["RightColorSensorPort"])
        frontDistancePort = portFromLetter(config.get("FrontDistanceSensorPort", None))

        primaryArmPort = portFromLetter(config["PrimaryArmPort"])
        secondaryArmPort = portFromLetter(config["SecondaryArmPort"])
        print("RIG 019 PORTS OK wheels={}/{} arms={}/{}".format(
            config["LeftWheelPort"], config["RightWheelPort"],
            config["PrimaryArmPort"], config["SecondaryArmPort"]))

        # ---- Pair wheel motors (PAIR_1) ----
        print("RIG 020 PAIR BEGIN left={} right={}".format(
            config["LeftWheelPort"], config["RightWheelPort"]))
        motor_pair.pair(motor_pair.PAIR_1, leftWheelPort, rightWheelPort)
        print("RIG 029 PAIR OK")

        # ---- Sensors ----
        print("RIG 030 SENSORS BEGIN")
        sensors = SensorHub(
            leftWheelPort, rightWheelPort, leftColorPort, rightColorPort,
            FrontDistancePort=frontDistancePort,
            SampleIntervalMs=config.get("SensorSampleIntervalMs", SensorHub.DEFAULT_SAMPLE_INTERVAL_MS),
            PrintDebug=config.get("PrintDebug", False)
        )
        print("RIG 039 SENSORS OK")

        # ---- Create DriveBot ----
        print("RIG 040 DRIVE BEGIN")
        drive = DriveBot(
            PairId=motor_pair.PAIR_1,
            Sensors=sensors,
            WheelDiameterMm=config["WheelDiameterMm"],
            MotorType=config["DriveMotorType"],
            BlackThreshold=config["BlackThreshold"],
            WhiteThreshold=config["WhiteThreshold"],
            WheelCenterSpacingMm=config.get("WheelCenterSpacingMm"),
            ColorSensorCenterSpacingMm=config.get("ColorSensorCenterSpacingMm"),
            ColorSensorAxleOffsetMm=config.get("ColorSensorAxleOffsetMm"),
            ColorSensorForeAftMismatchMm=config.get("ColorSensorForeAftMismatchMm", 0),
            LeftBlackReflection=config.get("LeftBlackReflection"),
            LeftWhiteReflection=config.get("LeftWhiteReflection"),
            LeftBoundaryReflection=config.get("LeftBoundaryReflection"),
            RightBlackReflection=config.get("RightBlackReflection"),
            RightWhiteReflection=config.get("RightWhiteReflection"),
            RightBoundaryReflection=config.get("RightBoundaryReflection"),
            LineSquareConfig=config.get("LineSquare", {}),
            LeftWheelPolarity=config.get("LeftWheelPolarity", 1),
            RightWheelPolarity=config.get("RightWheelPolarity", 1),
            RightTurnYawSign=config.get("RightTurnYawSign", 1),
            PrintDebug=config.get("PrintDebug", False)
        )
        print("RIG 049 DRIVE OK")

        # ---- Create ArmBot ----
        print("RIG 050 ARMS BEGIN")
        arms = ArmBot(
            PrimaryArmPort=primaryArmPort,
            PrimaryArmMotorType=config["PrimaryArmMotorType"],
            PrimaryArmGearRatio=config.get("PrimaryArmGearRatio", 1.0),
            SecondaryArmPort=secondaryArmPort,
            SecondaryArmMotorType=config["SecondaryArmMotorType"],
            SecondaryArmGearRatio=config.get("SecondaryArmGearRatio", 1.0),
            PrintDebug=config.get("PrintDebug", False)
        )
        print("RIG 059 ARMS OK")

        print("RIG 090 BUILD OK")
        return RobotRig(sensors=sensors, drive=drive, arms=arms)


print("BOOT PLATFORM robot_rig.py LOADED | modified __SOURCE_MODIFIED_UTC__")
