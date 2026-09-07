# Unit Test Guide

This page explains the robot unit tests in simple words.

A unit test is a small robot check. Instead of running a whole mission, we test
one skill at a time. That makes it easier to find what works and what needs
practice.

## How to Use the Test Menu

1. Start slot `A` to open the unit-test menu.
2. Tap LEFT or RIGHT to move through the tests.
3. Hold either button to run the test you picked.
4. Watch the robot and read the log.
5. Write down what happened.

The robot shows a lowercase letter on the hub screen. The log prints the full
test name.

## Test Progress

| Menu label | Test name | What it checks | Status |
| --- | --- | --- | --- |
| `a` | DriveStraightGyro | Drives straight while using the gyro to stay aimed correctly. | Tested |
| `b` | TurnSpin | Turns in place using both wheels. | Tested |
| `c` | TurnPivot | Turns around one wheel. | Tested |
| `d` | WallSquareUp | Backs or drives into a wall to make the robot straight. | Not tested yet |
| `g` | StopOnWhiteMarker | Follows until a white marker is found. | Not tested yet |
| `j` | ArmsBasicMoves | Moves the arms up, down, and back to zero. | Not tested yet |
| `h` | ParallelDriveAndArms | Drives and moves arms at the same time. | Not tested yet |
| `e` | LineSquareUpDual | Uses both color sensors to square up on a line. | Not tested yet |
| `f` | JoinAndFollowLine | Finds a line and follows it for a distance. | Not tested yet |
| `i` | CalibrateAll | Prints sensor values and sets the arm zero point. | Not tested yet |

We have tested `a`, `b`, and `c` so far. We will test the others as we go.

## What Each Tested Item Means

### `a. DriveStraightGyro`

This test checks if the robot can drive straight.

Good signs:

- The robot moves forward smoothly.
- It does not curve too much.
- It stops near the expected place.
- The log finishes normally.

If it looks bad:

- Check that the wheels are tight.
- Check that the robot starts straight.
- Check that the floor is not slippery.

### `b. TurnSpin`

This test checks if the robot can turn in place.

Good signs:

- The robot turns quickly.
- It does not wobble a lot at the end.
- It stops close to the target angle.
- The final error should usually be around `0.6°` or less.

What to watch:

- If it keeps twitching at the end, the final correction is too busy.
- If it stops too far away, the final correction may be too weak.
- If it times out, the robot got stuck trying to fix a tiny error.

### `c. TurnPivot`

This test checks if the robot can turn around one side.

Good signs:

- One side acts like the turning point.
- The robot turns smoothly.
- It stops close to the target angle.

What to watch:

- Pivot turns need more space than spin turns.
- Pivot turns may look a little different on carpet, mat, or tile.
- Use TurnPivot only when a mission needs that shape of turn.

## Simple Testing Notes

After each test, write down:

- Which test you ran.
- Did it finish?
- Did the robot look smooth?
- Was the final position good?
- Did anything bump, drag, or slip?

Example:

```text
b. TurnSpin
Finished: yes
Smooth: mostly
Final error: 0.6 degrees
Notes: small wiggle at the end, but much better
```

## Team Rule

Change only one thing at a time.

If we change speed, wait to change accuracy. If we change accuracy, wait to
change the mission path. This helps us know which change helped the robot.
