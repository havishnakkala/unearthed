# LEGO slot:0 autostart

default_mission = 'A'    # can be 'A', 'B', ... or -1 for auto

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
    if False:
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

    return 0

# ------------------------------------------------------------
# Mission: B
# ------------------------------------------------------------
@register
async def mission_B():
    print("Mission B")
    print("BioGlowMissionNames: Research Platform and Tangled")
    print("BotLaunchOffset: Left_22cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")

    if True:  # Write your mission steps under true

        # 1. Forward drive with obstacle stop
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=540,  TargetYaw="Keep",
            MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
            YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
            Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(10)
                
        # 2. Turn right
        right_spin_turn = rig.drive.post(
                Action="TurnSpin",  TargetYaw="Add:75",
                MaxSpeedPercent=22, MinSpeedPercent=0,  SettleDeg=0.6, SettleMs=100,  TimeoutMs=4500,
                StopMode="Brake"
            )
        await rig.drive.wait(right_spin_turn)
        await runloop.sleep_ms(300)
        
        # 3. Forward drive
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=250,  TargetYaw="Keep",
            MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
            YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
            Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(10)
        
        # 4. Turn left
        left_spin_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:-76",
            MaxSpeedPercent=22, MinSpeedPercent=0,  SettleDeg=0.6,  SettleMs=100,
            TimeoutMs=4500, StopMode="Brake"
        )
        await rig.drive.wait(left_spin_turn)
        await runloop.sleep_ms(300)

        # Secondary Arms spin to position for tangled
        # lift_primary_arm = rig.arms.post(
        #     Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-100, MaxSpeedPercent=50, AccelDegPerSec2=900, SecondaryGearRatio=5.0,
        #     TimeoutMs=10000,  StopMode="Break"
        # )
        # await rig.arms.wait(lift_primary_arm)
        # await runloop.sleep_ms(100)
            

        # 5. Forward drive
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=100,  TargetYaw="Keep",
            MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
            YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
            Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(10)


        # Secondary Arms spin to position for tangled
        # lift_primary_arm = rig.arms.post(
        #     Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=60, MaxSpeedPercent=60, AccelDegPerSec2=900, SecondaryGearRatio=5.0,
        #     TimeoutMs=10000,  StopMode="Break"
        # )
        # await rig.arms.wait(lift_primary_arm)
        # await runloop.sleep_ms(100)        
        
        # 6. Lift research platform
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

        # reverse drive
        reverse_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=-100,  TargetYaw="Keep",
            MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
            YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
            Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
        )
        await rig.drive.wait(reverse_drive)
        await runloop.sleep_ms(10)

        
        # 7. Turn right
        spin_turn_right = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:50",
            MaxSpeedPercent=22, MinSpeedPercent=0, SettleDeg=0.6,
            SettleMs=100,TimeoutMs=4500, StopMode="Brake"
        )
        await rig.drive.wait(spin_turn_right)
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

    else:
        primary_home = await rig.arms.homePrimary(
            Direction="CW", ReleaseDeg=10, CheckEveryMs=20
        )
        if primary_home != "Done":
            print("Primary arm home failed:", primary_home)

        secondary_home = await rig.arms.homeSecondary(
            Direction="CW", ReleaseDeg=10, CheckEveryMs=20
        )
        if secondary_home != "Done":
            print("Secondary arm home failed:", secondary_home)

        secondary_lift = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=90, MaxSpeedPercent=50, MinSpeedPercent=40,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_lift)
        await runloop.sleep_ms(10)

        secondary_drop = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-90, MaxSpeedPercent=60, MinSpeedPercent=40,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_drop)
        await runloop.sleep_ms(10)
        
        secondary_lift = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=15, MaxSpeedPercent=20, MinSpeedPercent=10,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_lift)
        await runloop.sleep_ms(10)
        
        await runloop.sleep_ms(3000)

        secondary_lift = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=20, MaxSpeedPercent=20, MinSpeedPercent=10,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_lift)
        await runloop.sleep_ms(10)

        await runloop.sleep_ms(3000)

        secondary_drop = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-35, MaxSpeedPercent=60, MinSpeedPercent=40,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_drop)
        await runloop.sleep_ms(10)

        await runloop.sleep_ms(3000)

        primary_lift = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=-550, SecondaryByDeg=0, MaxSpeedPercent=30, MinSpeedPercent=10,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_lift)
        await runloop.sleep_ms(10)

        await runloop.sleep_ms(3000)

        primary_drop = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=200, SecondaryByDeg=0, MaxSpeedPercent=60, MinSpeedPercent=40,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_drop)
        await runloop.sleep_ms(10)

        await runloop.sleep_ms(3000)

        primary_drop = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=350, SecondaryByDeg=0, MaxSpeedPercent=80, MinSpeedPercent=60,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_drop)
        await runloop.sleep_ms(10)

    return 0



