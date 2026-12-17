# LEGO slot:0 autostart

default_mission = 'E'    # can be 'A', 'B', 'C' ... or -1 for auto

from platform.testcode import *
from platform.missions_mgr import *

from hub import light_matrix

# ------------------------------------------------------------
# MISSIONS
# ------------------------------------------------------------

# BIOGLOW mission reference:
# 01 - Drone Survey
#      Drone off the mat: 20
#      LiDAR map flipped; scan marker in survey area: +10
# 02 - Exploding Seeds
#      Each seed released from the stalk: 10 each
# 03 - Flip the Rock
#      Research flag lowered: 20
#      Rock returned to its starting position: +10
# 04 - Lucky Leaves
#      First leaf removed from the nest: 10
#      Second leaf removed with katydid at its start: +20
#      Katydid outside its habitat makes this mission worth 0.
# 05 - Reaching Roots
#      Plant root partly extended: 10 OR fully extended: 20
# 06 - Leafcutter Frenzy
#      Ant at nest and leaf fragments inside: 10 per fragment
# 07 - Humongous Fungus
#      Mycelium fully extended: 20
#      Connection to opposing team's fully extended root: +10 (up to two)
# 08 - Tangled
#      Vine touching the mat: 30
# 09 - Research Platform
#      Research platform raised: 10
#      Camera trap deployed: 10
#      Seed released from the tree: 10
# 10 - Fragile Microhabitats
#      Spider habitat still at its starting position: 10
#      Snail habitat still at its starting position: 10
# 11 - Window to the Past
#      Root cover lowered to the mat: 20
# 12 - Forest Elder
#      Cane raised against the tree: 20
#      Support tie around the post: 10
# 13 - Keystone Species
#      Keystone species on platform and young trees raised: 30
# 14 - Seeds of Renewal
#      Seeds inside the replantation station: 5 each
#      Each contained seed also touching the mat: +5 each
# 15 - Biocentric Architecture
#      Nesting canopy raised: 10
#      Garden skylight fully inserted: 10
#      Compost hatch fully opened to the mat: 10
#      Dock's greatest ecological need completed: +10 (one bonus maximum)

# ------------------------------------------------------------
# Mission: A
# ------------------------------------------------------------

@register
async def mission_group_A():
    print("Mission A")
    print("BioGlowMissionNames: Research Platform and Tangled")
    print("BotLaunchOffset: Left_22cm")
    # Tested 9/10 PASS 11/21

    await mission_research_platform_approach()
    await mission_research_platform_tangled_mission()
    await mission_research_platform_drop_seed(skip=True) # Skip this mission by passing 'skip=True'
    await mission_research_platform_head_home()
    return 0

# ------------------------------------------------------------
# Mission: B
# ------------------------------------------------------------
@register
async def mission_group_B():
    print("Mission B")
    print("BioGlowMissionNames: FlipTheRock_ReachingRoots")
    print("BotLaunchOffset: Left_22cm")

    await mission_flip_the_rock()
    await mission_reaching_roots(skip=True) # Skip this mission by passing 'skip=True'
    return 0


# ------------------------------------------------------------
# Mission: C
# ------------------------------------------------------------
@register
async def mission_group_C():
    print("Mission C")
    print("BioGlowMissionNames:Exploding Seeds")
    print("BotLaunchOffset: Left_22cm")

    await mission_exploding_seeds()
    await mission_drone_survey()
    return 0


# ------------------------------------------------------------
# Mission: D
# ------------------------------------------------------------
@register
async def mission_group_D():
    print("Mission D")
    print("BioGlowMissionNames:Forest Elder")
    print("BotLaunchOffset: Right_28cm")

    await mission_forest_elder_support_tie()
    await mission_forest_elder_cane()
    await mission_leaf_cutter_frenzy()
    await mission_window2past_rootcover()
    await mission_humongous_fungus()

    
    # await mission_window2past_seed()
    # await mission_forest_elder_seed()

    return 0


