# LEGO slot:0 autostart

default_mission = 'E'    # can be 'A', 'B', ... or -1 for auto

# from ast import Add

# from os import sync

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
# FLL Missions: Bot movements demonstration 
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------

@register
async def mission_group_A():
    print("BioGlowMissionNames: FlipTheRock_ReachingRoots")
    print("BotLaunchOffset: Left_22cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    await mission_flip_the_rock()
    # await mission_reaching_roots()
    return 0


# ------------------------------------------------------------
# Mission: B
# ------------------------------------------------------------
@register
async def mission_group_B():
    print("Mission B")
    print("BioGlowMissionNames: Research Platform and Tangled")
    print("BotLaunchOffset: Left_22cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    await mission_research_platform_approach()
    #  await mission_research_platform_tangled_mission()
    return 0


# ------------------------------------------------------------
# Mission: C
# ------------------------------------------------------------
@register
async def mission_group_C():
    print("Mission C")
    print("BioGlowMissionNames:Exploding Seeds")
    print("BotLaunchOffset: Left_22cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    await mission_exploding_seeds()
    return 0


# ------------------------------------------------------------
# Mission: D
# ------------------------------------------------------------
@register
async def mission_group_D():
    print("Mission D")
    print("BioGlowMissionNames:Drone Survey")
    print("BotLaunchOffset: Left_22cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")
    await mission_drone_survey()
    await mission_return_to_right_base()
    return 0


# ------------------------------------------------------------
# Mission: E
# ------------------------------------------------------------
@register
async def mission_group_E():
    print("Mission E")
    print("BioGlowMissionNames:Forest Elder")
    print("BotLaunchOffset: Right_30cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")
    print("Arms Movement Test")

    await mission_forest_elder_support_tie()
    await mission_forest_elder_cane()
    await mission_leaf_cutter_frenzy()
    await mission_leaf_cutter_return_home()

    # TBD once everything works
    # await mission_humongous_fungus()

    return 0

# ------------------------------------------------------------
# Mission: F
# ------------------------------------------------------------
@register
async def mission_group_F():
    print("Mission F")
    print("BioGlowMissionNames:Forest Elder Seed / Window Seed")
    print("BotLaunchOffset: Right_30cm")

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=80, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-45", MaxSpeedPercent=10, MinSpeedPercent=10, 
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=300, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)

    # disengage secondary arm down 60 degrees
    primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-60, SecondaryByDeg=0, MaxSpeedPercent=20, MinSpeedPercent=20,
        AccelDegPerSec2=2000, PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_arm)
    await runloop.sleep_ms(50)

    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-250, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(10)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45", MaxSpeedPercent=10, MinSpeedPercent=10, 
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=60, SecondaryByDeg=0, MaxSpeedPercent=20, MinSpeedPercent=20,
        AccelDegPerSec2=2000, PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_arm)
    await runloop.sleep_ms(50)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=450, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45", MaxSpeedPercent=10, MinSpeedPercent=10, 
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-60, SecondaryByDeg=0, MaxSpeedPercent=20, MinSpeedPercent=20,
        AccelDegPerSec2=2000, PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_arm)
    await runloop.sleep_ms(50)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-45", MaxSpeedPercent=10, MinSpeedPercent=10, 
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-450, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(10)

    return 0


# ------------------------------------------------------------
# Mission: G
# ------------------------------------------------------------



