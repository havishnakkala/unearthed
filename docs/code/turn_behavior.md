# Turn Functional Behavior

## Purpose

TurnSpin and TurnPivot are gyro-closed-loop turn actions in DriveBot. They use the calibrated wheel polarity from robot_config.py and the project yaw convention from SensorHub. DriveGyroDistance calibration is not changed by the turn controller.

Both turn actions share one yaw controller, one speed profile, the same timeout and protection logic, and the same terminal status reporting. They differ only in wheel geometry.

## Quick Comparison

| Behavior | TurnSpin | TurnPivot |
| --- | --- | --- |
| Wheel command | Both wheels move in opposite logical directions. | One selected logical wheel remains at zero; the other moves. |
| Rotation center | Near the robot center. | Near the stationary wheel. |
| Space needed | Lower swept radius. | Wider sweep around the stationary side. |
| Best fit | Turning in place and precise repositioning. | Keeping one side near a wall, line, or model. |
| Default target | Add:90 | Add:45 |
| Default max speed | 25% | 25% |

Positive turn speed means positive project yaw. Physical motor signs are still handled once by _moveTank(), using LeftWheelPolarity and RightWheelPolarity.

## Mission API

~~~python
spin_id = drive.post(
    Action="TurnSpin",
    TargetYaw="Add:90",
    MaxSpeedPercent=22,
    MinSpeedPercent=0,
    MinTurnCommandPercent=3,
    MinTurnCommandStartDeg=6,
    FineCorrectionDeg=6,
    FineMinTurnCommandPercent=4,
    FineMaxTurnCommandPercent=5,
    PrecisionCorrectionDeg=1,
    UsePrecisionPulse=True,
    PrecisionPulseOnMs=45,
    PrecisionPulseOffMs=80,
    PrecisionMinTurnCommandPercent=1.2,
    PrecisionMaxTurnCommandPercent=2,
    PrecisionNoImproveCycles=0,
    PrecisionNoImproveFinishCycles=2,
    PrecisionNoImproveFinishDeg=1.0,
    PrecisionImproveMinDeg=0.1,
    PrecisionNoImproveHoldMs=120,
    OvershootMaxTurnCommandPercent=3,
    SettleDeg=0.6,
    SettleMs=100,
    NearSettleDeg=0,
    NearSettleMs=300,
    NearSettleMaxChangeDeg=0.2,
    TimeoutMs=4500,
    StopMode="Brake"
)
await drive.wait(spin_id)
spin_status = drive.status(spin_id)

pivot_id = drive.post(
    Action="TurnPivot",
    Side="Right",
    TargetYaw="Add:-45",
    MaxSpeedPercent=25,
    MinTurnCommandPercent=3,
    MinTurnCommandStartDeg=6,
    FineCorrectionDeg=6,
    PrecisionCorrectionDeg=2,
    SettleDeg=0.6,
    SettleMs=100,
    TimeoutMs=5500,
    StopMode="Brake"
)
await drive.wait(pivot_id)
pivot_status = drive.status(pivot_id)
~~~

