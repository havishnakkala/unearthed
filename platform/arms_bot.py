# =========================
# arms_bot.py  (ARMS)
# =========================
import runloop
import motor

# Import helpers only when they have not already been included in the bundle.
try:
    clamp, nowMs, elapsedMs
except NameError:
    from platform.math_utils import *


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

    async def homePrimary(self, Direction, ReleaseDeg=45, CheckEveryMs=50):
        return await self._homeArm("Primary", Direction, ReleaseDeg, CheckEveryMs)

    async def homeSecondary(self, Direction, ReleaseDeg=45, CheckEveryMs=50):
        return await self._homeArm("Secondary", Direction, ReleaseDeg, CheckEveryMs)

    async def _homeArm(self, armName, Direction, ReleaseDeg, CheckEveryMs):
        direction = str(Direction).upper()
        if direction == "CW":
            directionSign = 1
        elif direction == "CCW":
            directionSign = -1
        else:
            raise ValueError("Direction must be CW or CCW")
        releaseDeg = float(ReleaseDeg)
        if releaseDeg <= 0:
            raise ValueError("ReleaseDeg must be greater than zero")

        checkEveryMs = int(CheckEveryMs)
        if checkEveryMs <= 0:
            raise ValueError("CheckEveryMs must be greater than zero")
        consecutiveChecks = 3 if armName == "Primary" else 1

        if armName == "Primary":
            unlock = self.post(
                Action="ArmsSpinBy", PrimaryByDeg=-10 * directionSign,
                MaxSpeedPercent=20, TimeoutMs=1000, StopMode="Coast"
            )
        else:
            unlock = self.post(
                Action="ArmsSpinBy", SecondaryByDeg=-10 * directionSign,
                MaxSpeedPercent=20, TimeoutMs=1000, StopMode="Coast"
            )
        await self.wait(unlock)
        if self.status(unlock) != "Done":
            return "Unlock" + str(self.status(unlock))

        homeArgs = {
            "Action": "ArmsSpinBy",
            armName + "ByDeg": 400 * directionSign,
            "MaxSpeedPercent": 5,
            "AccelDegPerSec2": 800,
            "TimeoutMs": 14000,
            "StopMode": "Coast",
            "Stall": {"StartupGraceMs": 300, "CheckEveryMs": checkEveryMs,
                      "MinProgressDeg": 1, "MinCommandDegPerSec": 30,
                      "ConsecutiveChecks": consecutiveChecks, "ArmAfterProgressDeg": 5,
                      "LogEveryCheck": True}
        }
        home = self.post(**homeArgs)
        await self.wait(home)
        homeResult = self.status(home)
        if homeResult != armName + "Stalled":
            return "HomeNotStalled" if homeResult == "Done" else homeResult

        await runloop.sleep_ms(250)
        releaseArgs = {
            "Action": "ArmsSpinBy",
            armName + "ByDeg": -releaseDeg * directionSign,
            "MaxSpeedPercent": 25,
            "TimeoutMs": 1500,
            "StopMode": "Coast"
        }
        release = self.post(**releaseArgs)
        await self.wait(release)
        if self.status(release) != "Done":
            return "Release" + str(self.status(release))

        calibrate = self.post(Action="ArmsCalibrateZero", StopMode="Coast")
        await self.wait(calibrate)
        return self.status(calibrate)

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
        if not bool(stall.get("Enable", False)):
            return None
        if elapsedMs(self._stateStartMs) < int(stall.get("StartupGraceMs", 0)):
            self._lastStallCheckMs = nowMs()
            self._lastPrimaryPos = self._motorPos(self.primaryArmPort)
            self._lastSecondaryPos = self._motorPos(self.secondaryArmPort)
            return None
        if elapsedMs(self._lastStallCheckMs) < int(stall.get("CheckEveryMs", 250)):
            return None

        primaryNow = self._motorPos(self.primaryArmPort)
        secondaryNow = self._motorPos(self.secondaryArmPort)
        primaryProgress = abs(primaryNow - self._lastPrimaryPos)
        secondaryProgress = abs(secondaryNow - self._lastSecondaryPos)
        primaryTotalProgress = abs(primaryNow - self._stateArgs["_PrimaryStallStartPos"])
        secondaryTotalProgress = abs(secondaryNow - self._stateArgs["_SecondaryStallStartPos"])
        primaryDirectedProgress = ((primaryNow - self._stateArgs["_PrimaryStallStartPos"])
                       * (1 if primaryCommand > 0 else -1)) if primaryCommand != 0 else 0
        secondaryDirectedProgress = ((secondaryNow - self._stateArgs["_SecondaryStallStartPos"])
                         * (1 if secondaryCommand > 0 else -1)) if secondaryCommand != 0 else 0
        self._lastPrimaryPos = primaryNow
        self._lastSecondaryPos = secondaryNow
        self._lastStallCheckMs = nowMs()

        minProgress = float(stall.get("MinProgressDeg", 5))
        minCommand = float(stall.get("MinCommandDegPerSec", 120))
        requiredChecks = max(1, int(stall.get("ConsecutiveChecks", 1)))
        armAfterProgress = float(stall.get("ArmAfterProgressDeg", 0))
        primaryArmed = bool(self._stateArgs.get("_PrimaryStallArmed", False))
        secondaryArmed = bool(self._stateArgs.get("_SecondaryStallArmed", False))
        if primaryDirectedProgress >= armAfterProgress:
            primaryArmed = True
            self._stateArgs["_PrimaryStallArmed"] = True
        if secondaryDirectedProgress >= armAfterProgress:
            secondaryArmed = True
            self._stateArgs["_SecondaryStallArmed"] = True
        primaryLowProgress = primaryArmed and abs(primaryCommand) >= minCommand and primaryProgress < minProgress
        secondaryLowProgress = secondaryArmed and abs(secondaryCommand) >= minCommand and secondaryProgress < minProgress
        self._stateArgs["_PrimaryLowProgressChecks"] = (
            self._stateArgs.get("_PrimaryLowProgressChecks", 0) + 1 if primaryLowProgress else 0
        )
        self._stateArgs["_SecondaryLowProgressChecks"] = (
            self._stateArgs.get("_SecondaryLowProgressChecks", 0) + 1 if secondaryLowProgress else 0
        )
        if self.printDebug and (bool(stall.get("LogEveryCheck", False)) or primaryLowProgress or secondaryLowProgress):
            print("ARMS STALL CHECK: P pos={} progress={} total={} directed={} cmd={} armed={} checks={}/{} S pos={} progress={} total={} directed={} cmd={} armed={} checks={}/{}".format(
                primaryNow, primaryProgress, primaryTotalProgress, primaryDirectedProgress, int(primaryCommand), primaryArmed,
                self._stateArgs["_PrimaryLowProgressChecks"], requiredChecks,
                secondaryNow, secondaryProgress, secondaryTotalProgress, secondaryDirectedProgress, int(secondaryCommand), secondaryArmed,
                self._stateArgs["_SecondaryLowProgressChecks"], requiredChecks))
        primaryStalled = self._stateArgs["_PrimaryLowProgressChecks"] >= requiredChecks
        secondaryStalled = self._stateArgs["_SecondaryLowProgressChecks"] >= requiredChecks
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
        self._stateArgs["_PrimaryStallStartPos"] = self._lastPrimaryPos
        self._stateArgs["_SecondaryStallStartPos"] = self._lastSecondaryPos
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
    def _armSpeed(self, error, ratedMax, maxPercent, minPercent, decel, settleDeg):
        maxSpeed = ratedMax * (maxPercent / 100.0)
        speed = min(abs(error) * 5.0, maxSpeed)
        if minPercent > 0:
            minSpeed = ratedMax * (minPercent / 100.0)
            remaining = max(0.0, abs(error) - settleDeg)
            stoppingSpeed = (2.0 * decel * remaining) ** 0.5
            speed = min(max(speed, minSpeed), stoppingSpeed)
        return speed if error >= 0 else -speed

    def _armMoveDone(self, error, inputDeg, settleDeg):
        if self._stateName != "ArmsSpinBy" or inputDeg == 0:
            return abs(error) <= settleDeg
        if inputDeg > 0:
            return error <= settleDeg
        return error >= -settleDeg

    def _tickArmsSpin(self):
        if elapsedMs(self._stateStartMs) > int(self._stateArgs.get("TimeoutMs", 2500)):
            self._finishAction("Timeout")
            return

        maxPercent = clamp(float(self._stateArgs.get("MaxSpeedPercent", 50)), 0, 100)
        minPercent = clamp(float(self._stateArgs.get("MinSpeedPercent", 0)), 0, maxPercent)
        decel = max(1.0, float(self._stateArgs.get("DecelDegPerSec2", 800)))
        settleDeg = float(self._stateArgs.get("SettleMotorDeg", 3))
        primaryError = self._stateArgs["_PrimaryTargetMotorDeg"] - self._motorPos(self.primaryArmPort)
        secondaryError = self._stateArgs["_SecondaryTargetMotorDeg"] - self._motorPos(self.secondaryArmPort)
        primaryDone = self._armMoveDone(
            primaryError, self._stateArgs["_PrimaryInputDeg"], settleDeg
        )
        secondaryDone = self._armMoveDone(
            secondaryError, self._stateArgs["_SecondaryInputDeg"], settleDeg
        )
        if primaryDone and secondaryDone:
            self._finishAction("Done")
            return

        primarySpeed = self._armSpeed(
            primaryError, self.primaryRatedMaxDegPerSec,
            maxPercent, minPercent, decel, settleDeg
        )
        secondarySpeed = self._armSpeed(
            secondaryError, self.secondaryRatedMaxDegPerSec,
            maxPercent, minPercent, decel, settleDeg
        )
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


print("BOOT 025 PLATFORM arms_bot.py LOADED | modified __SOURCE_MODIFIED_UTC__")
