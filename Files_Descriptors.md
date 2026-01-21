## New Architecture

-   FULL PROJECT (Two Parallel FSMs)
    - DriveBot  -> wheels + gyro + line
    - ArmBot    -> left arm + right arm (stall + timeout)

robot_config.py
    - Captures Robot Port Mapping and other configurations

math_utils.py
    - Math utilities

pid.py
    - PID Controller used by Driver FSM

motion_profile.py
    - Trapezoid Profile

