# SensorHub

`SensorHub` (in [sensors.py](sensors.py)) is the robot's single source of sensor
truth. It periodically samples every onboard/attached sensor in the background and
caches the latest reading, so `DriveBot`, `ArmBot`, and mission code never talk to
hardware directly - they always read the **latest cached sample** plus a
**validity flag**.

## Requirements

1. **Sensors covered**: accelerometer (raw x/y/z), gyro yaw, left light
   (color reflection), right light (color reflection), front distance.
2. **Periodic sampling**: all sensors are sampled together on a background
   `task()` loop, at a compile-time configurable interval
   (`SensorHub.DEFAULT_SAMPLE_INTERVAL_MS = 20`, override via
   `SampleIntervalMs=` at construction or `RobotConfig["SensorSampleIntervalMs"]`).
   The interval is fixed for the run once `RobotRig.FromConfig()` builds the hub -
   it is not meant to change mid-match.
3. **Optional attachment**: light sensors and the front distance sensor may or
   may not be physically present, decided at mission start via `RobotConfig`
   (`None` = not attached, a port letter = attached). The accelerometer and gyro
   are built into the hub and are always attached.
4. **Validity**: every reading carries a `valid` flag, true only when the last
   sample succeeded and is not older than `StaleMs` (default 100 ms). Attachment
   and validity are independent:
   - `xAttached` -> configured with a port at mission start.
   - `xValid()` -> attached AND the last read succeeded AND it isn't stale.
5. **Initialization at mission start**: `RobotRig.FromConfig(RobotConfig)` builds
   `SensorHub` once, at slot start, from port letters in `RobotConfig` - the same
   place `DriveBot`/`ArmBot` get their ports from.
6. **No blocking hardware calls from algorithms**: `DriveBot`/`ArmBot` ticks read
   `sensors.yawDeg()`, `sensors.leftLight()`, etc. - plain cached-value reads,
   never a hardware round-trip - so control loop timing is unaffected by sensor
   I/O latency or a missing/faulted sensor.

## API

| Method | Returns | Notes |
|---|---|---|
| `yawDeg()` | float degrees | 0.0 if stale/invalid |
| `yawValid()` | bool | |
| `accelMilliG()` | `(x, y, z)` tuple, milli-G | raw/unfiltered by default (`AccelRawUnfiltered=True`); `(0,0,0)` if stale/invalid |
| `accelXMilliG()` / `accelYMilliG()` / `accelZMilliG()` | int | convenience accessors |
| `accelValid()` | bool | |
| `leftLight()` / `rightLight()` | int (0-100) or `None` | `None` if not attached or stale/invalid |
| `leftLightValid()` / `rightLightValid()` | bool | false if not attached |
| `frontDistanceMm(fallback=9999)` | int mm | `fallback` if not attached or stale/invalid |
| `frontDistanceValid()` | bool | false if not attached |
| `leftWheelDeg()` / `rightWheelDeg()` / `resetWheelEncoders()` | int / None | read straight from hardware (cheap, always attached, no caching benefit) |
| `leftLightAttached` / `rightLightAttached` / `frontDistanceAttached` / `gyroAttached` / `accelAttached` | bool | set once at construction from `RobotConfig` |

## Use cases

- **Line following / squaring (`DriveBot`)**: reads `leftLight()`/`rightLight()`
  every tick to detect a black line crossing, with no per-call hardware latency.
- **Gyro-corrected driving (`DriveBot`)**: reads `yawDeg()` every tick for PID
  steering correction.
- **Obstacle-aware missions (future)**: mission code can check
  `rig.sensors.frontDistanceAttached` to decide whether an obstacle-avoidance
  branch applies to this season's build, and `frontDistanceValid()` /
  `frontDistanceMm()` to react to a real-time reading (e.g. stop/slow before a
  wall or opposing robot).
- **Impact / collision detection (future)**: `accelMilliG()` gives raw 3-axis
  data so an algorithm can watch for a spike on any axis (e.g. hitting a mission
  model unexpectedly, or the robot being bumped) without needing its own polling
  loop - it just reads the latest sample already being collected.
- **Fall-back / defensive missions**: since every reading has a `*Valid()`
  companion, a mission can be written once and safely run on a robot build
  where a given sensor isn't installed (checks `*Attached` at start, treats
  `*Valid()` as false, and skips or substitutes logic accordingly) instead of
  crashing on `None`/missing hardware.

## Wiring

- `RobotConfig`: `FrontDistanceSensorPort` (port letter or `None`),
  `SensorSampleIntervalMs` (defaults to `SensorHub.DEFAULT_SAMPLE_INTERVAL_MS`).
- `RobotRig.FromConfig()`: builds `SensorHub` from those keys and passes it to
  both `DriveBot` and `ArmBot` as `Sensors=`.
- `main.py`: `rig.sensors.task()` is registered in `runloop.run(...)` alongside
  `rig.drive.task()`, `rig.arms.task()`, and `log.task()` - it must stay there
  for background sampling to run at all.
