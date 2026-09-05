# =========================
# drive_bot.py  (WHEELS)
# =========================
import runloop
import motor_pair
import motor
from hub import button

from pid import *
from motion_profile import *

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
        "TurnSpin",
        "TurnPivot",
        "WallSquareUp",
        "LineSquareUpDual",
        "JoinLineSingle",
        "FollowLineForDistance",
        "FollowLineUntilColorChange"
    ]

    def __init__(self, *, PairId, Sensors, WheelDiameterMm, MotorType, BlackThreshold, WhiteThreshold,
                 LeftWheelPolarity=1, RightWheelPolarity=1, PrintDebug=False):
        self.pairId = PairId
        self.sensors = Sensors
        self.wheelDiameterMm = float(WheelDiameterMm)

        # Empirically observed (port_scan.py Wheel Test) per-wheel sign needed
        # to drive straight forward - applied to every move_tank command.
        self.leftPolarity = int(LeftWheelPolarity)
        self.rightPolarity = int(RightWheelPolarity)

        self.blackThreshold = int(BlackThreshold)
        self.whiteThreshold = int(WhiteThreshold)

        self.printDebug = bool(PrintDebug)
        self.ratedMaxDegPerSec = self.MotorMaxRatingDegPerSec.get(MotorType, 1050)

        # queue and status tracking
        self._queue = []
        self._nextActionId = 1
        self._actionStatus = {}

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
        while self._actionStatus.get(actionId, None) != "Done":
            await runloop.sleep_ms(20)


    async def wait_all(self):
        while True:
            allDone = True
            for status in self._actionStatus.values():
                if status != "Done":
                    allDone = False
                    break
            if allDone:
                return
            await runloop.sleep_ms(20)


    async def task(self):
        while True:
            self._updateOneTick()
            await runloop.sleep_ms(20)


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
        return bool(stall.get("Enable", True))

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
        checkEveryMs = int(stall.get("CheckEveryMs", 250))
        minYawChangeDeg = float(stall.get("MinYawChangeDeg", 2))
        minCommand = float(stall.get("MinCommandDegPerSec", 150))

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
        elif actionName == "JoinLineSingle":
            self._stateArgs["_EdgeStableCount"] = 0
        elif actionName == "CalibrateMode":
            self._stateArgs["_LastPrintMs"] = self._stateStartMs
            self.sensors.resetWheelEncoders()

    def _finishAction(self):
        stopModeName = self._stateArgs.get("StopMode", "Brake") if self._stateArgs else "Brake"
        motor_pair.stop(self.pairId, stop=self._stopModeValue(stopModeName))

        if self._currentActionId is not None:
            self._actionStatus[self._currentActionId] = "Done"

        if self.printDebug:
            log.debug("drv", "DRIVE DONE:", self._currentActionId, self._stateName)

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
        self.sensors.resetWheelEncoders()
        self._stateArgs["_TargetDistanceDeg"] = mmToMotorDeg(distanceMm, self.wheelDiameterMm)
        self._stateArgs["_TargetYawDeg"] = self._resolveYaw(self._stateArgs.get("TargetYaw", "Keep"))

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


    def _tickDriveGyroDistance(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 4000))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            log.warn("drv", "DriveGyro: timeout. timeoutMs=", timeoutMs)
            self._finishAction()
            return

        traveledDeg = self._distanceDegAbsolute()
        targetDirection = 1.0 if self._stateArgs["_TargetDistanceDeg"] >= 0 else -1.0
        remainingDeg = max(0.0, abs(self._stateArgs["_TargetDistanceDeg"]) - traveledDeg)

        if remainingDeg <= 2.0:
            log.warn("drv", "DriveGyro: done. traveledDeg=", traveledDeg, "remainingDeg=", remainingDeg)
            self._finishAction()
            return

        baseSpeed = self._speedProfile.nextSpeed(remainingDeg, self._tickSeconds)

        yawNow = self.sensors.yawDeg()
        yawError = targetDirection * wrapDeg(self._stateArgs["_TargetYawDeg"] - yawNow)
        steeringCorrection = self._yawPid.update(yawError)

        # Sign matches TurnSpin's confirmed right>left=turn-right convention:
        # correcting a rightward drift needs left>right (turn left).
        leftSpeed = baseSpeed - steeringCorrection
        rightSpeed = baseSpeed + steeringCorrection

        maxAllowed = self._percentToDegPerSec(self._stateArgs.get("MaxSpeedPercent", 60))
        leftSpeed = clamp(leftSpeed, -maxAllowed, maxAllowed)
        rightSpeed = clamp(rightSpeed, -maxAllowed, maxAllowed)

        log.debug("drv", "DriveGyro: traveledDeg=", traveledDeg, "remainingDeg=", remainingDeg, 
                  "yawError=", yawError, "yawNow=", yawNow)
        log.debug("drv", "DriveGyro: leftSpeed=", leftSpeed, "rightSpeed=", rightSpeed, "maxAllowed=", maxAllowed)
        
        self._moveTank(
            targetDirection * leftSpeed,
            targetDirection * rightSpeed,
            self._stateArgs.get("AccelDegPerSec2", 600)
        )

        avgCommand = (abs(leftSpeed) + abs(rightSpeed)) / 2.0
        if self._stallCheckDistance(avgCommand):
            log.warn("drv", "DriveGyro: stall detected, stopping.")
            self._finishAction()


    # ---- Drive: TurnSpin ----
    def _setupTurnSpin(self):
        self._stateArgs["_TargetYawDeg"] = self._resolveYaw(self._stateArgs.get("TargetYaw", "Add:90"))

        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", 55))
        minPercent = float(self._stateArgs.get("MinSpeedPercent", 15))
        accel = float(self._stateArgs.get("AccelDegPerSec2", 700))
        decel = float(self._stateArgs.get("DecelDegPerSec2", 700))

        maxSpeed = self._percentToDegPerSec(maxPercent)
        minSpeed = self._percentToDegPerSec(minPercent)

        self._yawPid = PID(kp=1.6, ki=0.0, kd=0.05)
        self._speedProfile = TrapezoidProfile(maxSpeed, minSpeed, accel, decel)
        self._speedProfile.reset()


    def _tickTurnSpin(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 2500))
        settleDeg = float(self._stateArgs.get("SettleDeg", 2)) * 10.0
        
        if elapsedMs(self._stateStartMs) > timeoutMs:
            log.warn("drv", "TurnSpin: timeout. timeoutMs=", timeoutMs)
            self._finishAction()
            return

        yawNow = self.sensors.yawDeg()
        yawError = wrapDeg(self._stateArgs["_TargetYawDeg"] - yawNow)
        if abs(yawError) <= settleDeg:
            log.warn("drv", "TurnSpin: done. yawError=", yawError, "settleDeciDeg=", settleDeg)
            self._finishAction()
            return

        remaining = abs(yawError)
        speedCap = self._speedProfile.nextSpeed(remaining, self._tickSeconds)
        turnSpeed = self._yawPid.update(yawError)
        turnSpeed = clamp(turnSpeed, -speedCap, speedCap)

        log.info("drv", "TurnSpin: remaining=", remaining, "speedCap=", speedCap, 
                 "turnSpeed=", turnSpeed, "yawError=", yawError,
                 "_TargetYawDeg=", self._stateArgs["_TargetYawDeg"],
                 "yawNow=", yawNow)
        self._moveTank(turnSpeed, -turnSpeed, self._stateArgs.get("AccelDegPerSec2", 700))

        if self._stallCheckYaw(turnSpeed):
            log.warn("drv", "TurnSpin: stall detected, stopping.")
            self._finishAction()


    # ---- Drive: TurnPivot ----
    def _setupTurnPivot(self):
        self._stateArgs["Side"] = self._stateArgs.get("Side", "Left")
        self._stateArgs["_TargetYawDeg"] = self._resolveYaw(self._stateArgs.get("TargetYaw", "Add:45"))

        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", 55))
        minPercent = float(self._stateArgs.get("MinSpeedPercent", 15))
        accel = float(self._stateArgs.get("AccelDegPerSec2", 700))
        decel = float(self._stateArgs.get("DecelDegPerSec2", 700))

        maxSpeed = self._percentToDegPerSec(maxPercent)
        minSpeed = self._percentToDegPerSec(minPercent)

        self._yawPid = PID(kp=1.6, ki=0.0, kd=0.05)
        self._speedProfile = TrapezoidProfile(maxSpeed, minSpeed, accel, decel)
        self._speedProfile.reset()


    def _tickTurnPivot(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 2500))
        settleDeg = float(self._stateArgs.get("SettleDeg", 2)) * 10.0       # yaw is in deci degrees

        if elapsedMs(self._stateStartMs) > timeoutMs:
            log.warn("drv", "TurnPivot: timeout. timeoutMs=", timeoutMs)
            self._finishAction()
            return

        yawNow = self.sensors.yawDeg()
        yawError = wrapDeg(self._stateArgs["_TargetYawDeg"] - yawNow)
        if abs(yawError) <= settleDeg:
            log.warn("drv", "TurnPivot: done. yawError=", yawError, "settleDeciDeg=", settleDeg)
            self._finishAction()
            return

        remaining = abs(yawError)
        speedCap = self._speedProfile.nextSpeed(remaining, self._tickSeconds)
        pivotSpeed = self._yawPid.update(yawError)
        pivotSpeed = clamp(pivotSpeed, -speedCap, speedCap)

        if self._stateArgs["Side"] == "Left":
            leftSpeed = 0
            rightSpeed = int(-pivotSpeed)
        else:
            leftSpeed = int(pivotSpeed)
            rightSpeed = 0

        log.info("drv", "TurnPivot: remaining=", remaining, "speedCap=", speedCap, 
                 "pivotSpeed=", pivotSpeed, "yawError=", yawError,
                 "_TargetYawDeg=", self._stateArgs["_TargetYawDeg"],
                 "yawNow=", yawNow, "Side=", self._stateArgs["Side"])
        self._moveTank(leftSpeed, rightSpeed, self._stateArgs.get("AccelDegPerSec2", 700))

        if self._stallCheckYaw(pivotSpeed):
            log.warn("drv", "TurnPivot: stall detected, stopping.")
            self._finishAction()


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
    def _isOnColor(self, reflection, lineColor):
        if lineColor == "Black":
            return reflection <= self.blackThreshold
        return reflection >= self.whiteThreshold

    def _tickLineSquareUpDual(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 2500))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            self._finishAction()
            return

        lineColor = self._stateArgs.get("LineColor", "Black")
        debounce = int(self._stateArgs.get("DebounceSamples", 4))

        leftOn = self._isOnColor(self.sensors.leftLight(), lineColor)
        rightOn = self._isOnColor(self.sensors.rightLight(), lineColor)

        self._stateArgs["_LeftCount"] = self._stateArgs["_LeftCount"] + 1 if leftOn else 0
        self._stateArgs["_RightCount"] = self._stateArgs["_RightCount"] + 1 if rightOn else 0

        leftDone = self._stateArgs["_LeftCount"] >= debounce
        rightDone = self._stateArgs["_RightCount"] >= debounce

        approachPercent = float(self._stateArgs.get("ApproachSpeedPercent", 20))
        approachSpeed = self._percentToDegPerSec(approachPercent)

        leftSpeed = int(approachSpeed) if not leftDone else 0
        rightSpeed = int(approachSpeed) if not rightDone else 0

        self._moveTank(leftSpeed, rightSpeed, self._stateArgs.get("AccelDegPerSec2", 500))

        if leftDone and rightDone:
            self._finishAction()

    # ---- Drive: JoinLineSingle ----
    def _tickJoinLineSingle(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 2500))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            self._finishAction()
            return

        sensorSide = self._stateArgs.get("SensorSide", "Left")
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
            steer = -steerStrength if sensorSide == "Left" else steerStrength
        elif isBlack:
            steer = steerStrength if sensorSide == "Left" else -steerStrength
        else:
            steer = 0

        # steering API computes per-wheel speed internally, so wheel
        # polarity (used by _moveTank elsewhere) can't be applied here.
        motor_pair.move(
            self.pairId,
            int(clamp(steer, -100, 100)),
            velocity=int(forwardSpeed),
            acceleration=int(self._stateArgs.get("AccelDegPerSec2", 500))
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
                error = target - left
            else:
                error = right - target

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
            self._finishAction()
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
            self._finishAction()


    def _setupFollowLineUntilColorChange(self):
        self._stateArgs["_StopStableCount"] = 0

    def _colorChangeDetected(self, reflection, stopWhen):
        # StopWhen: "BlackToWhite" or "WhiteToBlack"
        if stopWhen == "BlackToWhite":
            return reflection >= self.whiteThreshold
        return reflection <= self.blackThreshold

    def _tickFollowLineUntilColorChange(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 8000))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            self._finishAction()
            return

        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", 30))
        minPercent = float(self._stateArgs.get("MinSpeedPercent", 15))

        maxSpeed = self._percentToDegPerSec(maxPercent)
        minSpeed = self._percentToDegPerSec(minPercent)
        baseSpeed = clamp(maxSpeed, minSpeed, maxSpeed)

        leftSpeed, rightSpeed = self._lineFollowSpeeds(baseSpeed)

        self._moveTank(leftSpeed, rightSpeed, self._stateArgs.get("AccelDegPerSec2", 500))

        sensorSide = self._stateArgs.get("SensorSide", "Left")
        stopWhen = self._stateArgs.get("StopWhen", "BlackToWhite")
        debounce = int(self._stateArgs.get("DebounceSamples", 5))

        reflection = self.sensors.leftLight() if sensorSide == "Left" else self.sensors.rightLight()
        changed = self._colorChangeDetected(reflection, stopWhen)

        self._stateArgs["_StopStableCount"] = self._stateArgs["_StopStableCount"] + 1 if changed else 0
        if self._stateArgs["_StopStableCount"] >= debounce:
            self._finishAction()
            return

        avgCommand = (abs(leftSpeed) + abs(rightSpeed)) / 2.0
        if self._stallCheckDistance(avgCommand):
            self._finishAction()