# ------------------------------------------------------------
# Mission: E
# ------------------------------------------------------------
@register
async def mission_group_E():
    print("Mission E")
    print("BioGlowMissionNames:Forest Elder")
    print("BotLaunchOffset: Right_28cm")

    # rotate arm to flip roots
    rotate_primary = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-180,
        MaxSpeedPercent=100, MinSpeedPercent=75, TimeoutMs=2000, StopMode="Break"
    )
    await rig.arms.wait(rotate_primary)
    await runloop.sleep_ms(20)

    # rotate arm to flip roots
    rotate_primary = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=180,
        MaxSpeedPercent=100, MinSpeedPercent=75, TimeoutMs=2000, StopMode="Break"
    )
    await rig.arms.wait(rotate_primary)
    await runloop.sleep_ms(20)

    return 0

# ------------------------------------------------------------
# Mission: F
# ------------------------------------------------------------
# @register
# async def mission_group_F():
#     print("Mission F")
#     print("BioGlowMissionNames:Unassigned")
#     return 0

# ------------------------------------------------------------
# Mission: G
# ------------------------------------------------------------
# @register
# async def mission_group_G():
#     print("Mission G")
#     print("BioGlowMissionNames:Unassigned")
#     return 0

# ------------------------------------------------------------
# Mission: H
# ------------------------------------------------------------
# @register
# async def mission_group_H():
#     print("Mission H")
#     print("BioGlowMissionNames:Unassigned")
#     return 0

# ------------------------------------------------------------
# Mission: I
# ------------------------------------------------------------
# @register
# async def mission_group_I():
#     print("Unit Tests")
#     await UnitTests()  # type: ignore    
#     return 0

# ------------------------------------------------------------
# Individual Missions
# ------------------------------------------------------------

'''
Flip the Rock Mission
'''
async def mission_flip_the_rock():    
    # approach the rock step1
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=100, TargetYaw="Keep",
        MaxSpeedPercent=60, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    # approach the rock, step2
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-45", MaxSpeedPercent=25,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)

    # approach the rock, step3
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=255, TargetYaw="Keep",
        MaxSpeedPercent=60, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    # approach the rock, step4
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45", MaxSpeedPercent=22,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=3000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)
    
    # approach the rock, step5
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=170, TargetYaw="Keep",
        MaxSpeedPercent=80, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    return 0

'''
Reaching Roots Mission
'''
async def mission_reaching_roots(skip=False):
    if skip:
        # Reverse and leave the attachment at the mission
        reverse_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=-400, TargetYaw="Keep",
            MaxSpeedPercent=100, MinSpeedPercent=90, TimeoutMs=2000, StopMode="Hold"
        )
        await rig.drive.wait(reverse_drive)
        await runloop.sleep_ms(40)
    else:
        # Reverse and leave the attachment at the mission
        reverse_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=-170, TargetYaw="Keep",
            MaxSpeedPercent=80, TimeoutMs=2000, StopMode="Hold"
        )
        await rig.drive.wait(reverse_drive)
        await runloop.sleep_ms(40)

        # initial turn to approach the roots
        spin_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:90", MaxSpeedPercent=25,
            SettleDeg=0.6, SettleMs=150, TimeoutMs=6000, StopMode="Brake"
        )
        await rig.drive.wait(spin_turn)
        await runloop.sleep_ms(40)

        # drive forward to approach the roots
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=150, TargetYaw="Keep",
            MaxSpeedPercent=60, TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(40)

        # turn to align with the roots
        spin_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:-90", MaxSpeedPercent=25, 
            SettleDeg=0.6, SettleMs=150, TimeoutMs=6000, StopMode="Brake"
        )
        await rig.drive.wait(spin_turn)
        await runloop.sleep_ms(40)    

        # head to roots
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=620, TargetYaw="Keep",
            MaxSpeedPercent=80, TimeoutMs=2000,  StopMode="Brake"
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(40)

        # rotate arm to flip roots
        rotate_primary = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=540, SecondaryByDeg=0,
            MaxSpeedPercent=100, TimeoutMs=10000, StopMode="Hold"
        )
        await rig.arms.wait(rotate_primary)
        await runloop.sleep_ms(40)

        # head home base
        reverse_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=-90, TargetYaw="Keep", MaxSpeedPercent=60,
            TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(reverse_drive)
        await runloop.sleep_ms(50)
        
        spin_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:-90", MaxSpeedPercent=22,
            SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
        )
        await rig.drive.wait(spin_turn)
        await runloop.sleep_ms(50)    

        # approach home base
        rotate_primary = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=-810, SecondaryByDeg=0, PrimaryGearRatio=1.8,
            MaxSpeedPercent=10, TimeoutMs=10000, StopMode="Brake"
        )
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=400, TargetYaw="Keep",
            MaxSpeedPercent=60, TimeoutMs=2000, StopMode="Hold"
        )
        await rig.arms.wait(rotate_primary)
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(50)

    return 0


