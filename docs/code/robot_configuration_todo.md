# Robot Configuration and Motion TODO

Evidence sources: `docs/port_tests.log`, captured from hub
`03970000-4D00-1E00-0E51-333136383836`, plus physical unit tests A-D and I run
on 2026-10-05.

Do not copy raw `motor.run()` signs directly into `DriveBot`. The scanner uses
individual motor commands, while production driving uses `motor_pair` APIs.

## P0: Correct the Hardware Map

- [x] Change `LeftWheelPort` from `F` to `B` in `robot_config.py`.
- [x] Change `RightWheelPort` from `B` to `F` in `robot_config.py`.
- [x] Keep `LeftColorSensorPort` as `D`.
- [x] Change `RightColorSensorPort` from `None` to `E`.
- [x] Change `FrontDistanceSensorPort` from `E` to `None` until a distance
  sensor is installed.
- [x] Keep the primary arm on `A` and the secondary arm on `C`.
- [x] Reassemble and upload `main.py` after changing the configuration.

Verified physical map:

| Role | Port | Device |
| --- | --- | --- |
| Primary arm | A | Medium motor, ID 48 |
| Left wheel | B | Large motor, ID 49 |
| Secondary arm | C | Medium motor, ID 48 |
| Left color sensor | D | Color/light sensor |
| Right color sensor | E | Color/light sensor |
| Right wheel | F | Large motor, ID 49 |

## P0: Validate Paired-Motor Polarity

- [x] Add a `motor_pair.move_tank()` calibration test using the corrected pair
  order `(B, F)`.
- [x] Test equal positive commands and ask whether the robot moved forward,
  backward, or turned.
- [x] Repeat the test with equal negative commands when needed.
- [x] Set `LeftWheelPolarity` and `RightWheelPolarity` from the paired test,
  not from the scanner's raw-motor signs.
- [x] Use paired polarities `(1, 1)`: hardware tests proved opposite paired
  commands rotate while equal paired commands translate. Equal positive
  commands are the forward direction.
- [x] Verify a positive `DriveGyroDistance` travels physically forward.
- [x] Verify a negative `DriveGyroDistance` travels physically backward.

Physical tests A and B confirmed positive distance moves forward and negative
distance moves backward. The measured 1000 mm encoder errors were about 0.035%
forward and 0.133% reverse, with near-zero final yaw error.

Current raw-motor evidence was `B=-1`, `F=1`. This made the scanner drive
straight, but those signs are not valid `motor_pair.move_tank()` polarities.

## P0: Revalidate Turns After Port Correction

Measured yaw convention: after the `SensorHub` inversion, a physical
right/clockwise turn is positive yaw. Software command-matrix checks pass for
spin and both pivot sides. This is configured with `RightTurnYawSign=1`,
independently from wheel polarity; the physical tests below are still required.

- [x] Run `TurnSpin` with `Add:90` and `Add:-90`.
- [x] Record which physical direction each sign produces.
- [x] Run `TurnPivot` on both `Side="Left"` and `Side="Right"`.
- [ ] Confirm the requested pivot side is the stationary/pivot wheel expected
  by the API.
- [x] Verify wrong-direction detection does not fire during correct turns.
- [ ] Retune turn PID/profile values only after side and polarity semantics
  are confirmed.

Spin and pivot tests completed in both yaw directions. Pivot terminal errors
were 0.4-0.5 degrees, within the configured 0.6-degree tolerance, with about
0.2 degrees cumulative drift after four turns. Near-target stiction still
causes repeated low-speed correction pulses and longer settling times.

Changing the pair order from `(F, B)` to `(B, F)` changes the meaning of the
left/right arguments used by spin turns, pivot turns, gyro correction, wheel
encoder sampling, and stall diagnostics.

## P1: Normalize All Drive API Polarity

- [x] Audit every direct `motor_pair.move()` and `motor_pair.move_tank()` call.
- [x] Route production wheel commands through a shared polarity-aware helper
  where practical.
- [x] Fix `JoinLineSingle`, which called `motor_pair.move()` directly
  and bypasses `LeftWheelPolarity`/`RightWheelPolarity`.
- [x] Confirm stop, brake, coast, and hold calls remain unaffected.
- [x] Add regression tests for straight, spin, pivot, wall square, line join,
  and line follow commands.

The regression tests exist in `platform/unit_tests.py`; this item records test coverage,
not successful physical validation of every action.

### Wall-square follow-up

- [ ] Correct the test setup text or approach sign: `ApproachSpeedPercent=-40`
  reverses, so the current test requires the robot's rear to face the wall.
- [ ] Fix the `WallSquareUp` timeout path to call
  `_finishAction("Timeout")` instead of recording the action as `Done`.
- [ ] Rerun WallSquare with the rear roughly 200-250 mm from the wall. Both
  current attempts timed out after about 2.0 seconds without detecting a stall.

## P1: Restore Dual Color-Sensor Behavior

- [x] Enable right color sensor port `E` in `RobotConfig`.
- [x] Run light calibration on black, white, and boundary surfaces for both `D`
  and `E`.
- [x] Review `BlackThreshold=25` and `WhiteThreshold=70` against measured
  values.
- [x] Test `LineSquareUpDual` with physical left sensor `D` and right sensor
  `E`.
- [ ] Test center and edge line-following modes.
- [ ] Verify sensor-side steering signs after correcting wheel order.

Measured reflection calibration:

| Sensor | Black | White | Boundary target |
| --- | ---: | ---: | ---: |
| Left, port D | 7.0 | 92.0 | 40.0 |
| Right, port E | 7.0 | 96.3 | 43.0 |

`LineSquareUpDual` now searches forward, brakes when either sensor first finds
the boundary, and uses independent bidirectional correction pulses. The final
physical validation completed alignment 2.406 seconds after first boundary
detection and finished at left reflection `41` and right reflection `43`.
The configured alignment deadline remains 3.0 seconds.

See [Dual-Sensor Line Square](line_square_up_dual.md) for configuration and
mission usage.

## P1: Add Startup Configuration Validation

- [x] Before pairing motors, verify both configured wheel ports contain motors.
- [x] Verify configured color ports respond as color sensors.
- [x] Verify a configured distance port responds as a distance sensor.
- [x] Verify arm ports contain motors.
- [x] Print the exact role and port before raising a configuration error.
- [x] Distinguish wiring/configuration failures from `motor_pair.pair()` API
  or firmware failures.

## P2: Improve Scanner Diagnostics

- [ ] Print paired-motor-ready configuration separately from raw-motor signs.
- [ ] Avoid the phrase `needs inverted cmd` unless it names the command API
  (`motor.run` versus `motor_pair`).
- [ ] Print battery temperature in degrees Celsius after confirming whether
  the hub reports tenths of a degree (`336` likely means `33.6 C`).
- [ ] Report filesystem capacity as `not exposed` when `statvfs` returns zero
  blocks instead of printing `0 bytes` as real capacity.
- [ ] Map reset cause `0` to the correct readable label when confirmed for
  this HubOS build.