@register
async def mission_group_G():
    print("Mission G")
    print("BioGlowMissionNames:WindowToThePast")
    print("BotLaunchOffset: 12 boxes from right wall")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")
    
    # spiky seed mission  
    
    # Initial forward drive to approach the target area
    
    forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=225,  TargetYaw="Keep",
        MaxSpeedPercent=20, TimeoutMs=2000,  StopMode="Brake"
    )
    await rig.drive.wait(forward)
    await runloop.sleep_ms(300)
    
    left_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw= "Add:-49.5",MaxSpeedPercent=20, 
        StopMode="Brake" 
    )
    await rig.drive.wait(left_turn)
    await runloop.sleep_ms(300)
    
    forward_ii = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=307,  TargetYaw="Keep",
            MaxSpeedPercent=20, TimeoutMs=2000,  StopMode="Brake"
        )
    await rig.drive.wait(forward_ii)
    await runloop.sleep_ms(300)
    
    # picking up the seed   
        
    prim_motor = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=60, SecondaryByDeg=0,
            MaxSpeedPercent=50, TimeoutMs=2000,  StopMode="hold"
        )
    await rig.arms.wait(prim_motor)
    await runloop.sleep_ms(300)

    # dropping off the seed 

    backwards = rig.drive.post(
                Action="DriveGyroDistance", DistanceMm=-315,  TargetYaw="Keep",
                MaxSpeedPercent=20, TimeoutMs=2000,  StopMode="Brake"
            )
    await rig.drive.wait(backwards)
    await runloop.sleep_ms(300)
    
    
    left_turn_ii = rig.drive.post(
            Action="TurnSpin", TargetYaw= "Add:-54.5", MaxSpeedPercent=20, 
            StopMode="Brake" 
        )
    await rig.drive.wait(left_turn_ii)
    await runloop.sleep_ms(500)
        
    forward_iii = rig.drive.post(
                    Action="DriveGyroDistance", DistanceMm=320,  TargetYaw="Keep",
                    MaxSpeedPercent=30, TimeoutMs=2000,  StopMode="Brake"
                )
    await rig.drive.wait(forward_iii)
    await runloop.sleep_ms(300)
    
    # getting us back home
    
    right_turn = rig.drive.post(
                Action="TurnSpin", TargetYaw= "Add:10", MaxSpeedPercent=20, 
                StopMode="Brake" 
            )
    await rig.drive.wait(right_turn)
    await runloop.sleep_ms(300)
            
    
    backwards_ii = rig.drive.post(
                    Action="DriveGyroDistance", DistanceMm=-350,  TargetYaw="Keep",
                    MaxSpeedPercent=20, TimeoutMs=2000,  StopMode="Brake"
                )
    await rig.drive.wait(backwards_ii)
    await runloop.sleep_ms(300) 

    return 0


# ------------------------------------------------------------
# Mission: H
# ------------------------------------------------------------
@register
async def mission_group_H():
    print("Mission H")
    print("BioGlowMissionNames:Unassigned")
    print("BotLaunchOffset: Left_?_?")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")
    return 0


# ------------------------------------------------------------
# Mission: I
# ------------------------------------------------------------
@register
async def mission_group_I():
    print("Unit Tests")

    await UnitTests()  # type: ignore
    
    return 0


# ------------------------------------------------------------
# Individual Missions
# ------------------------------------------------------------

async def mission_flip_the_rock():    
    # Home Base
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=100, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-45", MaxSpeedPercent=22,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)
    
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=260, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45", MaxSpeedPercent=22,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=3000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)
    
    # Line up with Flip the rock mission
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=170, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    # Reverse and leave the attachment at the mission
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-170, TargetYaw="Keep",
        MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(50)


    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-170, TargetYaw="Keep",
        MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(50)

    return 0


async def mission_reaching_roots():
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:90", MaxSpeedPercent=22,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=160, TargetYaw="Keep",
        MaxSpeedPercent=60, MinSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-91", MaxSpeedPercent=20, MinSpeedPercent=20,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)    

    # begin approach Reaching Roots mission
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=660, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    # Execute the mission
    # 2. rotate arm to flip roots
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-720, SecondaryByDeg=0, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0,
        MaxSpeedPercent=70, AccelDegPerSec2=900, SettleMotorDeg=1, TimeoutMs=10000, StopMode="Break"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)


    # Backup to home
    # begin approach Reaching Roots mission
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-130, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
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
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=400, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)
    return 0


async def mission_research_platform_approach():
    # 1. Forward drive with obstacle stop
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=610.054764576,  TargetYaw="Keep",
        MaxSpeedPercent=60, MinSpeedPercent=60, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)
            
    # 2. Turn right
    right_spin_turn = rig.drive.post(
            Action="TurnSpin",  TargetYaw="Add:90",
            MaxSpeedPercent=20, MinSpeedPercent=20,  SettleDeg=0.6, SettleMs=100,  TimeoutMs=5000,
            StopMode="Brake"
        )
    await rig.drive.wait(right_spin_turn)
    await runloop.sleep_ms(50)
    
    # 3. Forward drive
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=205,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=40, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)
    
    # 4. Turn left
    left_spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-90",
        MaxSpeedPercent=20, MinSpeedPercent=20,  SettleDeg=0.6,  SettleMs=100,
        TimeoutMs=5000, StopMode="Brake"
    )
    await rig.drive.wait(left_spin_turn)
    await runloop.sleep_ms(50)

    # reverse
    # reverse drive
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-60,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=40, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )    
    position_arms = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-360, MaxSpeedPercent=40, MinSpeedPercent=40,
        TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(position_arms)
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(50)

    # 5. Forward drive
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=105,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=40, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    await mission_research_platform_tangled_mission()
    
    # 7. Turn right
    spin_turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:90",
        MaxSpeedPercent=22, MinSpeedPercent=22, SettleDeg=0.6,
        SettleMs=100,TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_right)
    await runloop.sleep_ms(50)

    # reverse drive
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-160,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=40, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(50)

    # Turn left
    spin_turn_left = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-60",
        MaxSpeedPercent=22, MinSpeedPercent=22, SettleDeg=0.6,
        SettleMs=100,TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_left)
    await runloop.sleep_ms(50)
    
    # 8. Reverse drive with obstacle stop
    drive_home = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-600,  TargetYaw="Keep",
        MaxSpeedPercent=80, MinSpeedPercent=80, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    position_arms = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=280, SecondaryByDeg=400, MaxSpeedPercent=60, MinSpeedPercent=60, AccelDegPerSec2=900,
        TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(position_arms)
    await rig.drive.wait(drive_home)
    await runloop.sleep_ms(50)
    return 0


