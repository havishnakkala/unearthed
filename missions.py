from hub import port, motion_sensor, light_matrix, sound, light, button
import color
import runloop
import motor_pair

from botarms import *
from botdrive import *

logger = Logger()

# ------------------------------------------------------------
# MISSIONs HELPERS
# ------------------------------------------------------------

total_missions = 4
mission_number = 0
pending_messages = []       # FIFO queue of messages
waiting_for = {}            # name -> True/False for "broadcast and wait"


def broadcast(name):
    global pending_messages
    pending_messages.append(name)


def get_mission_number():
    global mission_number
    global total_missions
    mission_number = (mission_number + 1) % total_missions
    return chr(ord('A') + (mission_number % 26))


def broadcast_mission():
    global mission_number
    mission_letter = chr(ord('A') + (mission_number % 26))
    broadcast("mission_" + str(mission_letter))

async def task_loop():
    while True:
        if pending_messages:
            msg = pending_messages.pop(0)
            await on_message(msg)
        await runloop.sleep_ms(10)

async def on_message(name):
    """
    WHEN I RECEIVE [name]
    Handle all named broadcasts in one place.
    """
    light.color(light.POWER, color.RED)
    logger.log(Logger.WARNING, on_message.__name__, name)

    if name == "mission_A":
        await mission_A()
    elif name == "mission_B":
        await mission_B()
    elif name == "mission_C":
        await mission_C()
    elif name == "mission_D":
        await mission_D()
    else:
        await runloop.sleep_ms(50)

    light.color(light.POWER, color.GREEN)
    logger.log(Logger.WARNING, on_message.__name__, "ends")

# ------------------------------------------------------------

# ------------------------------------------------------------
# MISSIONS
# ------------------------------------------------------------

async def mission_A():
    logger.log(Logger.WARNING, mission_A.__name__, "Basic Movements")
    drive = BotDrive(port.A, port.C, motor_pair.PAIR_1)

    # Gyro Straight and Turns
    await drive.drive_straight_yaw_correct( db_forward(500), kp_steer=1.2, max_speed_dps=600, min_speed_dps=150, accel_deg=800, decel_deg=800 )
    await drive.drive_straight_yaw_correct( db_reverse(500), kp_steer=1.2, max_speed_dps=600, min_speed_dps=150, accel_deg=800, decel_deg=800 )
    await drive.turn_to_yaw(db_right(90), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
    await drive.turn_to_yaw(db_left(90), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)

    # Gyro Pivot Turns
    await drive.pivot_to_yaw(db_right(90), pivot="right", kp=4.0, settle_ms=200)
    await drive.pivot_to_yaw(db_left(90), pivot="right", kp=4.0, settle_ms=200)
    await drive.pivot_to_yaw(db_right(90), pivot="left", kp=4.0, settle_ms=200)
    await drive.pivot_to_yaw(db_left(90), pivot="left", kp=4.0, settle_ms=200)

    # Gyro Arc to Yaw
    await drive.arc_to_yaw(db_forward(200), db_right(30))
    await drive.arc_to_yaw(db_forward(200), db_left(30))

    # Gyro reverse turn to yaw
    await drive.reverse_turn_to_yaw(db_forward(200), db_right(0))
    await drive.reverse_turn_to_yaw(db_forward(200), db_right(0))



async def mission_B():
    logger.log(Logger.WARNING, mission_B.__name__)
    drive = BotDrive(port.A, port.C, motor_pair.PAIR_1)
    arms = BotArms(port.B, port.E, front_gear_ratio=2.0, rear_gear_ratio=4.0, rear_invert=False)

    # Arms Movements
    await arms.front.move(da_clock(90), velocity_pct=10)
    await arms.front.move(da_counterclock(90), velocity_pct=10)
    await arms.rear.move(da_clock(180), velocity_pct=20)
    await arms.rear.move(da_counterclock(180), velocity_pct=20)


async def mission_C():
    logger.log(Logger.WARNING, mission_C.__name__, "Demo Missions: Square to Wall")
    drive = BotDrive(port.A, port.C, motor_pair.PAIR_1)

    # Square to Wall
    await drive.square_to_wall(approach_mm=db_reverse(150))
    await drive.square_to_wall(approach_mm=db_forward(150))

    # await arms.home_front_arm(direction=-1)
    # await arms.home_rear_arm(direction=1)


async def mission_D():
    logger.log(Logger.WARNING, mission_C.__name__, "Left Launch Mission 01")
    logger.log(Logger.WARNING, mission_D.__name__, "Surface Brushing and Mineshaft Explorer")
    drive = BotDrive(port.A, port.C, motor_pair.PAIR_1)
    arms = BotArms(port.B, port.E)
    await drive.drive_straight_yaw_correct(600)
    await drive.drive_straight_yaw_correct(-200)
    await drive.arc_to_yaw(db_forward(100), db_right(45))
    await arms.move_front_arm(200)
    await drive.drive_straight_yaw_correct(50)
    await arms.move_front_arm(-100)