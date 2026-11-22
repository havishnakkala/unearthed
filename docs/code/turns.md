# Turn Behavior

The robot has two gyro turn actions:

- `TurnSpin`
- `TurnPivot`

Both try to stop close to the target angle. The current target is usually set
with `TargetYaw="Add:90"` or `TargetYaw="Add:-90"`.

On this robot, positive yaw is a physical right/clockwise turn when viewed
from above. `RobotConfig["RightTurnYawSign"]` stores that calibration (`1` for
right increasing yaw, `-1` for right decreasing yaw). With the current value
of `1`, `Add:90` turns right and `Add:-90` turns left.

## TurnSpin vs TurnPivot

| Action | What it does | Best when |
| --- | --- | --- |
| `TurnSpin` | Both wheels move in opposite directions. | You want a fast turn in place. |
| `TurnPivot` | One wheel stays still while the other wheel moves. | You want to swing around one side. |

## Spin Turn Example

```python
d1 = rig.drive.post(
    Action="TurnSpin",
    TargetYaw="Add:90",
    MaxSpeedPercent=22,
    MinSpeedPercent=0,
    SettleDeg=0.6,
    SettleMs=100,
    TimeoutMs=4500,
    StopMode="Brake"
)
await rig.drive.wait(d1)
await runloop.sleep_ms(300)
```

## Pivot Turn Example

```python
d1 = rig.drive.post(
    Action="TurnPivot",
    Side="Right",
    TargetYaw="Add:90",
    MaxSpeedPercent=25,
    MinSpeedPercent=0,
    TurnKp=0.70,
    TurnKd=0.03,
    SettleDeg=0.6,
    SettleMs=100,
    TimeoutMs=5500,
    StopMode="Brake"
)
await rig.drive.wait(d1)
await runloop.sleep_ms(300)
```

## Important Settings

| Setting | What it means |
| --- | --- |
| `TargetYaw` | The turn amount or final direction. `Add:90` means turn 90 degrees from now. |
| `Side` | Stationary pivot wheel: choose `"Left"` or `"Right"`. |
| `MaxSpeedPercent` | Fastest turn speed. |
| `MinSpeedPercent` | Usually `0` for smooth final turns. |
| `TurnKp`, `TurnKd` | Optional turn correction tuning. |
| `SettleDeg` | Allowed final angle error. `0.6` means within 0.6 degrees. |
| `SettleMs` | How long the robot must stay inside the allowed error. |
| `TimeoutMs` | Safety time limit. |
| `StopMode` | How the wheels stop. `Brake` is usually best. |

The driver also has advanced tuning settings for tiny final corrections. Keep
those in the driver unless a mentor is tuning the turn controller.

## Good Turn Signs

- The robot turns the correct direction.
- It turns quickly in the middle.
- It slows near the target.
- It does not keep twitching at the end.
- The final error is close to `0.6°` or better.

## If a Turn Looks Bad

| What you see | First thing to try |
| --- | --- |
| Turns wrong direction | Check wheel polarity and yaw direction. |
| Wobbles at the end | Lower tiny correction strength or use more settle time. |
| Stops short | Raise correction strength a little. |
| Overshoots | Lower speed or increase deceleration. |
| Times out | Check if it is stuck doing tiny corrections. |

## Status After a Turn

After waiting, mission code can check:

```python
status = rig.drive.status(d1)
```

Common statuses:

- `Done`: turn finished successfully
- `Timeout`: turn took too long
- `Stalled`: yaw did not change enough
- `WrongDirection`: yaw error grew while turning
- `SensorInvalid`: gyro data was not usable

## Unit Tests

`UnitTest_TurnSpin` runs:

```text
Add:+90, Add:-90, Add:-90, Add:+90
```

`UnitTest_TurnPivot` runs:

```text
Right Add:+90, Right Add:-90, Left Add:+90, Left Add:-90
```

More test details are in [Unit Test Guide](unit_tests_guide.md).
