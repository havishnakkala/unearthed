import runloop
import time
import math
from hub import button, light_matrix, sound

# The single-file SPIKE assembler may preload RobotConfig but leave this nested
# import in the generated program. Import only when running this module standalone.
try:
    RobotConfig
except NameError:
    from platform.robot_config import *

# ------------------------------------------------------------
# Small helper: wait for both actions (drive + arms)
# ------------------------------------------------------------
async def WaitDriveAndArms(driveActionId, armsActionId):
    global rig
    if driveActionId is not None:
        await rig.drive.wait(driveActionId)
    if armsActionId is not None:
        await rig.arms.wait(armsActionId)


async def WaitDriveWithDiagnostics(actionId, label, everyMs=250):
    global rig, log
    terminalStatuses = ("Done", "Timeout", "Stalled", "WrongDirection",
                        "SensorInvalid", "Fault")
    startedMs = time.ticks_ms()

    while True:
        status = rig.drive.status(actionId)
        elapsed = time.ticks_diff(time.ticks_ms(), startedMs)
        log.info("utest", label, "elapsedMs=", elapsed,
                 "actionId=", actionId, "status=", status,
                 "leftWheel=", rig.sensors.leftWheelDeg(),
                 "rightWheel=", rig.sensors.rightWheelDeg(),
                 "leftValid=", rig.sensors.leftLightValid(),
                 "rightValid=", rig.sensors.rightLightValid(),
                 "left=", rig.sensors.leftLight(),
                 "right=", rig.sensors.rightLight())
        if status in terminalStatuses:
            return status
        await runloop.sleep_ms(everyMs)


def _wrapYawDeciDeg(angleDeciDeg):
    while angleDeciDeg > 1800:
        angleDeciDeg -= 3600
    while angleDeciDeg < -1800:
        angleDeciDeg += 3600
    return angleDeciDeg


def _ReportDriveAccuracy(actionId, label, requestedDistanceMm, startYawDeciDeg):
    wheelDeg = (abs(rig.sensors.leftWheelDeg()) +
                abs(rig.sensors.rightWheelDeg())) / 2.0
    encoderDistanceMm = wheelDeg * math.pi * rig.drive.wheelDiameterMm / 360.0
    distanceErrorMm = encoderDistanceMm - abs(float(requestedDistanceMm))
    headingChangeDeg = _wrapYawDeciDeg(
        rig.sensors.yawDeg() - startYawDeciDeg) / 10.0
    status = rig.drive.status(actionId)
    passed = (status == "Done" and abs(distanceErrorMm) <= 15.0 and
              abs(headingChangeDeg) <= 2.0)
    print("ACCURACY {} {} status={} requestedMm={} encoderMm={:.1f} "
          "distanceErrorMm={:.1f} headingChangeDeg={:.1f}".format(
              label, "PASS" if passed else "FAIL", status,
              requestedDistanceMm, encoderDistanceMm, distanceErrorMm,
              headingChangeDeg))
    return passed


def _ReportTurnAccuracy(actionId, label, startYawDeciDeg, requestedTurnDeg):
    actualTurnDeciDeg = _wrapYawDeciDeg(
        rig.sensors.yawDeg() - startYawDeciDeg)
    errorDeg = _wrapYawDeciDeg(
        (float(requestedTurnDeg) * 10.0) - actualTurnDeciDeg) / 10.0
    actualTurnDeg = actualTurnDeciDeg / 10.0
    status = rig.drive.status(actionId)
    passed = status == "Done" and abs(errorDeg) <= 2.0
    print("ACCURACY {} {} status={} requestedDeg={} actualDeg={:.1f} "
          "errorDeg={:.1f}".format(
              label, "PASS" if passed else "FAIL", status,
              requestedTurnDeg, actualTurnDeg, errorDeg))
    return passed


