# ============================================================
# LEGO SPIKE PRIME: 2 FSMs running in parallel
#   1) DriveBot (wheels)
#   2) ArmBot   (left + right arms)
#
# Mission code style:
#   - post actions with named arguments
#   - wait for each action id
#   - BOTH DriveBot and ArmBot run in their own background task loops
#
# FEATURES INCLUDED
# -----------------
# Drive actions:
#   - CalibrateMode (prints sensors)
#   - DriveGyroDistance (mm input, accel/decel profile, gyro PID, stall + timeout)
#   - TurnSpin (gyro turn, accel/decel-ish, stall + timeout)
#   - TurnPivot (gyro turn, stall + timeout)
#   - WallSquareUp (stall + timeout)
#   - LineSquareUpDual (uses BOTH color sensors)
#   - JoinLineSingle (choose Left or Right sensor)
#   - FollowLineForDistance (mm input, stall + timeout)
#   - FollowLineUntilColorChange
#
# Arm actions:
#   - ArmsCalibrateZero (set "0 degrees" for both arms)
#   - ArmsSpinTo (move both arms to target angles, gear ratio, stall + timeout)
#   - ArmsSpinBy (move both arms by delta angles, gear ratio, stall + timeout)
#   - ArmsStop
#
# NOTE ABOUT STALL DETECTION
# --------------------------
# For wheels:
#   - Stall = encoder degrees barely change even though we commanded speed.
# For arms:
#   - Stall = arm motor degrees barely change even though we commanded speed.
#
# HOW TO USE
# ----------
# Plug in:
#   - Drive motors: ports A + B (example)
#   - Color sensors: ports C + D
#   - Arm motors: ports E + F
#
# Then run main.py
# ============================================================


# =========================
# robot_config.py
# =========================
RobotConfig = {
    # Software identity - edit these when making a release for the robot.
    "SoftwareName": "RobotPlatform",
    "SoftwareVersion": "0.4.1-drive-logs",

    # Hub allowlist.
    "AllowedHubDeviceUuids": ["03970000-4D00-1E00-0E51-333136383836", "03970000-2000-3000-0551-333037343632"],
    "AllowedHubHardwareIds": ["E"],

    # Wheels
    "WheelDiameterMm": 56,
    "DriveMotorType": "Large",  # "Small" | "Medium" | "Large"
    "LeftWheelPort": "F",
    "RightWheelPort": "B",
    # motor_pair.move_tank already corrects for the mirrored wheel motors
    # internally (same sign = straight, opposite sign = turn) - do NOT put
    # port_scan.py's raw-motor.run polarity here, it double-inverts and
    # turns "straight" into a spin. Both must match (1,1 or -1,-1) to keep
    # straight-vs-turn semantics intact; flip both together if forward
    # commands actually drive the robot backward.
    "LeftWheelPolarity": -1,
    "RightWheelPolarity": -1,

    # Color sensors (port_scan.py: only 1 light sensor wired, on D)
    "LeftColorSensorPort": "D",
    "RightColorSensorPort": None,

    # Distance sensor (port_scan.py: now on E, replacing the old 2nd light sensor)
    "FrontDistanceSensorPort": "E",

    # SensorHub background sampling rate
    "SensorSampleIntervalMs": 20,

    # Hub button hold duration that counts as "run" instead of navigation.
    "LongPressMs": 600,

    # Unit-test menu exits after this many milliseconds without button input.
    # This lets Mission A finish so the normal hub inactivity power-off logic
    # can work. Set to 0 to keep the unit-test menu open forever.
    "UnitTestMenuIdleExitMs": 2 * 60 * 1000,

    # Arms. These are stable hardware identities, not physical locations.
    # Current build mapping: Primary = fore arm (A); Secondary = aft arm (C).
    # Ratios are theoretical motor-degrees / attachment-output-degrees.
    # A mission may override them with practical measured ratios per action.
    "PrimaryArmPort": "A",
    "PrimaryArmMotorType": "Medium",
    "PrimaryArmGearRatio": 1.8,       # 20T -> 12T, then 12T -> 36T
    "SecondaryArmPort": "C",
    "SecondaryArmMotorType": "Medium",
    "SecondaryArmGearRatio": 5.0 / 3.0,  # 12T -> 20T, then 12T -> 36T

    # Line thresholds (calibrate on your mat!)
    "BlackThreshold": 25,
    "WhiteThreshold": 70,

    # Debug
    "PrintDebug": True
}
