# =========================
# File: sensors.py
# =========================
import hub
import motor
import color_sensor

def portFromLetter(letter):
    """
    Convert a port letter (A..F) to hub.port.A..hub.port.F
    """
    if letter == "A": return hub.port.A
    if letter == "B": return hub.port.B
    if letter == "C": return hub.port.C
    if letter == "D": return hub.port.D
    if letter == "E": return hub.port.E
    if letter == "F": return hub.port.F
    return hub.port.A

class RobotSensors:
    """
    Reads:
      - gyro yaw angle
      - reflection from left and right color sensors
      - wheel motor encoder degrees
    """
    def __init__(self, leftWheelPort, rightWheelPort, leftColorPort, rightColorPort):
        self.leftWheelPort = leftWheelPort
        self.rightWheelPort = rightWheelPort
        self.leftColorPort = leftColorPort
        self.rightColorPort = rightColorPort

    def yawDeg(self):
        return hub.motion_sensor.tilt_angles()[0] * -1  # invert to match standard coordinate system

    def leftLight(self):
        return color_sensor.reflection(self.leftColorPort)

    def rightLight(self):
        return color_sensor.reflection(self.rightColorPort)

    def resetWheelEncoders(self):
        motor.reset_relative_position(self.leftWheelPort, 0)
        motor.reset_relative_position(self.rightWheelPort, 0)

    def leftWheelDeg(self):
        return motor.relative_position(self.leftWheelPort)

    def rightWheelDeg(self):
        return motor.relative_position(self.rightWheelPort)