'''
Research Platform Approach
'''
async def mission_research_platform_approach():
    # 1. Forward drive with obstacle stop
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=610,  TargetYaw="Keep",
        MaxSpeedPercent=75, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(30)
            
    # 2. Turn right
    right_spin_turn = rig.drive.post(
        Action="TurnSpin",  TargetYaw="Add:80",
        MaxSpeedPercent=25,  SettleDeg=0.6, SettleMs=150,  TimeoutMs=5000, StopMode="Brake"
    )
    await rig.drive.wait(right_spin_turn)
    await runloop.sleep_ms(30)
    
    # 3. Forward drive
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=258,  TargetYaw="Keep",
        MaxSpeedPercent=75, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(30)
    
    # 4. Turn left
    left_spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-82",
        MaxSpeedPercent=25, SettleDeg=0.6,  SettleMs=150, TimeoutMs=5000, 
        StopMode="Brake"
    )
    await rig.drive.wait(left_spin_turn)
    await runloop.sleep_ms(30)

    # reverse drive
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-60,  TargetYaw="Keep",
        MaxSpeedPercent=40, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )    
    secondary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-360, MaxSpeedPercent=40, MinSpeedPercent=40,
        TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_arm)
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(30)

    # 5. Forward drive
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=120,  TargetYaw="Keep",
        MaxSpeedPercent=60, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(30)
    return 0


'''
function to handle the research platform liftingwhen tangled and maneuver it safely
'''
async def mission_research_platform_tangled_mission():
    # Secondary Arm, lift the vine
    secondary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=200, MaxSpeedPercent=40, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_arm)
    await runloop.sleep_ms(40)
    
    # Reverse drive to create space so vine falls freely
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-110,  TargetYaw="Keep",
        MaxSpeedPercent=50, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake"
    )
    secondary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-150, MaxSpeedPercent=30, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_arm)
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(40)

    # Forward drive to approach the lab
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=100,  TargetYaw="Keep",
        MaxSpeedPercent=50, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    # Lift research platform
    lift_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-500, SecondaryByDeg=0, MaxSpeedPercent=20, TimeoutMs=6000,  StopMode="Brake"
    )
    await rig.arms.wait(lift_primary_arm)
    await runloop.sleep_ms(40)
    return 0

'''
Function to drop seeds after handling the research platform 
'''
async def mission_research_platform_drop_seed(skip=False):
    if skip:
        return 0
    
    for i in range (6):  
        shake_f = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=9,  TargetYaw="Keep",
            MaxSpeedPercent=50, MinSpeedPercent=40, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Hold"
        )
        await rig.drive.wait(shake_f)
        await runloop.sleep_ms(10)  
    
        shake_b = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=-9,  TargetYaw="Keep",
            MaxSpeedPercent=50, MinSpeedPercent=40, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Hold"
        )
        await rig.drive.wait(shake_b)
        await runloop.sleep_ms(10) 


    return 0


'''
Function to head home after handling the research platform 
'''
async def mission_research_platform_head_home():
    # Lower primary arm and release the research platform
    lower_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=480, SecondaryByDeg=0, MaxSpeedPercent=30, TimeoutMs=10000, StopMode="Brake"
    )
    await rig.arms.wait(lower_primary_arm)
    await runloop.sleep_ms(40)

    # reverse drive, away from the research lab
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-113,  TargetYaw="Keep",
        MaxSpeedPercent=70, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(40)

    # Turn right
    spin_turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45",
        MaxSpeedPercent=50, SettleDeg=1, SettleMs=150,TimeoutMs=6000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_right)
    await runloop.sleep_ms(40)

    # reverse drive towards home base
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-800,  TargetYaw="Keep",
        MaxSpeedPercent=90, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(40)
    return 0