def _ReportArcAccuracy(actionId, label, startYawDeciDeg,
                       radiusMm, angleDeg, direction):
    halfSpacingMm = rig.drive.wheelCenterSpacingMm / 2.0
    angleRad = abs(float(angleDeg)) * math.pi / 180.0
    outerMm = angleRad * (float(radiusMm) + halfSpacingMm)
    innerMm = angleRad * (float(radiusMm) - halfSpacingMm)
    expectedLeftMm = innerMm if direction == "Left" else outerMm
    expectedRightMm = outerMm if direction == "Left" else innerMm
    leftMm = (abs(rig.sensors.leftWheelDeg()) * math.pi *
              rig.drive.wheelDiameterMm / 360.0)
    rightMm = (abs(rig.sensors.rightWheelDeg()) * math.pi *
               rig.drive.wheelDiameterMm / 360.0)
    directionSign = -1.0 if direction == "Left" else 1.0
    actualTurnDeg = _wrapYawDeciDeg(
        rig.sensors.yawDeg() - startYawDeciDeg) / 10.0
    angleErrorDeg = _wrapYawDeciDeg(
        directionSign * abs(float(angleDeg)) * 10.0 -
        actualTurnDeg * 10.0) / 10.0
    leftErrorMm = leftMm - expectedLeftMm
    rightErrorMm = rightMm - expectedRightMm
    status = rig.drive.status(actionId)
    passed = (status == "Done" and abs(angleErrorDeg) <= 3.0 and
              abs(leftErrorMm) <= 20.0 and abs(rightErrorMm) <= 20.0)
    print("ACCURACY {} {} status={} actualTurnDeg={:.1f} angleErrorDeg={:.1f} "
          "leftMm={:.1f}/{:.1f} rightMm={:.1f}/{:.1f}".format(
              label, "PASS" if passed else "FAIL", status,
              actualTurnDeg, angleErrorDeg,
              leftMm, expectedLeftMm, rightMm, expectedRightMm))
    return passed


# ------------------------------------------------------------
# UNIT TEST: Calibrate everything (easy first test)
# ------------------------------------------------------------
async def UnitTest_CalibrateAll():
    global rig, log    
    log.debug("utest", "Running UnitTest_CalibrateAll")
    
    # 1) Drive calibration prints sensors
    d1 = rig.drive.post(
        Action="CalibrateMode",
        Title="Calibrate_Wheels_Gyro_Colors",
        DurationMs=8000,
        PrintEveryMs=250
    )
    await rig.drive.wait(d1)

    # 2) Arms set zero
    a1 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a1)


# ------------------------------------------------------------
# UNIT TEST: Arms basic moves (MoveTo + MoveBy)
# ------------------------------------------------------------
async def UnitTest_ArmsBasicMoves():
    global rig, log    
    log.debug("utest", "Running UnitTest_ArmsBasicMoves")

    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    for _ in range(12):  # 12 × 90° = 3 requested output rotations
        a1 = rig.arms.post(
            Action="ArmsSpinBy",
            PrimaryByDeg=-90,
            SecondaryByDeg=90,
            PrimaryGearRatio=1.8,
            SecondaryGearRatio=5.0,
            MaxSpeedPercent=40,
            AccelDegPerSec2=900,
            SettleMotorDeg=1,
            TimeoutMs=3000,
            StopMode="Hold"
        )
        await rig.arms.wait(a1)
        print("Arm test result:", rig.arms.status(a1))

    return
    
    # Move both arms up
    a1 = rig.arms.post(
        Action="ArmsSpinTo",
        PrimaryTargetDeg=90,
        SecondaryTargetDeg=90,
        MaxSpeedPercent=50,
        AccelDegPerSec2=800,
        TimeoutMs=3000,
        StopMode="Hold",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 5, "MinCommandDegPerSec": 120}
    )
    await rig.arms.wait(a1)

    # Move down a little (relative move)
    a2 = rig.arms.post(
        Action="ArmsSpinBy",
        PrimaryByDeg=-30,
        SecondaryByDeg=-30,
        MaxSpeedPercent=40,
        AccelDegPerSec2=800,
        TimeoutMs=2500,
        StopMode="Hold"
    )
    await rig.arms.wait(a2)

    # Return to zero
    a3 = rig.arms.post(
        Action="ArmsSpinTo",
        PrimaryTargetDeg=0,
        SecondaryTargetDeg=0,
        MaxSpeedPercent=45,
        TimeoutMs=3000,
        StopMode="Hold"
    )
    await rig.arms.wait(a3)