| Argument | Default | Behavior |
| --- | ---: | --- |
| TargetYaw | Spin: Add:90; Pivot: Add:45 | Goal orientation. Supports Keep, Add:<degrees>, Set:<degrees>, or numeric absolute degrees. |
| MaxSpeedPercent | 25 | Maximum turn wheel speed as a percentage of motor rating. |
| MinSpeedPercent | 0 | Minimum speed while yaw error remains. 0 allows a gentle final approach. |
| MinTurnCommandPercent | 3 | Minimum non-zero correction command once the speed profile allows it. Helps the robot overcome static friction. |
| MinTurnCommandStartDeg | 6 | Minimum command is only forced outside this error band, preventing bang-bang correction near the target. |
| FineCorrectionDeg | 6 | Outer near-target band where the controller uses a stronger guaranteed nudge to avoid getting stuck several degrees from target. |
| FineMinTurnCommandPercent / FineMaxTurnCommandPercent | 4 / 5 | Minimum and maximum correction in the outer fine band. |
| PrecisionCorrectionDeg | 1 | Inner near-target band used for gentler final corrections. |
| UsePrecisionPulse | True | Uses short correction pulses inside the precision band instead of continuous motor command. This reduces ping-pong around the target. |
| PrecisionPulseOnMs / PrecisionPulseOffMs | 45 / 80 | Pulse timing for inner-band correction. Short on-time nudges the robot; off-time lets gyro and robot motion settle. |
| PrecisionMinTurnCommandPercent / PrecisionMaxTurnCommandPercent | 1.2 / 2 | Minimum and maximum correction in the inner precision band. |
| PrecisionNoImproveCycles | 0 | Optional old-style temporary hold after no improvement. The turn unit tests leave this disabled and use stable-final finish instead. |
| PrecisionNoImproveFinishCycles | 2 | Finishes the action if precision-band error fails to improve for this many controller cycles and is within PrecisionNoImproveFinishDeg. |
| PrecisionNoImproveFinishDeg | 1.0 | Maximum stable-final completion error. Keeps the robot from pulsing forever when it is physically stable just outside SettleDeg. |
| PrecisionImproveMinDeg | 0.1 | Minimum error reduction counted as real improvement during precision correction. |
| PrecisionNoImproveHoldMs | 120 | Quiet hold after no-improvement detection. This lets robot motion and gyro readings settle before another correction pulse. |
| OvershootMaxTurnCommandPercent | 3 | Maximum correction after crossing the target, reducing bounce-back oscillation. |
| TurnProfileRemainingScale | 0.1 | Converts yaw error from deci-degrees to degrees before feeding the speed profile. |
| AccelDegPerSec2 / DecelDegPerSec2 | 700 / 700 | Speed ramp-up and ramp-down limits. |
| TurnKp / TurnKd | Spin: 0.65 / 0.02; Pivot: 0.65 / 0.02 | Optional per-action PD tuning. |
| SettleDeg | 0.6 | Acceptable final yaw error, in degrees. |
| SettleMs | 100 | Error must stay inside SettleDeg for this long before success. |
| NearSettleDeg | 0 | Optional practical finish band used only when the robot is stable just outside SettleDeg. Set to 0 to disable. |
| NearSettleMs | 300 | Error must remain inside NearSettleDeg for this long before near-settle success. |
| NearSettleMaxChangeDeg | 0.2 | Near-settle timer resets if error changes by more than this amount, avoiding early success while the robot is still moving. |
| TimeoutMs | 2500 | Maximum turn duration. |
| StopMode | Brake | Final motor stop behavior. |
| Stall | enabled | Optional yaw-stall settings. |
| WrongDirection | enabled | Optional guard against yaw error growing while a strong turn is commanded. |

TurnPivot also accepts Side, defaulting to Left. Invalid values are logged and treated as Left.

## Wheel Geometry

TurnSpin commands equal and opposite logical wheel speeds:

~~~text
left  = -turnSpeed
right = +turnSpeed
~~~

TurnPivot drives only one logical wheel:

~~~text
Side="Left":  left = 0,           right = +pivotSpeed
Side="Right": left = -pivotSpeed, right = 0
~~~

These signs are intentional for the current design: DriveGyroDistance proved that robot_config.py's wheel polarity and SensorHub yaw convention are correct for straight driving, so the turn code maps positive yaw through turn-specific helpers instead of changing global polarity.

## Common Control Loop

~~~text
start action -> resolve target yaw -> reset PD/profile/turn guards
      |
      v
every ~20 ms:
  fail if yaw is invalid or stale
  fail if timeout expired
  read cached yaw
  shortest-path yaw error = wrap(target - current)
  stop only after error stays inside SettleDeg for SettleMs
  quiet-hold near-settle only if error is stable just outside the primary settle band
  calculate profiled speed cap from remaining yaw error converted from deci-degrees to degrees
  calculate PD turn request and clamp it to that cap
  apply a small minimum correction command only well outside the settle band
  apply fine correction limits near the target
  use pulsed precision correction inside the final 1 degree
  finish stable-final if precision-band error fails to improve for two cycles inside 1 degree
  damp correction speed after overshoot
  fail if error keeps growing while command is strong
  emit spin or pivot wheel command
  fail if yaw stall is detected
