import runloop
from hub import button, light_matrix, sound

# ------------------------------------------------------------
# Small helper: wait for both actions (drive + arms)
# ------------------------------------------------------------
async def WaitDriveAndArms(driveActionId, armsActionId):
    global rig
    if driveActionId is not None:
        await rig.drive.wait(driveActionId)
    if armsActionId is not None:
        await rig.arms.wait(armsActionId)


# ------------------------------------------------------------
# TEST 01: Calibrate everything (easy first test)
# ------------------------------------------------------------
async def Test01_CalibrateAll():
    global rig, log    
    log.debug("utest", "Running Test01_CalibrateAll")
    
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
# TEST 02: Arms basic moves (MoveTo + MoveBy)
# ------------------------------------------------------------
async def Test02_ArmsBasicMoves():
    global rig, log    
    log.debug("utest", "Running Test02_ArmsBasicMoves")

    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    # Move both arms up
    a1 = rig.arms.post(
        Action="ArmsMoveTo",
        LeftArmDeg=90,
        RightArmDeg=90,
        MaxSpeedPercent=50,
        AccelDegPerSec2=800,
        TimeoutMs=3000,
        StopMode="Hold",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 5, "MinCommandDegPerSec": 120}
    )
    await rig.arms.wait(a1)

    # Move down a little (relative move)
    a2 = rig.arms.post(
        Action="ArmsMoveBy",
        LeftByDeg=-30,
        RightByDeg=-30,
        MaxSpeedPercent=40,
        AccelDegPerSec2=800,
        TimeoutMs=2500,
        StopMode="Hold"
    )
    await rig.arms.wait(a2)

    # Return to zero
    a3 = rig.arms.post(
        Action="ArmsMoveTo",
        LeftArmDeg=0,
        RightArmDeg=0,
        MaxSpeedPercent=45,
        TimeoutMs=3000,
        StopMode="Hold"
    )
    await rig.arms.wait(a3)


# ------------------------------------------------------------
# TEST 03: Drive straight with gyro, slow then faster (profile + PID)
# ------------------------------------------------------------
async def Test03_DriveStraightGyro():
    global rig, log    
    log.debug("utest", "Running Test03_DriveStraightGyro")

    # Slow + careful
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=1000,
        TargetYaw="Keep",
        MaxSpeedPercent=80,
        MinSpeedPercent=40,
        AccelDegPerSec2=500,
        DecelDegPerSec2=500,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=3000,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    return

    # Slow + careful
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-500,
        TargetYaw="Keep",
        MaxSpeedPercent=40,
        MinSpeedPercent=10,
        AccelDegPerSec2=500,
        DecelDegPerSec2=500,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=3000,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    return

    # Faster run
    d2 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=500,
        TargetYaw="Keep",
        MaxSpeedPercent=70,
        MinSpeedPercent=40,
        AccelDegPerSec2=900,
        DecelDegPerSec2=900,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=3000,
        StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 150}
    )
    await rig.drive.wait(d2)
    await runloop.sleep_ms(300)

    d2 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-500,
        TargetYaw="Keep",
        MaxSpeedPercent=65,
        MinSpeedPercent=18,
        AccelDegPerSec2=900,
        DecelDegPerSec2=900,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=3000,
        StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 150}
    )
    await rig.drive.wait(d2)
    await runloop.sleep_ms(300)


# ------------------------------------------------------------
# TEST 04: Turns (Spin + Pivot)
# ------------------------------------------------------------
async def Test04_Turns():
    global rig, log    
    log.debug("utest", "Running Test04_Turns")

    # Spin 0 (ineffective when already at 0)
    d1 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Set:0",
        MaxSpeedPercent=25,
        MinSpeedPercent=0,
        AccelDegPerSec2=800,
        DecelDegPerSec2=800,
        SettleDeg=0.4,
        TimeoutMs=3000,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    if True:
        # Spin right 90
        d1 = rig.drive.post(
            Action="TurnSpin",
            TargetYaw="Add:90",
            MaxSpeedPercent=25,
            MinSpeedPercent=0,
            AccelDegPerSec2=800,
            DecelDegPerSec2=800,
            SettleDeg=0.4,
            TimeoutMs=3000,
            StopMode="Brake"
        )
        await rig.drive.wait(d1)
        await runloop.sleep_ms(300)
    
        # Spin back left 90
        d2 = rig.drive.post(
            Action="TurnSpin",
            TargetYaw="Add:-90",
            MaxSpeedPercent=25,
            TimeoutMs=3000,
            StopMode="Brake"
        )
        await rig.drive.wait(d2)
        await runloop.sleep_ms(300)


    if True:
        # Pivot right 90
        d3 = rig.drive.post(
            Action="TurnPivot",
            Side="Right",
            TargetYaw="Add:90",
            MaxSpeedPercent=55,
            TimeoutMs=3000,
            StopMode="Brake"
        )
        await rig.drive.wait(d3)
        await runloop.sleep_ms(300)
        
        # Pivot right -90
        d4 = rig.drive.post(
            Action="TurnPivot",
            Side="Right",
            TargetYaw="Add:-90",
            MaxSpeedPercent=55,
            TimeoutMs=3000,
            StopMode="Brake"
        )
        await rig.drive.wait(d4)
        await runloop.sleep_ms(300)

    if True:
        # Pivot left 90
        d3 = rig.drive.post(
            Action="TurnPivot",
            Side="Left",
            TargetYaw="Add:90",
            MaxSpeedPercent=40,
            TimeoutMs=3000,
            StopMode="Brake"
        )
        await rig.drive.wait(d3)
        await runloop.sleep_ms(300)

        # Pivot left -90
        d4 = rig.drive.post(
            Action="TurnPivot",
            Side="Left",
            TargetYaw="Add:-90",
            MaxSpeedPercent=40,
            TimeoutMs=3000,
            StopMode="Brake"
        )
        await rig.drive.wait(d4)
        await runloop.sleep_ms(300)


