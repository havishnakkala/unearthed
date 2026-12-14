# Mission Coding Guide

This guide is for students writing robot missions.

The most important rule:

```text
Mission code asks for actions.
DriveBot and ArmBot run the motors.
```

## Where Missions Live

Write mission steps in `bioglow_missions.py` and upload that file to the SPIKE hub.

Use:

- `rig.drive.post(...)`
- `rig.drive.wait(...)`
- `rig.arms.post(...)`
- `rig.arms.wait(...)`

Avoid direct motor calls in mission code. Let the robot helpers do that.

## Basic Drive Pattern

```python
d1 = rig.drive.post(
    Action="DriveGyroDistance",
    DistanceMm=500,
    TargetYaw="Keep",
    MaxSpeedPercent=60,
    TimeoutMs=5000,
    StopMode="Brake"
)
await rig.drive.wait(d1)
await runloop.sleep_ms(300)
```

## Basic Turn Pattern

```python
d1 = rig.drive.post(
    Action="TurnSpin",
    TargetYaw="Add:90",
    MaxSpeedPercent=22,
    SettleDeg=0.6,
    TimeoutMs=4500,
    StopMode="Brake"
)
await rig.drive.wait(d1)
await runloop.sleep_ms(300)
```

Use `TurnSpin` for a turn in place. Use `TurnPivot` when one side should swing
around the other side.

## Circular Arc Pattern

```python
d1 = rig.drive.post(
    Action="DriveArc",
    RadiusMm=300,
    AngleDeg=90,
    Direction="Left",
    MaxSpeedPercent=35,
    TimeoutMs=5000,
    StopMode="Brake"
)
await rig.drive.wait(d1)
```

`RadiusMm` measures from the center of the robot to the center of the circle.
See [DriveArc](drive_arc.md) for geometry, limits, and tuning settings.

## Basic Arm Pattern

```python
a1 = rig.arms.post(
    Action="ArmsSpinTo",
    PrimaryTargetDeg=90,
    SecondaryTargetDeg=0,
    TimeoutMs=3000,
    StopMode="Hold"
)
await rig.arms.wait(a1)
await runloop.sleep_ms(300)
```

Arm moves default to `MaxSpeedPercent=50`, `MinSpeedPercent=0`,
`AccelDegPerSec2=800`, and `DecelDegPerSec2=800`. Set a positive minimum for a
narrow cruise-speed range; the arm still slows below it near the target:

```python
a1 = rig.arms.post(
    Action="ArmsSpinBy", PrimaryByDeg=360, SecondaryByDeg=0,
    MinSpeedPercent=60, MaxSpeedPercent=80,
    AccelDegPerSec2=1200, DecelDegPerSec2=1200
)
await rig.arms.wait(a1)
```

Set `MinSpeedPercent` equal to `MaxSpeedPercent` for a fixed cruise speed.

## Drive and Arms Together

Drive and arms can move at the same time because they are different systems.

```python
d1 = rig.drive.post(Action="DriveGyroDistance", DistanceMm=400)
a1 = rig.arms.post(Action="ArmsSpinTo", PrimaryTargetDeg=90, SecondaryTargetDeg=0)

await rig.drive.wait(d1)
await rig.arms.wait(a1)
await runloop.sleep_ms(300)
```

Do not start two drive actions at the same time. The drive queue runs one drive
action at a time.

## Good Mission Shape

A reliable mission often looks like this:

```text
align -> drive -> turn -> use attachment -> back up
```

Example:

```python
d1 = rig.drive.post(Action="LineSquareUpDual", LineColor="Black")
await rig.drive.wait(d1)

a1 = rig.arms.post(Action="ArmsSpinTo", PrimaryTargetDeg=45, SecondaryTargetDeg=0)
await rig.arms.wait(a1)

d2 = rig.drive.post(Action="DriveGyroDistance", DistanceMm=-80)
await rig.drive.wait(d2)
```

Start `LineSquareUpDual` with both sensors on the source color. For a black
boundary, both sensors should start on white. The default calibrated targets,
pulsed correction behavior, action overrides, and timeout rules are documented
in [Dual-Sensor Line Square](line_square_up_dual.md).

## Status Checks

After waiting, you can ask what happened:

```python
status = rig.drive.status(d1)
```

Common drive statuses:

- `Done`
- `Timeout`
- `Stalled`
- `WrongDirection`
- `SensorInvalid`

Most simple missions can just wait. Competition missions may check status when
they need a backup plan.

## Common Mistakes

Do not use sleep instead of wait:

```python
await runloop.sleep_ms(1000)  # Not good for normal mission moves
```

Use this instead:

```python
await rig.drive.wait(d1)
```

Do not hide too many steps in one giant function. Small mission steps are
easier to test and fix.

## Best Advice

- Use named arguments.
- Keep each action easy to read.
- Test one change at a time.
- Prefer alignment actions over guessing.
- Slow and repeatable usually beats fast and wild.

Related pages:

- [DriveGyroDistance](drive_gyro_distance.md)
- [DriveArc](drive_arc.md)
- [Turn Behavior](turns.md)
- [Unit Test Guide](unit_tests_guide.md)