'''
Handles the sequence of actions to approach and interact with the exploding seeds mechanism.
'''
async def mission_exploding_seeds():
    # Forward drive
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=50,  TargetYaw="Keep",
        MaxSpeedPercent=50, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(30)
    
    # Spin turn right
    spin_turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45",
        MaxSpeedPercent=20, SettleDeg=0.8, SettleMs=150, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_right)
    await runloop.sleep_ms(10)
    
    # drop primary arm to be in position
    primary_drop = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=122, SecondaryByDeg=0, MaxSpeedPercent=40, 
        TimeoutMs=3000,  StopMode="Brake"
    )
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=277, TargetYaw="Keep", MaxSpeedPercent=75,
        YawKp=1.2, YawKd=0.15, TimeoutMs=2000, StopMode="Brake",
    )
    await rig.arms.wait(primary_drop)
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(30)
    
    # raise arm up
    primary_lift = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-50, SecondaryByDeg=0, MaxSpeedPercent=30, 
        TimeoutMs=2000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_lift)
    await runloop.sleep_ms(30)

    # raise arm up
    primary_lift = rig.arms.post(
       Action="ArmsSpinBy", PrimaryByDeg=-25, SecondaryByDeg=0, MaxSpeedPercent=10, 
        TimeoutMs=2000,  StopMode="Brake"
    )
    
    # Reverse gyro drive
    drive_reverse = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-10, TargetYaw="Keep", MaxSpeedPercent=10, YawKp=1.2, YawKd=0.15,
        TimeoutMs=2000, StopMode="Brake",
    )
    await rig.arms.wait(primary_lift)
    await rig.drive.wait(drive_reverse)
    await runloop.sleep_ms(30)
    
    # Reverse gyro drive
    drive_reverse = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-280, TargetYaw="Keep", MaxSpeedPercent=50, YawKp=1.2, YawKd=0.15,
        TimeoutMs=2000, StopMode="BBrake 1",
    )
    await rig.drive.wait(drive_reverse)
    await runloop.sleep_ms(30)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:44",
        MaxSpeedPercent=25, SettleDeg=0.6, SettleMs=150,TimeoutMs=5000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    return 0

