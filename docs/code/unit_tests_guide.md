# Unit Test Guide

Unit tests are small robot checks. Instead of running a whole mission, we test
one skill at a time.

Start with this page when you want to answer: “What should I test next?”

The current drive configuration uses `62 mm` wheel diameter. The `14 x 8 mm`
axle piece does not change a software setting by itself. Change
`WheelCenterSpacingMm` only after measuring the distance from the center of the
left tire to the center of the right tire; it remains `96 mm` for now.

## How to Use the Test Menu

1. Start mission `I`. For direct test boot, temporarily set
  `default_mission = 'I'` in `bioglow_missions.py`.
2. Tap LEFT or RIGHT to pick a test.
3. Hold either button to run the selected test.
4. Watch the robot.
5. Read the log.
6. Write down what happened.

The hub screen shows a lowercase letter. The log prints the full test name.

## Current Test Order

| Letter | Test | What it checks | Status |
| --- | --- | --- | --- |
| `a` | DriveStraightGyro | Drives forward while holding direction. | Tested |
| `b` | DriveReverseGyro | Drives backward while holding direction. | Tested |
| `c` | TurnSpin | Turns in place using both wheels. | Tested |
| `d` | TurnPivot | Turns around one wheel. | Tested |
| `e` | WallSquareUp | Uses a wall to straighten the robot. | Needs follow-up |
| `f` | StopOnWhiteMarker | Stops when a white marker is found. | Not tested yet |
| `g` | ArmsBasicMoves | Moves the arms and returns them to zero. | Not tested yet |
| `h` | ParallelDriveAndArms | Drives and moves arms at the same time. | Not tested yet |
| `i` | LineSquareUpDual | Uses two color sensors to square up on a line. | Tested |
| `j` | JoinAndFollowLine | Finds and follows a line. | Not tested yet |
| `k` | CalibrateAll | Prints sensor values and calibrates arms. | Not tested yet |
| `l` | DriveArc | Drives matching 90-degree left and right circular arcs. | Not tested yet |

## `a. DriveStraightGyro`

This test shows the basic drive API.

It does two moves:

- forward `1000 mm` with `ObstacleStop`
- backward `1000 mm`

The code uses the simple mission pattern:

```python
d1 = rig.drive.post(Action="DriveGyroDistance", ...)
await rig.drive.wait(d1)
await runloop.sleep_ms(300)
```

Good signs:

- The robot drives mostly straight.
- It does not snake left and right.
- The log says `DriveGyro: done`.
- The final `ACCURACY Drive forward` line says `PASS`.
- If an obstacle is placed correctly in front, the forward drive slows and stops
  before hitting it.

Watch for:

- `Timeout`: the robot did not finish before the time limit.
- `Stalled`: the robot was told to move, but the wheels did not make enough
  progress.

More detail: [DriveGyroDistance](drive_gyro_distance.md) and
[Distance-Sensor Smooth Stop](distance_sensor.md).

## `b. DriveReverseGyro`

This test requests `-1600 mm`, so it validates the reverse command path and
reverse gyro correction. The final `ACCURACY Drive reverse` line reports the
encoder distance and heading change and should say `PASS`.

For both drive tests, mark a start line and measure the real floor distance from
the same point on the robot. Encoder distance validates the software conversion,
but only the floor measurement detects tire compression or slipping. If the
measured distance is consistently wrong, calibrate the effective diameter:

```text
new diameter = 62 * measured distance / requested distance
```

Run each direction three times before changing the diameter.

## `c. TurnSpin`

This test turns the robot in place.

Good signs:

- The robot turns quickly.
- It does not wobble much at the end.
- The final angle is close to the target.
- Each `ACCURACY Spin` line says `PASS` with at most `2.0 deg` error.

More detail: [Turn Behavior](turns.md).

## `d. TurnPivot`

This test turns the robot around one wheel.

Good signs:

- One side acts like the turning point.
- The robot turns smoothly.
- The final angle is close to the target.
- Each `ACCURACY Pivot` line says `PASS` with at most `2.0 deg` error.

More detail: [Turn Behavior](turns.md).

## `l. DriveArc`

This test runs a `300 mm` robot-center radius through `90 degrees`, first left
and then right. Each result should say `PASS`, finish within `3 degrees` of the
requested gyro angle, and keep each wheel-distance error within `20 mm`.

More detail: [DriveArc](drive_arc.md).

## `i. LineSquareUpDual`

Place both color sensors on white, before a black boundary. Both starting
reflections should be above `WhiteThreshold` (`70`) so source-color arming is
unambiguous.

Good signs:

- The robot approaches slowly and brakes when either sensor reaches the line.
- Each wheel makes short independent corrections instead of one wheel staying
  permanently locked.
- The action finishes with status `Done` within 3 seconds of `ALIGN_BEGIN`.
- Final reflections are near the configured targets: left `40`, right `43`.

Watch for:

- `Timeout` during `Search`: the robot did not find the boundary.
- `Timeout` during `Align`: both sensors did not settle within 3 seconds.
- `SensorInvalid`: a color sensor is missing or stale.
- A sensor starting on the boundary: it must observe the source color before
  it is armed, so this makes the test less repeatable.

More detail: [Dual-Sensor Line Square](line_square_up_dual.md).

## Test Notes Template

Use this after each run:

```text
Test:
Finished: yes / no
Smooth: yes / no / mostly
Final position:
Log messages:
Notes:
```

## Idle Exit

The unit-test menu exits after a while if nobody presses a button. This lets
the SPIKE Prime hub return to normal idle behavior.

The setting is in `robot_config.py`:

```python
"UnitTestMenuIdleExitMs": 2 * 60 * 1000
```

That means 2 minutes.
