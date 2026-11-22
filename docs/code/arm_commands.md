# Arm Commands

This page explains how mission code controls the two attachment motors.

```text
Mission code asks for an arm action.
ArmBot runs the Primary and Secondary motors (currently ports A and C).
```

Do not call `motor.run(...)` directly from a mission.  Use `rig.arms.post(...)`
and then wait for the returned action ID.

## Quick Start

First, place the arms in the known starting position and reset their angle
readings:

```python
a0 = rig.arms.post(Action="ArmsCalibrateZero")
await rig.arms.wait(a0)
```

After this, `0` means the position where the arms were during calibration.

## Available Commands

| Action | What it does | Main angle arguments |
| --- | --- | --- |
| `ArmsCalibrateZero` | Makes the current position `0` for both arms. | none |
| `ArmsSpinTo` | Spins to an **absolute** output angle measured from the last calibration. | `PrimaryTargetDeg`, `SecondaryTargetDeg` |
| `ArmsSpinBy` | Spins by an **amount** from the current output angle. | `PrimaryByDeg`, `SecondaryByDeg` |
| `ArmsStop` | Stops both arm motors. | none |

The useful shared options are:

| Option | Meaning | Default | Typical starting value |
| --- | --- | --- | --- |
| `MaxSpeedPercent` | Top motor speed, from 0 to 100. | `50` | `40` to `70` |
| `MinSpeedPercent` | Minimum cruise speed. The arm may go slower in the braking zone. | `0` (disabled) | `0`, or `60` for a high-speed move |
| `AccelDegPerSec2` | How quickly the motor speeds up. | `800` | `800` or `900` |
| `DecelDegPerSec2` | Software braking rate when `MinSpeedPercent` is used. | `800` | `800` to `1200` |
| `TimeoutMs` | Safety time limit in milliseconds. | `2500` | `3000` for small moves; more for rotations |
| `StopMode` | What happens after the move: `Coast`, `Brake`, or `Hold`. | `Brake` | `Hold` for attachments |
| `SettleMotorDeg` | How close the motor must be to count as finished. | `3` | `3` |
| `Stall` | Optional check for an attachment that is stuck. | Disabled | See the example below. |
| `PrimaryGearRatio` / `SecondaryGearRatio` | Practical ratio override for this action. | The configured theoretical ratio | Measured attachment ratio |

## Spin to a Position: `ArmsSpinTo`

Use this when you know the desired final position relative to calibration.

```python
a1 = rig.arms.post(
    Action="ArmsSpinTo",
    PrimaryTargetDeg=-75,
    SecondaryTargetDeg=60,
    MaxSpeedPercent=40,
    AccelDegPerSec2=900,
    TimeoutMs=3000,
    StopMode="Hold"
)
await rig.arms.wait(a1)
```

Calling `ArmsSpinTo` again with the same target does not make that arm move.
For example, if the Secondary arm is already at `60`, then
`SecondaryTargetDeg=60` tells it to stay there.

## Turn More Than One Rotation: `ArmsSpinBy`

Use `ArmsSpinBy` when the attachment should turn **again**, especially for
full rotations:

```python
# Turn the left attachment two more output rotations.
# Keep the right attachment where it already is.
a2 = rig.arms.post(
    Action="ArmsSpinBy",
    PrimaryByDeg=-720,    # -2 x 360 degrees
    SecondaryByDeg=0,
    MaxSpeedPercent=60,
    AccelDegPerSec2=900,
    TimeoutMs=5000,
    StopMode="Hold",
    Stall={
        "Enable": True,
        "CheckEveryMs": 250,
        "MinProgressDeg": 5,
        "MinCommandDegPerSec": 120
    }
)
await rig.arms.wait(a2)
```

To keep an arm in a narrow speed range during most of its move, provide both
speed limits. The controller allows slower motion near the target so it can
stop accurately:

```python
a2 = rig.arms.post(
    Action="ArmsSpinBy",
    PrimaryByDeg=-360,
    SecondaryByDeg=0,
    MinSpeedPercent=60,
    MaxSpeedPercent=80,
    AccelDegPerSec2=1200,
    DecelDegPerSec2=1200,
    TimeoutMs=3000,
    StopMode="Brake"
)
await rig.arms.wait(a2)
```

Setting `MinSpeedPercent` equal to `MaxSpeedPercent` gives a fixed cruise
speed, followed by the same braking behavior near the target. Omitting
`MinSpeedPercent`, or setting it to `0`, keeps the original proportional-speed
behavior; in that mode `DecelDegPerSec2` is not used by the software speed
controller.

`ArmsSpinTo(PrimaryTargetDeg=-720)` means “go to -720 degrees from zero.” It does
**not** mean “turn another -720 degrees.” If the arm is already at `-720`, it
will not move. `ArmsSpinBy(PrimaryByDeg=-720)` always asks for another two turns.

## Move One Arm While Holding the Other

The controller commands both motors on every move. To move only one, give the
other arm a zero relative move:

```python
a3 = rig.arms.post(
    Action="ArmsSpinBy",
    PrimaryByDeg=0,
    SecondaryByDeg=360,
    MaxSpeedPercent=50,
    TimeoutMs=4000,
    StopMode="Hold"
)
await rig.arms.wait(a3)
```

## Home an Arm Against Its Stop

Use the homing helpers to move one arm slowly into its physical stop, release
the pressure, and reset both arm encoder readings:

```python
primary_home = await rig.arms.homePrimary(
    Direction="CW", ReleaseDeg=20, CheckEveryMs=50
)

secondary_home = await rig.arms.homeSecondary(
    Direction="CCW", ReleaseDeg=45, CheckEveryMs=40
)
```

| Argument | Meaning | Default |
| --- | --- | --- |
| `Direction` | Direction toward the physical stop: `"CW"` or `"CCW"`. | Required |
| `ReleaseDeg` | Output degrees to move away from the stop after contact. | `45` |
| `CheckEveryMs` | Milliseconds between encoder movement checks during homing. | `50` |

`ReleaseDeg` and `CheckEveryMs` must be greater than zero. A smaller
`CheckEveryMs` checks for contact more frequently but is more sensitive to
short pauses in encoder readings. Primary homing requires three consecutive
low-movement checks; Secondary homing requires one. For example, a Primary
arm using `CheckEveryMs=50` must remain stalled for about 150 ms.

Each helper returns `Done` after successful homing. Mission code should check
the result before continuing:

```python
if primary_home != "Done":
    print("Primary arm home failed:", primary_home)
```

## Mission C Notes

Mission C currently does these arm moves:

1. `PrimaryTargetDeg=-75`, `SecondaryTargetDeg=60`
2. `PrimaryTargetDeg=-360`, `SecondaryTargetDeg=60` — only Primary should rotate here.
3. `PrimaryTargetDeg=-360`, `SecondaryTargetDeg=180` — only Secondary should rotate here.

The third sequence is the first place Mission C asks the right arm to move
again. If the goal is for an arm to spin repeatedly, change that step to an
`ArmsSpinBy` command.

## Safety and Reliability Checklist

- Calibrate before the mission, with the attachment in its known start pose.
- Confirm the attachment, gears, and wires can turn the requested number of
  rotations without snagging.
- Start at `40` to `60` percent speed; reduce speed if the arm skips or jams.
- Give large moves enough `TimeoutMs`. A multi-turn, geared attachment needs
  more time than a small positioning move.
- Use `StopMode="Hold"` if gravity or a rubber band can pull the attachment
  away after stopping.
- Test one arm at a time before running both together.

## Stall Detection

A **stall** means the program is commanding the arm to move, but its encoder
angle barely changes. This usually means that the attachment hit a model,
gears are binding, a wire is caught, or the motor is disconnected.

Arm moves have stall detection disabled by default. Enable it for an action
with the `Stall` dictionary:

```python
Stall={
    "Enable": True,
    "CheckEveryMs": 250,
    "MinProgressDeg": 5,
    "MinCommandDegPerSec": 120
}
```

| Setting | Meaning |
| --- | --- |
| `Enable` | Turns stall detection on or off. Enable it when early jam detection is needed. |
| `CheckEveryMs` | How often the program checks for encoder movement. |
| `MinProgressDeg` | Minimum motor-encoder movement required during one check interval. |
| `MinCommandDegPerSec` | The motor must be commanded at least this fast before the program can call it stalled. This avoids false stalls while gently settling at a target. |

When a stall is detected, ArmBot stops both motors using the action's
`StopMode` and finishes the action. Use `StopMode="Hold"` when the arm must
stay put after a deliberate contact with a model. Use `Brake` when holding
position could strain the attachment.

### Important Current Limitation

The controller can report `PrimaryStalled`, `SecondaryStalled`, or
`BothStalled`, depending on which commanded arm stops making enough encoder
progress. Encoder stall detection cannot identify an immovable attachment if
gears slip while the motor encoder continues turning.

For this reason, when testing a new attachment:

1. Test each arm by itself with the other arm set to `0` relative degrees.
2. Watch that the moving arm reaches its physical endpoint or intended angle.
3. Set a realistic `TimeoutMs`; do not use a very large timeout to hide a
   mechanical problem.
4. If it repeatedly times out, stop testing and check the motor cable, port,
   gears, attachment clearance, and direction before increasing speed.

### Safe Contact Pattern

Some missions intentionally run an arm into a model so the attachment lands in
the same place every time. Use a slow speed and a short timeout for that kind
of move. The code will stop when a commanded arm is blocked, but the attachment
must be sturdy enough for that contact.

```python
# Gently lower both arms until the attachment reaches its contact position.
a4 = rig.arms.post(
    Action="ArmsSpinBy",
    PrimaryByDeg=-120,
    SecondaryByDeg=-120,
    MaxSpeedPercent=30,
    TimeoutMs=1500,
    StopMode="Hold",
    Stall={
        "Enable": True,
        "CheckEveryMs": 250,
        "MinProgressDeg": 5,
        "MinCommandDegPerSec": 120
    }
)
await rig.arms.wait(a4)
```

Do not use hard stalls as the normal way to position a fast-spinning or
multi-rotation attachment. It can skip gears, strain the motor, or wrap a
wire. Prefer encoder targets (`ArmsSpinTo` or `ArmsSpinBy`) for those moves.

## Gear Ratios and Results

The configuration holds a theoretical ratio for each arm. A mission can supply
`PrimaryGearRatio` or `SecondaryGearRatio` to use a practical, measured ratio
for one action. Ratios mean motor encoder degrees divided by attachment-output
degrees, and the controller applies each arm's own ratio.

After waiting, check `rig.arms.status(actionId)`. Terminal results are `Done`,
`Timeout`, `PrimaryStalled`, `SecondaryStalled`, and `BothStalled`.
