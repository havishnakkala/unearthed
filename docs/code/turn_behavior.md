# Turn Functional Behavior

## Purpose

TurnSpin and TurnPivot are gyro-closed-loop turn actions in DriveBot. Both rotate toward a requested yaw using the same PD controller, trapezoid speed profile, timeout, settling tolerance, and yaw-based stall check. They differ in the wheel geometry used to rotate the robot.

## Quick Comparison

| Behavior | TurnSpin | TurnPivot |
| --- | --- | --- |
| Wheel command | Both wheels move in opposite logical directions. | One selected logical wheel remains at zero; the other moves. |
| Rotation center | Near the robot center. | Near the stationary wheel. |
| Space needed | Lower swept radius. | Wider sweep around the stationary side. |
| Best fit | Turning in place and precise repositioning. | Keeping one side near a wall, line, or model. |
| Default target | Add:90 | Add:45 |

Wheel-polarity configuration is applied after these logical commands. Physical direction therefore depends on the calibrated values in robot_config.py.

## Mission API

~~~python
spin_id = drive.post(
    Action="TurnSpin",
    TargetYaw="Add:90",
    MaxSpeedPercent=40,
    SettleDeg=1,
    TimeoutMs=3000,
    StopMode="Brake"
)
await drive.wait(spin_id)

pivot_id = drive.post(
    Action="TurnPivot",
    Side="Right",
    TargetYaw="Add:-90",
    MaxSpeedPercent=40,
    SettleDeg=1,
    TimeoutMs=3000,
    StopMode="Brake"
)
await drive.wait(pivot_id)
~~~

| Argument | Default | Behavior |
| --- | ---: | --- |
| TargetYaw | Spin: Add:90; Pivot: Add:45 | Goal orientation. Supports Keep, Add:<degrees>, Set:<degrees>, or numeric absolute degrees. |
| MaxSpeedPercent | 55 | Maximum turn wheel speed as a percentage of motor rating. |
| MinSpeedPercent | 15 | Minimum speed while yaw error remains. 0 permits a lower final approach. |
| AccelDegPerSec2 / DecelDegPerSec2 | 700 / 700 | Speed ramp-up and ramp-down limits. |
| SettleDeg | 2 | Acceptable final yaw error, in degrees. |
| TimeoutMs | 2500 | Maximum turn duration. |
| StopMode | Brake | Final motor stop behavior. |
| Stall | enabled | Optional yaw-stall settings. |

TurnPivot also accepts Side, defaulting to Left.

| Side | Logical command before polarity mapping |
| --- | --- |
| Left | Left wheel 0, right wheel -pivotSpeed. |
| Right | Left wheel pivotSpeed, right wheel 0. |

Only Left is checked explicitly. An invalid Side value currently behaves like Right rather than raising an error.

## Common Control Loop

~~~text
start action -> resolve target yaw -> reset PD and speed profile
      |
      v
every ~20 ms:
  read cached yaw
  shortest-path yaw error = wrap(target - current)
  complete if error is inside settling tolerance
  calculate profiled speed cap from remaining yaw error
  calculate PD turn request and clamp it to that cap
  emit spin or pivot wheel command
  stop on timeout or yaw stall
~~~

Yaw is held internally in deci-degrees, while mission arguments are degrees. wrapDeg() normalizes error to -1800 through +1800 deci-degrees, so target selection takes the shortest path across the +/-180 degree boundary.

The controller is PD-only:

~~~text
turnRequest = 1.6 * yawError + 0.05 * errorRate
turnSpeed = clamp(turnRequest, -speedCap, +speedCap)
~~~

The profile starts from zero on each action and caps speed based on acceleration, maximum speed, and the speed that can stop within the remaining yaw error.

## TurnSpin Behavior

TurnSpin commands equal and opposite logical wheel speeds:

~~~text
left  = +turnSpeed
right = -turnSpeed
~~~

The sign of turnSpeed comes from the wrapped yaw error. The robot should rotate around its center, subject to traction and unequal motor response. This is generally the most space-efficient way to change heading.

Use it when neither side needs to stay fixed relative to a nearby model. Start at a stable position and reduce speed when the stopping position beside a mission model matters.

## TurnPivot Behavior

TurnPivot drives only one logical wheel:

~~~text
Side="Left":  left = 0,          right = -pivotSpeed
Side="Right": left = pivotSpeed, right = 0
~~~

The stationary wheel is commanded to zero during the turn. It is not actively held by a separate hold command until the action finishes, so friction and drivetrain backlash can move the nominal pivot point.

Use a pivot when the stationary side is deliberately positioned against a reference, such as a wall, line, or model. It is not inherently more accurate than a spin; its larger swept path can collide with nearby objects.

## Completion and Protection

| Terminal condition | Trigger | Result |
| --- | --- | --- |
| Settled | Absolute wrapped yaw error is no more than SettleDeg. | Stop motors and mark action Done. |
| Timeout | Elapsed time exceeds TimeoutMs. | Log warning, stop motors, mark Done. |
| Stall | Significant command but yaw changes too little during the check window. | Log warning, stop motors, mark Done. |

Default yaw-stall configuration:

~~~python
{"Enable": True, "CheckEveryMs": 250,
 "MinYawChangeDeg": 2, "MinCommandDegPerSec": 150}
~~~

Stall checking is skipped below the minimum command speed, avoiding a false stall while decelerating into the settling band. A stalled, timed-out, and successfully settled turn all present the same Done status to mission code.

## Sensor and Configuration Dependencies

- SensorHub.task() must be running so yaw is sampled roughly every 20 ms.
- SensorHub.yawDeg() returns 0.0 for stale or invalid data. The turn actions do not explicitly validate yaw before using it.
- SensorHub inverts raw hub yaw to match the project coordinate system. Validate positive Add turns on the assembled robot before relying on them.
- Correct wheel polarity is essential. An error can make a spin drive rather than rotate, or make a pivot turn in an unexpected direction.

## Tuning Guidance

- Start around 25 to 40% speed for calibration, then increase only after turns settle reliably.
- Tighten SettleDeg only if gyro stability and drivetrain stopping behavior support it. The included test uses 0.4 degrees for a slow spin calibration run.
- Lower maximum/minimum speed or raise deceleration if the robot overshoots.
- Turn gains are hard-coded: reduce the implementation's proportional gain if the robot hunts or oscillates.
- Increase timeout for slow or large turns. A timeout is a safety boundary, not normal completion.
- Re-run the turn unit test after changing polarity, tires, center of mass, or attachments.

## Current Limitations

- Turn gains are hard-coded at kp=1.6 and kd=0.05; callers cannot tune them per action.
- Spin and pivot share the same defaults even though their traction and inertia differ.
- The result exposes only Done, not terminal reason or final yaw error.
- Side is not validated, and the stationary pivot wheel is not actively held during rotation.