# ------------------------------------------------------------
# UNIT TEST: Drive straight with gyro, compact forward/reverse check
# ------------------------------------------------------------
async def UnitTest_DriveStraightGyro():
    global rig, log    
    log.debug("utest", "Running UnitTest_DriveStraightGyro")

    # Forward gyro drive with obstacle stop
    startYaw = rig.sensors.yawDeg()
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=2000,
        TargetYaw="Keep",
        MaxSpeedPercent=80,
        MinSpeedPercent=80,
        AccelDegPerSec2=1000,
        DecelDegPerSec2=1000,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=5000,
        StopMode="Brake",
        ObstacleStop={
            "Enable": True,
            "StopDistanceMm": 100,
            "ClosingSamples": 3,
            "ClosingToleranceMm": 5
        },
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(50)
    _ReportDriveAccuracy(d1, "Drive forward", 1600, startYaw)


# ------------------------------------------------------------
# UNIT TEST: Drive Reverse with gyro, compact forward/reverse check
# ------------------------------------------------------------
async def UnitTest_DriveReverseGyro():
    global rig, log    
    log.debug("utest", "Running UnitTest_DriveReverseGyro")

    # Reverse gyro drive
    startYaw = rig.sensors.yawDeg()
    d2 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-2000,
        TargetYaw="Keep",
        MaxSpeedPercent=80,
        MinSpeedPercent=80,
        AccelDegPerSec2=1000,
        DecelDegPerSec2=1000,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=5000,
        StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(d2)
    await runloop.sleep_ms(50)
    _ReportDriveAccuracy(d2, "Drive reverse", -1600, startYaw)


# ------------------------------------------------------------
# UNIT TEST: Spin turns
# ------------------------------------------------------------
async def UnitTest_TurnSpin():
    global rig, log
    log.debug("utest", "Running UnitTest_TurnSpin")

    startYaw = rig.sensors.yawDeg()
    d1 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:90",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    _ReportTurnAccuracy(d1, "Spin +90", startYaw, 90)

    startYaw = rig.sensors.yawDeg()
    d2 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:-90",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d2)
    await runloop.sleep_ms(300)
    _ReportTurnAccuracy(d2, "Spin -90", startYaw, -90)

    startYaw = rig.sensors.yawDeg()
    d3 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:-90",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d3)
    await runloop.sleep_ms(300)
    _ReportTurnAccuracy(d3, "Spin -90 repeat", startYaw, -90)

    startYaw = rig.sensors.yawDeg()
    d4 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:+90",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d4)
    await runloop.sleep_ms(300)
    _ReportTurnAccuracy(d4, "Spin +90 repeat", startYaw, 90)


# ------------------------------------------------------------
# UNIT TEST: Pivot turns
# ------------------------------------------------------------
async def UnitTest_TurnPivot():
    global rig, log
    log.debug("utest", "Running UnitTest_TurnPivot")

    startYaw = rig.sensors.yawDeg()
    d1 = rig.drive.post(
        Action="TurnPivot",
        Side="Right",
        TargetYaw="Add:90",
        MaxSpeedPercent=25,
        MinSpeedPercent=0,
        TurnKp=0.70,
        TurnKd=0.03,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=5500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    _ReportTurnAccuracy(d1, "Pivot right +90", startYaw, 90)

    startYaw = rig.sensors.yawDeg()
    d2 = rig.drive.post(
        Action="TurnPivot",
        Side="Right",
        TargetYaw="Add:-90",
        MaxSpeedPercent=25,
        MinSpeedPercent=0,
        TurnKp=0.70,
        TurnKd=0.03,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=5500,
        StopMode="Brake"
    )
    await rig.drive.wait(d2)
    await runloop.sleep_ms(300)
    _ReportTurnAccuracy(d2, "Pivot right -90", startYaw, -90)

    startYaw = rig.sensors.yawDeg()
    d3 = rig.drive.post(
        Action="TurnPivot",
        Side="Left",
        TargetYaw="Add:90",
        MaxSpeedPercent=25,
        MinSpeedPercent=0,
        TurnKp=0.70,
        TurnKd=0.03,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=5500,
        StopMode="Brake"
    )
    await rig.drive.wait(d3)
    await runloop.sleep_ms(300)
    _ReportTurnAccuracy(d3, "Pivot left +90", startYaw, 90)

    startYaw = rig.sensors.yawDeg()
    d4 = rig.drive.post(
        Action="TurnPivot",
        Side="Left",
        TargetYaw="Add:-90",
        MaxSpeedPercent=25,
        MinSpeedPercent=0,
        TurnKp=0.70,
        TurnKd=0.03,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=5500,
        StopMode="Brake"
    )
    await rig.drive.wait(d4)
    await runloop.sleep_ms(300)
    _ReportTurnAccuracy(d4, "Pivot left -90", startYaw, -90)

# ------------------------------------------------------------
# UNIT TEST: Wall square up (requires a wall!)
# ------------------------------------------------------------
async def UnitTest_WallSquareUp():
    global rig, log    
    log.debug("utest", "Running UnitTest_WallSquareUp")
    log.debug("utest", "Put robot facing a straight wall, then start.")

    d1 = rig.drive.post(
        Action="WallSquareUp",
        ApproachSpeedPercent=-40,
        AccelDegPerSec2=600,
        TimeoutMs=2000,
        UseStallToDetectWall=True,
        StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 300, "MinProgressDeg": 6, "MinCommandDegPerSec": 150}
    )
    await rig.drive.wait(d1)