'''
Drone Survey Mission
'''
async def mission_drone_survey():
    # raise arm up
    primary_lift = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-73, SecondaryByDeg=0, MaxSpeedPercent=30, 
        TimeoutMs=2000,  StopMode="Brake"
    )
    # Forward drive
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=550,  TargetYaw="Keep",
        MaxSpeedPercent=50, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.arms.wait(primary_lift)
    await rig.drive.wait(drive_forward) 
    await runloop.sleep_ms(30)


    # reverse drive
    drive_backward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-67,  TargetYaw="Keep",
        MaxSpeedPercent=80, MinSpeedPercent=60, YawKp=1.2, YawKd=0.15,  TimeoutMs=1000,  StopMode="Brake",
    )
    await rig.drive.wait(drive_backward)
    await runloop.sleep_ms(30)
    
    pivot_turn_left = rig.drive.post(
        Action="TurnPivot", Side="Left", TargetYaw="Add:-90", TurnKp=0.70, TurnKd=0.03,
        MaxSpeedPercent=15, SettleDeg=1, SettleMs=150, TimeoutMs=4000, StopMode="Brake"
    )
    await rig.drive.wait(pivot_turn_left)
    await runloop.sleep_ms(30)
    
    # Forward drive
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=140,  TargetYaw="Keep",
        MaxSpeedPercent=50, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(drive_forward) 
    await runloop.sleep_ms(30)
    
    pivot_turn_right = rig.drive.post(
        Action="TurnPivot", Side="Right", TargetYaw="Add:90", TurnKp=0.70, TurnKd=0.03,
        MaxSpeedPercent=15, SettleDeg=1, SettleMs=150, TimeoutMs=4000, StopMode="Brake"
    )
    await rig.drive.wait(pivot_turn_right)
    await runloop.sleep_ms(30)
    
    # Forward drive
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=1500,  TargetYaw="Keep",
        MaxSpeedPercent=100, MinSpeedPercent=90, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(drive_forward) 
    await runloop.sleep_ms(30)
    


    return 0

    # turn left
    pivot_turn_left = rig.drive.post(
        Action="TurnPivot", Side="Left", TargetYaw="Add:-15", TurnKp=0.70, TurnKd=0.03,
        MaxSpeedPercent=25, SettleDeg=1, SettleMs=150, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(pivot_turn_left)
    await runloop.sleep_ms(40)

    # Forward drive
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=100,  TargetYaw="Keep",
        MaxSpeedPercent=50, YawKp=1.2, YawKd=0.15,  TimeoutMs=4500,  StopMode="Brake",
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(40)

    # turn left
    pivot_turn_left = rig.drive.post(
        Action="TurnPivot", Side="Left", TargetYaw="Add:-20", TurnKp=0.70, TurnKd=0.03,
        MaxSpeedPercent=40, SettleDeg=1, SettleMs=150, TimeoutMs=3000, StopMode="Brake"
    )
    await rig.drive.wait(pivot_turn_left)
    await runloop.sleep_ms(10)

    # turn right
    spin_turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:20",
        MaxSpeedPercent=20, SettleDeg=4, SettleMs=150, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_right)
    await runloop.sleep_ms(10)

    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-200,  TargetYaw="Keep",
        MaxSpeedPercent=100, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(40)

    # turn right
    spin_turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:15",
        MaxSpeedPercent=20, SettleDeg=4, SettleMs=150, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_right)
    await runloop.sleep_ms(10)

    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-700,  TargetYaw="Keep",
        MaxSpeedPercent=100, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(40)

    return 0


'''
Navigate Forest Elder and place the tie around it
'''
async def mission_forest_elder_support_tie():
    # Home Base
    # move robot position right before ring with arm locked
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=420, TargetYaw="Keep",
        MaxSpeedPercent=75, MinSpeedPercent=50, TimeoutMs=2000, StopMode="Brake"
    )
    position_arms = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-170, SecondaryByDeg=180, 
        MaxSpeedPercent=100, MinSpeedPercent=75, TimeoutMs=3000,  StopMode="Brake"
    )
    await rig.arms.wait(position_arms)
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(30)

    # release primary arm
    primary_release = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=170, SecondaryByDeg=0, MaxSpeedPercent=100, MinSpeedPercent=75,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )    
    # angle of approach to the ring
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:4", MaxSpeedPercent=20, SettleDeg=0.6, SettleMs=100, 
        TimeoutMs=1000, StopMode="Brake"
    )
    await rig.arms.wait(primary_release)
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(30)

    # approach the ring
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=90, TargetYaw="Keep", MaxSpeedPercent=75, MinSpeedPercent=50, 
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(30)

    # lock primary arm to secure the ring
    primary_lock = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-150, SecondaryByDeg=0, MaxSpeedPercent=20,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_lock)
    await runloop.sleep_ms(30)
    
    # move back from the the ring
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-150, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=25, 
        TimeoutMs=2000, StopMode="Brake"
    )
    # release primary arm simultaneously
    primary_release = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=60, SecondaryByDeg=0, MaxSpeedPercent=20,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await rig.arms.wait(primary_release)
    await runloop.sleep_ms(30)

    # release primary arm to drop the ring
    primary_release = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=90, SecondaryByDeg=0, MaxSpeedPercent=10, 
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_release)
    await runloop.sleep_ms(30)

    # fix angle as move away from the ring
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-3", MaxSpeedPercent=20, SettleDeg=0.6, SettleMs=100, TimeoutMs=1000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(10)
    return 0

