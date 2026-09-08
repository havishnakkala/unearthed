# SensorHub

`SensorHub` is the robot's sensor helper.

Instead of every part of the code talking directly to hardware, `SensorHub`
keeps the latest sensor readings ready to use.

## Why It Exists

Robots need fresh sensor data. But sensor reads can be slow or sometimes fail.

`SensorHub` solves this by:

- reading sensors in the background
- saving the latest values
- marking values as valid or not valid
- letting drive, arms, and missions read the same trusted place

## Sensors It Handles

| Sensor | Used for |
| --- | --- |
| Gyro yaw | Driving straight and turning accurately. |
| Wheel encoders | Measuring drive distance. |
| Left and right color sensors | Lines and markers. |
| Front distance sensor | Obstacle-stop. |
| Accelerometer | Future bump or movement checks. |

## Common Reads

| Code | Meaning |
| --- | --- |
| `rig.sensors.yawDeg()` | Current yaw angle. |
| `rig.sensors.yawValid()` | Is the yaw reading fresh? |
| `rig.sensors.leftLight()` | Left color sensor reflection. |
| `rig.sensors.rightLight()` | Right color sensor reflection. |
| `rig.sensors.frontDistanceMm()` | Front distance in millimeters. |
| `rig.sensors.frontDistanceValid()` | Is the distance reading fresh? |
| `rig.sensors.leftWheelDeg()` | Left wheel encoder degrees. |
| `rig.sensors.rightWheelDeg()` | Right wheel encoder degrees. |
| `rig.sensors.resetWheelEncoders()` | Reset wheel distance to zero. |

## Valid vs Attached

Attached means the sensor is configured on the robot.

Valid means the sensor has a fresh reading right now.

Example:

```python
if rig.sensors.frontDistanceValid():
    distance = rig.sensors.frontDistanceMm()
```

That check keeps the robot from trusting missing or old sensor data.

## Configuration

Sensor ports are set in `robot_config.py`. The sample interval is also there:

```python
"SensorSampleIntervalMs": 20
```

That means the robot tries to refresh sensor values about every 20 ms.

## Remember

Mission code should usually ask `DriveBot` and `ArmBot` to do actions. Read
sensors directly only when the mission truly needs a decision, like “is an
object close enough?”