# ------------------------------------------------------------
# UNIT TEST: Line square up dual sensors (requires a black or white line)
# ------------------------------------------------------------
async def UnitTest_LineSquareUpDual():
    global rig, log
    log.warn("utest", "LineSquare TEST BEGIN",
             "leftWheelPort=", rig.sensors.leftWheelPort,
             "rightWheelPort=", rig.sensors.rightWheelPort,
             "leftPolarity=", rig.drive.leftPolarity,
             "rightPolarity=", rig.drive.rightPolarity,
             "leftPort=", rig.sensors.leftColorPort,
             "rightPort=", rig.sensors.rightColorPort,
             "leftAttached=", rig.sensors.leftLightAttached,
             "rightAttached=", rig.sensors.rightLightAttached,
             "leftValid=", rig.sensors.leftLightValid(),
             "rightValid=", rig.sensors.rightLightValid(),
             "left=", rig.sensors.leftLight(),
             "right=", rig.sensors.rightLight(),
             "black=", rig.drive.blackThreshold,
             "white=", rig.drive.whiteThreshold,
             "leftBoundary=", rig.drive.leftBoundaryReflection,
             "rightBoundary=", rig.drive.rightBoundaryReflection,
             "leftWheel=", rig.sensors.leftWheelDeg(),
             "rightWheel=", rig.sensors.rightWheelDeg())
    log.warn("utest", "Place robot before a BLACK line and start.")

    d1 = rig.drive.post(
        Action="LineSquareUpDual",
        LineColor="Black",
        AccelDegPerSec2=500,
        DiagnosticEveryMs=100,
        StopMode="Brake"
    )
    log.warn("utest", "LineSquare POSTED", "actionId=", d1)
    status = await WaitDriveWithDiagnostics(d1, "LineSquare SAMPLE", 200)
    log.warn("utest", "LineSquare TEST END",
             "actionId=", d1,
             "status=", status,
             "leftValid=", rig.sensors.leftLightValid(),
             "rightValid=", rig.sensors.rightLightValid(),
             "left=", rig.sensors.leftLight(),
             "right=", rig.sensors.rightLight(),
             "leftWheel=", rig.sensors.leftWheelDeg(),
             "rightWheel=", rig.sensors.rightWheelDeg())


