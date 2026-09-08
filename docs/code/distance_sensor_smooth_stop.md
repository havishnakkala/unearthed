# Distance-Sensor Smooth Stop for `DriveGyroDistance`

## Purpose

This feature lets a forward `DriveGyroDistance` action approach an object and
stop smoothly at a configurable distance from it. It supplements the existing
encoder-distance speed profile; gyro steering, timeout, stall detection,
`DistanceMm`, and `StopMode` continue to work normally.

It applies only when:

- `DistanceMm` is positive (forward).
- Obstacle stopping is enabled for the action.
- The front distance sensor is configured and attached.
- The sensor has fresh, valid samples.
- The measured distance is consistently closing.

Reverse moves and every other drive action are unaffected.

## Mission API

```python
action_id = drive.post(
    Action="DriveGyroDistance",
    DistanceMm=1000,
    TargetYaw="Keep",
    MaxSpeedPercent=60,
    MinSpeedPercent=15,
    AccelDegPerSec2=600,
    DecelDegPerSec2=900,
    StopMode="Brake",
    ObstacleStop={
        "Enable": True,
        "StopDistanceMm": 100,
        "ClosingSamples": 3,
        "ClosingToleranceMm": 5
    }
)
await drive.wait(action_id)
```

The `a. DriveStraightGyro` unit test includes this `ObstacleStop` block on its
forward drive example, so the team can see the basic API shape in a real test.

| Setting | Suggested default | Meaning |
| --- | ---: | --- |
| `Enable` | `False` | Enables sensor stopping for this action. |
| `StopDistanceMm` | `100` | Desired sensor-to-object clearance at rest. |
| `ClosingSamples` | `3` | Valid samples required to confirm approach. |
| `ClosingToleranceMm` | `5` | Allowed measurement noise when detecting approach. |

`StopDistanceMm` is the desired final clearance, not a fixed point where
braking begins. Braking begins earlier when the current speed and configured
deceleration require it.

## Activation and Validity

At action setup, distance history and approach state are cleared. On each 20 ms
drive tick, the feature checks:

```text
ObstacleStop.Enable is true
AND DistanceMm > 0
AND sensors.frontDistanceAttached is true
AND sensors.frontDistanceValid() is true
```

If a check fails, that tick uses the normal encoder-distance profile. A stale or
invalid reading is never converted to zero and never causes a false stop. It
also breaks an unconfirmed trend, so closing must be confirmed again when valid
samples resume.

## Confirming That Distance Is Closing

A single low reading is insufficient because object shape, angle, and reflections
can make the sensor fluctuate. The action keeps a short history of valid values.
A new value may belong to a closing trend when:

```text
newDistance <= previousDistance + ClosingToleranceMm
```

The whole confirmation window must also show a real decrease:

```text
oldestDistance - newestDistance > ClosingToleranceMm
```

After `ClosingSamples` confirm the trend, the approach state is latched for the
rest of the action. Latching prevents small variations from repeatedly switching
braking on and off.

## Available Stopping Distance

Once approach is confirmed:

```text
availableDistanceMm = measuredDistanceMm - StopDistanceMm
availableDegrees = availableDistanceMm * 360 / (pi * WheelDiameterMm)
```

For `StopDistanceMm=100`:

| Measured distance | Available stopping distance |
| ---: | ---: |
| 500 mm | 400 mm |
| 250 mm | 150 mm |
| 120 mm | 20 mm |
| 100 mm | 0 mm |

## Smooth Speed Selection

For deceleration `a` and available motor distance `d`, the theoretical speed
that can stop within that distance is:

```text
obstacleSpeedCap = sqrt(2 * a * availableDegrees)
```

The drive profile uses whichever endpoint is nearer:

```text
profileRemainingDegrees = min(
    encoderRemainingDegrees,
    availableDegrees
)

baseSpeed = speedProfile.nextSpeed(profileRemainingDegrees, tickSeconds)
```

Therefore the distance sensor has no effect while the object is far away. As
available clearance approaches the required braking distance, the allowed base
speed progressively falls. Encoder deceleration still wins when the requested
drive distance ends first.

The obstacle speed cap must be allowed below `MinSpeedPercent`. Keeping the
normal minimum speed close to the object would defeat progressive braking and
cause an abrupt final stop.

## Technical Implementation

The implementation is contained in `drive_bot.py` and changes only
`DriveGyroDistance`:

- `_setupDriveGyroDistance()` validates and stores the action configuration,
  clears sample history, and starts with approach confirmation set to false.
- `_updateDriveGyroObstacleStop()` checks attachment and sample validity,
  maintains the rolling history, confirms the closing trend, and returns the
  available clearance in motor degrees.
- `_tickDriveGyroDistance()` checks the final stop boundary before commanding
  the motors, selects the nearer endpoint, and applies the obstacle speed cap.

The following action-private values are stored in `_stateArgs`:

| Internal key | Purpose |
| --- | --- |
| `_ObstacleStopEnabled` | True only for an enabled forward action with an attached sensor. |
| `_ObstacleStopDistanceMm` | Sanitized non-negative final clearance. |
| `_ObstacleClosingSamples` | Sanitized confirmation-window size, minimum 2. |
| `_ObstacleClosingToleranceMm` | Sanitized non-negative noise tolerance. |
| `_ObstacleDistanceHistory` | Rolling list containing at most the configured number of samples. |
| `_ObstacleApproachConfirmed` | Latched once the history proves a closing approach. |