'''
Mission: Forest Elder Cane, Objective: Lift the cane 
'''
async def mission_forest_elder_cane():
    # move back from the the ring
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-50, TargetYaw="Keep", MaxSpeedPercent=75, MaxSpeedPercent=50, 
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(30)

    # turn left
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-45", MaxSpeedPercent=25, SettleDeg=1, SettleMs=100, 
        TimeoutMs=6000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(30)

    # move side
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=170, TargetYaw="Keep", MaxSpeedPercent=75, MinSpeedPercent=40,
        TimeoutMs=2000, StopMode="Brake"
    )
    position_arms = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-170, SecondaryByDeg=0, MaxSpeedPercent=80,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(position_arms)    
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(30)

    # turn right
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45", MaxSpeedPercent=20, SettleDeg=0.8, SettleMs=150, 
        TimeoutMs=3000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(30)

    # move forward
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=200, TargetYaw="Keep", MaxSpeedPercent=70, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(30)

    
    # turn right 78 deg
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:78", MaxSpeedPercent=50, SettleDeg=0.6, SettleMs=150, 
        TimeoutMs=4000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(30)
    
    
    # disengage secondary arm down 60 degrees
    secondary_drop = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-180, MaxSpeedPercent=60,
        PrimaryGearRatio=1.8, TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.arms.wait(secondary_drop)
    await runloop.sleep_ms(30)
    

    # move forward
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=100, TargetYaw="Keep", MaxSpeedPercent=75, MinSpeedPercent=50, 
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(30)

    # engage secondary arm to lift the object
    secondary_engage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=90, MaxSpeedPercent=100, 
        PrimaryGearRatio=1.8, TimeoutMs=2000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_engage)
    await runloop.sleep_ms(100)
    
   # Lower secondary arm to not get stuck on leaves
    secondary_engage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-25, MaxSpeedPercent=100, 
        PrimaryGearRatio=1.8, TimeoutMs=2000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_engage)
    await runloop.sleep_ms(100)
    return 0

'''
Mission: Leaf Cutter Frenzy, Objective: Navigate and leaf cutter frenzy and push the shaft
'''
async def mission_leaf_cutter_frenzy():
    # move reverse
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-80, TargetYaw="Keep", MaxSpeedPercent=75, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(40)

    # spin right
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-12", MaxSpeedPercent=25, SettleDeg=0.6, SettleMs=100, 
        TimeoutMs=2000, StopMode="Brake"
    )
   # Raise secondary arm back up to get out of way for upcoming missions
    secondary_engage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=25, MaxSpeedPercent=100, 
        PrimaryGearRatio=1.8, TimeoutMs=2000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_engage)
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)
    
    # drive reverse
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-100, TargetYaw="Keep", MaxSpeedPercent=75, MinSpeedPercent=50, 
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(40)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-115", MaxSpeedPercent=25, SettleDeg=0.6, SettleMs=150, 
        TimeoutMs=5000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)
    
    # move forward 
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=300, TargetYaw="Keep", MaxSpeedPercent=75, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)
    
    #turn left
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-80", MaxSpeedPercent=25, SettleDeg=0.6, SettleMs=150, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)

    # move reverse
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-280, TargetYaw="Keep", MaxSpeedPercent=25, TimeoutMs=2000, StopMode="Brake"
    )
    position_arms = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=170, SecondaryByDeg=0, MaxSpeedPercent=80,
        PrimaryGearRatio=1.8, TimeoutMs=4000,  StopMode="Hold"
    )
    await rig.arms.wait(position_arms)        
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(40)
    return 0

'''
Mission: Push down the window2past rootcover 
'''
async def mission_window2past_rootcover():
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=60, TargetYaw="Keep", MaxSpeedPercent=75, MinSpeedPercent=50, 
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    #turn right
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-95", MaxSpeedPercent=30, SettleDeg=0.6, SettleMs=150, 
        TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=215, TargetYaw="Keep", MaxSpeedPercent=80, MinSpeedPercent=50, 
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    #arm down
    arm_down = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-130, SecondaryByDeg=0, MaxSpeedPercent=60,
        PrimaryGearRatio=1.8, TimeoutMs=5000,  StopMode="Brake"
    )
    await rig.arms.wait(arm_down)
    await runloop.sleep_ms(40)
    return 0

