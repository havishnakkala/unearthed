# LEGO slot:0 autostart

default_mission = 'G'    # can be 'A', 'B', ... or -1 for auto

# from ast import Add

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
async def mission_A():
    global rig, log    
    await UnitTests() # type: ignore
    return


# ------------------------------------------------------------
# Mission: B
# ------------------------------------------------------------
@register
async def mission_B():
    print("Mission B")
    print("BioGlowMissionNames: FlipTheRock_ReachingRoots")
    print("BotLaunchOffset: Left_22cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")
    
    # Forward 10cm, Left 45, Forward 30cm
    # Right 45, Forward xx
    # Back up 12cm
    # Right 90, Forward 20cm
    # Left 90, Forward 80
    # w. Forward gyro drive with obstacle stop
    if True:
        lift_primary_arm = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=360, SecondaryByDeg=0, MaxSpeedPercent=100, AccelDegPerSec2=900,
            TimeoutMs=10000,  StopMode="Break"
        )
        await rig.arms.wait(lift_primary_arm)
        await runloop.sleep_ms(100)    
        return
    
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
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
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
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(reverse_drive)
    await runloop.sleep_ms(50)
    
    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:90", MaxSpeedPercent=22,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)

    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=155, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    spin_turn = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-88", MaxSpeedPercent=22,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(spin_turn)
    await runloop.sleep_ms(50)    

    # begin approach Reaching Roots mission
    forward_drive = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=600, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    # Execute the mission
    # 2. rotate arm to flip roots
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=720, SecondaryByDeg=0, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0,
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
        Action="DriveGyroDistance", DistanceMm=380, TargetYaw="Keep",
        MaxSpeedPercent=60,
        TimeoutMs=2000,
        StopMode="Brake"
    )
    await rig.drive.wait(forward_drive)
    await runloop.sleep_ms(50)

    return