After the normal profile calculation, the implementation explicitly applies:

```text
baseSpeed = min(profileSpeed, obstacleSpeedCap)
speedProfile.currentSpeed = baseSpeed
```

Updating `currentSpeed` keeps the profile synchronized with the command. If a
later sample is invalid, normal acceleration resumes from the reduced speed
rather than jumping back toward the former speed.

During confirmed obstacle braking, gyro correction is constrained to:

```text
-baseSpeed <= steeringCorrection <= baseSpeed
```

Consequently both logical wheel speeds remain forward or zero, while their
average remains the distance-limited base speed. This prevents a large yaw error
from making one wheel reverse as base speed approaches zero.

No changes are required in `SensorHub` or `TrapezoidProfile`. Sensor reads
remain cached and non-blocking, and disabled actions follow the original control
path.

### SPIKE single-file assembly

The hub receives `main.assembled.py`, not the individual project modules. Its
runtime therefore cannot resolve imports such as `from pid import *` unless the
assembler has embedded that source first.

`main.py` explicitly preloads `math_utils`, `pid`, and `motion_profile` before
it imports `robot_rig`. This gives the single-pass assembler a deterministic
dependency order. The assembler can still retain the nested PID import from
`drive_bot.py`, so that import is guarded with a `PID` existence check. Modular
Python imports `pid` normally; the assembled program skips the import because
the `PID` class has already been embedded.

Before uploading a newly generated bundle, verify that `main.assembled.py`
contains the `PID` and `TrapezoidProfile` class definitions and contains no
unconditional project-local imports. Hardware modules such as `hub`, `motor`,
`motor_pair`, and `runloop` must remain as imports because the SPIKE runtime
provides them.

## Final Stop

Before issuing the next motor command, a valid reading is checked against:

```text
measuredDistanceMm <= StopDistanceMm
```

When true, `DriveGyroDistance` finishes and applies its configured `StopMode`.
`Brake` is recommended for predictable clearance.

This check may stop immediately even before the closing window is complete when
an object unexpectedly appears inside `StopDistanceMm`. During a normal
approach, the earlier speed cap should already have made the final brake small
rather than abrupt.

## Control Flow

```text
start DriveGyroDistance
        |
        +-- reverse or feature disabled? --------> normal profile
        |
        +-- sensor not attached or invalid? -----> normal profile
        |
        v
collect valid distance samples
        |
        +-- distance not consistently closing? --> normal profile
        |
        v
latch approach-confirmed state
        |
        v
available = measured distance - configured stop distance
        |
        +-- available <= 0? ---------------------> brake and finish
        |
        v
profile against the nearer encoder or obstacle endpoint
        |
        v
progressively reduce base speed; gyro PID still steers
```

## Interaction With Existing Behavior

- **Gyro correction:** unchanged. The sensor limits base speed; yaw PID still
  produces left/right steering correction.
- **Encoder target:** unchanged. The action finishes normally if `DistanceMm`
  is reached first.
- **Timeout:** unchanged and remains active during the approach.
- **Stall detection:** unchanged. It continues ignoring commands below its
  configured minimum-command threshold during final deceleration.
- **Stop mode:** unchanged. `Brake` is recommended; `Coast` may exceed the
  intended clearance.
- **Sensor failure:** invalid or stale samples do not stop the robot. Normal
  encoder driving continues until valid closing samples resume.

## Tuning Guidance

Choose `StopDistanceMm` from the sensor's mounting point, not the front edge of
the robot. Include any recessed mounting offset when selecting the physical gap.

Start at low speed with generous clearance, then tune in this order:

1. Set the required clearance with `StopDistanceMm`.
2. Increase `DecelDegPerSec2` if slowing begins unnecessarily early.
3. Decrease `DecelDegPerSec2` if slowing is aggressive or jerky.
4. Increase `ClosingToleranceMm` if noise prevents trend confirmation.
5. Increase `ClosingSamples` if isolated readings activate braking.

The braking equation does not include control-loop latency, tire slip, motor
response, attachment weight, mat friction, or battery condition. Physical
testing and a safety margin are therefore required.

## Expected Test Cases

1. Forward drive with valid closing samples smoothly stops at the configured
   clearance.
2. An object beyond the encoder target has no effect.
3. Noisy but generally closing samples confirm without speed oscillation.
4. Constant or increasing distance does not activate obstacle deceleration.
5. A missing, stale, or invalid sensor preserves existing drive behavior.
6. Reverse driving preserves existing behavior.
7. An object suddenly inside `StopDistanceMm` causes an immediate brake.
8. When the encoder endpoint is nearer, normal encoder completion wins.

## Physical Validation

`UnitTest_DriveStraightGyro` enables this feature on its forward `1000 mm`
drive with:

```python
ObstacleStop={
    "Enable": True,
    "StopDistanceMm": 100,
    "ClosingSamples": 3,
    "ClosingToleranceMm": 5
}
```

Place a stable, sensor-visible object in the forward path before starting the
test. Begin at low speed or with generous separation during initial validation.
The log reports when the closing approach is confirmed and when the configured
stop boundary finishes the action.
