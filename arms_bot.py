# =========================
# arm_bot.py  (ARMS)
# =========================
import runloop
import motor

from math_utils import *

class ArmBot:
    """
    ArmBot controls two arm motors (Left + Right) in parallel with DriveBot.

    Mission code does:
      armActionId = arms.post(Action="ArmsMoveTo", LeftArmDeg=90, RightArmDeg=90, ...)
      await arms.wait(armActionId)

    Gear ratio:
      MotorDeg = ArmDeg * GearRatio
    """

    MotorMaxRatingDegPerSec = {"Small": 660, "Medium": 1110, "Large": 1050}

    StopModeMap = {
        "Coast": motor.COAST,
        "Brake": motor.BRAKE,
        "Hold": motor.HOLD
    }

    ACTIONS = [
        "ArmsCalibrateZero",
        "ArmsMoveTo",
        "ArmsMoveBy",
        "ArmsStop"
    ]

    def __init__(self, *, Arm1Port, Arm1MotorType, Arm1GearRatio, Arm2Port, Arm2MotorType, Arm2GearRatio, PrintDebug=False):
        self.leftArmPort = Arm1Port
        self.rightArmPort = Arm2Port

        # Unused
        self.leftGearRatio = float(Arm1GearRatio)
        self.rightGearRatio = float(Arm2GearRatio)
        self.leftRatedMaxDegPerSec = self.MotorMaxRatingDegPerSec.get(Arm1MotorType, 1110)
        self.rightRatedMaxDegPerSec = self.MotorMaxRatingDegPerSec.get(Arm2MotorType, 1110)
        # Unused
        
        self.gearRatio = float(Arm1GearRatio)                                           # TODO: support multi arms
        self.ratedMaxDegPerSec = self.MotorMaxRatingDegPerSec.get(Arm1MotorType, 1110)  # TODO: support multi arms

        self.printDebug = bool(PrintDebug)

        self._queue = []
        self._nextActionId = 1
        self._actionStatus = {}

        self._currentActionId = None
        self._stateName = "Idle"
        self._stateArgs = None
        self._stateStartMs = nowMs()

        # Stall tracking for both motors
        self._lastStallCheckMs = nowMs()
        self._lastLeftPos = 0
        self._lastRightPos = 0


    # ---- public API ----
    def post(self, *, Action, **Args):
        if Action not in self.ACTIONS:
            raise ValueError("Unknown Arm Action: " + str(Action))

        actionId = self._nextActionId
        self._nextActionId += 1

        self._queue.append({"ActionId": actionId, "Action": Action, "Args": Args})
        self._actionStatus[actionId] = "Queued"

        if self.printDebug:
            print("ARMS POST:", actionId, Action)

        return actionId

    async def wait(self, actionId):
        while self._actionStatus.get(actionId, None) != "Done":
            await runloop.sleep_ms(20)

    async def UpdateForever(self):
        while True:
            self._updateOneTick()
            await runloop.sleep_ms(20)

    # ---- helpers ----
    def _stopModeValue(self, stopModeName):
        return self.StopModeMap.get(stopModeName, motor.BRAKE)

    def _motorPos(self, port):
        return motor.relative_position(port)

    def _resetPos(self):
        motor.reset_relative_position(self.leftArmPort, 0)
        motor.reset_relative_position(self.rightArmPort, 0)

    def _stallEnabled(self):
        stall = self._stateArgs.get("Stall", {})
        return bool(stall.get("Enable", True))

    def _stallCheck(self, commandedSpeedDegPerSec):
        if not self._stallEnabled():
            return False

        stall = self._stateArgs.get("Stall", {})
        checkEveryMs = int(stall.get("CheckEveryMs", 250))
        minProgressDeg = float(stall.get("MinProgressDeg", 5))
        minCommand = float(stall.get("MinCommandDegPerSec", 120))

        if abs(commandedSpeedDegPerSec) < minCommand:
            return False

        if elapsedMs(self._lastStallCheckMs) < checkEveryMs:
            return False

        leftNow = self._motorPos(self.leftArmPort)
        rightNow = self._motorPos(self.rightArmPort)

        leftProgress = abs(leftNow - self._lastLeftPos)
        rightProgress = abs(rightNow - self._lastRightPos)

        self._lastLeftPos = leftNow
        self._lastRightPos = rightNow
        self._lastStallCheckMs = nowMs()

        # If BOTH arms barely moved, we treat it as stall.
        return (leftProgress < minProgressDeg) and (rightProgress < minProgressDeg)

    def _startAction(self, actionId, actionName, args):
        self._currentActionId = actionId
        self._actionStatus[actionId] = "Running"
        self._stateName = actionName
        self._stateArgs = dict(args)
        self._stateStartMs = nowMs()

        self._lastStallCheckMs = self._stateStartMs
        self._lastLeftPos = self._motorPos(self.leftArmPort)
        self._lastRightPos = self._motorPos(self.rightArmPort)

        if self.printDebug:
            print("ARMS START:", actionId, actionName)

        if actionName == "ArmsCalibrateZero":
            self._resetPos()
            self._finishAction()
        elif actionName == "ArmsMoveTo":
            self._setupMoveTo()
        elif actionName == "ArmsMoveBy":
            self._setupMoveBy()
        elif actionName == "ArmsStop":
            self._finishAction()

    def _finishAction(self):
        stopModeName = self._stateArgs.get("StopMode", "Brake") if self._stateArgs else "Brake"
        motor.stop(self.leftArmPort, stop=self._stopModeValue(stopModeName))
        motor.stop(self.rightArmPort, stop=self._stopModeValue(stopModeName))

        if self._currentActionId is not None:
            self._actionStatus[self._currentActionId] = "Done"

        if self.printDebug:
            print("ARMS DONE:", self._currentActionId, self._stateName)

        self._currentActionId = None
        self._stateName = "Idle"
        self._stateArgs = None

    def _updateOneTick(self):
        if self._stateName == "Idle":
            if self._queue:
                item = self._queue.pop(0)
                self._startAction(item["ActionId"], item["Action"], item["Args"])
            return

        if self._stateName == "ArmsMoveTo" or self._stateName == "ArmsMoveBy":
            self._tickArmsMove()
        else:
            self._finishAction()

    # ---- move setup ----
    def _degToMotorDeg(self, armDeg):
        return float(armDeg) * self.gearRatio

    def _setupMoveTo(self):
        # Targets are in ARM degrees (kid-friendly)
        leftArmDeg = float(self._stateArgs.get("LeftArmDeg", 0))
        rightArmDeg = float(self._stateArgs.get("RightArmDeg", 0))

        self._stateArgs["_LeftTargetMotorDeg"] = self._degToMotorDeg(leftArmDeg)
        self._stateArgs["_RightTargetMotorDeg"] = self._degToMotorDeg(rightArmDeg)

    def _setupMoveBy(self):
        leftByDeg = float(self._stateArgs.get("LeftByDeg", 0))
        rightByDeg = float(self._stateArgs.get("RightByDeg", 0))

        leftNow = self._motorPos(self.leftArmPort)
        rightNow = self._motorPos(self.rightArmPort)

        self._stateArgs["_LeftTargetMotorDeg"] = leftNow + self._degToMotorDeg(leftByDeg)
        self._stateArgs["_RightTargetMotorDeg"] = rightNow + self._degToMotorDeg(rightByDeg)

    # ---- move tick ----
    def _tickArmsMove(self):
        timeoutMs = int(self._stateArgs.get("TimeoutMs", 2500))
        if elapsedMs(self._stateStartMs) > timeoutMs:
            self._finishAction()
            return

        # Speeds: percent -> deg/sec
        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", 50))
        maxSpeed = self.ratedMaxDegPerSec * (maxPercent / 100.0)

        # "close enough" threshold
        settleDeg = float(self._stateArgs.get("SettleMotorDeg", 3))

        # Current positions
        leftNow = self._motorPos(self.leftArmPort)
        rightNow = self._motorPos(self.rightArmPort)

        leftTarget = self._stateArgs["_LeftTargetMotorDeg"]
        rightTarget = self._stateArgs["_RightTargetMotorDeg"]

        leftError = leftTarget - leftNow
        rightError = rightTarget - rightNow

        leftDone = abs(leftError) <= settleDeg
        rightDone = abs(rightError) <= settleDeg

        if leftDone and rightDone:
            self._finishAction()
            return

        # Simple control:
        # If error is positive, run forward. If negative, run backward.
        # Speed gets smaller when close to target (helps not overshoot).
        leftSpeed = clamp(leftError * 5.0, -maxSpeed, maxSpeed)
        rightSpeed = clamp(rightError * 5.0, -maxSpeed, maxSpeed)

        # If one side is already done, stop that side
        if leftDone:
            leftSpeed = 0
        if rightDone:
            rightSpeed = 0

        motor.run(self.leftArmPort, int(leftSpeed), acceleration=int(self._stateArgs.get("AccelDegPerSec2", 800)))
        motor.run(self.rightArmPort, int(rightSpeed), acceleration=int(self._stateArgs.get("AccelDegPerSec2", 800)))

        # Stall detection
        if self._stallCheck((abs(leftSpeed) + abs(rightSpeed)) / 2.0):
            self._finishAction()