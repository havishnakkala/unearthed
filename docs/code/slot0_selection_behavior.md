# Slot-0 Selection

Slot `A` opens the robot's unit-test menu.

There are two menus:

- uppercase mission menu
- lowercase unit-test menu

## Mission Menu

| Button action | What happens |
| --- | --- |
| short LEFT | previous mission |
| short RIGHT | next mission |
| long LEFT or RIGHT | run the displayed mission |
| both buttons | ignored, to avoid accidents |

Mission letters are uppercase: `A`, `B`, `C`, and so on.

## Unit-Test Menu

| Button action | What happens |
| --- | --- |
| short LEFT | previous test |
| short RIGHT | next test |
| long LEFT or RIGHT | run the displayed test |
| both buttons | ignored, to avoid accidents |

Test letters are lowercase: `a`, `b`, `c`, and so on.

The current test list is in [Unit Test Guide](unit_tests_guide.md).

## Short Press vs Long Press

The setting is in `robot_config.py`:

```python
"LongPressMs": 600
```

That means:

```text
less than 600 ms  -> move through the menu
600 ms or longer  -> run the selected item
```

## Idle Exit

The unit-test menu does not stay open forever. If nobody presses a button for
the configured time, it exits so the hub can return to normal idle behavior.

```python
"UnitTestMenuIdleExitMs": 2 * 60 * 1000
```

That means 2 minutes.