async def mission_research_platform_tangled_mission():
    # Secondary Arms spin to position for tangled
    secondary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=180, MaxSpeedPercent=40, MinSpeedPercent=40, 
        AccelDegPerSec2=900, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_arm)
    await runloop.sleep_ms(50)
    
    # reverse drive
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-80,  TargetYaw="Keep",
        MaxSpeedPercent=30, MinSpeedPercent=30, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(50)
    
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=75,  TargetYaw="Keep",
        MaxSpeedPercent=30, MinSpeedPercent=30, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)



    # 6. Lift research platform
    lift_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-530, SecondaryByDeg=0, MaxSpeedPercent=20, AccelDegPerSec2=900,
        TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(lift_primary_arm)
    await runloop.sleep_ms(100)
    
    lower_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=270, SecondaryByDeg=0, MaxSpeedPercent=20, AccelDegPerSec2=900,
        TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(lower_primary_arm)
    await runloop.sleep_ms(50)

    # Secondary Arms spin to position for tangled
    secondary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-180, MaxSpeedPercent=40, MinSpeedPercent=40, 
        AccelDegPerSec2=900, TimeoutMs=4000,  StopMode="Brake"
    )
    # reverse drive
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-50,  TargetYaw="Keep",
        MaxSpeedPercent=30, MinSpeedPercent=30, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.arms.wait(secondary_arm)
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(50)
    return 0


async def mission_exploding_seeds():
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    # 1. lift arms for position
    primary_lift = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-20, SecondaryByDeg=0, MaxSpeedPercent=40, 
        MinSpeedPercent=40, AccelDegPerSec2=900, TimeoutMs=3000,  StopMode="Break"
    )
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", 
        DistanceMm=5, TargetYaw="Keep", MaxSpeedPercent=40, MinSpeedPercent=40,
        AccelDegPerSec2=900, DecelDegPerSec2=900, YawKp=1.2, YawKd=0.15, TimeoutMs=2000,
        StopMode="Brake", Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.arms.wait(primary_lift)
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(10)

    launch_heading_deg = rig.sensors.yawDeg() / 10.0
    approach_heading_deg = launch_heading_deg + 46
    final_heading_deg = launch_heading_deg + 92

    # Turn to the right
    turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw=approach_heading_deg, MaxSpeedPercent=22, MinSpeedPercent=20,
        FineMinTurnCommandPercent=4, FineMaxTurnCommandPercent=5,
        PrecisionMinTurnCommandPercent=4, PrecisionMaxTurnCommandPercent=5,
        SettleDeg=2.0, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(turn_right)
    await runloop.sleep_ms(50)

    # Forward gyro drive with obstacle stop
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=270, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        AccelDegPerSec2=900, DecelDegPerSec2=900, YawKp=1.2, YawKd=0.15,
        TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(50)

    # raise arm up
    Arm_up = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-85, SecondaryByDeg=0, MaxSpeedPercent=40, MinSpeedPercent=20,
        AccelDegPerSec2=900, TimeoutMs=8000,  StopMode="Brake"
    )
    await rig.arms.wait(Arm_up)
    await runloop.sleep_ms(50)

    # Reverse gyro drive
    drive_reverse = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-200, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        AccelDegPerSec2=800, DecelDegPerSec2=800,  YawKp=1.2, YawKd=0.15,
        TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": False, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(drive_reverse)
    await runloop.sleep_ms(50)

    spin_turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:30",
        MaxSpeedPercent=22, MinSpeedPercent=22, SettleDeg=2,
        SettleMs=100,TimeoutMs=5000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_right)
    await runloop.sleep_ms(50)

    # Reverse gyro drive
    drive_reverse = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-180, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        AccelDegPerSec2=800, DecelDegPerSec2=800,  YawKp=1.2, YawKd=0.15,
        TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": False, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(drive_reverse)
    await runloop.sleep_ms(50)


    return 0 #seperate the sessions

    pivot_turn_left = rig.drive.post(
        Action="TurnPivot", Side="Left", TargetYaw=final_heading_deg, TurnKp=0.70, TurnKd=0.03,
        MaxSpeedPercent=42, MinSpeedPercent=13, MinTurnCommandPercent=10,
        FineMinTurnCommandPercent=10, FineMaxTurnCommandPercent=12,
        PrecisionMinTurnCommandPercent=10, PrecisionMaxTurnCommandPercent=12,
        SettleDeg=2.0, SettleMs=100, TimeoutMs=5500, StopMode="Brake"
    )
    await rig.drive.wait(pivot_turn_left)
    await runloop.sleep_ms(10)

    # End of exploding seeds mission, go drone survey mission
    return 0