# ------------------------------------------------------------
# UNIT TEST: Join line with one sensor + follow for distance
# ------------------------------------------------------------
async def UnitTest_JoinAndFollowLine():
    global rig, log    
    log.warn("utest", "JoinFollow TEST BEGIN",
             "leftAttached=", rig.sensors.leftLightAttached,
             "rightAttached=", rig.sensors.rightLightAttached,
             "leftValid=", rig.sensors.leftLightValid(),
             "rightValid=", rig.sensors.rightLightValid(),
             "left=", rig.sensors.leftLight(),
             "right=", rig.sensors.rightLight(),
             "black=", rig.drive.blackThreshold,
             "white=", rig.drive.whiteThreshold,
             "leftWheel=", rig.sensors.leftWheelDeg(),
             "rightWheel=", rig.sensors.rightWheelDeg())
    log.warn("utest", "Place robot near a line edge (between black/white).")

    # Join line using left sensor
    d1 = rig.drive.post(
        Action="JoinLineSingle",
        SensorSide="Left",
        ForwardSpeedPercent=18,
        SteeringStrength=45,
        DebounceSamples=4,
        TimeoutMs=3000,
        AccelDegPerSec2=500
    )
    log.warn("utest", "JoinLine POSTED", "actionId=", d1)
    joinStatus = await WaitDriveWithDiagnostics(d1, "JoinLine SAMPLE", 200)
    log.warn("utest", "JoinLine END", "actionId=", d1,
             "status=", joinStatus,
             "left=", rig.sensors.leftLight(),
             "right=", rig.sensors.rightLight(),
             "leftWheel=", rig.sensors.leftWheelDeg(),
             "rightWheel=", rig.sensors.rightWheelDeg())
    if joinStatus != "Done":
        log.warn("utest", "JoinFollow ABORT: join stage did not complete.")
        return

    # Follow line for 400mm
    d2 = rig.drive.post(
        Action="FollowLineForDistance",
        DistanceMm=400,
        Mode="Edge",
        EdgeSide="Left",
        MaxSpeedPercent=35,
        MinSpeedPercent=15,
        AccelDegPerSec2=500,
        DecelDegPerSec2=500,
        LineKp=0.9,
        TimeoutMs=7000,
        StopMode="Brake"
    )
    log.warn("utest", "FollowLine POSTED", "actionId=", d2)
    followStatus = await WaitDriveWithDiagnostics(d2, "FollowLine SAMPLE", 250)
    log.warn("utest", "JoinFollow TEST END", "actionId=", d2,
             "status=", followStatus,
             "left=", rig.sensors.leftLight(),
             "right=", rig.sensors.rightLight(),
             "leftWheel=", rig.sensors.leftWheelDeg(),
             "rightWheel=", rig.sensors.rightWheelDeg())


# ------------------------------------------------------------
# UNIT TEST: Stop on marker (Black -> White change on one sensor)
# Best for your "black white black" end pattern:
#   follow the line (edge) until the sensor hits white (middle stripe)
# ------------------------------------------------------------
async def UnitTest_StopOnWhiteMarker():
    global rig, log    
    log.warn("utest", "StopOnWhiteMarker TEST BEGIN",
             "sensorSide= Left", "stopWhen= BlackToWhite",
             "leftAttached=", rig.sensors.leftLightAttached,
             "rightAttached=", rig.sensors.rightLightAttached,
             "leftValid=", rig.sensors.leftLightValid(),
             "rightValid=", rig.sensors.rightLightValid(),
             "left=", rig.sensors.leftLight(),
             "right=", rig.sensors.rightLight(),
             "black=", rig.drive.blackThreshold,
             "white=", rig.drive.whiteThreshold,
             "leftWheel=", rig.sensors.leftWheelDeg(),
             "rightWheel=", rig.sensors.rightWheelDeg())
    log.warn("utest", "Start on black line, aim toward a white marker stripe.")

    d1 = rig.drive.post(
        Action="FollowLineUntilColorChange",
        Mode="Edge",
        EdgeSide="Left",
        SensorSide="Left",
        StopWhen="BlackToWhite",
        MaxSpeedPercent=30,
        MinSpeedPercent=15,
        DebounceSamples=5,
        TimeoutMs=9000,
        AccelDegPerSec2=500,
        LineKp=0.9,
        StopMode="Brake",
        Stall={"Enable": True, "StartupGraceMs": 600, "CheckEveryMs": 500,
               "MinProgressDeg": 5, "MinCommandDegPerSec": 150}
    )
    log.warn("utest", "StopOnWhiteMarker POSTED", "actionId=", d1)
    status = await WaitDriveWithDiagnostics(d1, "StopMarker SAMPLE", 200)
    log.warn("utest", "StopOnWhiteMarker result", "actionId=", d1,
             "status=", status,
             "leftValid=", rig.sensors.leftLightValid(),
             "rightValid=", rig.sensors.rightLightValid(),
             "left=", rig.sensors.leftLight(),
             "right=", rig.sensors.rightLight(),
             "leftWheel=", rig.sensors.leftWheelDeg(),
             "rightWheel=", rig.sensors.rightWheelDeg())


