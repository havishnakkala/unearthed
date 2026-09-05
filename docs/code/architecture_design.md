# Unearthed Design and Architecture

## Purpose

This codebase controls a LEGO SPIKE Prime robot for the `Unearthed` FLL project. The software is structured around a small set of long-running background tasks that continuously manage:

- hub input and operator events
- mission dispatch
- wheel motion control
- arm motion control
- sensor sampling
- buffered logging

The design favors simple, kid-friendly mission code on top of reusable robot control modules.

## High-Level Architecture

The runtime is built as a cooperative asynchronous system using `runloop.run(...)` in [main.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/main.py).

```text
+-------------------+
| main.py           |
| boot + wiring     |
+---------+---------+
          |
          v
+-------------------+
| RobotRig          |
| builds robot      |
+----+--------+-----+
     |        |
     v        v
+--------+  +--------+      +----------------+
|DriveBot|  |ArmBot  |<-----| Mission code   |
+--------+  +--------+      | posts actions  |
     ^           ^          +----------------+
     |           |
     +-----+-----+
           |
           v
      +---------+
      |SensorHub|
      +---------+

Parallel background tasks:
- hub_events_task()
- mission_task()
- rig.drive.task()
- rig.arms.task()
- rig.sensors.task()
- log.task()
```

## Main Runtime Flow

### 1. Boot and initialization

[main.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/main.py) performs startup in this order:

1. Creates the global logger.
2. Builds the robot from `RobotConfig` through `RobotRig.FromConfig(...)`.
3. Imports the hub event manager.
4. Starts all subsystem tasks with `runloop.run(...)`.

Each major subsystem is wrapped with `safe_task(...)`, which catches unhandled exceptions, logs them, pauses briefly, and restarts the failed task. This is an important resilience feature because SPIKE `runloop.run(...)` would otherwise cancel sibling tasks when one task crashes.

### 2. Hub interaction

[hub_mgr.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/hub_mgr.py) polls the SPIKE hub every 20 ms for:

- tilt changes
- gesture changes
- left button release
- right button release
- periodic timer events

User-visible behavior:

- left button cycles the displayed mission letter
- right button queues the currently selected mission
- timer events provide a heartbeat and optional diagnostics
- tap/tilt events are logged and can be extended into behaviors

### 3. Mission scheduling

[missions_mgr.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/missions_mgr.py) acts as a simple mission registry and dispatcher.

Its responsibilities are:

- register mission coroutines through `@register`
- maintain mission ordering
- resolve the active mission letter from `default_mission` and `mission_index`
- queue missions in `pending_messages`
- execute queued mission coroutines in `mission_task()`
- measure and display mission duration

Mission definitions live in [missions.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/missions.py). The current active missions are lightweight placeholders plus a `UnitTests()` mission, while older mission scripts remain commented out as references.

### 4. Robot hardware abstraction

[robot_rig.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/robot_rig.py) is the assembly layer. It converts raw configuration into working subsystem objects.

It performs:

- port-letter to hub-port conversion
- wheel motor pairing
- `SensorHub` construction
- `DriveBot` construction
- `ArmBot` construction

This keeps hardware wiring and mechanical setup in one place, while mission code can work with higher-level robot behaviors.

## Core Components

### SensorHub

[sensors.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/sensors.py) provides cached sensor access behind a background sampler.

Design characteristics:

- samples gyro, accelerometer, color sensors, and optional distance sensor
- stores values in `SensorSample` containers with timestamps and validity flags
- distinguishes between `attached` and `valid/fresh`
- exposes wheel encoders directly from the motors
- returns safe fallback values when data is stale

Why this matters:

- control loops can read stable cached values without each caller touching hardware directly
- stale sensor data is explicitly handled
- hardware-specific details stay localized

### DriveBot

[drive_bot.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/drive_bot.py) is the main wheel-motion subsystem. It is implemented as a queue-driven finite state machine.

Public contract:

- `post(Action=..., **Args)` queues an action and returns an action id
- `wait(actionId)` waits for one action to finish
- `wait_all()` waits for all queued actions
- `task()` advances the state machine every 20 ms

Implemented actions:

- `CalibrateMode`
- `DriveGyroDistance`
- `TurnSpin`
- `TurnPivot`
- `WallSquareUp`
- `LineSquareUpDual`
- `JoinLineSingle`
- `FollowLineForDistance`
- `FollowLineUntilColorChange`

Internal design:

- one active action at a time
- actions transition through `Queued -> Running -> Done`
- setup methods prepare controller state
- tick methods perform incremental closed-loop control
- motion is non-blocking because the FSM is advanced by the background task

Control strategies used:

- yaw correction via PID for straight driving and turning
- trapezoidal speed profiling for acceleration and deceleration
- encoder-based progress tracking
- stall detection for drive and turn actions
- timeout-based safety cutoffs

### ArmBot

[arms_bot.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/arms_bot.py) mirrors the DriveBot pattern for arm motors.

Supported actions:

- `ArmsCalibrateZero`
- `ArmsMoveTo`
- `ArmsMoveBy`
- `ArmsStop`

Design characteristics:

- queue-driven FSM
- simple proportional-style position control
- timeout and stall protection
- mission-friendly arm units expressed in arm degrees
- gear-ratio conversion between mission intent and motor motion

The arm subsystem is simpler than the drive subsystem and is aimed at easy use from mission scripts.

### Logger

[logger.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/logger.py) is a singleton asynchronous logger designed for SPIKE Prime constraints.

Key features:

- leveled logging
- ring-buffered output
- periodic flushing in a background task
- optional color formatting
- overflow handling with lower-priority eviction
- direct exception logging that bypasses the buffer

This reduces the chance that printing blocks time-sensitive control code.

## Support Modules

### Configuration

[robot_config.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/robot_config.py) centralizes:

- motor and sensor port mapping
- wheel geometry
- motor types
- gear ratios
- line-detection thresholds
- debug settings
- sensor sample interval

This file is the main season-to-season adaptation point.

### Math and control helpers

[math_utils.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/math_utils.py) contains utility functions such as:

- `clamp`
- `nowMs`
- `elapsedMs`
- `wrapDeg`
- `mmToMotorDeg`

[pid.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/pid.py) provides a lightweight PID controller.

[motion_profile.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/motion_profile.py) provides a trapezoidal speed profile used by motion actions.

### Test mission suite

[unit_tests.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/unit_tests.py) is a practical validation harness implemented as robot missions. It exercises:

- calibration
- arm movement
- straight driving
- turning
- wall alignment
- line operations
- parallel drive and arm execution

This is effectively the current integration-test layer for the robot.

## Data and Control Flow

The architecture follows a command-and-sample model:

1. `hub_events_task()` decides when to select or launch a mission.
2. `mission_task()` dispatches the chosen mission coroutine.
3. Mission code posts actions into `DriveBot` and `ArmBot`.
4. `SensorHub.task()` continuously refreshes sensor data.
5. `DriveBot.task()` and `ArmBot.task()` use cached sensor and encoder state to advance their FSMs.
6. `Logger.task()` flushes buffered diagnostics in the background.

This separation keeps mission code focused on sequencing while the subsystems manage low-level control loops.

## Design Principles Present In The Code

### 1. Kid-friendly mission programming

Mission authors can say things like:

- drive `500 mm`
- turn `Add:90`
- move arm to `90 degrees`

instead of working with raw motor commands directly.

### 2. Cooperative concurrency instead of threads

The system relies on several small async loops rather than true preemptive threads. This fits the SPIKE runtime model and keeps subsystem logic understandable.

### 3. Queued actions over direct blocking control

Motion subsystems expose an action queue and completion waits. This gives a clean boundary between sequencing code and controller implementation.

### 4. Safety through timeouts and stall detection

Most motion actions have:

- timeouts
- stop modes
- stall detection
- bounded speeds