async def mission_drone_survey():
    # Forward drive
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=500,  TargetYaw="Keep",
        MaxSpeedPercent=20, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(50)

    # turn left 30 degrees
    pivot_turn_left = rig.drive.post(
        Action="TurnPivot", Side="Left", TargetYaw="Add:-20", TurnKp=0.70, TurnKd=0.03,
        MaxSpeedPercent=20, MinSpeedPercent=20, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(pivot_turn_left)
    await runloop.sleep_ms(10)

    # Forward drive
    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=20,  TargetYaw="Keep",
        MaxSpeedPercent=30, MinSpeedPercent=30, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(10)

    # turn left 30 degrees
    pivot_turn_left = rig.drive.post(
        Action="TurnPivot", Side="Left", TargetYaw="Add:-30", TurnKp=0.70, TurnKd=0.03,
        MaxSpeedPercent=20, MinSpeedPercent=10, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(pivot_turn_left)
    await runloop.sleep_ms(10)

    # turn right
    spin_turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:50",
        MaxSpeedPercent=20, MinSpeedPercent=10, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn_right)
    await runloop.sleep_ms(10)
    return 0


async def mission_return_to_right_base():
    # Reverse gyro drive
    drive_reverse = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-400, TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=40, AccelDegPerSec2=800, DecelDegPerSec2=800,
        YawKp=1.2, YawKd=0.15, TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(drive_reverse)
    await runloop.sleep_ms(10)

    # turn left
    turn_left = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-90",
        MaxSpeedPercent=20, MinSpeedPercent=20, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(turn_left)
    await runloop.sleep_ms(10)

    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=140, TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=40, AccelDegPerSec2=800, DecelDegPerSec2=800,
        YawKp=1.2, YawKd=0.15, TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(10)

    # turn right
    turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:90",
        MaxSpeedPercent=20, MinSpeedPercent=20, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(turn_right)
    await runloop.sleep_ms(10)

    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=1000, TargetYaw="Keep",
        MaxSpeedPercent=90, MinSpeedPercent=90, AccelDegPerSec2=800, DecelDegPerSec2=800,
        YawKp=1.2, YawKd=0.15, TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(10)

    # turn right
    turn_right = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45",
        MaxSpeedPercent=20, MinSpeedPercent=20, SettleDeg=1, SettleMs=100, TimeoutMs=4000, StopMode="Brake"
    )
    await rig.drive.wait(turn_right)
    await runloop.sleep_ms(10)

    drive_forward = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=250, TargetYaw="Keep",
        MaxSpeedPercent=70, MinSpeedPercent=70, AccelDegPerSec2=800, DecelDegPerSec2=800,
        YawKp=1.2, YawKd=0.15, TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(drive_forward)
    await runloop.sleep_ms(10)

    return 0