# ------------------------------------------------------------
# Mission: C
# ------------------------------------------------------------
@register
async def mission_C():
    print("Mission C")
    print("BioGlowMissionNames: Reaching Roots and Lucky Leaves (Test)")
    print("BotLaunchOffset: Left_?_?")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    # 0. Calibrate arms to zero degrees
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)


    # 1. Move forward from base, position the arms
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=900,
        TargetYaw="Keep", MaxSpeedPercent=80, MinSpeedPercent=30,  AccelDegPerSec2=900, DecelDegPerSec2=900, 
        YawKp=1.2,  YawKd=0.15,  TimeoutMs=2000, StopMode="Brake",
        ObstacleStop={ "Enable": False,  "StopDistanceMm": 10, "ClosingSamples": 3, "ClosingToleranceMm": 5 },
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-90, SecondaryByDeg=0, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0,
        MaxSpeedPercent=40, AccelDegPerSec2=900, SettleMotorDeg=1, TimeoutMs=2000, StopMode="Hold"
    )
    await rig.arms.wait(a1)
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)


    # 2. rotate arm to flip roots
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-360, SecondaryByDeg=0, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0,
        MaxSpeedPercent=50, AccelDegPerSec2=900, SettleMotorDeg=1, TimeoutMs=3000, StopMode="Hold"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)


    # 3. Back up a bit
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-180,
        TargetYaw="Keep", MaxSpeedPercent=80, MinSpeedPercent=30,  AccelDegPerSec2=900, DecelDegPerSec2=900, 
        YawKp=1.2,  YawKd=0.15,  TimeoutMs=2000, StopMode="Brake",
        ObstacleStop={ "Enable": False,  "StopDistanceMm": 10, "ClosingSamples": 3, "ClosingToleranceMm": 5 },
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)


    # 4. Turn towards lucky leaves
    d1 = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-45", MaxSpeedPercent=40, MinSpeedPercent=0,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)


    # 5. Rotate arm to position for picking up lucky leaves
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-90, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0,
        MaxSpeedPercent=50, AccelDegPerSec2=900, SettleMotorDeg=1, TimeoutMs=3000, StopMode="Hold"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)


    # 6. Go close to the lucky leaves
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=100,
        TargetYaw="Keep", MaxSpeedPercent=80, MinSpeedPercent=30,  AccelDegPerSec2=900, DecelDegPerSec2=900, 
        YawKp=1.2,  YawKd=0.15,  TimeoutMs=2000, StopMode="Brake",
        ObstacleStop={ "Enable": False,  "StopDistanceMm": 10, "ClosingSamples": 3, "ClosingToleranceMm": 5 },
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)


    # 7. Rotate arm to pick up lucky leaves
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=40, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0,
        MaxSpeedPercent=50, AccelDegPerSec2=900, SettleMotorDeg=1, TimeoutMs=3000, StopMode="Hold"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)


    # 8. Back up a bit to drop leaves
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-100,
        TargetYaw="Keep", MaxSpeedPercent=80, MinSpeedPercent=30,  AccelDegPerSec2=900, DecelDegPerSec2=900, 
        YawKp=1.2,  YawKd=0.15,  TimeoutMs=2000, StopMode="Brake",
        ObstacleStop={ "Enable": False,  "StopDistanceMm": 10, "ClosingSamples": 3, "ClosingToleranceMm": 5 },
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-40, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0,
        MaxSpeedPercent=30, AccelDegPerSec2=900, SettleMotorDeg=1, TimeoutMs=3000, StopMode="Hold"
    )
    await rig.drive.wait(d1)
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)


    # 9. Turn to head home
    d1 = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:50", MaxSpeedPercent=40, MinSpeedPercent=0,
        SettleDeg=0.6, SettleMs=100, TimeoutMs=2000, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)


    # 10. Reverse drive towards the home base
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-700,
        TargetYaw="Keep", MaxSpeedPercent=80, MinSpeedPercent=30,  AccelDegPerSec2=900, DecelDegPerSec2=900, 
        YawKp=1.2,  YawKd=0.15,  TimeoutMs=2000, StopMode="Brake",
        ObstacleStop={ "Enable": False,  "StopDistanceMm": 10, "ClosingSamples": 3, "ClosingToleranceMm": 5 },
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=90, SecondaryByDeg=90, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0,
        MaxSpeedPercent=40, AccelDegPerSec2=900, SettleMotorDeg=1, TimeoutMs=2000, StopMode="Hold"
    )
    await rig.arms.wait(a1)
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    return



# ------------------------------------------------------------
# Mission: D
# ------------------------------------------------------------
@register
async def mission_D():
    print("Mission D")
    print("BioGlowMissionNames:Exploding Seeds and Drone Survey")
    print("BotLaunchOffset: Left_?_?")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    # 1. lift arms for position
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-20, SecondaryByDeg=0, MaxSpeedPercent=40, AccelDegPerSec2=900,
        TimeoutMs=3000,  StopMode="Break"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)

    # w. Forward gyro drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", 
        DistanceMm=50,
        TargetYaw="Keep",
        MaxSpeedPercent=100,
        MinSpeedPercent=20,
        AccelDegPerSec2=900,
        DecelDegPerSec2=900,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=2000,
        StopMode="Brake",
        ObstacleStop={
            "Enable": True,
            "StopDistanceMm": 100,
            "ClosingSamples": 3,
            "ClosingToleranceMm": 5
        },
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    # 2. Turn 45 degrees to the right
    d1 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:45",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    # 3. Forward gyro drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=280,
        TargetYaw="Keep",
        MaxSpeedPercent=50,
        MinSpeedPercent=20,
        AccelDegPerSec2=900,
        DecelDegPerSec2=900,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=2000,
        StopMode="Brake",
        ObstacleStop={
            "Enable": True,
            "StopDistanceMm": 100,
            "ClosingSamples": 3,
            "ClosingToleranceMm": 5
        },
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-55, SecondaryByDeg=0, MaxSpeedPercent=40, AccelDegPerSec2=900,
        TimeoutMs=3000,  StopMode="Break"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)

    # Reverse gyro drive
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-350,
        TargetYaw="Keep",
        MaxSpeedPercent=50,
        MinSpeedPercent=20,
        AccelDegPerSec2=800,
        DecelDegPerSec2=800,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=2000,
        StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-80, SecondaryByDeg=0, MaxSpeedPercent=80, AccelDegPerSec2=900,
        TimeoutMs=3000,  StopMode="Break"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)

    # Turn to the right
    d1 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:45",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    #end of exploding seeds mission
    
    # 1. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=610,  TargetYaw="Keep",
        MaxSpeedPercent=30, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # turn left 60 degrees
    d1 = rig.drive.post(
        Action="TurnSpin",  TargetYaw="Add:-40",
        MaxSpeedPercent=30, MinSpeedPercent=0, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)

    # turn left 60 degrees
    d1 = rig.drive.post(
        Action="TurnSpin",  TargetYaw="Add:-30",
        MaxSpeedPercent=80, MinSpeedPercent=0, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)

    # turn 
    d1 = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:60",
        MaxSpeedPercent=90, MinSpeedPercent=0, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # Reverse gyro drive
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-820, TargetYaw="Keep",
        MaxSpeedPercent=80, MinSpeedPercent=20, AccelDegPerSec2=800, DecelDegPerSec2=800,
        YawKp=1.2, YawKd=0.15, TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)
    
    return
    
