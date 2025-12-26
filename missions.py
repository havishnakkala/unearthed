from bot import *
from bot_cfg import *
from missions_mgr import *
from botpivotshift import *

# ------------------------------------------------------------
# MISSIONS
# ------------------------------------------------------------

BOT_CONFIG = merge_configs(BASE_CONFIG, ATTACHMENT_DISTACE)
# BOT_CONFIG = merge_configs(BASE_CONFIG, ATTACHMENT_PUSHER)
bot = Bot(BOT_CONFIG)

default_mission = 'H'    # can be 'A', 'B', ... or -1 for auto

@register
async def mission_A():
    global bot

    print("Gyro Straight and Turns")
    await bot.drive.straight_yaw_correct( db_forward(TravelDistance.DISTANCE_500MM), kp_steer=1.2, max_speed_dps=600, min_speed_dps=150, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(TravelDistance.DISTANCE_500MM), kp_steer=1.2, max_speed_dps=600, min_speed_dps=150, accel_deg=800, decel_deg=800 )

    print("Gyro Spin Turns")
    await bot.drive.turn_to_yaw(db_right(TurnAngle.ANGLE_090D), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
    await bot.drive.turn_to_yaw(db_left(TurnAngle.ANGLE_090D), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)

    print("Gyro Pivot Turns")
    await bot.drive.pivot_to_yaw(db_right(TurnAngle.ANGLE_090D), pivot="right", kp=4.0, settle_ms=200)
    await bot.drive.pivot_to_yaw(db_left(TurnAngle.ANGLE_090D), pivot="right", kp=4.0, settle_ms=200)
    await bot.drive.pivot_to_yaw(db_right(TurnAngle.ANGLE_090D), pivot="left", kp=4.0, settle_ms=200)
    await bot.drive.pivot_to_yaw(db_left(TurnAngle.ANGLE_090D), pivot="left", kp=4.0, settle_ms=200)

    print("Gyro Reverse to Yaw")
    await bot.drive.reverse_to_yaw(db_forward(TravelDistance.DISTANCE_300MM), db_left(TurnAngle.ANGLE_120D))

    print("Square to Wall")
    await bot.drive.square_to_wall(approach_mm=db_forward(TravelDistance.DISTANCE_300MM))
    await bot.drive.square_to_wall(approach_mm=db_reverse(TravelDistance.DISTANCE_300MM))

    print("Gyro Arc to Yaw")
    await bot.drive.arc_to_yaw(db_forward(TravelDistance.DISTANCE_300MM), db_right(TurnAngle.ANGLE_030D), kp_steer=1.2)
    await bot.drive.arc_to_yaw(db_forward(TravelDistance.DISTANCE_300MM), db_left(TurnAngle.ANGLE_030D), kp_steer=1.2)


@register
async def mission_B():
    global bot

    print("Front Arm Movements")
    await bot.arms.front.move(da_clock(90), velocity_pct=40)
    await bot.arms.front.move(da_counterclock(90), velocity_pct=40)
    
    print("Rear Arm Movements")
    await bot.arms.rear.move(da_clock(180), velocity_pct=20)
    await bot.arms.rear.move(da_counterclock(180), velocity_pct=20)

    print("Gyro Arc to Yaw")
    await bot.drive.arc_to_yaw(db_forward(TravelDistance.DISTANCE_500MM), db_right(TurnAngle.ANGLE_090D), kp_steer=1.2)
    await bot.drive.arc_to_yaw(db_forward(TravelDistance.DISTANCE_300MM), db_left(TurnAngle.ANGLE_030D), kp_steer=1.2)

    print("Square to Line")
    # await bot.drive.square_to_line(approach_mm=db_forward(TravelDistance.DISTANCE_300MM), speed_dps=150, black_threshold=30, timeout_ms=5000, settle_ms=20)
    await bot.drive.square_to_line2(approach_mm=db_forward(TravelDistance.DISTANCE_300MM), align_tol=3)

    # await arms.home_front_arm(direction=-1)
    # await arms.home_rear_arm(direction=1)


@register
async def mission_C():
    global bot
    print("mission_C: Lateral Moves and Precision Stops")

    while True:
        start_distace = bot.rear_clearance.update_leds_from_live_distance(near_mm=80, far_mm=500)
        print("distance {}, {}, avg={} ".format(start_distace, bot.rear_clearance.distance_mm(), bot.rear_clearance.accumulate_and_average_mm()))
        # await bot.drive.straight_yaw_correct( db_forward(400), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
        # await bot.drive.lateral_move("left", 30, cycles=1, kp=1.4, max_speed_dps=300, min_speed_dps=100, tolerance_deg=1.0)
        # await bot.drive.lateral_move("right", 30, cycles=1, kp=1.4, max_speed_dps=300, min_speed_dps=100, tolerance_deg=1.0)
        # await bot.drive.lateral_move("right", 30, cycles=1)
        await runloop.sleep_ms(10)


@register
async def mission_D():
    logger.log(Logger.WARNING, mission_D.__name__, "Surface Brushing and Mineshaft Explorer")
    global bot

    await bot.drive.square_to_wall(approach_mm=db_reverse(TravelDistance.DISTANCE_100MM))
    await bot.arms.rear.move(da_clock(120), velocity_pct=30)
    await bot.drive.straight_yaw_correct( db_forward(680), kp_steer=1.2, max_speed_dps=500, min_speed_dps=300, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(94), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_forward(94), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, accel_deg=800, decel_deg=800 )

    await bot.drive.turn_to_yaw(db_right(30), kp=0.6, tolerance_deg=1.5, max_speed_dps=200, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(250), kp_steer=1.2, max_speed_dps=500, min_speed_dps=300, accel_deg=800, decel_deg=800 )
    await bot.drive.pivot_to_yaw(db_right(53), pivot="left", kp=4.0, max_speed_dps=200, min_speed_dps=90, settle_ms=200) 
    await bot.arms.rear.move(da_counterclock(95), velocity_pct=10)
    await bot.arms.front.move(da_clock(120), velocity_pct=20)
    
    await bot.drive.straight_yaw_correct( db_forward(170), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    await bot.arms.front.move(da_counterclock(70), velocity_pct=20)
    await bot.arms.front.move(da_clock(70), velocity_pct=10)
    await bot.arms.rear.move(da_clock(7), velocity_pct=10)
    await bot.drive.straight_yaw_correct( db_reverse(170), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    # await bot.arms.rear.move(da_clock(2), velocity_pct=10)

    await bot.drive.pivot_to_yaw(db_right(41), pivot="right", kp=4.0, max_speed_dps=200, min_speed_dps=90, settle_ms=200) 
    await bot.drive.straight_yaw_correct( db_forward(260), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    await bot.arms.front.move(da_counterclock(36), velocity_pct=10)
    await bot.drive.turn_to_yaw(db_left(14), kp=0.6, tolerance_deg=1.5, max_speed_dps=100, min_speed_dps=60, settle_ms=10)
    await bot.arms.front.move(da_clock(36), velocity_pct=10)
    await bot.drive.straight_yaw_correct( db_reverse(30), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_right(20), kp=0.6, tolerance_deg=1.5, max_speed_dps=100, min_speed_dps=60, settle_ms=10)
    await bot.arms.front.move(da_counterclock(120), velocity_pct=20)
    await bot.drive.turn_to_yaw(db_right(10), kp=0.6, tolerance_deg=1.5, max_speed_dps=200, min_speed_dps=60, settle_ms=10)
    #await bot.arms.rear.move(da_counterclock(120), velocity_pct=30)
    await bot.drive.straight_yaw_correct( db_reverse(100), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    await bot.arms.rear.move(da_clock(40), velocity_pct=50)

    await bot.drive.turn_to_yaw(db_right(40), kp=0.6, tolerance_deg=1.5, max_speed_dps=100, min_speed_dps=60, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(90), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, accel_deg=800, decel_deg=800 )
    await bot.arms.rear.move(da_counterclock(80), velocity_pct=50)
    await bot.drive.straight_yaw_correct( db_reverse(140), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_right(40), kp=0.6, tolerance_deg=1.5, max_speed_dps=200, min_speed_dps=60, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(700), kp_steer=1.2, max_speed_dps=500, min_speed_dps=300, accel_deg=800, decel_deg=800 )


@register
async def mission_E():
    print("mission_E: Tip the Scales")
    global bot
    await bot.drive.square_to_wall(approach_mm=db_reverse(TravelDistance.DISTANCE_100MM))
    await bot.drive.straight_yaw_correct( db_forward(170), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(TurnAngle.ANGLE_090D), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(470), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_right(TurnAngle.ANGLE_090D), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(110), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.arms.front.move(da_clock(150), velocity_pct=45)
    await bot.arms.front.move(da_counterclock(90), velocity_pct=40)
    await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_right(TurnAngle.ANGLE_045D), kp=0.6, tolerance_deg=1.5, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    await bot.drive.pivot_to_yaw(db_right(TurnAngle.ANGLE_045D), pivot="right", kp=4.0, settle_ms=200) 
    await bot.drive.straight_yaw_correct( db_forward(900), kp_steer=1.2, max_speed_dps=600, min_speed_dps=400, accel_deg=800, decel_deg=800 )


@register
async def mission_F():
    print("mission_F: Rooftop Reveal")
    await bot.drive.square_to_wall(approach_mm=db_reverse(TravelDistance.DISTANCE_100MM))
    await bot.drive.straight_yaw_correct( db_forward(50), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(46), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(340), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(330), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=400, decel_deg=400 )
    await bot.drive.straight_yaw_correct( db_forward(70), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_right(30), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_reverse(200), kp_steer=1.2, max_speed_dps=600, min_speed_dps=400, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(70), kp=0.6, tolerance_deg=1.5, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_reverse(400), kp_steer=1.2, max_speed_dps=500, min_speed_dps=300, accel_deg=800, decel_deg=800 )


@register
async def mission_G():
    """
        Just merge what's on the shop or rooftop reveal with tip the scales
    """
    print("mission_G: Rooftop Reveal + Tip the Scales")
    if 0:
        print("mission_G: Rooftop Reveal + Tip the Scales + Angler Artifacts")
    else:
        await bot.drive.square_to_wall(approach_mm=db_reverse(TravelDistance.DISTANCE_100MM))
        bot.drive._reset_yaw()
        yaw_initial = bot.drive._yaw()
        print("initial yaw:", yaw_initial)
        await bot.drive.straight_yaw_correct( db_forward(170), kp_steer=1.2, reset_yaw=False, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
        await bot.drive.turn_to_yaw(db_left(31), kp=0.6, tolerance_deg=1.5, reset_yaw=False, max_speed_dps=300, min_speed_dps=90, settle_ms=10)
        yaw = await bot.drive._yaw()
        print("intial={} yaw={}".format(yaw_initial, yaw))
        await bot.drive.straight_yaw_correct( db_forward(280), kp_steer=1.2, reset_yaw=False, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
        await bot.drive.straight_yaw_correct( db_reverse(70), kp_steer=1.2, reset_yaw=False, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
        yaw = await bot.drive._yaw()
        print("intial={} yaw={}".format(yaw_initial, yaw))
        return
        await bot.drive.straight_yaw_correct( db_forward(50), kp_steer=1.2, reset_yaw=False, max_speed_dps=200, min_speed_dps=50, accel_deg=800, decel_deg=800 )
        yaw = await bot.drive._yaw()
        print("intial={} yaw={}".format(yaw_initial, yaw))
        # await bot.drive.pivot_to_yaw(db_left(40), pivot="right", kp=4.0, settle_ms=200)
        await bot.drive.turn_to_yaw(db_left(50), kp=0.6, tolerance_deg=1.5, reset_yaw=False, max_speed_dps=200, min_speed_dps=100, settle_ms=10)
        yaw = await bot.drive._yaw()
        print("intial={} yaw={}".format(yaw_initial, yaw))
        await bot.drive.pivot_to_yaw(db_left(40), pivot="right", kp=4.0, settle_ms=200)

    return


@register
async def mission_H():
    await bot.drive.straight_yaw_correct( db_forward(400), kp_steer=1.2, max_speed_dps=300, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(100), kp_steer=1.2, max_speed_dps=300, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_forward(180), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(300), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(500), kp_steer=1.2, max_speed_dps=500, min_speed_dps=400, accel_deg=800, decel_deg=800 )
