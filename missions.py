# from bot import *
# from bot_cfg import *
# from botpivotshift import *

from missions_mgr import *
from robot_rig import *
from unit_tests import *

from hub import light_matrix

# ------------------------------------------------------------
# MISSIONS
# ------------------------------------------------------------

# BOT_CONFIG = merge_configs(MOTION_CONFIG_TYPE_01, ATTACHMENT_TYPE_01)
# bot = Bot(BOT_CONFIG)

missions_separator = 'A' # Mission that indicates end of test sessions

@register
async def mission_A():
    await UnitTests()
    return


@register
async def mission_B():
    return


@register
async def mission_C():
    print("Missions Separator")
    global mission_index
    mission_index = 0  # Reset to A 
    light_matrix.write('A')
    return


# @register
# async def mission_A():
#     print("Salvage Operation")
#     print("LeftStartMark: 5, Time took 6.4s")
#     await bot.drive.straight_yaw_correct( db_forward(320), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
#     await bot.drive.straight_yaw_correct( db_reverse(100), kp_steer=1.2, max_speed_dps=300, min_speed_dps=200, accel_deg=800, decel_deg=800 )
#     await bot.drive.straight_yaw_correct( db_forward(220), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
#     await bot.drive.straight_yaw_correct( db_reverse(220), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
#     await bot.drive.straight_yaw_correct( db_reverse(280), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
#     return


# @register
# async def mission_B():
#     print("Surface Brushing, Mineshaft Explorer, Statue Rebuild")
#     print("LeftStartMark: 5, Time took 50s")
#     global bot
#     part1 = 1
#     part2 = 1
#     part3 = 1
    
#     if part1:
#         await bot.drive.square_to_wall(approach_mm=db_reverse(40))
#         await bot.drive.straight_yaw_correct( db_forward(680), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
#         await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=400, decel_deg=400 )
#         await bot.drive.straight_yaw_correct( db_forward(110), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=400, decel_deg=400 )

#         await bot.drive.turn_to_yaw(db_right(36), kp=1.0, tolerance_deg=0.3, max_speed_dps=50, min_speed_dps=45, settle_ms=10)
#         await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, accel_deg=800, decel_deg=800 )

#         await bot.drive.turn_to_yaw(db_right(54), kp=1.0, tolerance_deg=0.3, max_speed_dps=50, min_speed_dps=45, settle_ms=10)
#         await bot.drive.straight_yaw_correct( db_reverse(30), kp_steer=1.2, max_speed_dps=100, min_speed_dps=50, accel_deg=800, decel_deg=800 )
        
#         await bot.drive.turn_to_yaw(db_left(8), kp=1.0, tolerance_deg=0.3, max_speed_dps=50, min_speed_dps=45, settle_ms=10)

#         # Prepare the arms before going for precision artifact
#         await bot.arms.rear.move(da_counterclock(120), velocity_pct=14)
#         await bot.arms.front.move(da_clock(120), velocity_pct=20)
#         # Approach
#         await bot.drive.straight_yaw_correct( db_forward(160), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )

#         # Operate Arms
#         await bot.arms.front.move(da_counterclock(72), velocity_pct=10)
#         await bot.arms.front.move(da_clock(72), velocity_pct=20)
#         await bot.arms.rear.move(da_clock(13), velocity_pct=14)

#         # Reverse from Precision arttifact collection
#         await bot.drive.straight_yaw_correct( db_reverse(220), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=800, decel_deg=800 )

#         await bot.arms.rear.move(da_clock(108), velocity_pct=14)

