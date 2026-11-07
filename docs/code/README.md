# BioGlow Robot Code Docs

These notes explain the robot software in friendly language for middle school students.

The big idea is simple:

```text
Mission code asks for an action.
DriveBot, ArmBot, and SensorHub do the hard robot work.
```

## Start Here

### Opening the project in another folder or on another Windows computer

Copy the complete project, including `platform/preprocess.ps1` and `.vscode`.
Open that project folder in VS Code. Edit `.vscode/settings.json` and set the
custom preprocessor path to the full path of `platform/preprocess.ps1` in your copy:

```json
"legoSpikePrimeMindstorms.customPrepocessorPath": "powershell.exe -NoProfile -ExecutionPolicy Bypass -File \"D:/YourProject/platform/preprocess.ps1\""
```

Replace `D:/YourProject` with your actual project folder, save the settings, and
retry the upload. Update this path whenever you move or copy the project.
The installed LEGO extension passes the command
directly to a process and does not expand `${workspaceFolder}`. A path from
another computer or an old folder causes the `-File parameter does not exist`
error before any robot code runs.

To keep `.vscode/settings.json` in the repository while hiding your local path
edits from Git, run this from the project folder:

```powershell
git update-index --skip-worktree .vscode/settings.json
```

This setting applies only to your local checkout; repeat it on each computer
or new clone. The `.gitignore` entry does not hide changes to an already tracked
file. Before intentionally committing settings changes or updating this file
from the repository, show its changes again with:

```powershell
git update-index --no-skip-worktree .vscode/settings.json
```

| If you want to learn about... | Read this |
| --- | --- |
| A one-page robot coding handout | [Mission Quick Guide](mission_quick_handout.md) |
| Running the test menu | [Unit Test Guide](unit_tests_guide.md) |
| Writing mission code | [Mission Coding Guide](mission_coding_guide.md) |
| Controlling and tuning attachment arms | [Arm Commands](arm_commands.md) |
| Driving straight with the gyro | [DriveGyroDistance](drive_gyro_distance.md) |
| Driving a circular arc | [DriveArc](drive_arc.md) |
| Spin and pivot turns | [Turn Behavior](turns.md) |
| Squaring on a line with two color sensors | [Dual-Sensor Line Square](line_square_up_dual.md) |
| Distance-sensor obstacle stopping | [Distance-Sensor Smooth Stop](distance_sensor.md) |
| Sensors | [SensorHub](SensorHub.md) |
| Mission and unit-test button menus | [Slot-0 Selection](slot0_selection.md) |
| How the whole robot code fits together | [Architecture](architecture_design.md) |

## The Main Coding Pattern

Most robot moves use this pattern:

```python
d1 = rig.drive.post(Action="DriveGyroDistance", DistanceMm=500)
await rig.drive.wait(d1)
await runloop.sleep_ms(300)
```

Read it like this:

1. `post(...)` asks the robot to start an action.
2. `wait(...)` waits until that action is finished.
3. `sleep_ms(300)` gives the robot a short quiet moment before the next action.

## Good Team Rule

Change one thing at a time. If we change speed, test speed before changing
accuracy. If we change a sensor setting, test that before changing the mission.

That makes the robot less mysterious and easier to fix.

## Safety and Ownership

Copyright (c) All rights reserved. This code is for learning, testing, and FLL robot practice. It is not a promise
that the robot will behave exactly the same way every time. CREDITS:  Sivaram Nakkala (Platform), Students & Teams (Missions)

Always test safely. Keep hands, hair, strings, and loose parts away from moving
wheels and arms.

LEGO, SPIKE Prime, and FIRST LEGO League names belong to their owners. This
 code is not an official LEGO or FIRST document.
