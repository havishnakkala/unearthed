from bot import *
from bot_cfg import *
from missions_mgr import *
from botpivotshift import *

from hub import light_matrix

# ------------------------------------------------------------
# MISSIONS
# ------------------------------------------------------------

BOT_CONFIG = merge_configs(MOTION_CONFIG_TYPE_01, ATTACHMENT_TYPE_01)

# BOT_CONFIG = merge_configs(BASE_CONFIG, ATTACHMENT_PUSHER)
bot = Bot(BOT_CONFIG)

missions_separator = 'H' # Mission that indicates end of test sessions


@register
async def mission_A():
    print("Salvage Operation")
    print("LeftStartMark: 5, Time took 6.4s")
    await bot.drive.straight_yaw_correct( db_forward(320), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(100), kp_steer=1.2, max_speed_dps=300, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_forward(220), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(220), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(280), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    return


@register
async def mission_B():
    print("Surface Brushing, Mineshaft Explorer, Statue Rebuild")
    print("LeftStartMark: 5, Time took 45s")
    global bot
    part1 = 1
    part2 = 1
    part3 = 1
    
    if part1:
        await bot.drive.square_to_wall(approach_mm=db_reverse(40))
        await bot.drive.straight_yaw_correct( db_forward(680), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
        await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=400, decel_deg=400 )
        await bot.drive.straight_yaw_correct( db_forward(110), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=400, decel_deg=400 )

        await bot.drive.turn_to_yaw(db_right(36), kp=1.0, tolerance_deg=0.3, max_speed_dps=50, min_speed_dps=45, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, accel_deg=800, decel_deg=800 )

        await bot.drive.turn_to_yaw(db_right(54), kp=1.0, tolerance_deg=0.3, max_speed_dps=50, min_speed_dps=45, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_reverse(30), kp_steer=1.2, max_speed_dps=100, min_speed_dps=50, accel_deg=800, decel_deg=800 )
        
        await bot.drive.turn_to_yaw(db_left(8), kp=1.0, tolerance_deg=0.3, max_speed_dps=50, min_speed_dps=45, settle_ms=10)

        # Prepare the arms before going for precision artifact
        await bot.arms.rear.move(da_counterclock(120), velocity_pct=14)
        await bot.arms.front.move(da_clock(120), velocity_pct=20)
        # Approach
        await bot.drive.straight_yaw_correct( db_forward(160), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )

        # Operate Arms
        await bot.arms.front.move(da_counterclock(72), velocity_pct=10)
        await bot.arms.front.move(da_clock(72), velocity_pct=20)
        await bot.arms.rear.move(da_clock(13), velocity_pct=14)

        # Reverse from Precision arttifact collection
        await bot.drive.straight_yaw_correct( db_reverse(220), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )

        await bot.arms.rear.move(da_clock(108), velocity_pct=14)

    if part2:
        # Prepare and Approach Statue rebuild        
        await bot.drive.turn_to_yaw(db_right(36), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_forward(270), kp_steer=1.0, max_speed_dps=600, min_speed_dps=550, accel_deg=800, decel_deg=800 )
        await bot.arms.front.move(da_counterclock(8), velocity_pct=10)
        await bot.drive.straight_yaw_correct( db_forward(50), kp_steer=0.4, max_speed_dps=300, min_speed_dps=250, accel_deg=800, decel_deg=800 )
        await bot.arms.front.move(da_counterclock(32), velocity_pct=30)
        await bot.arms.front.move(da_counterclock(84), velocity_pct=30)

    if part3:
        await bot.drive.turn_to_yaw(db_left(45), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
        # await bot.drive.pivot_to_yaw(db_left(10), pivot="left", kp=1.0, tolerance_deg=2.0, max_speed_dps=300, min_speed_dps=100, settle_ms=90, overall_settle_ms=3000) 
        await bot.drive.straight_yaw_correct( db_forward(300), kp_steer=1.2, max_speed_dps=400, min_speed_dps=100, accel_deg=800, decel_deg=800 )
        await bot.drive.pivot_to_yaw(db_right(20), pivot="right", kp=1.0, tolerance_deg=2.0, max_speed_dps=300, min_speed_dps=100, settle_ms=90, overall_settle_ms=3000) 
        await bot.drive.straight_yaw_correct( db_forward(360), kp_steer=1.2, max_speed_dps=500, min_speed_dps=450, accel_deg=800, decel_deg=800 )
        await bot.drive.turn_to_yaw(db_right(40), kp=0.6, tolerance_deg=10.0, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=1.0, max_speed_dps=600, min_speed_dps=550, accel_deg=800, decel_deg=800 )
        await bot.drive.straight_yaw_correct( db_reverse(80), kp_steer=1.0, max_speed_dps=600, min_speed_dps=550, accel_deg=800, decel_deg=800 )
        await bot.drive.turn_to_yaw(db_left(30), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_forward(160), kp_steer=0.8, max_speed_dps=600, min_speed_dps=550, accel_deg=800, decel_deg=800 )
        await bot.drive.turn_to_yaw(db_right(44), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_forward(600), kp_steer=0.8, max_speed_dps=700, min_speed_dps=650, accel_deg=800, decel_deg=800 )
    else:
        await bot.drive.pivot_to_yaw(db_right(35), pivot="left", kp=1.0, tolerance_deg=2.0, max_speed_dps=300, min_speed_dps=100, settle_ms=90, overall_settle_ms=3000) 
        await bot.drive.straight_yaw_correct( db_reverse(250), kp_steer=1.2, max_speed_dps=400, min_speed_dps=100, accel_deg=800, decel_deg=800 )
        await bot.drive.turn_to_yaw(db_right(70), kp=0.6, tolerance_deg=1.5, max_speed_dps=100, min_speed_dps=60, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_forward(780), kp_steer=0.6, max_speed_dps=800, min_speed_dps=750, accel_deg=800, decel_deg=800 )
    return


@register
async def mission_C():
    print("Left Flag and Map Reveal")
    print("LeftStartMark: 5, Time took 16s")
    global bot
    await bot.drive.square_to_wall(approach_mm=db_reverse(50))
    await bot.drive.straight_yaw_correct( db_forward(450), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_right(27), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=0.8, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(60), kp_steer=0.8, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(27), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    
    await bot.drive.straight_yaw_correct( db_forward(90), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(45), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    
    await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=1.0, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=0.8, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
    await bot.drive.pivot_to_yaw(db_right(42), pivot="left", kp=1.0, tolerance_deg=1.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50) 
    await bot.drive.straight_yaw_correct( db_reverse(620), kp_steer=0.6, max_speed_dps=800, min_speed_dps=700, accel_deg=800, decel_deg=800 )    
    return


@register
async def mission_D():
    print("Arena Drop")
    print("LeftStartMark: 5, Time took 5.3s")
    global bot
    await bot.drive.square_to_wall(approach_mm=db_reverse(30))
    await bot.drive.straight_yaw_correct( db_forward(30), kp_steer=1.2, max_speed_dps=500, min_speed_dps=400, accel_deg=800, decel_deg=800 )
    await bot.drive.pivot_to_yaw(db_right(36), pivot="right", kp=1.0, max_speed_dps=200, min_speed_dps=100, settle_ms=50) 
    await bot.drive.straight_yaw_correct( db_forward(430), kp_steer=1.2, max_speed_dps=600, min_speed_dps=400, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(400), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    return


@register
async def mission_E():
    print("mission_E: Tip the Scales")
    print("RightStartMark: 3, Time took 14s")
    global bot
    await bot.drive.square_to_wall(approach_mm=db_reverse(30))
    await bot.drive.straight_yaw_correct( db_forward(170), kp_steer=1.2, max_speed_dps=700, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(90), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(430), kp_steer=1.2, max_speed_dps=700, min_speed_dps=500, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_right(90), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    
    # Calibrate Header towards Scale Pan
    await bot.drive.straight_yaw_correct( db_forward(102), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, timeout_ms=1000, accel_deg=800, decel_deg=800 )
    
    await bot.arms.front.move(da_clock(100), velocity_pct=25)
    await bot.arms.front.move(da_counterclock(100), velocity_pct=50)
    await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=400, decel_deg=400 )
    await bot.drive.turn_to_yaw(db_right(45), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    await bot.drive.pivot_to_yaw(db_right(45), pivot="right", kp=4.0, settle_ms=200) 
    await bot.drive.straight_yaw_correct( db_forward(520), kp_steer=1.2, max_speed_dps=700, min_speed_dps=300, accel_deg=800, decel_deg=800 )


@register
async def mission_F():
    print("Whats on Sale")
    print("RightStartMark: 7, Time took=10s")
    await bot.drive.square_to_wall(approach_mm=db_reverse(50))
    await bot.drive.straight_yaw_correct( db_forward(70), kp_steer=1.2, max_speed_dps=600, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(41), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(366), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_reverse(240), kp_steer=1.2, max_speed_dps=600, min_speed_dps=500, accel_deg=600, decel_deg=600 )
    # await bot.drive.straight_yaw_correct( db_forward(10), kp_steer=0.6, max_speed_dps=100, min_speed_dps=100, accel_deg=90, decel_deg=800 )
    
    # await bot.drive.turn_to_yaw(db_right(8), kp=1.2, tolerance_deg=3.0, max_speed_dps=100, min_speed_dps=90, settle_ms=100)
    # await runloop.sleep_ms(100)
    await bot.drive.straight_yaw_correct( db_forward(30), kp_steer=0.6, max_speed_dps=100, min_speed_dps=50, accel_deg=200, decel_deg=200 )
    await runloop.sleep_ms(100)
    await bot.drive.turn_to_yaw(db_left(16), kp=0.8, tolerance_deg=2.0, max_speed_dps=90, min_speed_dps=80, settle_ms=100)
    await runloop.sleep_ms(500)
    await bot.drive.straight_yaw_correct( db_reverse(35), kp_steer=1.2, max_speed_dps=500, min_speed_dps=300, accel_deg=400, decel_deg=400 )
    await bot.drive.turn_to_yaw(db_left(5), kp=1.2, tolerance_deg=8.0, max_speed_dps=100, min_speed_dps=90, settle_ms=100)
    await bot.drive.straight_yaw_correct( db_reverse(500), kp_steer=0.8, max_speed_dps=900, min_speed_dps=500, accel_deg=400, decel_deg=400 )
    return


@register
async def mission_G():
    print("Angler Artifacts")
    print("RightStartMark: 3, Time Took = 17s")
    global bot
    global return_to_homebase
    
    await bot.drive.square_to_wall(approach_mm=db_reverse(30))
    await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=1.2, max_speed_dps=1000, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(90), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    # await bot.drive.pivot_to_yaw(db_left(90), pivot="left", tolerance_deg=0.5, kp=1.0, max_speed_dps=200, min_speed_dps=100, settle_ms=50) 
    await bot.drive.straight_yaw_correct( db_forward(550), kp_steer=1.2, max_speed_dps=800, min_speed_dps=400, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(90), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    # await bot.drive.pivot_to_yaw(db_left(90), pivot="left", tolerance_deg=1.2,kp=1.0, max_speed_dps=200, min_speed_dps=100, settle_ms=50) 

    await bot.drive.straight_yaw_correct( db_forward(10), kp_steer=1.2, max_speed_dps=100, min_speed_dps=40, accel_deg=800, decel_deg=800 )
    await bot.drive.pivot_to_yaw(db_left(11), pivot="left", kp=1.0, tolerance_deg=4.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50)

    await bot.arms.front.move(da_clock(300), velocity_pct=20)

    if return_to_homebase:
        await bot.drive.pivot_to_yaw(db_right(12), pivot="left", kp=1.0, tolerance_deg=3.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50)
        await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.2, max_speed_dps=300, min_speed_dps=100, accel_deg=800, decel_deg=800 )
        await bot.drive.turn_to_yaw(db_left(82), kp=1.2, tolerance_deg=3.0, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_forward(630), kp_steer=0.8, max_speed_dps=700, min_speed_dps=650, accel_deg=800, decel_deg=800 )        
    else:
        await bot.drive.pivot_to_yaw(db_right(11), pivot="left", kp=1.0, tolerance_deg=4.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50)
        await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.2, max_speed_dps=300, min_speed_dps=100, accel_deg=800, decel_deg=800 )
        await bot.drive.turn_to_yaw(db_right(86), kp=1.2, tolerance_deg=3.0, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
        await bot.drive.straight_yaw_correct( db_forward(900), kp_steer=1.0, max_speed_dps=700, min_speed_dps=650, accel_deg=800, decel_deg=800 )
    return

    
@register
async def mission_H():
    print("Missions Separator")
    global mission_index
    mission_index = 0  # Reset to A 
    light_matrix.write('A')
    return


@register
async def mission_I():
    print("Rotate Wheels for Cleanup")
    global bot
    while True:
        await bot.drive.straight_yaw_correct( db_forward(1500), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    return


@register
async def mission_J():
    print("Placeholder")
    return


@register
async def mission_K():
    print("Angler Artifacts, Mineshaft, Right Flag")
    print("RightStartMark: 3, Time Took = 35s")
    global bot
    await bot.drive.square_to_wall(approach_mm=db_reverse(30))
    await bot.drive.straight_yaw_correct( db_forward(590), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    await bot.drive.pivot_to_yaw(db_left(49), pivot="left", tolerance_deg=1.2,kp=1.0, max_speed_dps=200, min_speed_dps=100, settle_ms=50) 
    await bot.drive.straight_yaw_correct( db_forward(340), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )

    await bot.drive.pivot_to_yaw(db_left(41), pivot="left", tolerance_deg=1.2, kp=1.0, max_speed_dps=100, min_speed_dps=40, settle_ms=50) 
    await bot.drive.straight_yaw_correct( db_forward(60), kp_steer=1.2, max_speed_dps=600, min_speed_dps=400, accel_deg=800, decel_deg=800 )
    await bot.drive.pivot_to_yaw(db_right(70), pivot="right", kp=1.0, max_speed_dps=100, min_speed_dps=60, settle_ms=50)
    await bot.drive.straight_yaw_correct( db_reverse(60), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )   
    await bot.drive.pivot_to_yaw(db_left(70), pivot="right", kp=1.0, max_speed_dps=300, min_speed_dps=60, tolerance_deg=1.5, settle_ms=50, overall_settle_ms=5000)

    await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=400, decel_deg=400 )   
    await bot.drive.turn_to_yaw(db_left(89), kp=1.0, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=20, settle_ms=10)   
    await bot.drive.straight_yaw_correct( db_forward(500), kp_steer=1.2, max_speed_dps=600, min_speed_dps=400, accel_deg=800, decel_deg=800 )
    await bot.drive.straight_yaw_correct( db_forward(75), kp_steer=1.2, max_speed_dps=80, min_speed_dps=40, accel_deg=800, decel_deg=800 )
    await bot.drive.pivot_to_yaw(db_left(11), pivot="left", kp=1.0, tolerance_deg=4.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50)

    await bot.arms.front.move(da_clock(360), velocity_pct=20)

    await bot.drive.pivot_to_yaw(db_right(11), pivot="left", kp=1.0, tolerance_deg=4.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50)
    await bot.drive.straight_yaw_correct( db_reverse(100), kp_steer=1.2, max_speed_dps=300, min_speed_dps=100, accel_deg=800, decel_deg=800 )
    await bot.drive.turn_to_yaw(db_left(90), kp=1.0, tolerance_deg=3.0, max_speed_dps=100, min_speed_dps=20, settle_ms=10)
    await bot.drive.straight_yaw_correct( db_forward(700), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    return


@register
async def mission_L():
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
async def mission_M():
    global bot

    print("Front Arm Movements")
    await bot.arms.front.move(da_clock(90), velocity_pct=40)
    await bot.arms.front.move(da_counterclock(90), velocity_pct=40)
    
    print("Rear Arm Movements")
    await bot.arms.rear.move(da_clock(180), velocity_pct=20)
    await bot.arms.rear.move(da_counterclock(180), velocity_pct=20)

    # print("Gyro Arc to Yaw")
    # await bot.drive.arc_to_yaw(db_forward(TravelDistance.DISTANCE_500MM), db_right(TurnAngle.ANGLE_090D), kp_steer=1.2)
    # await bot.drive.arc_to_yaw(db_forward(TravelDistance.DISTANCE_300MM), db_left(TurnAngle.ANGLE_030D), kp_steer=1.2)

    # print("Square to Line")
    # # await bot.drive.square_to_line(approach_mm=db_forward(TravelDistance.DISTANCE_300MM), speed_dps=150, black_threshold=30, timeout_ms=5000, settle_ms=20)
    # await bot.drive.square_to_line2(approach_mm=db_forward(TravelDistance.DISTANCE_300MM), align_tol=3)

    # await arms.home_front_arm(direction=-1)
    # await arms.home_rear_arm(direction=1)


@register
async def mission_N():
    global bot
    print("mission_L: Lateral Moves and Precision Stops")
    await bot.arms.front.move(da_clock(360 * 3), velocity_pct=30)

    # while True:
    #     start_distace = bot.rear_clearance.update_leds_from_live_distance(near_mm=80, far_mm=500)
    #     print("distance {}, {}, avg={} ".format(start_distace, bot.rear_clearance.distance_mm(), bot.rear_clearance.accumulate_and_average_mm()))
    #     # await bot.drive.straight_yaw_correct( db_forward(400), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
    #     # await bot.drive.lateral_move("left", 30, cycles=1, kp=1.4, max_speed_dps=300, min_speed_dps=100, tolerance_deg=1.0)
    #     # await bot.drive.lateral_move("right", 30, cycles=1, kp=1.4, max_speed_dps=300, min_speed_dps=100, tolerance_deg=1.0)
    #     # await bot.drive.lateral_move("right", 30, cycles=1)
    #     await runloop.sleep_ms(10)