# ------------------------------------------------------------
# Mission: E
# ------------------------------------------------------------
@register
async def mission_E():
    print("Mission E")
    print("BioGlowMissionNames:Research Platform and Tangled")
    print("BotLaunchOffset: Left_?_?")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    # Test Attachment: Research Platform
    if False:
        lift_primary_arm = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=-580, SecondaryByDeg=0, MaxSpeedPercent=10, AccelDegPerSec2=900,
            TimeoutMs=10000,  StopMode="Break"
        )
        await rig.arms.wait(lift_primary_arm)
        await runloop.sleep_ms(100)

        lower_primary_arm = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=580, SecondaryByDeg=0, MaxSpeedPercent=10, AccelDegPerSec2=900,
            TimeoutMs=10000,  StopMode="Break"
        )
        await rig.arms.wait(lower_primary_arm)
        await runloop.sleep_ms(100)
        return
    
    # Mission E: Research Platform and Tangled                 
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    # 1. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=540,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    # lift_primary_arm = rig.arms.post(
    #     Action="ArmsSpinBy", PrimaryByDeg=-600, SecondaryByDeg=0, MaxSpeedPercent=30, AccelDegPerSec2=900,
    #     TimeoutMs=6000,  StopMode="Break"
    # )
    # await rig.arms.wait(lift_primary_arm)
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)
    
    # lower_primary_arm = rig.arms.post(
    #     Action="ArmsSpinBy", PrimaryByDeg=570, SecondaryByDeg=0, MaxSpeedPercent=30, AccelDegPerSec2=900,
    #     TimeoutMs=10000,  StopMode="Break"
    # )
    # await runloop.sleep_ms(100)
    
    # 2. Turn 65 degrees to the left
    d1 = rig.drive.post(
            Action="TurnSpin",  TargetYaw="Add:75",
            MaxSpeedPercent=22, MinSpeedPercent=0,  SettleDeg=0.6, SettleMs=100,  TimeoutMs=4500,
            StopMode="Brake"
        )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    
    # 3. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=250,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)
    
    # 4. Turn to the left 
    d1 = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:-76",
        MaxSpeedPercent=22, MinSpeedPercent=0,  SettleDeg=0.6,  SettleMs=100,
        TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    # await rig.arms.wait(lower_primary_arm)

    # Secondary Arms spin to position for tangled
    lift_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-100, MaxSpeedPercent=50, AccelDegPerSec2=900, SecondaryGearRatio=5.0,
        TimeoutMs=10000,  StopMode="Break"
    )
    await rig.arms.wait(lift_primary_arm)
    await runloop.sleep_ms(100)
        

    # 3. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=100,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # Secondary Arms spin to position for tangled
    lift_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=60, MaxSpeedPercent=60, AccelDegPerSec2=900, SecondaryGearRatio=5.0,
        TimeoutMs=10000,  StopMode="Break"
    )
    await rig.arms.wait(lift_primary_arm)
    await runloop.sleep_ms(100)
    
    # # Turn to the right 
    # d1 = rig.drive.post(
    #     Action="TurnSpin", TargetYaw="Add:30",
    #     MaxSpeedPercent=22, MinSpeedPercent=0,  SettleDeg=0.6,  SettleMs=100,
    #     TimeoutMs=4500, StopMode="Brake"
    # )
    # await rig.drive.wait(d1)
    # await runloop.sleep_ms(300)

    # # Turn to the left 
    # d1 = rig.drive.post(
    #     Action="TurnSpin", TargetYaw="Add:-30",
    #     MaxSpeedPercent=22, MinSpeedPercent=0,  SettleDeg=0.6,  SettleMs=100,
    #     TimeoutMs=4500, StopMode="Brake"
    # )
    # await rig.drive.wait(d1)
    # await runloop.sleep_ms(300)
    return
    
    # 5. Arms spin to position for research platform
    lift_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-500, SecondaryByDeg=0, MaxSpeedPercent=10, AccelDegPerSec2=900,
        TimeoutMs=10000,  StopMode="Break"
    )
    await rig.arms.wait(lift_primary_arm)
    await runloop.sleep_ms(100)
    
    lower_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=100, SecondaryByDeg=0, MaxSpeedPercent=10, AccelDegPerSec2=900,
        TimeoutMs=10000,  StopMode="Break"
    )
    await rig.arms.wait(lower_primary_arm)
    await runloop.sleep_ms(100)

    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-100,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # 6. Arms spin to position for tangled
        # 3. Reverse drive with obstacle stop

    
    # 7. Turn 65 degrees to the left
    d1 = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:50",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    
    # 8. Reverse drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-750,  TargetYaw="Keep",
        MaxSpeedPercent=100, MinSpeedPercent=50, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    lower_primary_arm = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=500, SecondaryByDeg=0, MaxSpeedPercent=10, AccelDegPerSec2=900,
        TimeoutMs=10000,  StopMode="Break"
    )
    await rig.arms.wait(lower_primary_arm)
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # # 9. Turn 45 degrees to the left
    # d1 = rig.drive.post(
    #     Action="TurnSpin",
    #     TargetYaw="Add:-75",
    #     MaxSpeedPercent=22,
    #     MinSpeedPercent=0,  
    #     SettleDeg=0.6,
    #     SettleMs=100,
    #     TimeoutMs=4500,
    #     StopMode="Brake"
    # )
    # await rig.drive.wait(d1)
    # await runloop.sleep_ms(300)

    # 10. Forward drive with obstacle stop
    # d1 = rig.drive.post(
    #     Action="DriveGyroDistance", DistanceMm=-700,  TargetYaw="Keep",
    #     MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
    #     YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    #     ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
    #     Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    # )
    # await rig.drive.wait(d1)
    # await runloop.sleep_ms(10)

    return

