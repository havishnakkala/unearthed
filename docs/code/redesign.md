# Redesign Notes

The current design summary now lives in [Robot Code Architecture](architecture_design.md).

Short version:

- `DriveBot` controls wheel actions.
- `ArmBot` controls arm actions.
- `SensorHub` keeps sensor readings fresh.
- `robot_config.py` stores ports, tuning values, and software identity.
- `missions.py` and `unit_tests.py` show how students use the robot APIs.

Keep this file only for future redesign ideas that are not ready for the main
architecture page yet.
