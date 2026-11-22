# =========================
# drive_bot.py  (WHEELS)
# =========================
import runloop
import motor_pair
import motor
import math
from hub import button

from platform.math_utils import *
# The single-file SPIKE assembler may preload PID but leave this nested import
# in the generated program. Import only when this module is running standalone.
try:
    PID
except NameError:
    from platform.pid import *
from platform.motion_profile import *

class DriveBot:
    """
    DriveBot: controls wheels with a queue + FSM.
    """
    global log

    MotorMaxRatingDegPerSec = {"Small": 660, "Medium": 1110, "Large": 1050}

    StopModeMap = {
        "Coast": motor.COAST,
        "Brake": motor.BRAKE,
        "Hold": motor.HOLD,
        "Continue": motor.CONTINUE,
        "SmartCoast": motor.SMART_COAST,
        "SmartBrake": motor.SMART_BRAKE
    }

    ACTIONS = [
        "CalibrateMode",
        "DriveGyroDistance",
        "DriveArc",
        "TurnSpin",
        "TurnPivot",
        "WallSquareUp",
        "LineSquareUpDual",
        "JoinLineSingle",
        "FollowLineForDistance",
        "FollowLineUntilColorChange"
    ]

    def __init__(self, *, PairId, Sensors, WheelDiameterMm, MotorType, BlackThreshold, WhiteThreshold,
                 WheelCenterSpacingMm=None, ColorSensorCenterSpacingMm=None,
                 ColorSensorAxleOffsetMm=None, ColorSensorForeAftMismatchMm=0,
                 LeftBlackReflection=None, LeftWhiteReflection=None, LeftBoundaryReflection=None,
                 RightBlackReflection=None, RightWhiteReflection=None, RightBoundaryReflection=None,
                 LineSquareConfig=None,
                 LeftWheelPolarity=1, RightWheelPolarity=1, RightTurnYawSign=1,
                 PrintDebug=False):
        self.pairId = PairId
        self.sensors = Sensors
        self.wheelDiameterMm = float(WheelDiameterMm)
        self.wheelCenterSpacingMm = None if WheelCenterSpacingMm is None else float(WheelCenterSpacingMm)
        self.colorSensorCenterSpacingMm = None if ColorSensorCenterSpacingMm is None else float(ColorSensorCenterSpacingMm)
        self.colorSensorAxleOffsetMm = None if ColorSensorAxleOffsetMm is None else float(ColorSensorAxleOffsetMm)
        self.colorSensorForeAftMismatchMm = float(ColorSensorForeAftMismatchMm)
        self.leftBlackReflection = None if LeftBlackReflection is None else float(LeftBlackReflection)
        self.leftWhiteReflection = None if LeftWhiteReflection is None else float(LeftWhiteReflection)
        self.leftBoundaryReflection = None if LeftBoundaryReflection is None else float(LeftBoundaryReflection)
        self.rightBlackReflection = None if RightBlackReflection is None else float(RightBlackReflection)
        self.rightWhiteReflection = None if RightWhiteReflection is None else float(RightWhiteReflection)
        self.rightBoundaryReflection = None if RightBoundaryReflection is None else float(RightBoundaryReflection)
        lineSquare = LineSquareConfig if isinstance(LineSquareConfig, dict) else {}
        self.lineSquareApproachPercent = float(lineSquare.get("ApproachSpeedPercent", 6))
        self.lineSquareDebounceSamples = max(1, int(lineSquare.get("DebounceSamples", 1)))
        self.lineSquareLockAccelDegPerSec2 = max(1, int(lineSquare.get("LockAccelDegPerSec2", 2200)))
        self.lineSquareSearchTimeoutMs = max(1, int(lineSquare.get("SearchTimeoutMs", 3000)))
        self.lineSquareAlignTimeoutMs = max(1, int(lineSquare.get("AlignTimeoutMs", 3000)))
        self.lineSquareReflectionTolerance = max(0.0, float(lineSquare.get("ReflectionTolerance", 3.0)))
        self.lineSquareCorrectionKp = max(0.0, float(lineSquare.get("CorrectionKp", 2.0)))
        self.lineSquareCorrectionMinPercent = max(0.0, float(lineSquare.get("CorrectionMinPercent", 6.0)))
        self.lineSquareCorrectionMaxPercent = max(
            self.lineSquareCorrectionMinPercent, float(lineSquare.get("CorrectionMaxPercent", 7.0)))
        self.lineSquareCorrectionPulseMs = max(1, int(lineSquare.get("CorrectionPulseMs", 70)))
        self.lineSquareCorrectionPulseMinMs = max(1, min(
            self.lineSquareCorrectionPulseMs, int(lineSquare.get("CorrectionPulseMinMs", 25))))
        self.lineSquareCorrectionFullPulseError = max(
            self.lineSquareReflectionTolerance,
            float(lineSquare.get("CorrectionFullPulseError", 20.0)))
        self.lineSquareInitialSettleMs = max(0, int(lineSquare.get("InitialSettleMs", 100)))
        self.lineSquareMeasurementSettleMs = max(0, int(lineSquare.get("MeasurementSettleMs", 60)))
        self.lineSquareStableSamples = max(1, int(lineSquare.get("StableSamples", 4)))

        # These calibrate motor_pair's logical wheel velocities. Do not copy
        # raw motor.run signs from port_scan.py into these values.
        self.leftPolarity = int(LeftWheelPolarity)
        self.rightPolarity = int(RightWheelPolarity)
        self.rightTurnYawSign = int(RightTurnYawSign)
        if self.rightTurnYawSign not in (-1, 1):
            raise ValueError("RightTurnYawSign must be -1 or 1")

        self.blackThreshold = int(BlackThreshold)
        self.whiteThreshold = int(WhiteThreshold)

        self.printDebug = bool(PrintDebug)
        self.ratedMaxDegPerSec = self.MotorMaxRatingDegPerSec.get(MotorType, 1050)

        # queue and status tracking
        self._queue = []
        self._nextActionId = 1
        self._actionStatus = {}
        self._terminalStatuses = ("Done", "Timeout", "Stalled", "WrongDirection", "SensorInvalid", "Fault")

        # current action
        self._currentActionId = None
        self._stateName = "Idle"
        self._stateArgs = None
        self._stateStartMs = nowMs()

        # controllers
        self._yawPid = None
        self._speedProfile = None
        self._lineKp = 0.9

        # stall tracking
        self._stallLastLeftDeg = 0.0
        self._stallLastRightDeg = 0.0
        self._lastStallCheckMs = nowMs()
        self._lastStallYawDeg = 0.0
        self._turnSettleStartMs = None
        self._turnLastAbsError = None
        self._turnWrongDirectionStartMs = None

        self._tickSeconds = 0.02


    # ---- public API ----
    def post(self, *, Action, **Args):
        if Action not in self.ACTIONS:
            raise ValueError("Unknown Drive Action: " + str(Action))

        actionId = self._nextActionId
        self._nextActionId += 1

        self._queue.append({"ActionId": actionId, "Action": Action, "Args": Args})
        self._actionStatus[actionId] = "Queued"

        if self.printDebug:
            log.debug("drv", "DRIVE POST:", actionId, Action)

        return actionId


    async def wait(self, actionId):
        while self._actionStatus.get(actionId, None) not in self._terminalStatuses:
            await runloop.sleep_ms(20)


    async def wait_all(self):
        while True:
            allDone = True
            for status in self._actionStatus.values():
                if status not in self._terminalStatuses:
                    allDone = False
                    break
            if allDone:
                return
            await runloop.sleep_ms(20)


    def status(self, actionId):
        return self._actionStatus.get(actionId, None)


    async def task(self):
        while True:
            self._updateOneTick()
            await runloop.sleep_ms(20)

    def emergencyStop(self, status="Fault"):
        motor_pair.stop(self.pairId, stop=motor.BRAKE)
        if self._currentActionId is not None:
            self._actionStatus[self._currentActionId] = status
        for item in self._queue:
            self._actionStatus[item["ActionId"]] = status
        self._queue = []
        self._currentActionId = None
        self._stateName = "Idle"
        self._stateArgs = None


    # ---- internal helpers ----
    def _percentToDegPerSec(self, percent):
        return self.ratedMaxDegPerSec * (float(percent) / 100.0)


    def _stopModeValue(self, stopModeName):
        return self.StopModeMap.get(stopModeName, motor.BRAKE)


    def _moveTank(self, leftSpeed, rightSpeed, acceleration):
        motor_pair.move_tank(
            self.pairId,
            int(leftSpeed * self.leftPolarity),
            int(rightSpeed * self.rightPolarity),
            acceleration=int(acceleration)
        )

    def _moveSpinTurn(self, turnSpeed, acceleration):
        physicalRightSpeed = turnSpeed * self.rightTurnYawSign
        self._moveTank(physicalRightSpeed, -physicalRightSpeed, acceleration)

    def _movePivotTurn(self, turnSpeed, side, acceleration):
        physicalRightSpeed = turnSpeed * self.rightTurnYawSign
        if side == "Left":
            self._moveTank(0, -physicalRightSpeed, acceleration)
        else:
            self._moveTank(physicalRightSpeed, 0, acceleration)

    def _moveSteered(self, forwardSpeed, steeringPercent, acceleration):
        steering = clamp(float(steeringPercent), -100.0, 100.0) / 100.0
        if steering > 0:
            leftSpeed = forwardSpeed
            rightSpeed = forwardSpeed * (1.0 - steering)
        else:
            leftSpeed = forwardSpeed * (1.0 + steering)
            rightSpeed = forwardSpeed
        self._moveTank(leftSpeed, rightSpeed, acceleration)


    def _distanceDegAbsolute(self):
        """
        Distance traveled (degrees) ignoring direction.
        Good for "Drive forward 400mm" even if wheels count opposite signs.
        """
        left = abs(self.sensors.leftWheelDeg())
        right = abs(self.sensors.rightWheelDeg())
        return (left + right) / 2.0


    def _resetStallDistanceBaseline(self):
        """
        Save the CURRENT wheel positions so later we can measure how much
        the wheels moved since the last stall check.
        """
        self._stallLastLeftDeg = self.sensors.leftWheelDeg()
        self._stallLastRightDeg = self.sensors.rightWheelDeg()
        self._lastStallCheckMs = nowMs()


    def _stallProgressDegSinceBaseline(self):
        """
        How much the wheels rotated since the last baseline save.
        Uses absolute delta for each wheel, then averages them.
        This works even if one wheel encoder goes negative.
        """
        leftNow = self.sensors.leftWheelDeg()
        rightNow = self.sensors.rightWheelDeg()

        leftProgress = abs(leftNow - self._stallLastLeftDeg)
        rightProgress = abs(rightNow - self._stallLastRightDeg)

        averageProgress = (leftProgress + rightProgress) / 2.0
        return averageProgress, leftProgress, rightProgress


    def _resolveYaw(self, targetYaw):
        # NOTE: this assumes sensors.yawDeg() returns deci-degrees.
        if isinstance(targetYaw, (int, float)):
            return float(targetYaw) * 10.0
        if targetYaw == "Keep":
            return float(self.sensors.yawDeg())
        if isinstance(targetYaw, str) and targetYaw.startswith("Add:"):
            add = float(targetYaw.split(":")[1]) * 10.0
            return float(self.sensors.yawDeg()) + add
        if isinstance(targetYaw, str) and targetYaw.startswith("Set:"):
            return float(targetYaw.split(":")[1]) * 10.0
        return float(self.sensors.yawDeg())

    def _stallEnabled(self):
        stall = self._stateArgs.get("Stall", {})
        return bool(stall.get("Enable", False))

    def _stallCheckDistance(self, commandedSpeedDegPerSec):
        """
        Stall detection for driving:
        - We commanded a meaningful speed
        - After checkEveryMs, wheels did NOT rotate enough
        """
        if not self._stallEnabled():
            return False

        stall = self._stateArgs.get("Stall", {})
        checkEveryMs = int(stall.get("CheckEveryMs", 250))
        minProgressDeg = float(stall.get("MinProgressDeg", 10))
        minCommand = float(stall.get("MinCommandDegPerSec", 150))
        startupGraceMs = int(stall.get("StartupGraceMs", 0))

        if elapsedMs(self._stateStartMs) < startupGraceMs:
            self._resetStallDistanceBaseline()
            return False

        # If we are barely commanding anything, do NOT do stall detection
        if abs(commandedSpeedDegPerSec) < minCommand:
            return False

        # Time gate FIRST (prevents elapsedMs=0 false stall)
        dt = elapsedMs(self._lastStallCheckMs)
        if dt < checkEveryMs:
            return False

        avgProgress, leftProgress, rightProgress = self._stallProgressDegSinceBaseline()
        isStalled = avgProgress < minProgressDeg

        self._resetStallDistanceBaseline()

        if isStalled:
            log.warn("drv", "StallCheck : cmd=", commandedSpeedDegPerSec,
                     "dtMs=", dt,
                     "avgProgress=", avgProgress,
                     "leftProgress=", leftProgress,
                     "rightProgress=", rightProgress,
                     "leftNow=", self.sensors.leftWheelDeg(),
                     "rightNow=", self.sensors.rightWheelDeg())
            return True

        return False

    def _stallCheckYaw(self, commandedTurnDegPerSec):
        if not self._stallEnabled():
            return False

        stall = self._stateArgs.get("Stall", {})
        graceMs = int(stall.get("GraceMs", 700))
        if elapsedMs(self._stateStartMs) < graceMs:
            return False

        checkEveryMs = int(stall.get("CheckEveryMs", 250))
        minYawChangeDeg = float(stall.get("MinYawChangeDeg", 1))
        minCommand = float(stall.get("MinCommandDegPerSec", 180))

        if abs(commandedTurnDegPerSec) < minCommand:
            return False
        if elapsedMs(self._lastStallCheckMs) < checkEveryMs:
            return False

        yawNow = self.sensors.yawDeg()
        yawChange = abs(wrapDeg(yawNow - self._lastStallYawDeg))

        self._lastStallYawDeg = yawNow
        self._lastStallCheckMs = nowMs()

        return yawChange < (minYawChangeDeg * 10.0)

    # ---- FSM start/finish ----
    def _startAction(self, actionId, actionName, args):
        self._currentActionId = actionId
        self._actionStatus[actionId] = "Running"

        self._stateName = actionName
        self._stateArgs = dict(args)
        self._stateStartMs = nowMs()

        self._resetStallDistanceBaseline()
        self._lastStallYawDeg = self.sensors.yawDeg()

        if self.printDebug:
            log.info("drv", "DRIVE START:", actionId, actionName)

        # setup states
        if actionName == "DriveGyroDistance":
            self._setupDriveGyroDistance()
        elif actionName == "DriveArc":
            self._setupDriveArc()
        elif actionName == "TurnSpin":
            self._setupTurnSpin()
        elif actionName == "TurnPivot":
            self._setupTurnPivot()
        elif actionName == "FollowLineForDistance":
            self._setupFollowLineForDistance()
        elif actionName == "FollowLineUntilColorChange":
            self._setupFollowLineUntilColorChange()
        elif actionName == "LineSquareUpDual":
            self._stateArgs["_LeftCount"] = 0
            self._stateArgs["_RightCount"] = 0
            self._stateArgs["_LeftArmed"] = False
            self._stateArgs["_RightArmed"] = False
            self._stateArgs["_LeftWasDone"] = False
            self._stateArgs["_RightWasDone"] = False
            self._stateArgs["_FirstLockMs"] = None
            self._stateArgs["_AlignStableCount"] = 0
            self._stateArgs["_AlignPulseStartMs"] = None
            self._stateArgs["_AlignSettleStartMs"] = None
            self._stateArgs["_AlignSettleDurationMs"] = 0
            self._stateArgs["_AlignPulseLeftSpeed"] = 0
            self._stateArgs["_AlignPulseRightSpeed"] = 0
            self._stateArgs["_AlignPulseLeftMs"] = 0
            self._stateArgs["_AlignPulseRightMs"] = 0
            self._stateArgs["_LastDiagnosticMs"] = self._stateStartMs
            sharedEdge = self._stateArgs.get("EdgeThreshold")
            defaultEdge = (self.blackThreshold + self.whiteThreshold) / 2.0
            leftEdge = self._stateArgs.get(
                "LeftEdgeThreshold", sharedEdge if sharedEdge is not None else
                (self.leftBoundaryReflection if self.leftBoundaryReflection is not None else defaultEdge))
            rightEdge = self._stateArgs.get(
                "RightEdgeThreshold", sharedEdge if sharedEdge is not None else
                (self.rightBoundaryReflection if self.rightBoundaryReflection is not None else defaultEdge))
            self._stateArgs["_LeftEdgeThreshold"] = float(leftEdge)
            self._stateArgs["_RightEdgeThreshold"] = float(rightEdge)
            log.warn("drv", "LineSquare SETUP",
                     "id=", actionId,
                     "color=", self._stateArgs.get("LineColor", "Black"),
                     "black=", self.blackThreshold,
                     "white=", self.whiteThreshold,
                     "leftEdge=", self._stateArgs["_LeftEdgeThreshold"],
                     "rightEdge=", self._stateArgs["_RightEdgeThreshold"],
                     "speedPct=", self._stateArgs.get(
                         "ApproachSpeedPercent", self.lineSquareApproachPercent),
                     "debounce=", self._stateArgs.get(
                         "DebounceSamples", self.lineSquareDebounceSamples),
                     "lockAccel=", self._stateArgs.get(
                         "LockAccelDegPerSec2", self.lineSquareLockAccelDegPerSec2),
                     "searchTimeoutMs=", self._stateArgs.get(
                         "TimeoutMs", self.lineSquareSearchTimeoutMs),
                     "alignTimeoutMs=", self._stateArgs.get(
                         "AlignTimeoutMs", self.lineSquareAlignTimeoutMs),
                     "correctionKp=", self._stateArgs.get(
                         "CorrectionKp", self.lineSquareCorrectionKp),
                     "correctionPct=", self._stateArgs.get(
                         "CorrectionMinPercent", self.lineSquareCorrectionMinPercent),
                     "/", self._stateArgs.get(
                         "CorrectionMaxPercent", self.lineSquareCorrectionMaxPercent),
                     "pulseMs=", self._stateArgs.get(
                         "CorrectionPulseMs", self.lineSquareCorrectionPulseMs),
                     "pulseMinMs=", self._stateArgs.get(
                         "CorrectionPulseMinMs", self.lineSquareCorrectionPulseMinMs),
                     "initialSettleMs=", self._stateArgs.get(
                         "InitialSettleMs", self.lineSquareInitialSettleMs),
                     "settleMs=", self._stateArgs.get(
                         "MeasurementSettleMs", self.lineSquareMeasurementSettleMs),
                     "tolerance=", self._stateArgs.get(
                         "ReflectionTolerance", self.lineSquareReflectionTolerance),
                     "stableSamples=", self._stateArgs.get(
                         "StableSamples", self.lineSquareStableSamples),
                     "leftPolarity=", self.leftPolarity,
                     "rightPolarity=", self.rightPolarity,
                     "leftAttached=", self.sensors.leftLightAttached,
                     "rightAttached=", self.sensors.rightLightAttached)
        elif actionName == "JoinLineSingle":
            self._stateArgs["_EdgeStableCount"] = 0
        elif actionName == "CalibrateMode":
            self._stateArgs["_LastPrintMs"] = self._stateStartMs
            self.sensors.resetWheelEncoders()

    def _finishAction(self, status="Done"):
        stopModeName = self._stateArgs.get("StopMode", "Brake") if self._stateArgs else "Brake"
        motor_pair.stop(self.pairId, stop=self._stopModeValue(stopModeName))

        if self._currentActionId is not None:
            self._actionStatus[self._currentActionId] = status

        if self.printDebug:
            log.debug("drv", "DRIVE DONE:", self._currentActionId, self._stateName, "status=", status)

        self._currentActionId = None
        self._stateName = "Idle"
        self._stateArgs = None

    # ---- FSM tick ----
    def _updateOneTick(self):
        if self._stateName == "Idle":
            if self._queue:
                item = self._queue.pop(0)
                self._startAction(item["ActionId"], item["Action"], item["Args"])
            return

        if self._stateName == "CalibrateMode":
            self._tickCalibrateMode()
        elif self._stateName == "DriveGyroDistance":
            self._tickDriveGyroDistance()
        elif self._stateName == "DriveArc":
            self._tickDriveArc()
        elif self._stateName == "TurnSpin":
            self._tickTurnSpin()
        elif self._stateName == "TurnPivot":
            self._tickTurnPivot()
        elif self._stateName == "WallSquareUp":
            self._tickWallSquareUp()
        elif self._stateName == "LineSquareUpDual":
            self._tickLineSquareUpDual()
        elif self._stateName == "JoinLineSingle":
            self._tickJoinLineSingle()
        elif self._stateName == "FollowLineForDistance":
            self._tickFollowLineForDistance()
        elif self._stateName == "FollowLineUntilColorChange":
            self._tickFollowLineUntilColorChange()
        else:
            self._finishAction()

    # ---- Drive: CalibrateMode ----
    def _tickCalibrateMode(self):
        durationMs = int(self._stateArgs.get("DurationMs", 8000))
        printEveryMs = int(self._stateArgs.get("PrintEveryMs", 200))
        title = self._stateArgs.get("Title", "CalibrateMode")

        if button.pressed(button.LEFT):
            log.warn("drv", "CalibrateMode stopped early (left button).")
            self._finishAction()
            return

        if elapsedMs(self._stateStartMs) > durationMs:
            self._finishAction()
            return

        if elapsedMs(self._stateArgs["_LastPrintMs"]) >= printEveryMs:
            self._stateArgs["_LastPrintMs"] = nowMs()
            print("==", title, "==")
            log.warn("drv",
                     "LeftLight:", self.sensors.leftLight(),
                     "RightLight:", self.sensors.rightLight(),
                     "YawDeg:", self.sensors.yawDeg(),
                     "LeftWheelDeg:", self.sensors.leftWheelDeg(),
                     "RightWheelDeg:", self.sensors.rightWheelDeg())

    # ---- Drive: DriveGyroDistance ----
    def _setupDriveGyroDistance(self):
        distanceMm = float(self._stateArgs.get("DistanceMm", 0))
        if not self.sensors.yawValid():
            log.warn("drv", "DriveGyro: yaw sensor invalid at setup.")
            self._finishAction("SensorInvalid")
            return
        self.sensors.resetWheelEncoders()
        self._stateArgs["_TargetDistanceDeg"] = mmToMotorDeg(distanceMm, self.wheelDiameterMm)
        self._stateArgs["_TargetYawDeg"] = self._resolveYaw(self._stateArgs.get("TargetYaw", "Keep"))
        # TimeoutMs is a no-progress watchdog for distance driving. It is
        # refreshed only after meaningful forward/reverse encoder progress.
        self._stateArgs["_LastProgressDeg"] = 0.0
        self._stateArgs["_LastProgressMs"] = self._stateStartMs

        obstacle = self._stateArgs.get("ObstacleStop", {})
        if not isinstance(obstacle, dict):
            obstacle = {}

        obstacleRequested = bool(obstacle.get("Enable", False))
        sensorAttached = bool(getattr(self.sensors, "frontDistanceAttached", False))
        self._stateArgs["_ObstacleStopEnabled"] = (
            obstacleRequested and distanceMm > 0 and sensorAttached
        )
        self._stateArgs["_ObstacleStopDistanceMm"] = max(
            0.0, float(obstacle.get("StopDistanceMm", 100))
        )
        self._stateArgs["_ObstacleClosingSamples"] = max(
            2, int(obstacle.get("ClosingSamples", 3))
        )
        self._stateArgs["_ObstacleClosingToleranceMm"] = max(
            0.0, float(obstacle.get("ClosingToleranceMm", 5))
        )
        self._stateArgs["_ObstacleDistanceHistory"] = []
        self._stateArgs["_ObstacleApproachConfirmed"] = False

        if obstacleRequested and not self._stateArgs["_ObstacleStopEnabled"]:
            log.warn("drv", "DriveGyro obstacle stop inactive: requires forward drive and attached sensor.")

        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", 60))
        minPercent = float(self._stateArgs.get("MinSpeedPercent", 15))
        accel = float(self._stateArgs.get("AccelDegPerSec2", 600))
        decel = float(self._stateArgs.get("DecelDegPerSec2", 600))

        yawKp = float(self._stateArgs.get("YawKp", 1.2))
        yawKi = float(self._stateArgs.get("YawKi", 0.0))
        yawKd = float(self._stateArgs.get("YawKd", 0.15))

        maxSpeed = self._percentToDegPerSec(maxPercent)
        minSpeed = self._percentToDegPerSec(minPercent)

        self._yawPid = PID(kp=yawKp, ki=yawKi, kd=yawKd)
        self._speedProfile = TrapezoidProfile(maxSpeed, minSpeed, accel, decel)
        self._speedProfile.reset()
        self._stateArgs["_LastDiagnosticMs"] = self._stateStartMs
        log.warn("drv", "DriveGyro SETUP",
             "distanceMm=", distanceMm,
             "targetYaw=", self._stateArgs["_TargetYawDeg"],
             "yawNow=", self.sensors.yawDeg(),
             "yawValid=", self.sensors.yawValid(),
             "kp=", yawKp, "kd=", yawKd,
             "leftPolarity=", self.leftPolarity,
                 "rightPolarity=", self.rightPolarity,
                 "rightYawSign=", self.rightTurnYawSign)


    def _updateDriveGyroObstacleStop(self):
        """
        Return (stopNow, availableMotorDeg, distanceMm).

        availableMotorDeg is None until a closing approach is confirmed.
        Only fresh, valid front-distance samples participate.
        """
        if not self._stateArgs.get("_ObstacleStopEnabled", False):
            return False, None, None

        if not self.sensors.frontDistanceValid():
            if not self._stateArgs["_ObstacleApproachConfirmed"]:
                self._stateArgs["_ObstacleDistanceHistory"] = []
            return False, None, None

        distanceMm = float(self.sensors.frontDistanceMm())
        stopDistanceMm = self._stateArgs["_ObstacleStopDistanceMm"]

        # Safety boundary: do not command another forward tick when a valid
        # reading is already at or inside the requested clearance.
        if distanceMm <= stopDistanceMm:
            return True, 0.0, distanceMm

        history = self._stateArgs["_ObstacleDistanceHistory"]
        history.append(distanceMm)

        sampleCount = self._stateArgs["_ObstacleClosingSamples"]
        if len(history) > sampleCount:
            history.pop(0)

        if not self._stateArgs["_ObstacleApproachConfirmed"] and len(history) == sampleCount:
            toleranceMm = self._stateArgs["_ObstacleClosingToleranceMm"]
            isClosing = True

            for index in range(1, len(history)):
                if history[index] > history[index - 1] + toleranceMm:
                    isClosing = False
                    break

            netClosingMm = history[0] - history[-1]
            if isClosing and netClosingMm > toleranceMm:
                self._stateArgs["_ObstacleApproachConfirmed"] = True
                log.warn("drv", "DriveGyro obstacle approach confirmed. distanceMm=", distanceMm)

        if not self._stateArgs["_ObstacleApproachConfirmed"]:
            return False, None, distanceMm

        availableMm = max(0.0, distanceMm - stopDistanceMm)
        availableMotorDeg = abs(mmToMotorDeg(availableMm, self.wheelDiameterMm))
        return False, availableMotorDeg, distanceMm


    def _tickDriveGyroDistance(self):
        if not self.sensors.yawValid():
            log.warn("drv", "DriveGyro: yaw sensor invalid or stale.")
            self._finishAction("SensorInvalid")
            return

        timeoutMs = int(self._stateArgs.get("TimeoutMs", 4000))
        traveledDeg = self._distanceDegAbsolute()
        targetDirection = 1.0 if self._stateArgs["_TargetDistanceDeg"] >= 0 else -1.0
        remainingDeg = max(0.0, abs(self._stateArgs["_TargetDistanceDeg"]) - traveledDeg)

        progressStepDeg = float(self._stateArgs.get("TimeoutProgressDeg", 5))
        if traveledDeg >= self._stateArgs["_LastProgressDeg"] + progressStepDeg:
            self._stateArgs["_LastProgressDeg"] = traveledDeg
            self._stateArgs["_LastProgressMs"] = nowMs()

        if timeoutMs > 0 and elapsedMs(self._stateArgs["_LastProgressMs"]) > timeoutMs:
            log.warn("drv", "DriveGyro: no-progress timeout. timeoutMs=", timeoutMs,
                     "traveledDeg=", traveledDeg, "remainingDeg=", remainingDeg,
                     "yawNow=", self.sensors.yawDeg())
            self._finishAction("Timeout")
            return

        maxDurationMs = int(self._stateArgs.get("MaxDurationMs", 0))
        if maxDurationMs > 0 and elapsedMs(self._stateStartMs) > maxDurationMs:
            log.warn("drv", "DriveGyro: maximum duration reached. maxDurationMs=", maxDurationMs,
                     "traveledDeg=", traveledDeg, "remainingDeg=", remainingDeg)
            self._finishAction("Timeout")
            return

        if remainingDeg <= 2.0:
            log.warn("drv", "DriveGyro: done. traveledDeg=", traveledDeg, "remainingDeg=", remainingDeg)
            self._finishAction()
            return

        (stopForObstacle,
         obstacleRemainingDeg,
         obstacleDistanceMm) = self._updateDriveGyroObstacleStop()

        if stopForObstacle:
            log.warn("drv", "DriveGyro: obstacle stop. distanceMm=", obstacleDistanceMm,
                     "stopDistanceMm=", self._stateArgs["_ObstacleStopDistanceMm"])
            self._finishAction()
            return

        profileRemainingDeg = remainingDeg
        if obstacleRemainingDeg is not None:
            profileRemainingDeg = min(profileRemainingDeg, obstacleRemainingDeg)

        baseSpeed = self._speedProfile.nextSpeed(profileRemainingDeg, self._tickSeconds)

        if obstacleRemainingDeg is not None:
            decel = max(1.0, float(self._stateArgs.get("DecelDegPerSec2", 600)))
            obstacleSpeedCap = math.sqrt(2.0 * decel * obstacleRemainingDeg)

            # The ordinary profile enforces MinSpeedPercent while distance
            # remains. Obstacle stopping must be able to go below that floor.
            baseSpeed = min(baseSpeed, obstacleSpeedCap)
            self._speedProfile.currentSpeed = baseSpeed

        yawNow = self.sensors.yawDeg()
        yawError = targetDirection * wrapDeg(self._stateArgs["_TargetYawDeg"] - yawNow)
        steeringCorrection = self._yawPid.update(yawError)

        # Heading hold must remain an arc, not reverse one wheel into a U-turn.
        steeringCorrection = clamp(steeringCorrection, -baseSpeed, baseSpeed)

        physicalRightCorrection = steeringCorrection * self.rightTurnYawSign
        leftSpeed = baseSpeed + physicalRightCorrection
        rightSpeed = baseSpeed - physicalRightCorrection

        maxAllowed = self._percentToDegPerSec(self._stateArgs.get("MaxSpeedPercent", 60))
        peakSpeed = max(abs(leftSpeed), abs(rightSpeed))
        if peakSpeed > maxAllowed and peakSpeed > 0:
            saturationScale = maxAllowed / peakSpeed
            leftSpeed *= saturationScale
            rightSpeed *= saturationScale
        leftSpeed = clamp(leftSpeed, -maxAllowed, maxAllowed)
        rightSpeed = clamp(rightSpeed, -maxAllowed, maxAllowed)

        diagnosticEveryMs = int(self._stateArgs.get("DiagnosticEveryMs", 250))
        if elapsedMs(self._stateArgs["_LastDiagnosticMs"]) >= diagnosticEveryMs:
            self._stateArgs["_LastDiagnosticMs"] = nowMs()
            leftCommand = targetDirection * leftSpeed
            rightCommand = targetDirection * rightSpeed
            log.warn("drv", "DriveGyro TICK",
                     "targetYaw=", self._stateArgs["_TargetYawDeg"],
                     "yawNow=", yawNow, "yawError=", yawError,
                     "correction=", steeringCorrection,
                     "base=", baseSpeed,
                     "leftCmd=", leftCommand,
                     "rightCmd=", rightCommand,
                     "leftEffective=", leftCommand * self.leftPolarity,
                     "rightEffective=", rightCommand * self.rightPolarity)

        log.debug("drv", "DriveGyro: traveledDeg=", traveledDeg, "remainingDeg=", remainingDeg, 
                  "yawError=", yawError, "yawNow=", yawNow)
        log.debug("drv", "DriveGyro: leftSpeed=", leftSpeed, "rightSpeed=", rightSpeed, "maxAllowed=", maxAllowed)
        if obstacleRemainingDeg is not None:
            log.debug("drv", "DriveGyro obstacle: distanceMm=", obstacleDistanceMm,
                      "availableDeg=", obstacleRemainingDeg, "baseSpeed=", baseSpeed)

        self._moveTank(
            targetDirection * leftSpeed,
            targetDirection * rightSpeed,
            self._stateArgs.get("AccelDegPerSec2", 600)
        )

        avgCommand = (abs(leftSpeed) + abs(rightSpeed)) / 2.0
        if self._stallCheckDistance(avgCommand):
            log.warn("drv", "DriveGyro: stall detected, stopping.")
            self._finishAction("Stalled")


    # ---- Drive: DriveArc ----
    def _setupDriveArc(self):
        radiusMm = float(self._stateArgs.get("RadiusMm", 0))
        angleDeg = abs(float(self._stateArgs.get("AngleDeg", 0)))
        direction = self._stateArgs.get("Direction", "Right")

        if direction not in ("Left", "Right"):
            log.warn("drv", "DriveArc: Direction must be Left or Right.")
            self._finishAction("Fault")
            return
        if self.wheelCenterSpacingMm is None or self.wheelCenterSpacingMm <= 0:
            log.warn("drv", "DriveArc: WheelCenterSpacingMm is required.")
            self._finishAction("Fault")
            return

        halfSpacingMm = self.wheelCenterSpacingMm / 2.0
        if radiusMm <= halfSpacingMm:
            log.warn("drv", "DriveArc: RadiusMm must exceed half the wheel spacing.",
                     "radiusMm=", radiusMm, "halfSpacingMm=", halfSpacingMm)
            self._finishAction("Fault")
            return
        if not self.sensors.yawValid():
            log.warn("drv", "DriveArc: yaw sensor invalid at setup.")
            self._finishAction("SensorInvalid")
            return
        if angleDeg <= 0:
            self._finishAction()
            return

        angleRad = angleDeg * math.pi / 180.0
        outerDistanceMm = angleRad * (radiusMm + halfSpacingMm)
        innerDistanceMm = angleRad * (radiusMm - halfSpacingMm)
        self.sensors.resetWheelEncoders()
        self._stateArgs["_DirectionSign"] = -1.0 if direction == "Left" else 1.0
        self._stateArgs["_StartYawDeg"] = float(self.sensors.yawDeg())
        self._stateArgs["_AngleDeciDeg"] = angleDeg * 10.0
        self._stateArgs["_OuterTargetDeg"] = abs(
            mmToMotorDeg(outerDistanceMm, self.wheelDiameterMm))
        self._stateArgs["_InnerTargetDeg"] = abs(
            mmToMotorDeg(innerDistanceMm, self.wheelDiameterMm))
        self._stateArgs["_InnerSpeedRatio"] = innerDistanceMm / outerDistanceMm
        self._stateArgs["_LastProgressDeg"] = 0.0
        self._stateArgs["_LastProgressMs"] = self._stateStartMs
        self._stateArgs["_LastDiagnosticMs"] = self._stateStartMs

        maxSpeed = self._percentToDegPerSec(
            self._stateArgs.get("MaxSpeedPercent", 40))
        minSpeed = self._percentToDegPerSec(
            self._stateArgs.get("MinSpeedPercent", 12))
        accel = float(self._stateArgs.get("AccelDegPerSec2", 600))
        decel = float(self._stateArgs.get("DecelDegPerSec2", 700))
        self._speedProfile = TrapezoidProfile(maxSpeed, minSpeed, accel, decel)
        self._speedProfile.reset()
        self._yawPid = PID(
            kp=float(self._stateArgs.get("YawKp", 1.2)),
            ki=float(self._stateArgs.get("YawKi", 0.0)),
            kd=float(self._stateArgs.get("YawKd", 0.08)))

        log.warn("drv", "DriveArc SETUP",
                 "direction=", direction, "radiusMm=", radiusMm,
                 "angleDeg=", angleDeg, "outerMm=", outerDistanceMm,
                 "innerMm=", innerDistanceMm,
                 "innerRatio=", self._stateArgs["_InnerSpeedRatio"])


    def _tickDriveArc(self):
        if not self.sensors.yawValid():
            log.warn("drv", "DriveArc: yaw sensor invalid or stale.")
            self._finishAction("SensorInvalid")
            return

        directionSign = self._stateArgs["_DirectionSign"]
        leftDeg = abs(self.sensors.leftWheelDeg())
        rightDeg = abs(self.sensors.rightWheelDeg())
        outerDeg = rightDeg if directionSign < 0 else leftDeg
        outerTargetDeg = self._stateArgs["_OuterTargetDeg"]
        remainingDeg = max(0.0, outerTargetDeg - outerDeg)

        progressStepDeg = float(self._stateArgs.get("TimeoutProgressDeg", 5))
        if outerDeg >= self._stateArgs["_LastProgressDeg"] + progressStepDeg:
            self._stateArgs["_LastProgressDeg"] = outerDeg
            self._stateArgs["_LastProgressMs"] = nowMs()

        timeoutMs = int(self._stateArgs.get("TimeoutMs", 5000))
        if timeoutMs > 0 and elapsedMs(self._stateArgs["_LastProgressMs"]) > timeoutMs:
            log.warn("drv", "DriveArc: no-progress timeout.",
                     "outerDeg=", outerDeg, "remainingDeg=", remainingDeg)
            self._finishAction("Timeout")
            return

        if remainingDeg <= 2.0:
            finalError = wrapDeg(
                self._stateArgs["_StartYawDeg"] +
                directionSign * self._stateArgs["_AngleDeciDeg"] -
                self.sensors.yawDeg())
            log.warn("drv", "DriveArc: done.", "outerDeg=", outerDeg,
                     "yawError=", finalError)
            self._finishAction()
            return

        outerSpeed = self._speedProfile.nextSpeed(remainingDeg, self._tickSeconds)
        innerSpeed = outerSpeed * self._stateArgs["_InnerSpeedRatio"]
        progress = clamp(outerDeg / outerTargetDeg, 0.0, 1.0)
        targetYaw = (self._stateArgs["_StartYawDeg"] +
                     directionSign * self._stateArgs["_AngleDeciDeg"] * progress)
        yawNow = self.sensors.yawDeg()
        yawError = wrapDeg(targetYaw - yawNow)
        correction = self._yawPid.update(yawError) * self.rightTurnYawSign
        correction = clamp(correction, -innerSpeed, innerSpeed)

        if directionSign < 0:
            leftSpeed = innerSpeed + correction
            rightSpeed = outerSpeed - correction
        else:
            leftSpeed = outerSpeed + correction
            rightSpeed = innerSpeed - correction

        maxAllowed = self._percentToDegPerSec(
            self._stateArgs.get("MaxSpeedPercent", 40))
        peakSpeed = max(abs(leftSpeed), abs(rightSpeed))
        if peakSpeed > maxAllowed and peakSpeed > 0:
            scale = maxAllowed / peakSpeed
            leftSpeed *= scale
            rightSpeed *= scale

        diagnosticEveryMs = int(self._stateArgs.get("DiagnosticEveryMs", 250))
        if elapsedMs(self._stateArgs["_LastDiagnosticMs"]) >= diagnosticEveryMs:
            self._stateArgs["_LastDiagnosticMs"] = nowMs()
            log.warn("drv", "DriveArc TICK",
                     "progress=", progress, "targetYaw=", targetYaw,
                     "yawNow=", yawNow, "yawError=", yawError,
                     "leftCmd=", leftSpeed, "rightCmd=", rightSpeed)

        self._moveTank(leftSpeed, rightSpeed,
                       self._stateArgs.get("AccelDegPerSec2", 600))
        if self._stallCheckDistance((abs(leftSpeed) + abs(rightSpeed)) / 2.0):
            log.warn("drv", "DriveArc: stall detected, stopping.")
            self._finishAction("Stalled")


    # ---- Drive: TurnSpin ----
    def _setupTurnCommon(self, defaultTargetYaw, defaultMaxSpeedPercent, defaultKp, defaultKd):
        self._stateArgs["_TargetYawDeg"] = self._resolveYaw(self._stateArgs.get("TargetYaw", defaultTargetYaw))

        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", defaultMaxSpeedPercent))
        minPercent = float(self._stateArgs.get("MinSpeedPercent", 0))
        accel = float(self._stateArgs.get("AccelDegPerSec2", 700))
        decel = float(self._stateArgs.get("DecelDegPerSec2", 700))

        maxSpeed = self._percentToDegPerSec(maxPercent)
        minSpeed = self._percentToDegPerSec(minPercent)

        kp = float(self._stateArgs.get("TurnKp", defaultKp))
        kd = float(self._stateArgs.get("TurnKd", defaultKd))

        self._yawPid = PID(kp=kp, ki=0.0, kd=kd)
        self._speedProfile = TrapezoidProfile(maxSpeed, minSpeed, accel, decel)
        self._speedProfile.reset()
        self._turnSettleStartMs = None
        self._turnLastAbsError = None
        self._turnLastYawError = None
        self._turnHasOvershot = False
        self._turnWrongDirectionStartMs = None
        self._turnPrecisionPulseStartMs = None
        self._turnPrecisionPulseActive = True
        self._turnNearSettleStartMs = None
        self._turnNearSettleLastError = None
        self._turnPrecisionLastAbsError = None
        self._turnPrecisionNoImproveCount = 0
        self._turnPrecisionHoldStartMs = None
        self._turnStableFinalLastAbsError = None
        self._turnStableFinalNoImproveCount = 0


    def _signOf(self, value):
        if value > 0:
            return 1
        if value < 0:
            return -1
        return 0


    def _updateTurnOvershoot(self, yawError, settleDeciDeg):
        errorSign = self._signOf(yawError)
        lastSign = self._signOf(self._turnLastYawError) if self._turnLastYawError is not None else 0

        if errorSign != 0 and lastSign != 0 and errorSign != lastSign:
            self._turnHasOvershot = True

        if abs(yawError) > (settleDeciDeg * 3.0):
            self._turnHasOvershot = False

        self._turnLastYawError = yawError


    def _applyTurnMinCommand(self, turnSpeed, speedCap, yawError, settleDeciDeg):
        minPercent = float(self._stateArgs.get("MinTurnCommandPercent", 3))
        minCommand = self._percentToDegPerSec(minPercent)
        minCommandStartDeciDeg = float(self._stateArgs.get("MinTurnCommandStartDeg", 6)) * 10.0
        if minCommand <= 0 or abs(yawError) <= settleDeciDeg:
            return turnSpeed
        if abs(yawError) < minCommandStartDeciDeg:
            return turnSpeed
        if abs(turnSpeed) <= 0 or abs(turnSpeed) >= minCommand:
            return turnSpeed
        if speedCap < minCommand:
            return turnSpeed
        return minCommand if turnSpeed > 0 else -minCommand


    def _applyTurnFineCorrection(self, turnSpeed, speedCap, yawError, settleDeciDeg):
        absError = abs(yawError)
        if absError <= settleDeciDeg:
            self._turnPrecisionPulseStartMs = None
            self._turnPrecisionLastAbsError = None
            self._turnPrecisionNoImproveCount = 0
            self._turnPrecisionHoldStartMs = None
            return 0

        fineBandDeciDeg = float(self._stateArgs.get("FineCorrectionDeg", 6.0)) * 10.0
        precisionBandDeciDeg = float(self._stateArgs.get("PrecisionCorrectionDeg", 2.0)) * 10.0
        if absError > fineBandDeciDeg:
            self._turnPrecisionPulseStartMs = None
            self._turnPrecisionLastAbsError = None
            self._turnPrecisionNoImproveCount = 0
            self._turnPrecisionHoldStartMs = None
            return turnSpeed

        sign = self._signOf(yawError)
        if sign == 0:
            return 0

        if absError <= precisionBandDeciDeg:
            noImproveCycles = int(self._stateArgs.get("PrecisionNoImproveCycles", 2))
            improveDeciDeg = float(self._stateArgs.get("PrecisionImproveMinDeg", 0.1)) * 10.0
            holdMs = int(self._stateArgs.get("PrecisionNoImproveHoldMs", 120))

            if self._turnPrecisionHoldStartMs is not None:
                if elapsedMs(self._turnPrecisionHoldStartMs) < holdMs:
                    return 0
                self._turnPrecisionHoldStartMs = None
                self._turnPrecisionLastAbsError = absError
                self._turnPrecisionNoImproveCount = 0

            if self._turnPrecisionLastAbsError is None:
                self._turnPrecisionLastAbsError = absError
                self._turnPrecisionNoImproveCount = 0
            elif absError < (self._turnPrecisionLastAbsError - improveDeciDeg):
                self._turnPrecisionLastAbsError = absError
                self._turnPrecisionNoImproveCount = 0
            else:
                self._turnPrecisionNoImproveCount += 1
                self._turnPrecisionLastAbsError = absError

            if noImproveCycles > 0 and self._turnPrecisionNoImproveCount >= noImproveCycles:
                self._turnPrecisionHoldStartMs = nowMs()
                self._turnPrecisionPulseStartMs = None
                self._turnPrecisionPulseActive = True
                self._turnPrecisionNoImproveCount = 0
                return 0

            usePulse = bool(self._stateArgs.get("UsePrecisionPulse", True))
            if usePulse:
                onMs = int(self._stateArgs.get("PrecisionPulseOnMs", 45))
                offMs = int(self._stateArgs.get("PrecisionPulseOffMs", 120))
                if self._turnPrecisionPulseStartMs is None:
                    self._turnPrecisionPulseStartMs = nowMs()
                    self._turnPrecisionPulseActive = True

                pulseAgeMs = elapsedMs(self._turnPrecisionPulseStartMs)
                if self._turnPrecisionPulseActive and pulseAgeMs >= onMs:
                    self._turnPrecisionPulseStartMs = nowMs()
                    self._turnPrecisionPulseActive = False
                    return 0
                if not self._turnPrecisionPulseActive:
                    if pulseAgeMs < offMs:
                        return 0
                    self._turnPrecisionPulseStartMs = nowMs()
                    self._turnPrecisionPulseActive = True

            minPercent = float(self._stateArgs.get("PrecisionMinTurnCommandPercent", 1.2))
            maxPercent = float(self._stateArgs.get("PrecisionMaxTurnCommandPercent", 2.0))
        else:
            self._turnPrecisionPulseStartMs = None
            self._turnPrecisionLastAbsError = None
            self._turnPrecisionNoImproveCount = 0
            self._turnPrecisionHoldStartMs = None
            minPercent = float(self._stateArgs.get("FineMinTurnCommandPercent", 4.0))
            maxPercent = float(self._stateArgs.get("FineMaxTurnCommandPercent", 5.0))

        maxCommand = self._percentToDegPerSec(maxPercent)
        if self._turnHasOvershot:
            overshootMaxPercent = float(self._stateArgs.get("OvershootMaxTurnCommandPercent", maxPercent))
            maxCommand = min(maxCommand, self._percentToDegPerSec(overshootMaxPercent))

        effectiveMax = min(abs(speedCap), maxCommand)
        if effectiveMax <= 0:
            return turnSpeed

        turnSpeed = clamp(turnSpeed, -effectiveMax, effectiveMax)

        minCommand = min(self._percentToDegPerSec(minPercent), effectiveMax)
        if abs(turnSpeed) < minCommand:
            return sign * minCommand

        return turnSpeed


    def _turnYawValid(self, actionName):
        if not self.sensors.yawValid():
            log.warn("drv", actionName + ": yaw sensor invalid or stale.")
            self._finishAction("SensorInvalid")
            return False
        return True


    def _turnStableFinalDone(self, actionName, yawError, settleDeciDeg):
        finishDeciDeg = float(self._stateArgs.get("PrecisionNoImproveFinishDeg", 0)) * 10.0
        if finishDeciDeg <= settleDeciDeg:
            return False

        absError = abs(yawError)
        if absError <= settleDeciDeg or absError > finishDeciDeg:
            self._turnStableFinalLastAbsError = None
            self._turnStableFinalNoImproveCount = 0
            return False

        improveDeciDeg = float(self._stateArgs.get("PrecisionImproveMinDeg", 0.1)) * 10.0
        finishCycles = int(self._stateArgs.get("PrecisionNoImproveFinishCycles", 2))

        if self._turnStableFinalLastAbsError is None:
            self._turnStableFinalLastAbsError = absError
            self._turnStableFinalNoImproveCount = 0
            return False

        if absError < (self._turnStableFinalLastAbsError - improveDeciDeg):
            self._turnStableFinalLastAbsError = absError
            self._turnStableFinalNoImproveCount = 0
            return False

        self._turnStableFinalLastAbsError = absError
        self._turnStableFinalNoImproveCount += 1
        if finishCycles <= 0 or self._turnStableFinalNoImproveCount < finishCycles:
            return False

        self._moveTank(0, 0, self._stateArgs.get("AccelDegPerSec2", 700))
        log.warn("drv", actionName + ": stable-final done. yawError=", yawError,
                 "settleDeciDeg=", settleDeciDeg,
                 "finishDeciDeg=", finishDeciDeg,
                 "noImproveCycles=", finishCycles)
        self._finishAction("Done")
        return True


    def _turnSettled(self, actionName, yawError, settleDeciDeg):
        settleMs = int(self._stateArgs.get("SettleMs", 80))
        if abs(yawError) > settleDeciDeg:
            self._turnSettleStartMs = None
        else:
            self._turnNearSettleStartMs = None
            self._turnNearSettleLastError = None

            if self._turnSettleStartMs is None:
                self._turnSettleStartMs = nowMs()

            if elapsedMs(self._turnSettleStartMs) < settleMs:
                self._moveTank(0, 0, self._stateArgs.get("AccelDegPerSec2", 700))
                return True

            log.warn("drv", actionName + ": done. yawError=", yawError,
                     "settleDeciDeg=", settleDeciDeg, "settleMs=", settleMs)
            self._finishAction("Done")
            return True

        nearSettleDeciDeg = float(self._stateArgs.get("NearSettleDeg", 0)) * 10.0
        if nearSettleDeciDeg <= settleDeciDeg or abs(yawError) > nearSettleDeciDeg:
            self._turnNearSettleStartMs = None
            self._turnNearSettleLastError = None
            return False

        nearSettleMs = int(self._stateArgs.get("NearSettleMs", 300))
        nearMaxChangeDeciDeg = float(self._stateArgs.get("NearSettleMaxChangeDeg", 0.2)) * 10.0

        if self._turnNearSettleStartMs is None:
            self._turnNearSettleStartMs = nowMs()
            self._turnNearSettleLastError = yawError

        nearErrorChange = abs(yawError - self._turnNearSettleLastError)
        if nearErrorChange > nearMaxChangeDeciDeg:
            self._turnNearSettleStartMs = nowMs()
            self._turnNearSettleLastError = yawError

        if elapsedMs(self._turnNearSettleStartMs) < nearSettleMs:
            self._moveTank(0, 0, self._stateArgs.get("AccelDegPerSec2", 700))
            return True

        log.warn("drv", actionName + ": near-settle done. yawError=", yawError,
                 "settleDeciDeg=", settleDeciDeg,
                 "nearSettleDeciDeg=", nearSettleDeciDeg,
                 "nearSettleMs=", nearSettleMs)
        self._finishAction("Done")
        return True


    def _turnWrongDirection(self, actionName, yawError, turnSpeed):
        guard = self._stateArgs.get("WrongDirection", {})
        if guard is False:
            self._turnLastAbsError = abs(yawError)
            self._turnWrongDirectionStartMs = None
            return False
        if not isinstance(guard, dict):
            guard = {}

        minCommand = float(guard.get("MinCommandDegPerSec", 150))
        growthDeciDeg = float(guard.get("GrowthDeg", 3)) * 10.0
        durationMs = int(guard.get("DurationMs", 220))
        absError = abs(yawError)

        if self._turnLastAbsError is None:
            self._turnLastAbsError = absError
            return False

        growing = abs(turnSpeed) >= minCommand and absError > (self._turnLastAbsError + growthDeciDeg)
        self._turnLastAbsError = absError

        if not growing:
            self._turnWrongDirectionStartMs = None
            return False

        if self._turnWrongDirectionStartMs is None:
            self._turnWrongDirectionStartMs = nowMs()
            return False

        if elapsedMs(self._turnWrongDirectionStartMs) < durationMs:
            return False

        log.warn("drv", actionName + ": wrong direction detected. yawError=", yawError,
                 "turnSpeed=", turnSpeed)
        self._finishAction("WrongDirection")
        return True


    def _tickTurnCommon(self, actionName):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 2500))
        settleDeciDeg = float(self._stateArgs.get("SettleDeg", 2)) * 10.0

        if elapsedMs(self._stateStartMs) > timeoutMs:
            log.warn("drv", actionName + ": timeout. timeoutMs=", timeoutMs)
            self._finishAction("Timeout")
            return None

        if not self._turnYawValid(actionName):
            return None

        yawNow = self.sensors.yawDeg()
        yawError = wrapDeg(self._stateArgs["_TargetYawDeg"] - yawNow)
        if self._turnSettled(actionName, yawError, settleDeciDeg):
            return None
        if self._turnStableFinalDone(actionName, yawError, settleDeciDeg):
            return None
        self._updateTurnOvershoot(yawError, settleDeciDeg)

        remaining = abs(yawError)
        profileRemaining = remaining * float(self._stateArgs.get("TurnProfileRemainingScale", 0.1))
        speedCap = self._speedProfile.nextSpeed(profileRemaining, self._tickSeconds)
        turnSpeed = self._yawPid.update(yawError)
        turnSpeed = clamp(turnSpeed, -speedCap, speedCap)
        turnSpeed = self._applyTurnMinCommand(turnSpeed, speedCap, yawError, settleDeciDeg)
        turnSpeed = self._applyTurnFineCorrection(turnSpeed, speedCap, yawError, settleDeciDeg)

        if self._turnWrongDirection(actionName, yawError, turnSpeed):
            return None

        return yawNow, yawError, remaining, speedCap, turnSpeed


    def _setupTurnSpin(self):
        self._setupTurnCommon("Add:90", 25, 0.65, 0.02)


    def _tickTurnSpin(self):
        turnState = self._tickTurnCommon("TurnSpin")
        if turnState is None:
            return

        yawNow, yawError, remaining, speedCap, turnSpeed = turnState

        log.info("drv", "TurnSpin: remaining=", remaining, "speedCap=", speedCap,
                 "turnSpeed=", turnSpeed, "yawError=", yawError,
                 "_TargetYawDeg=", self._stateArgs["_TargetYawDeg"],
                 "yawNow=", yawNow)
        self._moveSpinTurn(turnSpeed, self._stateArgs.get("AccelDegPerSec2", 700))

        if self._stallCheckYaw(turnSpeed):
            log.warn("drv", "TurnSpin: stall detected, stopping.")
            self._finishAction("Stalled")


    # ---- Drive: TurnPivot ----
    def _setupTurnPivot(self):
        self._stateArgs["Side"] = self._stateArgs.get("Side", "Left")
        if self._stateArgs["Side"] not in ("Left", "Right"):
            log.warn("drv", "TurnPivot: invalid Side, using Left. Side=", self._stateArgs["Side"])
            self._stateArgs["Side"] = "Left"

        self._setupTurnCommon("Add:45", 25, 0.65, 0.02)


    def _tickTurnPivot(self):
        turnState = self._tickTurnCommon("TurnPivot")
        if turnState is None:
            return

        yawNow, yawError, remaining, speedCap, pivotSpeed = turnState

        log.info("drv", "TurnPivot: remaining=", remaining, "speedCap=", speedCap,
                 "pivotSpeed=", pivotSpeed, "yawError=", yawError,
                 "_TargetYawDeg=", self._stateArgs["_TargetYawDeg"],
                 "yawNow=", yawNow, "Side=", self._stateArgs["Side"])
        self._movePivotTurn(pivotSpeed, self._stateArgs["Side"],
                            self._stateArgs.get("AccelDegPerSec2", 700))

        if self._stallCheckYaw(pivotSpeed):
            log.warn("drv", "TurnPivot: stall detected, stopping.")
            self._finishAction("Stalled")


    # ---- Drive: WallSquareUp ----
    def _tickWallSquareUp(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 1200))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            log.warn("drv", "WallSquareUp: Timeout")
            self._finishAction()
            return

        approachPercent = float(self._stateArgs.get("ApproachSpeedPercent", 20))
        approachSpeed = self._percentToDegPerSec(approachPercent)

        self._moveTank(approachSpeed, approachSpeed, self._stateArgs.get("AccelDegPerSec2", 600))

        useStall = bool(self._stateArgs.get("UseStallToDetectWall", True))
        if useStall and self._stallCheckDistance(abs(approachSpeed)):
            log.warn("drv", "WallSquareUp: wall reached (stall).")
            self._finishAction()
            return


    # ---- Drive: LineSquareUpDual ----
    def _isOnColor(self, reflection, lineColor, threshold=None):
        if threshold is not None:
            if lineColor == "Black":
                return reflection <= threshold
            return reflection >= threshold
        if lineColor == "Black":
            return reflection <= self.blackThreshold
        return reflection >= self.whiteThreshold

    def _lineSquareCorrectionSpeed(self, error):
        tolerance = float(self._stateArgs.get(
            "ReflectionTolerance", self.lineSquareReflectionTolerance))
        if abs(error) <= tolerance:
            return 0

        kp = float(self._stateArgs.get("CorrectionKp", self.lineSquareCorrectionKp))
        minSpeed = self._percentToDegPerSec(self._stateArgs.get(
            "CorrectionMinPercent", self.lineSquareCorrectionMinPercent))
        maxSpeed = self._percentToDegPerSec(self._stateArgs.get(
            "CorrectionMaxPercent", self.lineSquareCorrectionMaxPercent))
        magnitude = clamp(abs(error) * kp, minSpeed, maxSpeed)
        return magnitude if error > 0 else -magnitude

    def _lineSquareCorrectionPulseDuration(self, error, speed):
        if speed == 0:
            return 0
        tolerance = float(self._stateArgs.get(
            "ReflectionTolerance", self.lineSquareReflectionTolerance))
        minPulseMs = int(self._stateArgs.get(
            "CorrectionPulseMinMs", self.lineSquareCorrectionPulseMinMs))
        maxPulseMs = int(self._stateArgs.get(
            "CorrectionPulseMs", self.lineSquareCorrectionPulseMs))
        fullPulseError = float(self._stateArgs.get(
            "CorrectionFullPulseError", self.lineSquareCorrectionFullPulseError))
        errorRange = max(0.1, fullPulseError - tolerance)
        scale = clamp((abs(error) - tolerance) / errorRange, 0.0, 1.0)
        return int(minPulseMs + ((maxPulseMs - minPulseMs) * scale))

    def _tickLineSquareUpDual(self):
        elapsed = elapsedMs(self._stateStartMs)
        firstLockMs = self._stateArgs["_FirstLockMs"]
        searchTimeoutMs = int(self._stateArgs.get(
            "TimeoutMs", self.lineSquareSearchTimeoutMs))
        alignTimeoutMs = int(self._stateArgs.get(
            "AlignTimeoutMs", self.lineSquareAlignTimeoutMs))
        searchTimedOut = firstLockMs is None and elapsed > searchTimeoutMs
        alignElapsed = elapsedMs(firstLockMs) if firstLockMs is not None else 0
        alignTimedOut = firstLockMs is not None and alignElapsed >= alignTimeoutMs
        if searchTimedOut or alignTimedOut:
            log.warn("drv", "LineSquare TIMEOUT",
                     "elapsedMs=", elapsed,
                     "phase=", "Align" if firstLockMs is not None else "Search",
                     "alignElapsedMs=", alignElapsed,
                     "leftCount=", self._stateArgs["_LeftCount"],
                     "rightCount=", self._stateArgs["_RightCount"])
            self._finishAction("Timeout")
            return

        lineColor = self._stateArgs.get("LineColor", "Black")
        debounce = int(self._stateArgs.get(
            "DebounceSamples", self.lineSquareDebounceSamples))
        leftEdgeThreshold = self._stateArgs["_LeftEdgeThreshold"]
        rightEdgeThreshold = self._stateArgs["_RightEdgeThreshold"]

        leftValid = self.sensors.leftLightValid()
        rightValid = self.sensors.rightLightValid()
        leftReflection = self.sensors.leftLight()
        rightReflection = self.sensors.rightLight()
        if not leftValid or not rightValid:
            log.warn("drv", "LineSquare SENSOR_INVALID",
                     "elapsedMs=", elapsed,
                     "leftAttached=", self.sensors.leftLightAttached,
                     "leftValid=", leftValid,
                     "left=", leftReflection,
                     "rightAttached=", self.sensors.rightLightAttached,
                     "rightValid=", rightValid,
                     "right=", rightReflection)
            self._finishAction("SensorInvalid")
            return

        if lineColor == "Black":
            leftSourceColor = leftReflection >= self.whiteThreshold
            rightSourceColor = rightReflection >= self.whiteThreshold
        else:
            leftSourceColor = leftReflection <= self.blackThreshold
            rightSourceColor = rightReflection <= self.blackThreshold

        if leftSourceColor:
            self._stateArgs["_LeftArmed"] = True
        if rightSourceColor:
            self._stateArgs["_RightArmed"] = True

        leftOn = self._stateArgs["_LeftArmed"] and \
            self._isOnColor(leftReflection, lineColor, leftEdgeThreshold)
        rightOn = self._stateArgs["_RightArmed"] and \
            self._isOnColor(rightReflection, lineColor, rightEdgeThreshold)

        diagnosticEveryMs = int(self._stateArgs.get("DiagnosticEveryMs", 100))
        if firstLockMs is None:
            self._stateArgs["_LeftCount"] = self._stateArgs["_LeftCount"] + 1 if leftOn else 0
            self._stateArgs["_RightCount"] = self._stateArgs["_RightCount"] + 1 if rightOn else 0
            leftFound = self._stateArgs["_LeftCount"] >= debounce
            rightFound = self._stateArgs["_RightCount"] >= debounce

            if leftFound or rightFound:
                self._stateArgs["_FirstLockMs"] = nowMs()
                self._stateArgs["_LeftWasDone"] = leftFound
                self._stateArgs["_RightWasDone"] = rightFound
                self._stateArgs["_AlignSettleStartMs"] = nowMs()
                self._stateArgs["_AlignSettleDurationMs"] = int(self._stateArgs.get(
                    "InitialSettleMs", self.lineSquareInitialSettleMs))
                motor_pair.stop(self.pairId, stop=motor.BRAKE)
                log.warn("drv", "LineSquare ALIGN_BEGIN",
                         "elapsedMs=", elapsed,
                         "left=", leftReflection, "leftFound=", leftFound,
                         "right=", rightReflection, "rightFound=", rightFound)
                return
            else:
                approachPercent = float(self._stateArgs.get(
                    "ApproachSpeedPercent", self.lineSquareApproachPercent))
                approachSpeed = int(self._percentToDegPerSec(approachPercent))
                self._moveTank(
                    approachSpeed, approachSpeed,
                    self._stateArgs.get("AccelDegPerSec2", 500))
                if elapsedMs(self._stateArgs["_LastDiagnosticMs"]) >= diagnosticEveryMs:
                    self._stateArgs["_LastDiagnosticMs"] = nowMs()
                    log.warn("drv", "LineSquare SEARCH",
                             "elapsedMs=", elapsed,
                             "left=", leftReflection, "leftArmed=", self._stateArgs["_LeftArmed"],
                             "right=", rightReflection, "rightArmed=", self._stateArgs["_RightArmed"],
                             "cmd=", approachSpeed)
                return

        settleMs = int(self._stateArgs.get(
            "MeasurementSettleMs", self.lineSquareMeasurementSettleMs))
        pulseStartMs = self._stateArgs["_AlignPulseStartMs"]
        if pulseStartMs is not None:
            pulseAgeMs = elapsedMs(pulseStartMs)
            leftPulseMs = self._stateArgs["_AlignPulseLeftMs"]
            rightPulseMs = self._stateArgs["_AlignPulseRightMs"]
            if pulseAgeMs < max(leftPulseMs, rightPulseMs):
                self._moveTank(
                    self._stateArgs["_AlignPulseLeftSpeed"] if pulseAgeMs < leftPulseMs else 0,
                    self._stateArgs["_AlignPulseRightSpeed"] if pulseAgeMs < rightPulseMs else 0,
                    self._stateArgs.get("LockAccelDegPerSec2", self.lineSquareLockAccelDegPerSec2))
            else:
                motor_pair.stop(self.pairId, stop=motor.BRAKE)
                self._stateArgs["_AlignPulseStartMs"] = None
                self._stateArgs["_AlignSettleStartMs"] = nowMs()
                self._stateArgs["_AlignSettleDurationMs"] = settleMs
            return

        settleStartMs = self._stateArgs["_AlignSettleStartMs"]
        if settleStartMs is not None:
            motor_pair.stop(self.pairId, stop=motor.BRAKE)
            if elapsedMs(settleStartMs) < self._stateArgs["_AlignSettleDurationMs"]:
                return
            self._stateArgs["_AlignSettleStartMs"] = None

        leftError = leftReflection - leftEdgeThreshold
        rightError = rightReflection - rightEdgeThreshold
        if lineColor != "Black":
            leftError = -leftError
            rightError = -rightError

        leftSpeed = self._lineSquareCorrectionSpeed(leftError)
        rightSpeed = self._lineSquareCorrectionSpeed(rightError)
        tolerance = float(self._stateArgs.get(
            "ReflectionTolerance", self.lineSquareReflectionTolerance))
        bothStable = abs(leftError) <= tolerance and abs(rightError) <= tolerance
        self._stateArgs["_AlignStableCount"] = \
            self._stateArgs["_AlignStableCount"] + 1 if bothStable else 0
        stableSamples = int(self._stateArgs.get("StableSamples", self.lineSquareStableSamples))

        if bothStable:
            motor_pair.stop(self.pairId, stop=motor.BRAKE)
        else:
            self._stateArgs["_AlignPulseLeftSpeed"] = leftSpeed
            self._stateArgs["_AlignPulseRightSpeed"] = rightSpeed
            self._stateArgs["_AlignPulseLeftMs"] = self._lineSquareCorrectionPulseDuration(
                leftError, leftSpeed)
            self._stateArgs["_AlignPulseRightMs"] = self._lineSquareCorrectionPulseDuration(
                rightError, rightSpeed)
            self._stateArgs["_AlignPulseStartMs"] = nowMs()
            self._moveTank(
                leftSpeed, rightSpeed,
                self._stateArgs.get("LockAccelDegPerSec2", self.lineSquareLockAccelDegPerSec2))

        if elapsedMs(self._stateArgs["_LastDiagnosticMs"]) >= diagnosticEveryMs:
            self._stateArgs["_LastDiagnosticMs"] = nowMs()
            log.warn("drv", "LineSquare ALIGN",
                     "elapsedMs=", elapsed,
                     "left=", leftReflection, "leftTarget=", leftEdgeThreshold,
                     "leftError=", leftError, "leftCmd=", leftSpeed,
                     "right=", rightReflection, "rightTarget=", rightEdgeThreshold,
                     "rightError=", rightError, "rightCmd=", rightSpeed,
                     "pulseMs=", self._stateArgs["_AlignPulseLeftMs"],
                     "/", self._stateArgs["_AlignPulseRightMs"],
                     "phase=", "STABLE" if bothStable else "PULSE",
                     "stable=", self._stateArgs["_AlignStableCount"], "/", stableSamples)

        if self._stateArgs["_AlignStableCount"] >= stableSamples:
            log.warn("drv", "LineSquare DONE",
                     "elapsedMs=", elapsed,
                     "left=", leftReflection, "leftError=", leftError,
                     "right=", rightReflection, "rightError=", rightError,
                     "stableSamples=", self._stateArgs["_AlignStableCount"])
            self._finishAction()

    # ---- Drive: JoinLineSingle ----
    def _lightSideValid(self, sensorSide):
        if sensorSide == "Left":
            return self.sensors.leftLightValid()
        if sensorSide == "Right":
            return self.sensors.rightLightValid()
        return False

    def _lineFollowSensorsValid(self):
        mode = self._stateArgs.get("Mode", "Edge")
        if mode == "Center":
            return self.sensors.leftLightValid() and self.sensors.rightLightValid()
        return self._lightSideValid(self._stateArgs.get("EdgeSide", "Left"))

    def _tickJoinLineSingle(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 2500))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            self._finishAction("Timeout")
            return

        sensorSide = self._stateArgs.get("SensorSide", "Left")
        if not self._lightSideValid(sensorSide):
            log.warn("drv", "JoinLineSingle: invalid light sensor. side=", sensorSide)
            self._finishAction("SensorInvalid")
            return
        reflection = self.sensors.leftLight() if sensorSide == "Left" else self.sensors.rightLight()

        isBlack = reflection <= self.blackThreshold
        isWhite = reflection >= self.whiteThreshold
        onEdge = (not isBlack) and (not isWhite)

        debounce = int(self._stateArgs.get("DebounceSamples", 4))
        self._stateArgs["_EdgeStableCount"] = self._stateArgs["_EdgeStableCount"] + 1 if onEdge else 0
        if self._stateArgs["_EdgeStableCount"] >= debounce:
            self._finishAction()
            return

        forwardPercent = float(self._stateArgs.get("ForwardSpeedPercent", 18))
        forwardSpeed = self._percentToDegPerSec(forwardPercent)

        steerStrength = clamp(float(self._stateArgs.get("SteeringStrength", 40)), 0, 100)

        if isWhite:
            steer = steerStrength if sensorSide == "Left" else -steerStrength
        elif isBlack:
            steer = -steerStrength if sensorSide == "Left" else steerStrength
        else:
            steer = 0

        self._moveSteered(
            forwardSpeed,
            steer,
            self._stateArgs.get("AccelDegPerSec2", 500)
        )

    # ---- Drive: Follow line ----
    def _edgeTarget(self):
        return (self.blackThreshold + self.whiteThreshold) / 2.0

    def _lineFollowSpeeds(self, baseSpeed):
        mode = self._stateArgs.get("Mode", "Edge")         # "Edge" or "Center"
        edgeSide = self._stateArgs.get("EdgeSide", "Left") # "Left" or "Right"
        self._lineKp = float(self._stateArgs.get("LineKp", 0.9))

        left = self.sensors.leftLight()
        right = self.sensors.rightLight()

        if mode == "Center":
            error = left - right
        else:
            target = self._edgeTarget()
            if edgeSide == "Left":
                error = left - target
            else:
                error = target - right

        steer = self._lineKp * error

        leftSpeed = baseSpeed + steer
        rightSpeed = baseSpeed - steer

        maxAllowed = self._percentToDegPerSec(self._stateArgs.get("MaxSpeedPercent", 35))
        leftSpeed = clamp(leftSpeed, -maxAllowed, maxAllowed)
        rightSpeed = clamp(rightSpeed, -maxAllowed, maxAllowed)

        return leftSpeed, rightSpeed

    def _setupFollowLineForDistance(self):
        distanceMm = float(self._stateArgs.get("DistanceMm", 0))
        self.sensors.resetWheelEncoders()
        self._stateArgs["_TargetDistanceDeg"] = mmToMotorDeg(distanceMm, self.wheelDiameterMm)

        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", 35))
        minPercent = float(self._stateArgs.get("MinSpeedPercent", 15))
        accel = float(self._stateArgs.get("AccelDegPerSec2", 500))
        decel = float(self._stateArgs.get("DecelDegPerSec2", 500))

        maxSpeed = self._percentToDegPerSec(maxPercent)
        minSpeed = self._percentToDegPerSec(minPercent)

        self._speedProfile = TrapezoidProfile(maxSpeed, minSpeed, accel, decel)
        self._speedProfile.reset()

    def _tickFollowLineForDistance(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 6000))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            log.warn("drv", "FollowLine: timeout. timeoutMs=", timeoutMs)
            self._finishAction("Timeout")
            return

        if not self._lineFollowSensorsValid():
            log.warn("drv", "FollowLine: required light sensor invalid.")
            self._finishAction("SensorInvalid")
            return

        traveledDeg = self._distanceDegAbsolute()
        remainingDeg = max(0.0, abs(self._stateArgs["_TargetDistanceDeg"]) - traveledDeg)

        if remainingDeg <= 2.0:
            log.warn("drv", "FollowLine: done. traveledDeg=", traveledDeg)
            self._finishAction()
            return

        baseSpeed = self._speedProfile.nextSpeed(remainingDeg, self._tickSeconds)
        leftSpeed, rightSpeed = self._lineFollowSpeeds(baseSpeed)

        self._moveTank(leftSpeed, rightSpeed, self._stateArgs.get("AccelDegPerSec2", 500))

        avgCommand = (abs(leftSpeed) + abs(rightSpeed)) / 2.0
        if self._stallCheckDistance(avgCommand):
            log.warn("drv", "FollowLine: stall detected, stopping.")
            self._finishAction("Stalled")


    def _setupFollowLineUntilColorChange(self):
        self._stateArgs["_StopStableCount"] = 0
        self._stateArgs["_StopArmed"] = False

    def _colorChangeDetected(self, reflection, stopWhen):
        # StopWhen: "BlackToWhite" or "WhiteToBlack"
        if stopWhen == "BlackToWhite":
            return reflection >= self.whiteThreshold
        return reflection <= self.blackThreshold

    def _tickFollowLineUntilColorChange(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 8000))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            self._finishAction("Timeout")
            return

        sensorSide = self._stateArgs.get("SensorSide", "Left")
        if not self._lineFollowSensorsValid() or not self._lightSideValid(sensorSide):
            log.warn("drv", "FollowLineUntilColorChange: required light sensor invalid.")
            self._finishAction("SensorInvalid")
            return

        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", 30))
        minPercent = float(self._stateArgs.get("MinSpeedPercent", 15))

        maxSpeed = self._percentToDegPerSec(maxPercent)
        minSpeed = self._percentToDegPerSec(minPercent)
        baseSpeed = clamp(maxSpeed, minSpeed, maxSpeed)

        leftSpeed, rightSpeed = self._lineFollowSpeeds(baseSpeed)

        self._moveTank(leftSpeed, rightSpeed, self._stateArgs.get("AccelDegPerSec2", 500))

        stopWhen = self._stateArgs.get("StopWhen", "BlackToWhite")
        debounce = int(self._stateArgs.get("DebounceSamples", 5))

        reflection = self.sensors.leftLight() if sensorSide == "Left" else self.sensors.rightLight()
        onSourceColor = reflection <= self.blackThreshold if stopWhen == "BlackToWhite" \
            else reflection >= self.whiteThreshold
        if onSourceColor:
            self._stateArgs["_StopArmed"] = True

        changed = self._stateArgs["_StopArmed"] and self._colorChangeDetected(reflection, stopWhen)

        self._stateArgs["_StopStableCount"] = self._stateArgs["_StopStableCount"] + 1 if changed else 0
        if self._stateArgs["_StopStableCount"] >= debounce:
            log.warn("drv", "FollowLineUntilColorChange: color change detected.",
                     "stopWhen=", stopWhen, "reflection=", reflection)
            self._finishAction()
            return

        avgCommand = (abs(leftSpeed) + abs(rightSpeed)) / 2.0
        if self._stallCheckDistance(avgCommand):
            self._finishAction("Stalled")


print("BOOT PLATFORM drive_bot.py LOADED | modified __SOURCE_MODIFIED_UTC__")