# ------------------------------------------------------------
# Mission: C
# ------------------------------------------------------------
@register
async def mission_C():
    print("Mission C")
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

    return 0



# ------------------------------------------------------------
# Mission: D
# ------------------------------------------------------------
@register
async def mission_D():
    print("Mission D")
    print("BioGlowMissionNames:Forest Elder")
    print("BotLaunchOffset: Right_28_or_26cm")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")
    print("Arms Movement Test")


    if True:  # Write your mission steps under true
        # Home Base
        # move robot position right before ring with arm locked
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=420, TargetYaw="Keep",
            MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
        )
        primary_lock = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=-170, SecondaryByDeg=0, MaxSpeedPercent=100, MinSpeedPercent=100,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_lock)
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(10)

        # release primary arm
        primary_release = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=170, SecondaryByDeg=0, MaxSpeedPercent=100, MinSpeedPercent=100,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_release)
        await runloop.sleep_ms(10)
        
        # angle of approach to the ring
        spin_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:5", MaxSpeedPercent=22, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
        )
        await rig.drive.wait(spin_turn)
        await runloop.sleep_ms(50)

        # approach the ring
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=105, TargetYaw="Keep", MaxSpeedPercent=50, TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(10)

        # lock primary arm to secure the ring
        primary_release = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=-115, SecondaryByDeg=0, MaxSpeedPercent=10, MinSpeedPercent=10,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_release)
        await runloop.sleep_ms(10)
        


        # move back from the the ring
        reverse_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=-180, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(reverse_drive)
        await runloop.sleep_ms(10)
        


        # release primary arm
        primary_release = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=170, SecondaryByDeg=0, MaxSpeedPercent=100, MinSpeedPercent=100,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_release)
        await runloop.sleep_ms(10)
        return 0


        # move back from the the ring
        reverse_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=-100, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(reverse_drive)
        await runloop.sleep_ms(10)


        # turn left 60 deg
        spin_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:-60", MaxSpeedPercent=22, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
        )
        await rig.drive.wait(spin_turn)
        await runloop.sleep_ms(50)


        # move side
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=180, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(10)


        # turn right 30 deg
        spin_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:60", MaxSpeedPercent=22, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
        )
        await rig.drive.wait(spin_turn)
        await runloop.sleep_ms(50)


        # move forward
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=380, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(10)


        # turn right 90 deg
        spin_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw="Add:90", MaxSpeedPercent=22, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
        )
        await rig.drive.wait(spin_turn)
        await runloop.sleep_ms(50)


        # move forward
        forward_drive = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=60, TargetYaw="Keep", MaxSpeedPercent=70, TimeoutMs=2000, StopMode="Brake"
        )
        await rig.drive.wait(forward_drive)
        await runloop.sleep_ms(10)


        # engage secondary arm to lift the object
        secondary_engage = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=80, MaxSpeedPercent=100, MinSpeedPercent=100,
            AccelDegPerSec2=2000, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_engage)
        await runloop.sleep_ms(100)


        # disengage secondary arm
        secondary_disengage = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-80, MaxSpeedPercent=100, MinSpeedPercent=100,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_disengage)
        await runloop.sleep_ms(10)

        # # move backward
        # reverse_drive = rig.drive.post(
        #     Action="DriveGyroDistance", DistanceMm=-100, TargetYaw="Keep", MaxSpeedPercent=20, TimeoutMs=2000, StopMode="Brake"
        # )
        # await rig.drive.wait(reverse_drive)
        # await runloop.sleep_ms(10)


        # get back home or go to next mission
    else:
        primary_home = await rig.arms.homePrimary(
            Direction="CW", ReleaseDeg=10, CheckEveryMs=20
        )
        if primary_home != "Done":
            print("Primary arm home failed:", primary_home)


        secondary_home = await rig.arms.homeSecondary(
            Direction="CCW", ReleaseDeg=10, CheckEveryMs=20
        )
        if secondary_home != "Done":
            print("Secondary arm home failed:", secondary_home)


        primary_lock = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=-170, SecondaryByDeg=0, MaxSpeedPercent=100, MinSpeedPercent=100,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_lock)
        await runloop.sleep_ms(1000)


        primary_release = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=170, SecondaryByDeg=0, MaxSpeedPercent=100, MinSpeedPercent=100,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(primary_release)
        await runloop.sleep_ms(10)


        secondary_engage = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=80, MaxSpeedPercent=100, MinSpeedPercent=100,
            AccelDegPerSec2=2000, PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_engage)
        await runloop.sleep_ms(10)


        await runloop.sleep_ms(1000)


        secondary_disengage = rig.arms.post(
            Action="ArmsSpinBy", PrimaryByDeg=0, SecondaryByDeg=-80, MaxSpeedPercent=100, MinSpeedPercent=100,
            PrimaryGearRatio=1.8, SecondaryGearRatio=5.0, TimeoutMs=10000,  StopMode="Brake"
        )
        await rig.arms.wait(secondary_disengage)
        await runloop.sleep_ms(10)
            
    return 0