# ------------------------------------------------------------
# UNIT TEST: Parallel test (drive + arms at the same time)
# ------------------------------------------------------------
async def UnitTest_ParallelDriveAndArms():
    global rig, log    
    log.debug("utest", "Running UnitTest_ParallelDriveAndArms")

    # Start with arms zero
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    # Post both actions without waiting (they run in parallel)
    driveId = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=350,
        TargetYaw="Keep",
        MaxSpeedPercent=55,
        MinSpeedPercent=15,
        AccelDegPerSec2=700,
        DecelDegPerSec2=700,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=6000,
        StopMode="Brake"
    )

    armsId = rig.arms.post(
        Action="ArmsSpinTo",
        PrimaryTargetDeg=75,
        SecondaryTargetDeg=75,
        MaxSpeedPercent=55,
        AccelDegPerSec2=900,
        TimeoutMs=3000,
        StopMode="Hold"
    )

    await WaitDriveAndArms(driveId, armsId)

    # Lower arms after drive
    armsDownId = rig.arms.post(
        Action="ArmsSpinTo",
        PrimaryTargetDeg=0,
        SecondaryTargetDeg=0,
        MaxSpeedPercent=45,
        TimeoutMs=3000,
        StopMode="Hold"
    )
    await rig.arms.wait(armsDownId)


# ------------------------------------------------------------
# UNIT TEST: Gyro-corrected circular arcs
# ------------------------------------------------------------
async def UnitTest_DriveArc():
    global rig, log
    log.debug("utest", "Running UnitTest_DriveArc")

    for direction in ("Left", "Right"):
        startYaw = rig.sensors.yawDeg()
        actionId = rig.drive.post(
            Action="DriveArc",
            RadiusMm=300,
            AngleDeg=90,
            Direction=direction,
            MaxSpeedPercent=35,
            MinSpeedPercent=12,
            AccelDegPerSec2=600,
            DecelDegPerSec2=700,
            YawKp=1.2,
            YawKd=0.08,
            TimeoutMs=5000,
            StopMode="Brake",
            Stall={"Enable": True, "CheckEveryMs": 250,
                   "MinProgressDeg": 8, "MinCommandDegPerSec": 100}
        )
        await rig.drive.wait(actionId)
        await runloop.sleep_ms(300)
        _ReportArcAccuracy(
            actionId, "Arc " + direction, startYaw, 300, 90, direction)


# ------------------------------------------------------------
# Interactive test picker.
#
# Navigation (mirrors the menu pattern in port_scan.py):
#   - Quick TAP of LEFT or RIGHT  -> move the highlighted selection
#     left/right (wraps around at the ends).
#   - LONG PRESS (hold >= LONG_PRESS_MS) of either button -> run the
#     highlighted test, then return
#     to the menu so another test can be picked.
# The light matrix shows a lowercase letter for the highlighted test and
# the logger prints its name, so no PC connection is needed to use it.
# ------------------------------------------------------------

# Hold duration (ms) that counts as "run" instead of a quick nav tap.
LONG_PRESS_MS = RobotConfig.get("LongPressMs", 600)

# Ordered (display name, coroutine) pairs shown/run by the menu below.
# Add new tests here only - everything else (nav/run/error handling) is generic.
TEST_ITEMS = [
    ("a. DriveStraightGyro", UnitTest_DriveStraightGyro),
    ("b. DriveReverseGyro", UnitTest_DriveReverseGyro),
    ("c. TurnSpin", UnitTest_TurnSpin),
    ("d. TurnPivot", UnitTest_TurnPivot),
    ("e. WallSquareUp", UnitTest_WallSquareUp),
    ("f. StopOnWhiteMarker", UnitTest_StopOnWhiteMarker),
    ("g. ArmsBasicMoves", UnitTest_ArmsBasicMoves),
    ("h. ParallelDriveAndArms", UnitTest_ParallelDriveAndArms),
    ("i. LineSquareUpDual", UnitTest_LineSquareUpDual),
    ("j. JoinAndFollowLine", UnitTest_JoinAndFollowLine),
    ("k. CalibrateAll", UnitTest_CalibrateAll),
    ("l. DriveArc", UnitTest_DriveArc),
]


