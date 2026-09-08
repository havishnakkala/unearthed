# Distance-Sensor Smooth Stop

`ObstacleStop` lets a forward `DriveGyroDistance` slow down and stop before it
hits an object.

It uses the front distance sensor.

## When It Works

Obstacle-stop is used only when all of these are true:

- the drive is forward
- `ObstacleStop.Enable` is `True`
- the front distance sensor is attached
- the distance reading is valid
- the robot sees the object getting closer

Reverse drives ignore obstacle-stop.

## Example

```python
d1 = rig.drive.post(
    Action="DriveGyroDistance",
    DistanceMm=1000,
    TargetYaw="Keep",
    MaxSpeedPercent=60,
    MinSpeedPercent=20,
    DecelDegPerSec2=900,
    TimeoutMs=7000,
    StopMode="Brake",
    ObstacleStop={
        "Enable": True,
        "StopDistanceMm": 100,
        "ClosingSamples": 3,
        "ClosingToleranceMm": 5
    }
)
await rig.drive.wait(d1)
await runloop.sleep_ms(300)
```

The `a. DriveStraightGyro` unit test includes this on the forward `1000 mm`
drive.

## Settings

| Setting | What it means |
| --- | --- |
| `Enable` | Turns obstacle-stop on for this action. |
| `StopDistanceMm` | Desired final sensor distance from the object. |
| `ClosingSamples` | Number of readings used to prove the robot is approaching. |
| `ClosingToleranceMm` | Small sensor wiggle allowed while checking approach. |

## How It Feels on the Robot

1. Far away: the robot drives normally.
2. Object is getting closer: the robot starts slowing smoothly.
3. At the stop distance: the robot brakes.

If the object is already too close, the robot stops right away.

## Test Tips

- Use a solid object the distance sensor can see.
- Start with plenty of space.
- Use `Brake` for the stop mode.
- If it stops too late, increase `StopDistanceMm` or lower speed.
- If it slows too early, increase `DecelDegPerSec2` a little.
- If it never detects the object, check the sensor port and the object shape.

## Important Reminder

`StopDistanceMm` is measured from the distance sensor, not from the very front
of the robot. If the sensor is behind a bumper, add that extra gap in your plan.
