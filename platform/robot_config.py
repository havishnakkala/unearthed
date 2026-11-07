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
    "SoftwareVersion": "0.4.2-line-lineup",

    # Hub allowlist.
    "AllowedHubDeviceUuids": ["03970000-4D00-1E00-0E51-333136383836", "03970000-2000-3000-0551-333037343632"],
    "AllowedHubHardwareIds": ["E"],
    "AllowedHubMachineIds": ["200030000551333037343632", "4D001E000E51333136383836"],

    # Wheels
    "WheelDiameterMm": 62,
    "WheelCenterSpacingMm": 96,
    "DriveMotorType": "Large",  # "Small" | "Medium" | "Large"
    "LeftWheelPort": "B",
    "RightWheelPort": "F",
    # motor_pair.move_tank uses physical left/right velocity semantics and
    # compensates for mirrored motors. Keep these equal for straight motion.
    "LeftWheelPolarity": 1,
    "RightWheelPolarity": 1,
    # Sign of sampled yaw change during a physical right/clockwise turn.
    "RightTurnYawSign": 1,

    # Color sensors
    "LeftColorSensorPort": "D",
    "RightColorSensorPort": "E",
    "ColorSensorCenterSpacingMm": 96,       # Measured +/- 2 mm
    "ColorSensorAxleOffsetMm": 64,          # Optical centers ahead of drive axle, +/- 2 mm
    "ColorSensorForeAftMismatchMm": 0,      # Right center ahead of left; negative means behind
    "LeftBlackReflection": 7.0,
    "LeftWhiteReflection": 92.0,
    "LeftBoundaryReflection": 40.0,
    "RightBlackReflection": 7.0,
    "RightWhiteReflection": 96.3,
    "RightBoundaryReflection": 43.0,

    # Dual-sensor line-square tuning. Individual actions may override these.
    "LineSquare": {
        "ApproachSpeedPercent": 6,
        "DebounceSamples": 1,
        "LockAccelDegPerSec2": 2200,
        "SearchTimeoutMs": 3000,
        "AlignTimeoutMs": 3000,
        "CorrectionKp": 2.0,
        "CorrectionMinPercent": 6.0,
        "CorrectionMaxPercent": 7.0,
        "CorrectionPulseMs": 70,
        "CorrectionPulseMinMs": 25,
        "CorrectionFullPulseError": 20.0,
        "InitialSettleMs": 100,
        "MeasurementSettleMs": 60,
        "ReflectionTolerance": 3.0,
        "StableSamples": 4
    },

    # No distance sensor is currently installed.
    "FrontDistanceSensorPort": None,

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

print("BOOT PLATFORM robot_config.py LOADED | modified __SOURCE_MODIFIED_UTC__")