# ------------------------------------------------------------
# Mission: F
# ------------------------------------------------------------
@register
async def mission_F():
    print("Mission F")
    print("BioGlowMissionNames:Forest Elder")
    print("BotLaunchOffset: Right_28cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    arms_calibrate = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(arms_calibrate)
    await runloop.sleep_ms(50)

    # initialize arms positions to zeros
    # primary_arm_init = rig.arms.post(
    #     Action="ArmsSpinBy", PrimaryByDeg=180, SecondaryByDeg=0, MaxSpeedPercent=40, TimeoutMs=10000, StopMode="Brake",
    #     Stall={ "Enable": True, "CheckEveryMs": 180, "MinProgressDeg": 10, "MinCommandDegPerSec": 10 }
    # )
    # secondary_arm_init = rig.arms.post(
    #     Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-180, MaxSpeedPercent=40, TimeoutMs=10000, StopMode="Brake",
    #     Stall={ "Enable": True, "CheckEveryMs": 190, "MinProgressDeg": 5, "MinCommandDegPerSec": 10 }
    # )
    # await rig.arms.wait(primary_arm_init)
    # await rig.arms.wait(secondary_arm_init)
    # await runloop.sleep_ms(50)
    # return

    secondary_arm_lift = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=180, MaxSpeedPercent=100, TimeoutMs=10000, StopMode="Brake"
    )
    await rig.arms.wait(secondary_arm_lift)
    await runloop.sleep_ms(50)

    primary_arm_lock = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-140, SecondaryByDeg=0, MaxSpeedPercent=40, TimeoutMs=10000, StopMode="Brake"
    )
    await rig.arms.wait(primary_arm_lock)
    await runloop.sleep_ms(50)


    # # 1. Forward drive with obstacle stop
    # d1 = rig.drive.post(
    #     Action="DriveGyroDistance", DistanceMm=500,  TargetYaw="Keep",
    #     MaxSpeedPercent=20, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
    #     YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
    #     ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
    #     Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    # )
    # await rig.drive.wait(d1)
    # await runloop.sleep_ms(10)
    
        
    return


