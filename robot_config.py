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
#   - ArmsMoveTo (move both arms to target angles, gear ratio, stall + timeout)
#   - ArmsMoveBy (move both arms by delta angles, gear ratio, stall + timeout)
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
    # Wheels
    "WheelDiameterMm": 56,
    "DriveMotorType": "Large",  # "Small" | "Medium" | "Large"
    "LeftWheelPort": "F",
    "RightWheelPort": "B",
    # From port_scan.py Wheel Test: raw command sign each wheel needs to
    # drive straight forward together (1 = as-is, -1 = inverted).
    "LeftWheelPolarity": 1,
    "RightWheelPolarity": -1,

    # Color sensors
    "LeftColorSensorPort": "D",
    "RightColorSensorPort": "E",

    # Distance sensor (set to a port letter if attached this season, else None)
    "FrontDistanceSensorPort": None,

    # SensorHub background sampling rate
    "SensorSampleIntervalMs": 20,

    # Arms
    "Arm1Port": "A",
    "Arm1MotorType": "Medium",  # often Medium motors used for arms
    "Arm1GearRatio": 2.0,       # motorDeg = armDeg * ArmGearRatio
    "Arm2Port": "C",
    "Arm2MotorType": "Medium",   # often Medium motors used for arms    
    "Arm2GearRatio": 4.0,        # motorDeg = armDeg * ArmGearRatio

    # Line thresholds (calibrate on your mat!)
    "BlackThreshold": 25,
    "WhiteThreshold": 70,

    # Debug
    "PrintDebug": True
}