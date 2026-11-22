# DriveArc

`DriveArc` drives forward along part of a circle using wheel encoders and gyro
correction.

`RadiusMm` is the radius of the path followed by the center of the robot. It is
not the radius of the inner or outer wheel path.

```python
arc = rig.drive.post(
    Action="DriveArc",
    RadiusMm=300,
    AngleDeg=90,
    Direction="Left",
    MaxSpeedPercent=35,
    MinSpeedPercent=12,
    TimeoutMs=5000,
    StopMode="Brake"
)
await rig.drive.wait(arc)
```

## Settings

| Setting | Meaning |
| --- | --- |
| `RadiusMm` | Robot-center turn radius in millimeters. Must exceed half the configured wheel spacing. |
| `AngleDeg` | Arc angle in degrees. The action uses its absolute value. |
| `Direction` | `"Left"` or `"Right"`. |
| `MaxSpeedPercent` | Maximum outer-wheel speed. Default `40`. |
| `MinSpeedPercent` | Minimum outer-wheel speed while moving. Default `12`. |
| `AccelDegPerSec2` | Outer-wheel acceleration. Default `600`. |
| `DecelDegPerSec2` | Outer-wheel deceleration. Default `700`. |
| `YawKp`, `YawKi`, `YawKd` | Gyro correction tuning. Defaults `1.2`, `0`, and `0.08`. |
| `TimeoutMs` | No-progress timeout. Default `5000`. |
| `StopMode` | Motor stop behavior. `Brake` is recommended. |

The wheel paths are calculated from the configured wheel-center spacing. For
center radius $R$, wheel spacing $W$, and angle $\theta$ in radians:

$$
d_{outer}=\theta\left(R+\frac{W}{2}\right),\qquad
d_{inner}=\theta\left(R-\frac{W}{2}\right)
$$

Use `TurnPivot` when the requested radius is half the wheel spacing, and
`TurnSpin` for a turn around the robot center.

## Unit Test

Mission `I`, test `l. DriveArc`, runs a `300 mm`, `90 degree` arc in both
directions. The `ACCURACY Arc` lines report final gyro error and each wheel's
actual and expected distance.