# ------------------------------------------------------------
# Mission: G
# ------------------------------------------------------------
@register
async def mission_G():
    print("Mission G")
    print("BioGlowMissionNames:WindowToThePast")
    print("BotLaunchOffset: Right_?_?")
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
        Action="TurnSpin", TargetYaw= "Add:-50.9",MaxSpeedPercent=20, 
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
            MaxSpeedPercent=10, TimeoutMs=2000,  StopMode="hold"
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
    
    
    # fungus mission
    
    right_turn_ii = rig.drive.post(
                    Action="TurnSpin", TargetYaw= "Add:90", MaxSpeedPercent=20, 
                    StopMode="Brake" 
                )
    await rig.drive.wait(right_turn_ii)
    await runloop.sleep_ms(300)
    
    forward_iv = rig.drive.post(
                        Action="DriveGyroDistance", DistanceMm=500,  TargetYaw="Keep",
                        MaxSpeedPercent=30, TimeoutMs=2000,  StopMode="Brake"
                    )
    await rig.drive.wait(forward_iv)
    await runloop.sleep_ms(300)
        
      
    left_turn_iii = rig.drive.post(
                Action="TurnSpin", TargetYaw= "Add:-90", MaxSpeedPercent=20, 
                StopMode="Brake" 
            )
    await rig.drive.wait(left_turn_iii)
    await runloop.sleep_ms(500)
                
    forward_v = rig.drive.post(
                            Action="DriveGyroDistance", DistanceMm=200,  TargetYaw="Keep",
                            MaxSpeedPercent=30, TimeoutMs=2000,  StopMode="Brake"
                        )
    await rig.drive.wait(forward_v)
    await runloop.sleep_ms(300)
    
    right_turn_iii = rig.drive.post(
                        Action="TurnSpin", TargetYaw= "Add:90", MaxSpeedPercent=20, 
                        StopMode="Brake" 
                    )
    await rig.drive.wait(right_turn_iii)
    await runloop.sleep_ms(300)                    
    
    return


# ------------------------------------------------------------
# Mission: H
# ------------------------------------------------------------
@register
async def mission_H():
    print("Mission H")
    print("BioGlowMissionNames:Unassigned")
    print("BotLaunchOffset: Left_?_?")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    return

# ------------------------------------------------------------
# Mission: I
# ------------------------------------------------------------
@register
async def mission_I():
    print("Mission I")
    print("BioGlowMissionNames:Unassigned")
    print("BotLaunchOffset: Left_?_?")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")   
    # What are the goals?
    
    return


# Start the robot only after all mission functions have been registered.
print("BOOT MISSIONS REGISTERED count={}".format(len(MISSIONS)))
from platform.runloop_app import *


# end of programs