async def _show_test_menu(index):
    """Print the highlighted test and show its lowercase letter on the
    light matrix (visible feedback even without a connected console)."""
    global log
    name, _ = TEST_ITEMS[index]
    testLetter = chr(ord('a') + index)
    log.warn("utest", "---- SELECT: {} {} ({}/{}) ----".
             format(testLetter, name, index + 1, len(TEST_ITEMS)))
    log.debug("utest", "Tap LEFT/RIGHT = change test. Hold either = run.")
    light_matrix.write(testLetter)


async def _run_selected_test(index):
    """Run the highlighted test, isolating failures (log + keep the menu alive)."""
    global log
    name, testFunc = TEST_ITEMS[index]

    log.debug("utest", "------------------------------------")
    log.warn("utest", "START TEST:", name)
    log.debug("utest", "------------------------------------")

    try:
        await testFunc()
    except Exception as e:
        log.error("utest", "TEST FAILED:", name, "ERR:", e)

    log.debug("utest", "------------------------------------")
    log.warn("utest", "END TEST:", name)
    log.debug("utest", "------------------------------------")

    await runloop.sleep_ms(300)  # let motors/sensors settle before redrawing the menu


async def UnitTests():
    """
    Interactive unit-test picker (replaces the old fixed run-everything loop).
    Exits after UnitTestMenuIdleExitMs of no button input so Mission A can
    finish and the hub's normal inactivity power-off can work.
    """
    global rig, log

    if rig is None:
        log.error("utest", "ERROR: missions.rig is not set. main.py must set it.")
        return

    if len(TEST_ITEMS) > 26:
        log.error("utest", "ERROR: lowercase test display supports at most 26 tests.")
        return

    index = 0
    idleExitMs = int(RobotConfig.get("UnitTestMenuIdleExitMs", 2 * 60 * 1000))
    lastInputMs = time.ticks_ms()
    await _show_test_menu(index)

    while True:
        nowMs = time.ticks_ms()
        if idleExitMs > 0 and time.ticks_diff(nowMs, lastInputMs) >= idleExitMs:
            log.warn("utest", "Unit test menu idle exit. idleExitMs=", idleExitMs)
            light_matrix.write("BYE")
            await runloop.sleep_ms(300)
            return

        left = button.pressed(button.LEFT)
        right = button.pressed(button.RIGHT)

        if left and right:
            lastInputMs = nowMs
            # A two-button chord is intentionally ignored to prevent an
            # accidental selection.
            while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                await runloop.sleep_ms(20)
            await _show_test_menu(index)

        elif left or right:
            lastInputMs = nowMs
            pressedButton = button.LEFT if left else button.RIGHT
            heldMs = 0
            longPress = False
            bothPressed = False

            # Track how long the single button stays down, watching for
            # either a long-press or the other button joining in.
            while button.pressed(pressedButton):
                if button.pressed(button.LEFT) and button.pressed(button.RIGHT):
                    bothPressed = True
                    break
                await runloop.sleep_ms(20)
                heldMs += 20
                if heldMs >= LONG_PRESS_MS:
                    longPress = True
                    break

            if bothPressed:
                while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                    await runloop.sleep_ms(20)
                await _show_test_menu(index)
            elif longPress:
                sound.beep(700, 100, 90)
                while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                    await runloop.sleep_ms(20)
                await _run_selected_test(index)
                lastInputMs = time.ticks_ms()
                await _show_test_menu(index)
            else:
                # Released before the long-press threshold -> quick nav tap.
                while button.pressed(pressedButton):
                    await runloop.sleep_ms(20)
                index = (index + 1) % len(TEST_ITEMS) if pressedButton == button.RIGHT \
                    else (index - 1) % len(TEST_ITEMS)
                sound.beep(600, 60, 60)
                await _show_test_menu(index)

        await runloop.sleep_ms(30)


print("BOOT PLATFORM unit_tests.py LOADED | modified __SOURCE_MODIFIED_UTC__")
