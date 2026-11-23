# Write Your Robot Mission

## Where Do I Add My Mission?

1. Open `bioglow_missions.py`.
2. Find the **MISSIONS** section.
3. Add your mission with the other mission functions.
4. Give it a name that is not already being used, such as `mission_group_D`.

Every mission starts like this:

```python
@register
async def mission_group_D():
    # Your robot steps go here.
```

Keep every step indented under the mission name. Do not add mission code to
`drive_bot.py` or `arms_bot.py`.

**Important:** Each robot action has two lines. The first line tells the robot
what to do. The `await` line waits for that action to finish.

## Example 1: Drive and Turn

```python
@register
async def mission_group_D():
    # Drive forward 30 cm. 300 mm = 30 cm.
    move = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=300,
        MaxSpeedPercent=50,
        StopMode="Brake"
    )
    await rig.drive.wait(move)

    # Turn right 90 degrees.
    turn = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:90",
        MaxSpeedPercent=25,
        SettleDeg=1
    )
    await rig.drive.wait(turn)

    # Drive backward 20 cm. A minus number means backward.
    move = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-200,
        MaxSpeedPercent=40,
        StopMode="Brake"
    )
    await rig.drive.wait(move)
```

Change `DistanceMm` to change the distance. Change `Add:90` to `Add:-90` to
turn left instead of right.

## Example 2: Move an Arm

```python
@register
async def mission_group_E():
    # Move the primary arm 90 degrees. Keep the secondary arm still.
    arm = rig.arms.post(
        Action="ArmsSpinBy",
        PrimaryByDeg=90,
        SecondaryByDeg=0,
        MaxSpeedPercent=40,
        StopMode="Hold"
    )
    await rig.arms.wait(arm)
```

Use `0` for an arm that should stay still. Use a minus number to move an arm
the other way.

Arm speed defaults are `MaxSpeedPercent=50`, `MinSpeedPercent=0`,
`AccelDegPerSec2=800`, and `DecelDegPerSec2=800`. For a fast, narrow cruise
range, add `MinSpeedPercent=60, MaxSpeedPercent=80`. The arm automatically
slows below the minimum near its target. Use equal minimum and maximum values
for a fixed cruise speed.

## Example 3: Put Steps Together

```python
@register
async def mission_group_F():
    # Drive to the mission model.
    move = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=500,
        MaxSpeedPercent=50,
        StopMode="Brake"
    )
    await rig.drive.wait(move)

    # Turn left toward the model.
    turn = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:-45",
        MaxSpeedPercent=25,
        SettleDeg=1
    )
    await rig.drive.wait(turn)

    # Back away from the model.
    move = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-300,
        MaxSpeedPercent=50,
        StopMode="Brake"
    )
    await rig.drive.wait(move)
```

## Example 4: Drive and Move an Arm Together

To run two actions at the same time, start both actions **before** the `await`
lines. The robot will drive while its arm moves.

```python
@register
async def mission_group_G():
    # Start driving, but do not wait yet.
    move = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=500,
        MaxSpeedPercent=40,
        StopMode="Brake"
    )

    # Start moving the primary arm while the robot is driving.
    arm = rig.arms.post(
        Action="ArmsSpinBy",
        PrimaryByDeg=90,
        SecondaryByDeg=0,
        MaxSpeedPercent=40,
        StopMode="Hold"
    )

    # Wait until both actions are finished.
    await rig.drive.wait(move)
    await rig.arms.wait(arm)
```

Start only one drive action and one arm action together. Test at a slow speed
first and make sure the moving arm cannot hit the mat, robot, or mission model.

Start by copying one example into `bioglow_missions.py`. Change one number at a time,
run the mission, and watch what the robot does. Keep hands, hair, and wires
away from moving wheels and arms.
