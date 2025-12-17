from bot import *
from bot_cfg import *
from missions_mgr import *

# ------------------------------------------------------------
# MISSIONS
# ------------------------------------------------------------

BOT_CONFIG = merge_configs(BASE_CONFIG, ATTACHMENT_LIFT)
# BOT_CONFIG = merge_configs(BASE_CONFIG, ATTACHMENT_PUSHER)
bot = Bot(BOT_CONFIG)

@register
async def mission_A():
    logger.log(Logger.WARNING, mission_A.__name__, "Basic Movements")

    global bot

    # Gyro Straight and Turns
    await bot.drive.straight_yaw_correct( db_forward(bot.drive.DISTANCE_500MM), kp_steer=1.2, max_speed_dps=600, min_speed_dps=150, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(500), kp_steer=1.2, max_speed_dps=600, min_speed_dps=150, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_right(bot.drive.ANGLE_090D), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
    await bot.drive.turn_to_yaw(db_left(90), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)

    # Gyro Pivot Turns
    await bot.drive.pivot_to_yaw(db_right(90), pivot="right", kp=4.0, settle_ms=200)
    await bot.drive.pivot_to_yaw(db_left(90), pivot="right", kp=4.0, settle_ms=200)
    await bot.drive.pivot_to_yaw(db_right(90), pivot="left", kp=4.0, settle_ms=200)
    await bot.drive.pivot_to_yaw(db_left(90), pivot="left", kp=4.0, settle_ms=200)

    # Gyro Arc to Yaw
    await bot.drive.arc_to_yaw(db_forward(200), db_right(30))
    await bot.drive.arc_to_yaw(db_forward(200), db_left(30))

    # Gyro reverse turn to yaw
    await bot.drive.reverse_to_yaw(db_forward(TravelDistance.DISTANCE_300MM), db_left(TurnAngle.ANGLE_120D))

    # Square to wall forward and reverse
    await bot.drive.square_to_wall(approach_mm=db_forward(TravelDistance.DISTANCE_300MM))
    await bot.drive.square_to_wall(approach_mm=db_reverse(TravelDistance.DISTANCE_300MM))


@register
async def mission_B():
    logger.log(Logger.WARNING, mission_B.__name__, "Arms Movements")

    global bot
    await bot.arms.front.move(da_clock(90), velocity_pct=40)
    await bot.arms.front.move(da_counterclock(90), velocity_pct=40)
    await bot.arms.rear.move(da_clock(180), velocity_pct=20)
    await bot.arms.rear.move(da_counterclock(180), velocity_pct=20)


@register
async def mission_C():
    logger.log(Logger.WARNING, mission_C.__name__)

    global bot

    # Gyro Arc to Yaw
    #await bot.drive.arc_to_yaw(db_forward(TravelDistance.DISTANCE_500MM), db_right(TurnAngle.ANGLE_090D), kp_steer=1.2)
    #await bot.drive.arc_to_yaw(db_forward(TravelDistance.DISTANCE_300MM), db_left(TurnAngle.ANGLE_030D), kp_steer=1.2)

    # await bot.drive.square_to_line(approach_mm=db_forward(TravelDistance.DISTANCE_300MM), speed_dps=150, black_threshold=30, timeout_ms=5000, settle_ms=20)
    await bot.drive.square_to_line2(approach_mm=db_forward(TravelDistance.DISTANCE_300MM), align_tol=3)

    # await arms.home_front_arm(direction=-1)
    # await arms.home_rear_arm(direction=1)


@register
async def mission_D():
    logger.log(Logger.WARNING, mission_C.__name__, "Left Launch Mission 01")
    logger.log(Logger.WARNING, mission_D.__name__, "Surface Brushing and Mineshaft Explorer")

    global bot

    await bot.drive.straight_yaw_correct(600)
    await bot.drive.straight_yaw_correct(-200)
    await bot.drive.arc_to_yaw(db_forward(100), db_right(45))
    await bot.arms.move_front_arm(200)
    await bot.drive.straight_yaw_correct(50)
    await bot.arms.move_front_arm(-100)