# DriveGyroDistance Functional Behavior

## Purpose

`DriveGyroDistance` drives a requested linear distance while continuously correcting heading from the hub gyro. It is the standard action for a long, straight mission movement where repeatability matters more than raw speed.

The implementation is in `drive_bot.py`, in `_setupDriveGyroDistance()` and `_tickDriveGyroDistance()`.

## Mission API

```python
action_id = drive.post(
    Action="DriveGyroDistance",
    DistanceMm=500,
    TargetYaw="Keep",
    MaxSpeedPercent=60,
    MinSpeedPercent=15,
    AccelDegPerSec2=600,
    DecelDegPerSec2=600,
    YawKp=1.2,
    YawKd=0.15,
    TimeoutMs=4000,
    StopMode="Brake",
    Stall={"Enable": True}
)
await drive.wait(action_id)
```

| Argument | Default | Behavior |
| --- | ---: | --- |
| `DistanceMm` | `0` | Signed linear travel. Positive is logical forward; negative is logical reverse. |
| `TargetYaw` | `"Keep"` | Heading to hold. |
| `MaxSpeedPercent` | `60` | Maximum wheel speed as a percentage of the configured motor rating. |
| `MinSpeedPercent` | `15` | Lowest profile speed while distance remains. |
| `AccelDegPerSec2` | `600` | Wheel-speed ramp-up limit. |
| `DecelDegPerSec2` | `600` | Wheel-speed ramp-down limit. |
| `YawKp` / `YawKd` | `1.2` / `0.15` | PD heading-correction gains. |
| `TimeoutMs` | `4000` | Maximum action duration. |
| `StopMode` | `"Brake"` | Final motor stop behavior. |
| `Stall` | enabled | Optional stall-detection settings. |

`TargetYaw` accepts `"Keep"` (capture current yaw), `"Add:90"` (relative degrees), `"Set:0"` (absolute degrees), or a numeric absolute degree value.

## Runtime Flow

```text
mission posts action
        |
        v
DriveBot queue -> start action -> reset both wheel encoders
        |                         capture target yaw
        v
20 ms control tick
        |
        +-> measure average absolute wheel travel
        +-> calculate remaining distance
        +-> choose profiled base speed
        +-> calculate gyro heading correction
        +-> command left/right tank speeds
        +-> finish on distance, timeout, or detected stall
```

`DriveBot.task()` executes one control update roughly every 20 ms. Drive actions are serialized, so the next queued action starts only after this one finishes.

## Distance Measurement

At start, `SensorHub.resetWheelEncoders()` zeroes both drive encoders. The requested millimeters are converted to motor degrees:

```text
targetDegrees = DistanceMm * 360 / (pi * WheelDiameterMm)
```

With the configured 56 mm wheel diameter, 500 mm is about 1023 motor degrees. Travel is the average of the *absolute* left and right encoder positions. This intentionally ignores encoder sign, allowing correct progress measurement even when the motors report opposite encoder directions. The sign of `DistanceMm` only selects the command direction.

The action completes when remaining travel is 2 encoder degrees or less. With a 56 mm wheel that is roughly 1 mm, before traction, backlash, and final stopping behavior are considered.

## Heading Control

Hub yaw is stored in deci-degrees. The mission API uses degrees; target values are converted internally.

Each tick uses shortest-path wrapped yaw error:

```text
forward: error = wrap(targetYaw - currentYaw)
reverse: error = -wrap(targetYaw - currentYaw)
```

The reverse sign change preserves the intended physical correction while driving backward. A PD controller applies differential wheel speed:

```text
leftSpeed  = baseSpeed + correction
rightSpeed = baseSpeed - correction
```

The resulting speeds are clamped to `MaxSpeedPercent`, then travel direction and configured wheel polarities are applied. Integral gain is intentionally zero.

## Speed Profile

`TrapezoidProfile` begins at zero and increases speed by at most `AccelDegPerSec2 * 0.02` each tick. It caps speed by the configured maximum and by the speed that can stop within the remaining encoder distance. `MinSpeedPercent` remains a floor while distance is positive.

A high minimum speed makes a short movement more likely to coast or brake past its target. A lower speed, gentler acceleration, and stronger deceleration are safer starting points for precision moves.

## Completion and Safety Behavior

Every terminal path stops the paired motors using `StopMode` and changes the action status to `Done`.

| Terminal condition | Trigger | Effect |
| --- | --- | --- |
| Distance reached | Remaining travel is at most 2 encoder degrees | Stop and mark done. |
| Timeout | Elapsed time exceeds `TimeoutMs` | Log warning, stop, mark done. |
| Stall | Meaningful command but too little wheel movement over a check interval | Log warning, stop, mark done. |

Default distance-stall settings:

```python
{"Enable": True, "CheckEveryMs": 250,
 "MinProgressDeg": 10, "MinCommandDegPerSec": 150}
```

Stall checking is skipped below `MinCommandDegPerSec`, avoiding a false stall during intentional final deceleration. A stall ends the action; it does not retry or recover automatically.

## Dependencies and Assumptions

- `SensorHub.task()` must run; it samples yaw and encoders every 20 ms by default, with readings considered stale after 100 ms.
- A stale or invalid sensor read becomes `0.0`. This action does not explicitly require yaw or encoders to be valid before moving.
- `LeftWheelPolarity` and `RightWheelPolarity` in `robot_config.py` must be calibrated because they are applied to every tank command.
- Encoder distance is not guaranteed field distance. Tire slip, mat seams, battery voltage, and attachments affect the final position.

## Tuning Guidance

- Use `TargetYaw="Keep"` for normal straight runs that begin at a trusted heading.
- Reduce `MaxSpeedPercent` and/or raise deceleration if the robot overshoots.
- Reduce `YawKp` if it snakes; raise it modestly if it drifts without correcting. Raise `YawKd` only enough to dampen correction.
- Give a long drive a timeout comfortably above normal run time; timeouts end as `Done`.
- Use a line or wall alignment action after a distance move when field accuracy is critical.

## Current Limitations

- Distance reach, timeout, and stall all surface as `Done`; mission code cannot distinguish them without logs.
- The action resets shared wheel encoders.
- The distance completion threshold is fixed at 2 degrees and cannot be set per action.