~~~

Yaw is held internally in deci-degrees, while mission arguments are degrees. wrapDeg() normalizes error to -1800 through +1800 deci-degrees, so target selection takes the shortest path across the +/-180 degree boundary.

## Completion and Protection

| Terminal status | Trigger |
| --- | --- |
| Done | Error stayed within SettleDeg for SettleMs, or stable-final error stopped improving inside PrecisionNoImproveFinishDeg. |
| Timeout | Elapsed time exceeded TimeoutMs. |
| Stalled | Significant command was issued but yaw changed too little during the stall window. |
| WrongDirection | Yaw error kept increasing while a significant turn command was active. |
| SensorInvalid | Cached yaw sample was invalid or stale. |

drive.wait(actionId) returns for all terminal statuses. Call drive.status(actionId) after wait if the mission or test needs to distinguish success from failure.

Default yaw-stall configuration:

~~~python
{"Enable": True, "GraceMs": 700, "CheckEveryMs": 250,
 "MinYawChangeDeg": 1, "MinCommandDegPerSec": 180}
~~~

GraceMs prevents false stalls while the motor command is ramping up and the
robot is still overcoming static friction. Pivot turns usually need a longer
grace period than spin turns.

Default wrong-direction configuration:

~~~python
{"GrowthDeg": 3, "DurationMs": 220, "MinCommandDegPerSec": 150}
~~~

Set WrongDirection=False for a special diagnostic run where the robot should continue even if error grows.

## Turn Unit Tests

`UnitTest_TurnSpin` and `UnitTest_TurnPivot` use relative Add targets instead of Set:0. This avoids confusing turn behavior with whatever yaw the hub had at boot.

`UnitTest_TurnSpin` sequence:

~~~text
Add:+90, Add:-90, Add:-90, Add:+90
~~~

`UnitTest_TurnPivot` sequence:

~~~text
Right Add:+90, Right Add:-90, Left Add:+90, Left Add:-90
~~~

Each case logs START, END, and the final drive status.

## Tuning Guidance

- Start with small Add:+/-15 spin turns after any wheel, tire, hub, or polarity change.
- Keep MinSpeedPercent at 0 while tuning. Raise it only if the robot cannot overcome static friction.
- Use SettleDeg=0.6 only after direction and stopping behavior are reliable.
- If the robot gets stuck 2-6 degrees from the target, raise FineMinTurnCommandPercent slightly.
- If the robot bounces within the final 1 degree, lower PrecisionMaxTurnCommandPercent or shorten PrecisionPulseOnMs.
- If the robot pauses outside 0.6 degrees and never enters the settle band, use PrecisionNoImproveFinishDeg before raising correction strength.
- If it repeatedly sits steady near 0.8-1.0 degrees, stable-final completion is usually better than repeated tiny pulses.
- If the robot bounces after crossing the target, lower OvershootMaxTurnCommandPercent or raise TurnKd slightly.
- If the robot is accurate but slow, raise MaxSpeedPercent first, then AccelDegPerSec2. Do not raise fine/precision commands just to improve full-turn speed.
- Use TurnKp and TurnKd per action if spin and pivot need different behavior.
- Avoid single mission turns near 180 degrees when possible; split them into two smaller turns for less wrap-boundary ambiguity.

## Sensor and Configuration Dependencies

- SensorHub.task() must be running so yaw is sampled roughly every 20 ms.
- SensorHub.yawDeg() returns deci-degrees using the project convention where positive turn speed should increase project yaw.
- LeftWheelPolarity and RightWheelPolarity are global drive calibration values. Do not change them only to fix turn behavior if DriveGyroDistance is already correct.

## Current Limitations

- The profile still uses remaining yaw error as its distance-like input. This is practical but not a fully physical angular motion model.
- The stationary pivot wheel is commanded to zero during the turn, not actively held by a separate hold command until the action finishes.
- Large turns near +/-180 degrees remain inherently ambiguous because shortest path wrapping can change sign at the boundary.
