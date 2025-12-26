import hub
import motor_pair

BASE_CONFIG = {
    "DRIVE_LEFT_PORT":  hub.port.A,
    "DRIVE_RIGHT_PORT": hub.port.C,
    "DRIVE_PAIR_ID":    motor_pair.PAIR_1,
    "WHEEL_DIAM_MM":    56.0,
    "ARM_MAX_DPS":      1050,
}

TEAM_BOT_BASE_CONFIG = {
    "DRIVE_LEFT_PORT":  hub.port.B,
    "DRIVE_RIGHT_PORT": hub.port.E,
    "DRIVE_PAIR_ID":    motor_pair.PAIR_1,
    "WHEEL_DIAM_MM":    56.0,
    "ARM_MAX_DPS":      1050,
}

TEAM_BOT_ATTACHMENT = {
    "FRONT_ARM_PORT":   hub.port.A,
    "FRONT_GEAR_RATIO": 2.0,
    "FRONT_ARM_INVERT": False,

    "REAR_ARM_PORT":   hub.port.E,
    "REAR_GEAR_RATIO": 4.0,
    "REAR_ARM_INVERT": False,

    "LEFT_COLOR_SENSOR_PORT":  hub.port.D,
    "RIGHT_COLOR_SENSOR_PORT": None,
    "DISTANCE_SENSOR_PORT": hub.port.F,
}

ATTACHMENT_LIGHTS = {
    "FRONT_ARM_PORT":   hub.port.B,
    "FRONT_GEAR_RATIO": 2.0,
    "FRONT_ARM_INVERT": False,

    "REAR_ARM_PORT":   hub.port.E,
    "REAR_GEAR_RATIO": 4.0,
    "REAR_ARM_INVERT": False,

    "LEFT_COLOR_SENSOR_PORT":  hub.port.D,
    "RIGHT_COLOR_SENSOR_PORT": hub.port.F,
}

ATTACHMENT_DISTACE = {
    "FRONT_ARM_PORT":   hub.port.B,
    "FRONT_GEAR_RATIO": 2.0,
    "FRONT_ARM_INVERT": False,

    "REAR_ARM_PORT":   hub.port.E,
    "REAR_GEAR_RATIO": 4.0,
    "REAR_ARM_INVERT": False,

    "LEFT_COLOR_SENSOR_PORT":  hub.port.D,
    "RIGHT_COLOR_SENSOR_PORT": None,
    "DISTANCE_SENSOR_PORT": hub.port.F,
}

ATTACHMENT_PUSHER = {
    "FRONT_ARM_PORT":   hub.port.B,
    "FRONT_GEAR_RATIO": 1.5,
    "FRONT_ARM_INVERT": True,

    "REAR_ARM_PORT":   hub.port.E,
    "REAR_GEAR_RATIO": 0.75,
    "REAR_ARM_INVERT": True,
}

def merge_configs(*configs):
    merged = {}
    for c in configs:
        merged.update(c)
    return merged