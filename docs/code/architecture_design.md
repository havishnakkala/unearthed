# Robot Code Architecture

This page explains how the robot code is organized.

Think of the robot like a small team:

```text
main.py starts the robot
RobotRig builds the robot parts
bioglow_missions.py asks for actions
DriveBot moves the wheels
ArmBot moves the arms
SensorHub reads sensors
logger.py prints useful messages
```

## Big Picture

```text
bioglow_missions.py
   |
   v
post an action
   |
   v
DriveBot or ArmBot
   |
   v
motors move while SensorHub supplies fresh readings
```

Mission code should be easy to read. The harder robot-control logic stays in
the helper classes.

## Main Files

| File | Job |
| --- | --- |
| `main.py` | SPIKE Prime autostart entry point; sets `default_mission` and loads the run loop. |
| `runloop_app.py` | Performs startup, builds the robot rig, and starts the background tasks. |
| `robot_config.py` | Stores ports, geometry, sensor calibration, motion tuning, and software version. |
| `robot_rig.py` | Builds `DriveBot`, `ArmBot`, and `SensorHub` from config. |
| `bioglow_missions.py` | Holds the real robot missions and is the SPIKE upload entrypoint. |
| `platform/unit_tests.py` | Holds small test missions. |
| `drive_bot.py` | Runs wheel actions like drive, turn, square-up, and line follow. |
| `arms_bot.py` | Runs arm actions. |
| `sensors.py` | Keeps sensor values fresh. |
| `hub_mgr.py` | Reads hub buttons and starts missions. |
| `missions_mgr.py` | Registers and runs missions. |
| `logger.py` | Prints logs without slowing the robot too much. |

## Background Tasks

The robot runs several small loops at the same time:

- hub button loop
- mission loop
- drive loop
- arm loop
- sensor loop
- log loop

These are cooperative async tasks. That means each task gets a turn, then gives
control back so another task can run.

`main.py` is the SPIKE Prime slot-0 autostart file. Keep `runloop_app.py`
alongside it in the SPIKE project; it contains the startup code and uses the
hub's built-in `runloop` module for cooperative scheduling.

## Action Queues

`DriveBot` and `ArmBot` use action queues.

```text
Queued -> Running -> Done
```

Some actions can also finish with a safety status like `Timeout` or `Stalled`.

The mission asks for an action:

```python
d1 = rig.drive.post(Action="DriveGyroDistance", DistanceMm=500)
```

Then the mission waits:

```python
await rig.drive.wait(d1)
```

## Why This Design Helps

- Mission code stays short.
- Robot behavior is easier to test.
- Sensors are read in one place.
- Motors are controlled in one place.
- Timeouts and stall checks help protect the robot.
- Students can learn one action at a time.

## Where to Make Changes

| Goal | Edit |
| --- | --- |
| Change a mission path | `bioglow_missions.py` |
| Change test order or test examples | `platform/unit_tests.py` |
| Change the default mission | `main.py` |
| Change ports, calibration, geometry, or shared tuning | `robot_config.py` |
| Change driving or turning behavior | `drive_bot.py` |
| Change arm behavior | `arms_bot.py` |
| Change sensor behavior | `sensors.py` |

## Current Cleanup Ideas

These are good future improvements, but not required for running the robot:

- Keep mission examples short and current.
- Move old mission experiments into an archive.
- Replace wildcard imports over time.
- Add simple computer-side tests for math and motion-profile helpers.