This is important for physical robots where attachments, walls, and field elements can jam motion.

### 5. Caching sensor reads

The code prefers one sampler feeding many readers, which is a strong fit for repeated control-loop access.

## Architectural Strengths

- Clear separation between mission logic and hardware control.
- Reusable `DriveBot` and `ArmBot` interfaces.
- Good resilience from `safe_task(...)` restart behavior.
- Centralized robot configuration.
- Practical testing support through `unit_tests.py`.
- Sensor freshness handling is explicit.
- Logging is thoughtfully adapted to a resource-constrained runtime.

## Current Limitations and Technical Debt

The code is already usable, but a few design limitations are visible:

### Global shared state

Several modules rely on globals such as `rig`, `log`, `default_mission`, and `missions_separator`. This makes coupling tighter than necessary and can make reuse or testing harder.

### Heavy wildcard imports

Modules frequently use `from ... import *`, which obscures where names come from and makes dependencies less explicit.

### Mixed maturity of mission layer

`missions.py` contains both active missions and large commented historical mission blocks. That is useful for preservation, but it makes the current mission surface harder to read.

### Partial multi-arm abstraction

`ArmBot` stores separate per-arm properties, but currently uses a single shared gear ratio and speed model for control in several places. The code itself marks this as a TODO.

### Informal dependency wiring

Some modules depend on globals being imported in a particular order rather than receiving explicit constructor dependencies.

### Lightweight testing only

`unit_tests.py` is valuable, but it is mostly integration-style runtime validation on the robot. There is not yet a strong host-side unit-test structure for control logic.

## Suggested Future Evolution

If the team continues growing this codebase, these would be strong next improvements:

1. Replace wildcard imports with explicit imports.
2. Pass shared dependencies like `log` and `rig` explicitly where practical.
3. Move archived/commented missions into dedicated archive files.
4. Split action argument schemas into named helper builders or small dataclasses if the runtime allows it.
5. Add a clearer mission authoring guide tied directly to the current APIs.
6. Add host-runnable tests for math, PID, motion profile, and mission registry logic.

## Recommended Mental Model For New Contributors

When reading or extending the system, think in four layers:

1. `main.py` starts the robot.
2. `RobotRig` builds the robot subsystems from configuration.
3. `SensorHub`, `DriveBot`, and `ArmBot` implement reusable robot capabilities.
4. `missions.py` and `unit_tests.py` sequence those capabilities into real runs.

If you want to change robot behavior:

- edit `missions.py` for mission sequencing
- edit `robot_config.py` for wiring and tuning constants
- edit `drive_bot.py` or `arms_bot.py` for control behavior
- edit `sensors.py` for hardware sensing behavior

## File Map

- [main.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/main.py): bootstraps the robot and starts all background tasks
- [robot_rig.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/robot_rig.py): constructs the hardware abstraction layer from config
- [robot_config.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/robot_config.py): season-specific robot configuration
- [hub_mgr.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/hub_mgr.py): operator input and hub event loop
- [missions_mgr.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/missions_mgr.py): mission registry, selection, queueing, dispatch
- [missions.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/missions.py): mission definitions
- [sensors.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/sensors.py): sensor acquisition and caching
- [drive_bot.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/drive_bot.py): wheel-motion FSM and control logic
- [arms_bot.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/arms_bot.py): arm-motion FSM and control logic
- [logger.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/logger.py): buffered async logging
- [math_utils.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/math_utils.py): math/time utilities
- [pid.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/pid.py): PID controller
- [motion_profile.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/motion_profile.py): trapezoidal speed profile
- [unit_tests.py](/D:/3_personal/nhavish/FLL_project/BioGlow/unearthed/unit_tests.py): robot integration test missions

## Summary

The codebase uses a good small-robot architecture: asynchronous background tasks, high-level mission sequencing, subsystem-level finite state machines, cached sensing, and safety-oriented motion control. The design is approachable for students while still introducing strong software ideas like abstraction layers, queues, control loops, and fault isolation.
