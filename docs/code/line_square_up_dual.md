# Dual-Sensor Line Square

`LineSquareUpDual` squares the robot to a black or white boundary using both
color sensors. The left sensor is on port D and the right sensor is on port E.

## Mission Use

```python
action_id = rig.drive.post(
    Action="LineSquareUpDual",
    LineColor="Black",
    StopMode="Brake"
)
await rig.drive.wait(action_id)
```

For a black boundary, start with both sensors on white. For a white boundary,
start with both sensors on black. A sensor must observe the source color before
it can detect the destination boundary. This prevents an action from finishing
immediately when the robot starts on the line.

## Control Phases

1. **Search:** Both wheels approach at `6%`. Search has a 3000 ms timeout.
2. **Boundary detection:** The first sensor crossing its calibrated target
   starts alignment. Both wheels brake immediately.
3. **Initial settle:** The robot remains stopped for 100 ms so approach inertia
   and sensor sampling can settle.
4. **Correction:** Each wheel independently moves forward or backward using an
   adaptive pulse. Large errors use longer pulses; small errors use shorter
   pulses.
5. **Measurement settle:** The robot brakes for 60 ms after each pulse, giving
   three sensor samples at the configured 20 ms sampling interval.
6. **Completion:** Both sensors must remain within their target tolerance for
   four consecutive control samples.

For a black boundary:

```text
reflection above target -> move that wheel forward
reflection below target -> move that wheel backward
```

The directions reverse when aligning to a white boundary.

## Calibrated Values

| Setting | Left, D | Right, E |
| --- | ---: | ---: |
| Black reflection | 7.0 | 7.0 |
| White reflection | 92.0 | 96.3 |
| Boundary target | 40.0 | 43.0 |

Generic `BlackThreshold=25` and `WhiteThreshold=70` are retained for source
color arming and other color actions. Line-square completion uses the separate
per-sensor boundary targets.

Measured geometry:

| Setting | Value |
| --- | ---: |
| Wheel diameter | 56 mm |
| Wheel-center spacing | 96 mm |
| Color-sensor center spacing | 96 mm |
| Drive axle to optical centers | 64 mm |
| Sensor fore/aft mismatch | 0 mm |

## Configuration

The defaults are grouped under `RobotConfig["LineSquare"]`:

```python
"LineSquare": {
    "ApproachSpeedPercent": 6,
    "DebounceSamples": 1,
    "LockAccelDegPerSec2": 2200,
    "SearchTimeoutMs": 3000,
    "AlignTimeoutMs": 3000,
    "CorrectionKp": 2.0,
    "CorrectionMinPercent": 6.0,
    "CorrectionMaxPercent": 7.0,
    "CorrectionPulseMs": 70,
    "CorrectionPulseMinMs": 25,
    "CorrectionFullPulseError": 20.0,
    "InitialSettleMs": 100,
    "MeasurementSettleMs": 60,
    "ReflectionTolerance": 3.0,
    "StableSamples": 4
}
```

`AlignTimeoutMs` is a hard deadline measured from the first boundary detection,
not from action start. The complete alignment phase must finish within 3000 ms.
The search phase has its own 3000 ms deadline.

## Action Overrides

A mission can override tuning for one action without changing `RobotConfig`:

- `LeftEdgeThreshold`, `RightEdgeThreshold`: per-sensor boundary targets.
- `EdgeThreshold`: shared target retained for backward compatibility.
- `ApproachSpeedPercent`, `DebounceSamples`, `LockAccelDegPerSec2`.
- `TimeoutMs`: search timeout.
- `AlignTimeoutMs`: alignment timeout after first detection.
- `CorrectionKp`, `CorrectionMinPercent`, `CorrectionMaxPercent`.
- `CorrectionPulseMs`, `CorrectionPulseMinMs`, `CorrectionFullPulseError`.
- `InitialSettleMs`, `MeasurementSettleMs`.
- `ReflectionTolerance`, `StableSamples`.
- `DiagnosticEveryMs`, `StopMode`.

Prefer changing the shared configuration only after repeated physical tests.
Use action overrides for a mission with a genuinely different mat or approach.

## Logs and Status

Useful log markers:

- `LineSquare SEARCH`: approaching and waiting for a boundary.
- `LineSquare ALIGN_BEGIN`: first calibrated boundary detection.
- `LineSquare ALIGN`: current reflections, errors, commands, and pulse lengths.
- `LineSquare DONE`: both sensors remained within tolerance.
- `LineSquare TIMEOUT`: search or alignment exceeded its deadline.

Terminal statuses are `Done`, `Timeout`, or `SensorInvalid`.

The final physical validation completed 2.406 seconds after `ALIGN_BEGIN` and
finished at left reflection `41` and right reflection `43`, against targets
`40` and `43`.