'''
Mission: Humongous Fungus, Objective: Lift the Humongous Fungus using the secondary arm
'''
async def mission_humongous_fungus():    
    # turn left
    pivot_left = rig.drive.post(
        Action="TurnPivot", Side="Left", TargetYaw="Add:-132",
        MaxSpeedPercent=50, TurnKp=0.70, TurnKd=0.03, SettleDeg=0.6, SettleMs=150, 
        TimeoutMs=5000, StopMode="Brake"
    )
    await rig.drive.wait(pivot_left)
    await runloop.sleep_ms(40)

    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-190, TargetYaw="Keep", MaxSpeedPercent=80, MinSpeedPercent=50, 
        TimeoutMs=1000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(40)

    # disengage secondary arm down 60 degrees
    secondary_disengage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-80, MaxSpeedPercent=60,
        PrimaryGearRatio=1.8, TimeoutMs=5000,  StopMode="Brake"
    )
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=110, TargetYaw="Keep", MaxSpeedPercent=70, MinSpeedPercent=50, 
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await rig.arms.wait(secondary_disengage)
    await runloop.sleep_ms(40)

    # engage secondary arm to lift the object
    secondary_engage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=130, MaxSpeedPercent=100, MinSpeedPercent=98,
        PrimaryGearRatio=1.8, TimeoutMs=1000,  StopMode="Brake"
    )
    
    # lower secondary arm so it is clear of the object
    secondary_engage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-130, MaxSpeedPercent=100, MinSpeedPercent=95, AccelDegPerSec2=10000,
        PrimaryGearRatio=1.8, TimeoutMs=1000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_engage)
    await runloop.sleep_ms(40)    
    return 0

'''
Mission: Window2Past Seed, Objective: Approach the window2past mission and pick up the seed
(UNUSED)
'''
async def mission_window2past_seed():
    # approach window2past mission 
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=900, TargetYaw="Keep", MaxSpeedPercent=100, MinSpeedPercent=60, TimeoutMs=2000, StopMode="Brake"
    )
    # position the arm for picking up the seed
    primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=120, SecondaryByDeg=0, MaxSpeedPercent=10,
        AccelDegPerSec2=2000, TimeoutMs=5000, StopMode="Brake"
    )
    await rig.arms.wait(primary_arm)
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    if False:
        # adjust the arm to pick up the seed
        primary_arm = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=-60, SecondaryByDeg=0, MaxSpeedPercent=10, MinSpeedPercent=5,
            AccelDegPerSec2=2000, TimeoutMs=5000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_arm)
        await runloop.sleep_ms(40)

        # reverse slightly to clear the seed pickup area
        reverse_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=300, TargetYaw="Keep", MaxSpeedPercent=40,
            TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(reverse_drive)
        await runloop.sleep_ms(40)

    # Turn right to head home
    spin_turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:35",
        MaxSpeedPercent=50, SettleDeg=2, SettleMs=150,TimeoutMs=3000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_right)
    await runloop.sleep_ms(40)

    # reverse drive towards home base
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=600,  TargetYaw="Keep",
        MaxSpeedPercent=100, YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(40)
    return 0


'''
Mission: Forest Elder Seed, Objective: Approach the forest elder and pick up the seed
(UNUSED)
'''
async def mission_forest_elder_seed():
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:70", MaxSpeedPercent=20, MinSpeedPercent=10, SettleDeg=0.6, SettleMs=100, 
        TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=200, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-90", MaxSpeedPercent=20, MinSpeedPercent=10, SettleDeg=0.6, SettleMs=100, 
        TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=400, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:90", MaxSpeedPercent=20, MinSpeedPercent=10, SettleDeg=0.6, SettleMs=100, 
        TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(40)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=400, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(40)

    return 0

# Start the robot only after all mission functions have been registered.
print("REGISTERED MISSION GROUPS count={}".format(len(MISSIONS)))
from platform.runloop_app import *

# end of file