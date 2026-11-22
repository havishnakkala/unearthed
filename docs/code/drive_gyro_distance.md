# DriveGyroDistance

`DriveGyroDistance` drives forward or backward while using the gyro to stay
pointed in the right direction.

Use it for straight mission moves.

## Basic Example

```python
d1 = rig.drive.post(
    Action="DriveGyroDistance",
    DistanceMm=1000,
    TargetYaw="Keep",
    MaxSpeedPercent=60,
    MinSpeedPercent=20,
    AccelDegPerSec2=700,
    DecelDegPerSec2=900,
    YawKp=1.2,
    YawKd=0.15,
    TimeoutMs=7000,
    StopMode="Brake"
)
await rig.drive.wait(d1)
await runloop.sleep_ms(300)
```

## Important Settings

| Setting | What it means |
| --- | --- |
| `DistanceMm` | How far to drive. Positive is forward. Negative is backward. |
| `TargetYaw` | Direction to hold. Use `"Keep"` for the current direction. |
| `MaxSpeedPercent` | Fastest allowed wheel speed. |
| `MinSpeedPercent` | Slowest moving speed while there is still distance left. |
| `AccelDegPerSec2` | How gently the robot speeds up. |
| `DecelDegPerSec2` | How strongly the robot slows down. |
| `YawKp`, `YawKd` | How strongly the robot corrects heading drift. |
| `TimeoutMs` | No-progress safety timeout; it resets whenever the wheel encoders advance. |
| `TimeoutProgressDeg` | Encoder movement that refreshes the timeout; default is `5` motor degrees. |
| `MaxDurationMs` | Optional hard limit for the whole action; `0` (default) disables it. |
| `StopMode` | How the wheels stop at the end. `Brake` is usually best. |
| `ObstacleStop` | Optional front-distance-sensor stop. See [Distance-Sensor Smooth Stop](distance_sensor.md). |
| `Stall` | Optional wheel-stall check. Disabled by default; use `{"Enable": True}` to enable it. |

Wheel stall detection is disabled by default for distance drives and turns.
`WallSquareUp` also requires `Stall={"Enable": True}` when
`UseStallToDetectWall=True` is used to detect contact with the wall.

## What Happens Inside

1. The robot resets the wheel encoders.
2. It remembers the target yaw.
3. Every control tick, it checks wheel distance and yaw.
4. It chooses a safe speed using acceleration and deceleration.
5. It nudges the left and right wheel speeds to stay straight.
6. It stops when the distance is reached, the wheels stop progressing for too
   long, an optional hard duration expires, or a stall is detected.

The calibrated yaw convention is positive for a physical right/clockwise
turn. `RobotConfig["RightTurnYawSign"]` configures this independently from
wheel motor polarity. Heading correction is limited so neither wheel reverses
into an unexpected spin while a straight-drive action is running.

## Log Messages

| Message | Meaning |
| --- | --- |
| `DriveGyro: done` | The distance target was reached. |
| `DriveGyro: no-progress timeout` | The wheels stopped making meaningful encoder progress for `TimeoutMs`. |
| `DriveGyro: maximum duration reached` | The optional hard `MaxDurationMs` limit expired. |
| `DriveGyro: stall detected` | The wheels were commanded, but did not move enough. |

After `await rig.drive.wait(d1)`, mission code can check:

```python
status = rig.drive.status(d1)
```

Possible statuses include `Done`, `Timeout`, and `Stalled`.

## Tuning Tips

- If the robot curves, check that it starts straight and the wheels are tight.
- If the robot snakes left and right, lower `YawKp` a little.
- If the robot drifts and does not correct enough, raise `YawKp` a little.
- If it overshoots the distance, lower speed or increase `DecelDegPerSec2`.
- Set `TimeoutMs` for how long the robot may be stuck. Use `MaxDurationMs`
  only when you also want a hard upper bound on the entire trip.

## Remember

Encoder distance is not the same as exact field distance. Tire slip, battery
level, mat bumps, and attachments can all change where the robot really stops.
