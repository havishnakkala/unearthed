import runloop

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
        DistanceMm=500,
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
# MissionRun: choose a test mission by ACTIVE_TEST_NAME
# ------------------------------------------------------------
async def UnitTests():
    global rig, log    

    if rig is None:
        log.error("utest", "ERROR: missions.rig is not set. main.py must set it.")
        return

    tests = {
        # "Test01_CalibrateAll": Test01_CalibrateAll,
        "Test02_ArmsBasicMoves": Test02_ArmsBasicMoves,
        "Test03_DriveStraightGyro": Test03_DriveStraightGyro,
        #"Test04_Turns": Test04_Turns,
        #"Test05_WallSquareUp": Test05_WallSquareUp,
        # "Test06_LineSquareUpDual": Test06_LineSquareUpDual,
        # "Test07_JoinAndFollowLine": Test07_JoinAndFollowLine,
        # "Test08_StopOnWhiteMarker": Test08_StopOnWhiteMarker,
        # "Test09_ParallelDriveAndArms": Test09_ParallelDriveAndArms
    }

    for test_name in sorted(tests.keys()):
        testFunc = tests[test_name]

        log.debug("utest", "------------------------------------")
        log.warn("utest", "START TEST:", test_name)
        log.debug("utest", "------------------------------------")

        try:
            await testFunc()
            
        except Exception as e:
            log.error("utest", "TEST FAILED:", test_name, "ERR:", e)
            # optional: break here if you want to stop on failure
            # break

        log.debug("utest", "------------------------------------")
        log.warn("utest", "END TEST:", test_name)
        log.debug("utest", "------------------------------------")

        # short pause between tests so motors & sensors settle
        await runloop.sleep_ms(300)
        

    await runloop.sleep_ms(500)