#     if part2:
#         # Prepare and Approach Statue rebuild        
#         await bot.drive.turn_to_yaw(db_right(36), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
#         await bot.drive.straight_yaw_correct( db_forward(230), kp_steer=1.2, max_speed_dps=450, min_speed_dps=400, accel_deg=800, decel_deg=800 )
#         await bot.arms.front.move(da_counterclock(7), velocity_pct=10)
#         await bot.drive.straight_yaw_correct( db_forward(100), kp_steer=0.5, max_speed_dps=250, min_speed_dps=150, accel_deg=800, decel_deg=800 )
#         await bot.arms.front.move(da_counterclock(28), velocity_pct=40)
#         await bot.drive.turn_to_yaw(db_left(20), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
#         await bot.arms.front.move(da_counterclock(85), velocity_pct=40)

#     if part3:
#         await bot.drive.turn_to_yaw(db_left(25), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
#         await bot.drive.straight_yaw_correct( db_forward(414), kp_steer=1.2, max_speed_dps=400, min_speed_dps=100, accel_deg=800, decel_deg=800 )
#         await bot.drive.pivot_to_yaw(db_right(20), pivot="right", kp=1.0, tolerance_deg=2.0, max_speed_dps=300, min_speed_dps=100, settle_ms=90, overall_settle_ms=3000) 
#         await bot.drive.straight_yaw_correct( db_forward(268), kp_steer=1.2, max_speed_dps=500, min_speed_dps=450, accel_deg=800, decel_deg=800 )
#         await bot.drive.turn_to_yaw(db_right(48), kp=1.2, tolerance_deg=10.0, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
        
#         await bot.drive.straight_yaw_correct( db_forward(118), kp_steer=1.0, max_speed_dps=500, min_speed_dps=450, accel_deg=800, decel_deg=800 )
#         await bot.drive.straight_yaw_correct( db_reverse(30), kp_steer=1.0, max_speed_dps=300, min_speed_dps=350, accel_deg=800, decel_deg=800 )
#         await bot.drive.turn_to_yaw(db_left(48), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)
#         await bot.drive.straight_yaw_correct( db_forward(80), kp_steer=0.8, max_speed_dps=600, min_speed_dps=550, accel_deg=800, decel_deg=800 )
        
#         await bot.drive.turn_to_yaw(db_right(56), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=94, settle_ms=10)       
#         await bot.drive.straight_yaw_correct( db_forward(600), kp_steer=0.8, max_speed_dps=700, min_speed_dps=650, accel_deg=800, decel_deg=800 )
#     else:
#         await bot.drive.pivot_to_yaw(db_right(35), pivot="left", kp=1.0, tolerance_deg=2.0, max_speed_dps=300, min_speed_dps=100, settle_ms=90, overall_settle_ms=3000) 
#         await bot.drive.straight_yaw_correct( db_reverse(250), kp_steer=1.2, max_speed_dps=400, min_speed_dps=100, accel_deg=800, decel_deg=800 )
#         await bot.drive.turn_to_yaw(db_right(70), kp=0.6, tolerance_deg=1.5, max_speed_dps=100, min_speed_dps=60, settle_ms=10)
#         await bot.drive.straight_yaw_correct( db_forward(780), kp_steer=0.6, max_speed_dps=800, min_speed_dps=750, accel_deg=800, decel_deg=800 )
#     return


# @register
# async def mission_C():
#     print("Left Flag and Map Reveal")
#     print("LeftStartMark: 5, Time took 16s")
#     global bot
#     await bot.drive.square_to_wall(approach_mm=db_reverse(50))
#     await bot.drive.straight_yaw_correct( db_forward(450), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
#     await bot.drive.turn_to_yaw(db_right(27), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
#     await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=0.8, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
#     await bot.drive.straight_yaw_correct( db_reverse(60), kp_steer=0.8, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
#     await bot.drive.turn_to_yaw(db_left(27), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    
#     await bot.drive.straight_yaw_correct( db_forward(90), kp_steer=1.0, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
#     await bot.drive.turn_to_yaw(db_left(45), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    
#     await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=1.0, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
#     await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=0.8, max_speed_dps=600, min_speed_dps=500, accel_deg=800, decel_deg=800 )
#     await bot.drive.pivot_to_yaw(db_right(42), pivot="left", kp=1.0, tolerance_deg=1.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50) 
#     await bot.drive.straight_yaw_correct( db_reverse(620), kp_steer=0.6, max_speed_dps=800, min_speed_dps=700, accel_deg=800, decel_deg=800 )    
#     return


