# Bioglow

# Push Code

- git add unearthed_code.llsp3
- git commit -m "update mission messages handling"
- git push -u origin main

# Clone Code

- git remote add origin https://github.com/havishnakkala/unearthed.git
- git branch -M main
- git fetch
- git pull

# Documentation & Links

- [Unit Test Guide](code/unit_tests_guide.md)
- [SPIKE3.html](https://tuftsceeo.github.io/SPIKEPythonDocs/SPIKE3.html)
- [SPIKE3 Prime Protocol](https://lego.github.io/spike-prime-docs/index.html)
- [SPIKE App Releases](https://education.lego.com/en-us/downloads/spike-app/software/)
- [Unearthed Points Table](unearthed.md)

# Project Notice

Copyright (c) 2026 Sivaram Nakkala. All rights reserved.

This robot software is for learning, testing, and FLL robot practice. Test
results can change because of battery level, mat position, wheel grip,
attachments, and sensor noise. Always test safely and do not assume one good
run proves every future run will be perfect.

LEGO, SPIKE Prime, and FIRST LEGO League names belong to their owners. This
project is team-created software and is not an official LEGO or FIRST document.


# Non waitable Motor Pair APIs

- move(pair: int, steering: int, *, velocity: int = 360, acceleration: int = 1000) -> None
    - Move a Motor Pair at a constant speed until a new command is given.
    - pair: int, The pair slot of the Motor Pair.
    - steering: int, The steering (-100 to 100)
    - Optional keyword arguments:
        - velocity: int, The velocity in degrees/sec
            - Value ranges depends on motor type.
            - Small motor (essential): -660 to 660
            - Medium motor: -1110 to 1110
            - Large motor: -1050 to 1050
        - acceleration: int, The acceleration (deg/sec²) (1 - 10000)

- move_tank(pair: int, left_velocity: int, right_velocity: int, *, acceleration: int = 1000) -> None
    - Perform a tank move on a Motor Pair at a constant speed until a new command is given.
    - pair: int, The pair slot of the Motor Pair
    - left_velocity: int, The velocity (deg/sec) of the left motor.
    - right_velocity: int, The velocity (deg/sec) of the right motor.
    - Optional keyword arguments:
        - acceleration: int, The acceleration (deg/sec²) (1 - 10000)

- stop(pair: int, *, stop: int = motor.BRAKE) -> None
    - stop motor pair
    - The behavior of the Motor after it has stopped. Use the constants in the motor module.
    - Possible values are
        - motor.COAST to make the motor coast until a stop
        - motor.BREAK to brake and continue to brake after stop 
        - motor.HOLD to tell the motor to hold it's position 
        - motor.CONTINUE to tell the motor to keep running at whatever velocity it's running at until it gets another command
        - motor.SMART_COAST to make the motor brake until stop and then coast and compensate for inaccuracies in the next command 
        - motor.SMART_BRAKE to make the motor brake and continue to brake after stop and compensate for inaccuracies in the next command

# Color Sensor APIs
   - reflection(port: int) -> int
   - Retrieves the intensity of the reflected light (0-100%).

# Non Waitable APIs of motor

- reset_relative_position, reset_relative_position(port: int, position: int) -> None
    - Change the position used as the offset when using the run_to_relative_position function.
- run(port: int, velocity: int, *, acceleration: int = 1000) -> None
- stop(port: int, *, stop: int = BRAKE) -> None
    - The behavior of the Motor after it has stopped. Use the constants in the motor module.
    - Possible values are
        - motor.COAST to make the motor coast until a stop
        - motor.BREAK to brake and continue to brake after stop 
        - motor.HOLD to tell the motor to hold it's position 
        - motor.CONTINUE to tell the motor to keep running at whatever velocity it's running at until it gets another command
        - motor.SMART_COAST to make the motor brake until stop and then coast and compensate for inaccuracies in the next command 
        - motor.SMART_BRAKE to make the motor brake and continue to brake after stop and compensate for inaccuracies in the next command

# Stall detection
