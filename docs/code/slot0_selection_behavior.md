# Slot-0 Mission and Unit-Test Selection

Slot 0 uses two nested, case-distinguished menus.

## Mission Menu

- Missions display as uppercase letters: `A`, `B`, `C`, and so on.
- A short LEFT press selects the previous mission.
- A short RIGHT press selects the next mission.
- A long press of either LEFT or RIGHT runs the displayed mission.
- Navigation wraps at both ends.
- A two-button press is ignored to prevent accidental execution.

Mission `A` opens the unit-test menu. While a mission is queued or active, the
outer mission selector ignores button releases so unit-test navigation cannot
change the selected mission.

## Unit-Test Menu

- Tests display as lowercase letters in `TEST_ITEMS` order: `a`, `b`, `c`, and
  so on.
- A short LEFT press selects the previous test.
- A short RIGHT press selects the next test.
- A long press of either LEFT or RIGHT runs the displayed test.
- Navigation wraps at both ends.
- A two-button press is ignored.
- If nobody presses a button for `RobotConfig["UnitTestMenuIdleExitMs"]`, the
  unit-test menu exits so Mission A can finish and the normal hub inactivity
  power-off can work.

The current unit-test priority order is:

```python
("a. DriveStraightGyro", UnitTest_DriveStraightGyro)
("b. TurnSpin", UnitTest_TurnSpin)
("c. TurnPivot", UnitTest_TurnPivot)
("d. WallSquareUp", UnitTest_WallSquareUp)
("g. StopOnWhiteMarker", UnitTest_StopOnWhiteMarker)
("j. ArmsBasicMoves", UnitTest_ArmsBasicMoves)
("h. ParallelDriveAndArms", UnitTest_ParallelDriveAndArms)
("e. LineSquareUpDual", UnitTest_LineSquareUpDual)
("f. JoinAndFollowLine", UnitTest_JoinAndFollowLine)
("i. CalibrateAll", UnitTest_CalibrateAll)
```

The light matrix shows the current menu position letter, while the logger prints
the full registry label.

## Press Classification

Both menus use `RobotConfig["LongPressMs"]`, currently set to `600` ms:

```text
held for less than 600 ms  -> navigate
held for at least 600 ms   -> run displayed item
```

An action is committed only once per press. A long press does not also perform
its short-press navigation action.

## Idle Exit and Power

The hub will not enter low-power mode while the unit-test menu is running
forever. To avoid that, `UnitTests()` returns after the configured idle time:

```python
"UnitTestMenuIdleExitMs": 2 * 60 * 1000
```

Set this to `0` only when you intentionally want the unit-test menu to stay open
until the hub program is manually stopped.