# @register
# async def mission_D():
#     print("Arena Drop")
#     print("LeftStartMark: 5, Time took 5.3s")
#     global bot
#     await bot.drive.square_to_wall(approach_mm=db_reverse(30))
#     await bot.drive.straight_yaw_correct( db_forward(30), kp_steer=1.2, max_speed_dps=500, min_speed_dps=400, accel_deg=800, decel_deg=800 )
#     await bot.drive.pivot_to_yaw(db_right(36), pivot="right", kp=1.0, max_speed_dps=200, min_speed_dps=100, settle_ms=50) 
#     await bot.drive.straight_yaw_correct( db_forward(430), kp_steer=1.2, max_speed_dps=600, min_speed_dps=400, accel_deg=800, decel_deg=800 )
#     await bot.drive.straight_yaw_correct( db_reverse(400), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
#     return


# @register
# async def mission_E():
#     print("mission_E: Tip the Scales")
#     print("RightStartMark: 3, Time took 14s")
#     global bot
#     await bot.drive.square_to_wall(approach_mm=db_reverse(30))
#     await bot.drive.straight_yaw_correct( db_forward(170), kp_steer=1.2, max_speed_dps=700, min_speed_dps=600, accel_deg=800, decel_deg=800 )
#     await bot.drive.turn_to_yaw(db_left(90), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
#     await bot.drive.straight_yaw_correct( db_forward(430), kp_steer=1.2, max_speed_dps=700, min_speed_dps=500, accel_deg=800, decel_deg=800 )
#     await bot.drive.turn_to_yaw(db_right(90), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
    
#     # Calibrate Header towards Scale Pan
#     await bot.drive.straight_yaw_correct( db_forward(102), kp_steer=1.2, max_speed_dps=400, min_speed_dps=300, timeout_ms=1000, accel_deg=800, decel_deg=800 )
    
#     await bot.arms.front.move(da_clock(100), velocity_pct=25)
#     await bot.arms.front.move(da_counterclock(100), velocity_pct=50)
#     await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.2, max_speed_dps=200, min_speed_dps=100, accel_deg=400, decel_deg=400 )
#     await bot.drive.turn_to_yaw(db_right(45), kp=1.2, tolerance_deg=1.2, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
#     await bot.drive.pivot_to_yaw(db_right(45), pivot="right", kp=4.0, settle_ms=200) 
#     await bot.drive.straight_yaw_correct( db_forward(520), kp_steer=1.2, max_speed_dps=700, min_speed_dps=300, accel_deg=800, decel_deg=800 )


# @register
# async def mission_F():
#     print("Whats on Sale")
#     print("RightStartMark: 7, Time took=10s")
#     await bot.drive.square_to_wall(approach_mm=db_reverse(50))
#     await bot.drive.straight_yaw_correct( db_forward(70), kp_steer=1.2, max_speed_dps=600, min_speed_dps=200, accel_deg=800, decel_deg=800 )
#     await bot.drive.turn_to_yaw(db_left(41), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
#     await bot.drive.straight_yaw_correct( db_forward(366), kp_steer=1.2, max_speed_dps=400, min_speed_dps=200, accel_deg=800, decel_deg=800 )
#     await bot.drive.straight_yaw_correct( db_reverse(240), kp_steer=1.2, max_speed_dps=600, min_speed_dps=500, accel_deg=600, decel_deg=600 )
#     await bot.drive.straight_yaw_correct( db_forward(30), kp_steer=0.6, max_speed_dps=100, min_speed_dps=50, accel_deg=200, decel_deg=200 )
#     await runloop.sleep_ms(100)
#     await bot.drive.turn_to_yaw(db_left(16), kp=0.8, tolerance_deg=2.0, max_speed_dps=90, min_speed_dps=80, settle_ms=100)
#     await runloop.sleep_ms(500)
#     await bot.drive.straight_yaw_correct( db_reverse(35), kp_steer=1.2, max_speed_dps=500, min_speed_dps=300, accel_deg=400, decel_deg=400 )
#     await bot.drive.turn_to_yaw(db_left(5), kp=1.2, tolerance_deg=8.0, max_speed_dps=100, min_speed_dps=90, settle_ms=100)
#     await bot.drive.straight_yaw_correct( db_reverse(500), kp_steer=0.8, max_speed_dps=900, min_speed_dps=500, accel_deg=400, decel_deg=400 )
#     return