# ------------------------------------------------------------
# Mission: E
# ------------------------------------------------------------
@register
async def mission_E():
    print("Mission E")
    print("BioGlowMissionNames:GET FROM RIGHT TO LEFT")
    print("BotLaunchOffset: Left_?_?")
    print("AttachmentCodes: ?")
    print("AttachmentsLocation: ?")
    print("Team: DAR#17423, AuraTurtles")
    
    forward = rig.drive.post(
            Action="DriveGyroDistance", DistanceMm=25,  TargetYaw="Keep",
            MaxSpeedPercent=20, TimeoutMs=2000,  StopMode="Brake"
        )
    await rig.drive.wait(forward)
    await runloop.sleep_ms(300)
    right_turn = rig.drive.post(
            Action="TurnSpin", TargetYaw= "Add:90",MaxSpeedPercent=20, 
            StopMode="Brake" 
        )
    await rig.drive.wait(right_turn)
    await runloop.sleep_ms(300)
    forward_ii = rig.drive.post(
                Action="DriveGyroDistance", DistanceMm=1000,  TargetYaw="Keep",
                MaxSpeedPercent=20, TimeoutMs=2000,  StopMode="Brake"
            )
    await rig.drive.wait(forward_ii)
    await runloop.sleep_ms(300)
    left_turn = rig.drive.post(
                Action="TurnSpin", TargetYaw= "Add:-90",MaxSpeedPercent=20, 
                StopMode="Brake" 
            )
    await rig.drive.wait(left_turn)
    await runloop.sleep_ms(300)
    forward_iii = rig.drive.post(
                Action="DriveGyroDistance", DistanceMm=25,  TargetYaw="Keep",
                MaxSpeedPercent=20, TimeoutMs=2000,  StopMode="Brake"
            )
    await rig.drive.wait(forward_iii)
    await runloop.sleep_ms(300)
    return 0
    

# ------------------------------------------------------------
# Mission: F
# ------------------------------------------------------------
@register
async def mission_F():
    print("Mission F")



# ------------------------------------------------------------
# Mission: G
# ------------------------------------------------------------
@register
async def mission_G():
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
            Action="ArmsSpinBy", PrimaryByDeg=63, SecondaryByDeg=0,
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
    
    return 0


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
    return 0


# ------------------------------------------------------------
# Mission: I
# ------------------------------------------------------------
@register
async def mission_I():
    print("Mission I")
    print("Unit Tests")

    # await UnitTests()  # type: ignore
    
    return 0


# Start the robot only after all mission functions have been registered.
print("BOOT MISSIONS REGISTERED count={}".format(len(MISSIONS)))
from platform.runloop_app import *


# end of programs