async def mission_forest_elder_support_tie():
    # Home Base
    # move robot position right before ring with arm locked
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=420, TargetYaw="Keep",
        MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
    )
    position_arms = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-170, SecondaryByDeg=150, MaxSpeedPercent=80, MinSpeedPercent=80,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(position_arms)
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)

    # release primary arm
    primary_release = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=170, SecondaryByDeg=0, MaxSpeedPercent=100, MinSpeedPercent=100,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_release)
    await runloop.sleep_ms(10)
    
    # angle of approach to the ring
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:4", MaxSpeedPercent=5, SettleDeg=0.6, SettleMs=100, TimeoutMs=1000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(10)

    # approach the ring
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=96, TargetYaw="Keep", MaxSpeedPercent=50, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)

    # lock primary arm to secure the ring
    primary_lock = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-130, SecondaryByDeg=0, MaxSpeedPercent=10, MinSpeedPercent=10,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_lock)
    await runloop.sleep_ms(10)
    
    # move back from the the ring
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-160, TargetYaw="Keep", MaxSpeedPercent=30, TimeoutMs=2000, StopMode="Brake"
    )
    # release primary arm simultaneously
    primary_release = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=60, SecondaryByDeg=0, MaxSpeedPercent=10, MinSpeedPercent=10,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await rig.arms.wait(primary_release)
    await runloop.sleep_ms(10)

    # release primary arm to drop the ring
    primary_release = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=90, SecondaryByDeg=0, MaxSpeedPercent=4, MinSpeedPercent=4,
        PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(primary_release)
    await runloop.sleep_ms(10)

    # fix angle as move away from the ring
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-3", MaxSpeedPercent=5, SettleDeg=0.6, SettleMs=100, TimeoutMs=1000, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(10)
    return 0


async def mission_forest_elder_cane():
    # move back from the the ring
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-50, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(10)


    # turn left
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-45", MaxSpeedPercent=22, SettleDeg=1, SettleMs=100, TimeoutMs=5500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)


    # move side
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=170, TargetYaw="Keep", MaxSpeedPercent=60, MinSpeedPercent=60, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    # turn right
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:45", MaxSpeedPercent=20, MinSpeedPercent=20, SettleDeg=0.8, SettleMs=100, TimeoutMs=5500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    # disengage secondary arm down 60 degrees
    secondary_disengage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-150, MaxSpeedPercent=40, MinSpeedPercent=40,
        AccelDegPerSec2=2000, PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_disengage)
    await runloop.sleep_ms(50)


    # move forward
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=180, TargetYaw="Keep", MaxSpeedPercent=75, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)
    
    # Due to frequent failures, implement this mission at the last
    # await mission_humongous_fungus()
    
    # turn right
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:80", MaxSpeedPercent=10, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)


    # move forward
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=100, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)


    # engage secondary arm to lift the object
    secondary_engage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=150, MaxSpeedPercent=80, MinSpeedPercent=80,
        AccelDegPerSec2=2000, PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_engage)
    await runloop.sleep_ms(100)


async def mission_humongous_fungus():

    #turn right 20 degrees
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:10", MaxSpeedPercent=10, SettleDeg=1, SettleMs=10, TimeoutMs=4500, StopMode="Brake"
    )   
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    # engage secondary arm to lift the object
    secondary_engage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=150, MaxSpeedPercent=75, MinSpeedPercent=70,
        AccelDegPerSec2=1000, PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_engage)
    await runloop.sleep_ms(50)
    
    # disengage secondary arm down 60 degrees
    secondary_disengage = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-150, MaxSpeedPercent=40, MinSpeedPercent=40,
        AccelDegPerSec2=2000, PrimaryGearRatio=1.8, TimeoutMs=10000,  StopMode="Brake"
    )
    await rig.arms.wait(secondary_disengage)
    await runloop.sleep_ms(50)
    return 0


async def mission_leaf_cutter_frenzy():
    # move reverse
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-80, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(10)

    #spin right
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-20", MaxSpeedPercent=10, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)
    
    # drive reverse
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-60, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(10)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-130", MaxSpeedPercent=10, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)
    
    # move forward 
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=220, TargetYaw="Keep", MaxSpeedPercent=40, MinSpeedPercent=40,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)
    
    #turn left
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-60", MaxSpeedPercent=10, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    # move reverse
    reverse_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-260, TargetYaw="Keep", MaxSpeedPercent=20, MinSpeedPercent=20,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(10)

async def mission_leaf_cutter_return_home():
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=20, TargetYaw="Keep", MaxSpeedPercent=50, MinSpeedPercent=50,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)

    #turn right
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-95", MaxSpeedPercent=10, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=800, TargetYaw="Keep", MaxSpeedPercent=80, MinSpeedPercent=80,
        TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(10)



# Start the robot only after all mission functions have been registered.
print("BOOT MISSIONS REGISTERED count={}".format(len(MISSIONS)))
from platform.runloop_app import *


# end of programs