# @register
# async def mission_G():
#     print("Angler Artifacts")
#     print("RightStartMark: 3, Time Took = 17s")
#     global bot
#     global return_to_homebase
    
#     await bot.drive.square_to_wall(approach_mm=db_reverse(30))
#     await bot.drive.straight_yaw_correct( db_forward(200), kp_steer=1.2, max_speed_dps=1000, min_speed_dps=600, accel_deg=800, decel_deg=800 )
#     await bot.drive.turn_to_yaw(db_left(90), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
#     await bot.drive.straight_yaw_correct( db_forward(550), kp_steer=1.2, max_speed_dps=800, min_speed_dps=400, accel_deg=800, decel_deg=800 )
#     await bot.drive.turn_to_yaw(db_left(90), kp=1.2, tolerance_deg=0.5, max_speed_dps=100, min_speed_dps=90, settle_ms=10)

#     await bot.drive.straight_yaw_correct( db_forward(10), kp_steer=1.2, max_speed_dps=100, min_speed_dps=40, accel_deg=800, decel_deg=800 )
#     await bot.drive.pivot_to_yaw(db_left(11), pivot="left", kp=1.0, tolerance_deg=4.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50)

#     await bot.arms.front.move(da_clock(300), velocity_pct=20)

#     if return_to_homebase:
#         await bot.drive.pivot_to_yaw(db_right(12), pivot="left", kp=1.0, tolerance_deg=3.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50)
#         await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.2, max_speed_dps=300, min_speed_dps=100, accel_deg=800, decel_deg=800 )
#         await bot.drive.turn_to_yaw(db_left(82), kp=1.2, tolerance_deg=3.0, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
#         await bot.drive.straight_yaw_correct( db_forward(630), kp_steer=0.8, max_speed_dps=700, min_speed_dps=650, accel_deg=800, decel_deg=800 )        
#     else:
#         await bot.drive.pivot_to_yaw(db_right(11), pivot="left", kp=1.0, tolerance_deg=4.0, max_speed_dps=100, min_speed_dps=50, settle_ms=50)
#         await bot.drive.straight_yaw_correct( db_reverse(110), kp_steer=1.2, max_speed_dps=300, min_speed_dps=100, accel_deg=800, decel_deg=800 )
#         await bot.drive.turn_to_yaw(db_right(86), kp=1.2, tolerance_deg=3.0, max_speed_dps=100, min_speed_dps=90, settle_ms=10)
#         await bot.drive.straight_yaw_correct( db_forward(900), kp_steer=1.0, max_speed_dps=700, min_speed_dps=650, accel_deg=800, decel_deg=800 )
#     return

    
# @register
# async def mission_H():
#     print("Missions Separator")
#     global mission_index
#     mission_index = 0  # Reset to A 
#     light_matrix.write('A')
#     return


# @register
# async def mission_I():
#     print("Rotate Wheels for Cleanup")
#     global bot
#     while True:
#         await bot.drive.straight_yaw_correct( db_forward(1500), kp_steer=1.2, max_speed_dps=800, min_speed_dps=600, accel_deg=800, decel_deg=800 )
#     return


# @register
# async def mission_J():
#     print("Placeholder")
#     return

