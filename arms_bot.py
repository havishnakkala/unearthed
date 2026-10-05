# =========================
# arms_bot.py  (ARMS)
# =========================
import runloop
import motor

# Source-file runs need these helpers imported. The SPIKE single-file assembler
# has already inlined them before this module, and does not provide a
# ``math_utils`` module at runtime.
try:
    from math_utils import clamp, nowMs, elapsedMs
except ImportError:
    pass


class ArmBot:
    """Controls the Primary and Secondary attachment motors.

    Mission code uses finite, encoder-controlled rotations:
      a1 = arms.post(Action="ArmsSpinTo", PrimaryTargetDeg=90, SecondaryTargetDeg=0)
      await arms.wait(a1)

    GearRatio is motor encoder degrees divided by attachment-output degrees.
    Configured ratios are theoretical defaults; an action can provide a
    practical PrimaryGearRatio or SecondaryGearRatio override.
    """

    MotorMaxRatingDegPerSec = {"Small": 660, "Medium": 1110, "Large": 1050}
    StopModeMap = {"Coast": motor.COAST, "Brake": motor.BRAKE, "Hold": motor.HOLD}
    ACTIONS = ["ArmsCalibrateZero", "ArmsSpinTo", "ArmsSpinBy", "ArmsStop"]

    def __init__(self, *, PrimaryArmPort, PrimaryArmMotorType, PrimaryArmGearRatio,
                 SecondaryArmPort, SecondaryArmMotorType, SecondaryArmGearRatio,
                 PrintDebug=False):
        self.primaryArmPort = PrimaryArmPort
        self.secondaryArmPort = SecondaryArmPort
        self.primaryGearRatio = float(PrimaryArmGearRatio)
        self.secondaryGearRatio = float(SecondaryArmGearRatio)
        self.primaryRatedMaxDegPerSec = self.MotorMaxRatingDegPerSec.get(PrimaryArmMotorType, 1110)
        self.secondaryRatedMaxDegPerSec = self.MotorMaxRatingDegPerSec.get(SecondaryArmMotorType, 1110)
        self.printDebug = bool(PrintDebug)
        self._queue = []
        self._nextActionId = 1
        self._actionStatus = {}
        self._currentActionId = None
        self._stateName = "Idle"
        self._stateArgs = None
        self._stateStartMs = nowMs()
        self._lastStallCheckMs = nowMs()
        self._lastPrimaryPos = 0
        self._lastSecondaryPos = 0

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

    def status(self, actionId):
        return self._actionStatus.get(actionId, None)

    async def wait(self, actionId):
        while self._actionStatus.get(actionId, None) in ("Queued", "Running"):
            await runloop.sleep_ms(20)

    async def task(self):
        while True:
            self._updateOneTick()
            await runloop.sleep_ms(20)

    def emergencyStop(self, status="Fault"):
        motor.stop(self.primaryArmPort, stop=motor.BRAKE)
        motor.stop(self.secondaryArmPort, stop=motor.BRAKE)
        if self._currentActionId is not None:
            self._actionStatus[self._currentActionId] = status
        for item in self._queue:
            self._actionStatus[item["ActionId"]] = status
        self._queue = []
        self._currentActionId = None
        self._stateName = "Idle"
        self._stateArgs = None

    # ---- helpers ----
    def _stopModeValue(self, stopModeName):
        return self.StopModeMap.get(stopModeName, motor.BRAKE)

    def _motorPos(self, port):
        return motor.relative_position(port)

    def _resetPos(self):
        motor.reset_relative_position(self.primaryArmPort, 0)
        motor.reset_relative_position(self.secondaryArmPort, 0)

    def _ratio(self, name, configuredRatio):
        value = self._stateArgs.get(name, None)
        ratio = configuredRatio if value is None else float(value)
        if ratio <= 0:
            raise ValueError(name + " must be greater than zero")
        return ratio

    def _primaryRatio(self):
        return self._ratio("PrimaryGearRatio", self.primaryGearRatio)

    def _secondaryRatio(self):
        return self._ratio("SecondaryGearRatio", self.secondaryGearRatio)

    def _stallCheck(self, primaryCommand, secondaryCommand):
        """Return a precise terminal stall result, or None."""
        stall = self._stateArgs.get("Stall", {})
        if not bool(stall.get("Enable", True)):
            return None
        if elapsedMs(self._lastStallCheckMs) < int(stall.get("CheckEveryMs", 250)):
            return None

        primaryNow = self._motorPos(self.primaryArmPort)
        secondaryNow = self._motorPos(self.secondaryArmPort)
        primaryProgress = abs(primaryNow - self._lastPrimaryPos)
        secondaryProgress = abs(secondaryNow - self._lastSecondaryPos)
        self._lastPrimaryPos = primaryNow
        self._lastSecondaryPos = secondaryNow
        self._lastStallCheckMs = nowMs()

        minProgress = float(stall.get("MinProgressDeg", 5))
        minCommand = float(stall.get("MinCommandDegPerSec", 120))
        primaryStalled = abs(primaryCommand) >= minCommand and primaryProgress < minProgress
        secondaryStalled = abs(secondaryCommand) >= minCommand and secondaryProgress < minProgress
        if primaryStalled and secondaryStalled:
            return "BothStalled"
        if primaryStalled:
            return "PrimaryStalled"
        if secondaryStalled:
            return "SecondaryStalled"
        return None

    def _startAction(self, actionId, actionName, args):
        self._currentActionId = actionId
        self._actionStatus[actionId] = "Running"
        self._stateName = actionName
        self._stateArgs = dict(args)
        self._stateStartMs = nowMs()
        self._lastStallCheckMs = self._stateStartMs
        self._lastPrimaryPos = self._motorPos(self.primaryArmPort)
        self._lastSecondaryPos = self._motorPos(self.secondaryArmPort)
        if self.printDebug:
            print("ARMS START:", actionId, actionName)

        if actionName == "ArmsCalibrateZero":
            self._resetPos()
            self._finishAction("Done")
        elif actionName == "ArmsSpinTo":
            self._setupSpinTo()
        elif actionName == "ArmsSpinBy":
            self._setupSpinBy()
        elif actionName == "ArmsStop":
            self._finishAction("Done")

    def _finishAction(self, result="Done"):
        stopModeName = self._stateArgs.get("StopMode", "Brake") if self._stateArgs else "Brake"
        motor.stop(self.primaryArmPort, stop=self._stopModeValue(stopModeName))
        motor.stop(self.secondaryArmPort, stop=self._stopModeValue(stopModeName))
        self._logSpinResult(result)
        if self._currentActionId is not None:
            self._actionStatus[self._currentActionId] = result
        if self.printDebug:
            print("ARMS DONE:", self._currentActionId, self._stateName, result)
        self._currentActionId = None
        self._stateName = "Idle"
        self._stateArgs = None

    def _updateOneTick(self):
        if self._stateName == "Idle":
            if self._queue:
                item = self._queue.pop(0)
                self._startAction(item["ActionId"], item["Action"], item["Args"])
            return
        if self._stateName == "ArmsSpinTo" or self._stateName == "ArmsSpinBy":
            self._tickArmsSpin()
        else:
            self._finishAction("Done")

    # ---- target setup ----
    def _logSpinPlan(self):
        if not self.printDebug:
            return
        pRatio = self._stateArgs["_PrimaryRatio"]
        sRatio = self._stateArgs["_SecondaryRatio"]
        pStart = self._stateArgs["_PrimaryStartMotorDeg"]
        sStart = self._stateArgs["_SecondaryStartMotorDeg"]
        pTarget = self._stateArgs["_PrimaryTargetMotorDeg"]
        sTarget = self._stateArgs["_SecondaryTargetMotorDeg"]
        print("ARMS PLAN {} P: input={} ratio={} motor={}->{} output={}->{}".format(
            self._stateName, self._stateArgs["_PrimaryInputDeg"], pRatio,
            pStart, pTarget, pStart / pRatio, pTarget / pRatio))
        print("ARMS PLAN {} S: input={} ratio={} motor={}->{} output={}->{}".format(
            self._stateName, self._stateArgs["_SecondaryInputDeg"], sRatio,
            sStart, sTarget, sStart / sRatio, sTarget / sRatio))

    def _logSpinResult(self, result):
        if not self.printDebug or self._stateArgs is None:
            return
        if "_PrimaryTargetMotorDeg" not in self._stateArgs:
            return
        pRatio = self._stateArgs["_PrimaryRatio"]
        sRatio = self._stateArgs["_SecondaryRatio"]
        pNow = self._motorPos(self.primaryArmPort)
        sNow = self._motorPos(self.secondaryArmPort)
        pTarget = self._stateArgs["_PrimaryTargetMotorDeg"]
        sTarget = self._stateArgs["_SecondaryTargetMotorDeg"]
        print("ARMS RESULT {} P: motor={} target={} error={} output={} target={}".format(
            result, pNow, pTarget, pTarget - pNow, pNow / pRatio, pTarget / pRatio))
        print("ARMS RESULT {} S: motor={} target={} error={} output={} target={}".format(
            result, sNow, sTarget, sTarget - sNow, sNow / sRatio, sTarget / sRatio))

    def _setupSpinTo(self):
        primaryTargetDeg = float(self._stateArgs.get("PrimaryTargetDeg", 0))
        secondaryTargetDeg = float(self._stateArgs.get("SecondaryTargetDeg", 0))
        pRatio = self._primaryRatio()
        sRatio = self._secondaryRatio()
        self._stateArgs["_PrimaryRatio"] = pRatio
        self._stateArgs["_SecondaryRatio"] = sRatio
        self._stateArgs["_PrimaryInputDeg"] = primaryTargetDeg
        self._stateArgs["_SecondaryInputDeg"] = secondaryTargetDeg
        self._stateArgs["_PrimaryStartMotorDeg"] = self._motorPos(self.primaryArmPort)
        self._stateArgs["_SecondaryStartMotorDeg"] = self._motorPos(self.secondaryArmPort)
        self._stateArgs["_PrimaryTargetMotorDeg"] = primaryTargetDeg * pRatio
        self._stateArgs["_SecondaryTargetMotorDeg"] = secondaryTargetDeg * sRatio
        self._logSpinPlan()

    def _setupSpinBy(self):
        primaryByDeg = float(self._stateArgs.get("PrimaryByDeg", 0))
        secondaryByDeg = float(self._stateArgs.get("SecondaryByDeg", 0))
        pRatio = self._primaryRatio()
        sRatio = self._secondaryRatio()
        pStart = self._motorPos(self.primaryArmPort)
        sStart = self._motorPos(self.secondaryArmPort)
        self._stateArgs["_PrimaryRatio"] = pRatio
        self._stateArgs["_SecondaryRatio"] = sRatio
        self._stateArgs["_PrimaryInputDeg"] = primaryByDeg
        self._stateArgs["_SecondaryInputDeg"] = secondaryByDeg
        self._stateArgs["_PrimaryStartMotorDeg"] = pStart
        self._stateArgs["_SecondaryStartMotorDeg"] = sStart
        self._stateArgs["_PrimaryTargetMotorDeg"] = pStart + primaryByDeg * pRatio
        self._stateArgs["_SecondaryTargetMotorDeg"] = sStart + secondaryByDeg * sRatio
        self._logSpinPlan()

    # ---- control tick ----
    def _tickArmsSpin(self):
        if elapsedMs(self._stateStartMs) > int(self._stateArgs.get("TimeoutMs", 2500)):
            self._finishAction("Timeout")
            return

        maxPercent = float(self._stateArgs.get("MaxSpeedPercent", 50))
        primaryMax = self.primaryRatedMaxDegPerSec * (maxPercent / 100.0)
        secondaryMax = self.secondaryRatedMaxDegPerSec * (maxPercent / 100.0)
        settleDeg = float(self._stateArgs.get("SettleMotorDeg", 3))
        primaryError = self._stateArgs["_PrimaryTargetMotorDeg"] - self._motorPos(self.primaryArmPort)
        secondaryError = self._stateArgs["_SecondaryTargetMotorDeg"] - self._motorPos(self.secondaryArmPort)
        primaryDone = abs(primaryError) <= settleDeg
        secondaryDone = abs(secondaryError) <= settleDeg
        if primaryDone and secondaryDone:
            self._finishAction("Done")
            return

        primarySpeed = clamp(primaryError * 5.0, -primaryMax, primaryMax)
        secondarySpeed = clamp(secondaryError * 5.0, -secondaryMax, secondaryMax)
        if primaryDone:
            primarySpeed = 0
        if secondaryDone:
            secondarySpeed = 0
        acceleration = int(self._stateArgs.get("AccelDegPerSec2", 800))
        motor.run(self.primaryArmPort, int(primarySpeed), acceleration=acceleration)
        motor.run(self.secondaryArmPort, int(secondarySpeed), acceleration=acceleration)
        result = self._stallCheck(primarySpeed, secondarySpeed)
        if result is not None:
            self._finishAction(result)