# ------------------------------------------------------------
# TEST 05: Wall square up (requires a wall!)
# ------------------------------------------------------------
async def Test05_WallSquareUp():
    global rig, log    
    log.debug("utest", "Running Test05_WallSquareUp")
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
# TEST 06: Line square up dual sensors (requires a black or white line)
# ------------------------------------------------------------
async def Test06_LineSquareUpDual():
    global rig, log    
    log.debug("utest", "Running Test06_LineSquareUpDual")
    log.debug("utest", "Place robot before a BLACK line and start.")

    d1 = rig.drive.post(
        Action="LineSquareUpDual",
        LineColor="Black",
        ApproachSpeedPercent=20,
        AccelDegPerSec2=500,
        DebounceSamples=4,
        TimeoutMs=3000,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)


# ------------------------------------------------------------
# TEST 07: Join line with one sensor + follow for distance
# ------------------------------------------------------------
async def Test07_JoinAndFollowLine():
    global rig, log    
    log.debug("utest", "Running Test07_JoinAndFollowLine")
    log.debug("utest", "Place robot near a line edge (between black/white).")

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
    await rig.drive.wait(d1)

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
    await rig.drive.wait(d2)


# ------------------------------------------------------------
# TEST 08: Stop on marker (Black -> White change on one sensor)
# Best for your "black white black" end pattern:
#   follow the line (edge) until the sensor hits white (middle stripe)
# ------------------------------------------------------------
async def Test08_StopOnWhiteMarker():
    global rig, log    
    log.debug("utest", "Running Test08_StopOnWhiteMarker")
    log.debug("utest", "Start on black line, aim toward a white marker stripe.")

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
        StopMode="Brake"
    )
    await rig.drive.wait(d1)


# ------------------------------------------------------------
# TEST 09: Parallel test (drive + arms at the same time)
# ------------------------------------------------------------
async def Test09_ParallelDriveAndArms():
    global rig, log    
    log.debug("utest", "Running Test09_ParallelDriveAndArms")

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
        Action="ArmsMoveTo",
        LeftArmDeg=75,
        RightArmDeg=75,
        MaxSpeedPercent=55,
        AccelDegPerSec2=900,
        TimeoutMs=3000,
        StopMode="Hold"
    )

    await WaitDriveAndArms(driveId, armsId)

    # Lower arms after drive
    armsDownId = rig.arms.post(
        Action="ArmsMoveTo",
        LeftArmDeg=0,
        RightArmDeg=0,
        MaxSpeedPercent=45,
        TimeoutMs=3000,
        StopMode="Hold"
    )
    await rig.arms.wait(armsDownId)


# ------------------------------------------------------------
# Interactive test picker.
#
# Navigation (mirrors the menu pattern in port_scan.py):
#   - Quick TAP of LEFT or RIGHT  -> move the highlighted selection
#     left/right (wraps around at the ends).
#   - LONG PRESS (hold >= LONG_PRESS_MS) of either button, OR pressing
#     BOTH buttons together -> run the highlighted test, then return
#     to the menu so another test can be picked.
# The light matrix shows the 1-based index of the highlighted test and
# the logger prints its name, so no PC connection is needed to use it.
# ------------------------------------------------------------

# Hold duration (ms) that counts as "run" instead of a quick nav tap.
LONG_PRESS_MS = 600

# Ordered (display name, coroutine) pairs shown/run by the menu below.
# Add new tests here only - everything else (nav/run/error handling) is generic.
TEST_ITEMS = [
    ("01 CalibrateAll", Test01_CalibrateAll),
    ("02 ArmsBasicMoves", Test02_ArmsBasicMoves),
    ("03 DriveStraightGyro", Test03_DriveStraightGyro),
    ("04 Turns", Test04_Turns),
    ("05 WallSquareUp", Test05_WallSquareUp),
    ("06 LineSquareUpDual", Test06_LineSquareUpDual),
    ("07 JoinAndFollowLine", Test07_JoinAndFollowLine),
    ("08 StopOnWhiteMarker", Test08_StopOnWhiteMarker),
    ("09 ParallelDriveAndArms", Test09_ParallelDriveAndArms),
]


async def _show_test_menu(index):
    """Print the highlighted test and show its 1-based number on the
    light matrix (visible feedback even without a connected console)."""
    global log
    name, _ = TEST_ITEMS[index]
    log.warn("utest", "---- SELECT: {} ({}/{}) ----".format(name, index + 1, len(TEST_ITEMS)))
    log.debug("utest", "Tap LEFT/RIGHT = change test. Hold either (or press BOTH) = run.")
    light_matrix.write(str(index + 1))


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
    Loops forever - use the hub's own Stop control to leave, same as any
    other slot program.
    """
    global rig, log

    if rig is None:
        log.error("utest", "ERROR: missions.rig is not set. main.py must set it.")
        return

    index = 0
    await _show_test_menu(index)

    while True:
        left = button.pressed(button.LEFT)
        right = button.pressed(button.RIGHT)

        if left and right:
            # Both already down together -> run immediately, no hold needed.
            while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                await runloop.sleep_ms(20)
            sound.beep(700, 100, 90)
            await _run_selected_test(index)
            await _show_test_menu(index)

        elif left or right:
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

            if bothPressed or longPress:
                sound.beep(700, 100, 90)
                while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                    await runloop.sleep_ms(20)
                await _run_selected_test(index)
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