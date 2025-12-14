from hub import port, motion_sensor, light_matrix, sound, light, button
import color

from logger import *

DEBUG = False
def log(*args, **kwargs):
    if DEBUG:
        logger = Logger("MissionControl", min_interval_ms=100, enabled=verbose)
        logger.log(*args, **kwargs)

# ------------------------------------------------------------
# MISSIONS
# ------------------------------------------------------------
total_missions = 4

# On Message Event
async def on_message(name):
    """
    WHEN I RECEIVE [name]
    Handle all named broadcasts in one place.
    """
    light.color(light.POWER, color.RED)
    log("mission begins")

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
    log("mission ends")


async def mission_A():
    log("mission_A")
    botDrive = BotDrive(port.A, port.C, motor_pair.PAIR_1, verbose=True)
    # await botDrive.turn_to_yaw(90), kp=0.6, max_speed_dps=300, settle_ms=10)
    # await botDrive.turn_by(-90, kp=0.6, max_speed_dps=300, settle_ms=10)
    # await botDrive.pivot_to_yaw(90, pivot="right", kp=4.0, settle_ms=200)
    # await botDrive.arc_to_yaw(db_forward(300), db_left(30))
    # await botDrive.square_to_wall(approach_mm=db_reverse(150))
    await botDrive.reverse_turn_to_yaw(db_forward(400), db_right(0))


async def mission_B():
    log("mission_B")
    botDrive = BotDrive(port.A, port.C, motor_pair.PAIR_1, verbose=True)
    await botDrive.drive_straight_yaw_correct(600,    #  mm
        # max_speed_dps=500,
        # min_speed_dps=150,
        # kp_steer=1.2,
        # accel_deg=500,
        # decel_deg=600
    )

    # await gyro_turn_deg(90, velocity_pct=20)
    # await runloop.sleep_ms(100)
    # await gyro_turn_deg(-90, velocity_pct=30)



async def mission_C():
    log("mission_C")



async def mission_D():
    log("mission_D: TipTheScales")
    #await drive_reverse_cm(10, velocity_pct=40)

    # await drive_forward_cm(30, velocity_pct=40, straight=1)
    # await runloop.sleep_ms(100)
    # await gyro_turn_deg(-90, velocity_pct=20)
    # await runloop.sleep_ms(100)
    # await drive_forward_cm(96, velocity_pct=40, straight=1)
    # await gyro_turn_deg(90, velocity_pct=20)
    # await runloop.sleep_ms(100)
    # await drive_forward_cm(2, velocity_pct=40, straight=1)
    # await move_front_arm_motor(180)
    # await runloop.sleep_ms(50)
    # await move_front_arm_motor(-180)
    # await runloop.sleep_ms(50)
    # # Mission Accomplished
    # await drive_reverse_cm(2, velocity_pct=40)
    # await gyro_turn_deg(-90, velocity_pct=20)
    # await runloop.sleep_ms(50)
    # await drive_forward_cm(30, velocity_pct=40)