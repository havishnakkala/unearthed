from missions_mgr import *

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
    await UnitTests() # type: ignore
    return


# ------------------------------------------------------------
# Mission: B
# FLL Missions: Drone Survey
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_B():
    global rig, log    

    # Goal 
    # 1. forward 10cm 
    # 2. left 40 (spin turn)
    # 3. Forward 10cm 
    # 4. left 30 
    # 5. right 30 
    # 6. reverse 10cm 
    # 7. right 40 
    # 8. reverse 10

    # 1. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=730,  TargetYaw="Keep",
        MaxSpeedPercent=70, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # turn left 60 degrees
    d1 = rig.drive.post(
        Action="TurnSpin",  TargetYaw="Add:-60",
        MaxSpeedPercent=22, MinSpeedPercent=0, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)

    # turn 
    d1 = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:60",
        MaxSpeedPercent=22, MinSpeedPercent=0, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # Reverse gyro drive
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-730, TargetYaw="Keep",
        MaxSpeedPercent=100, MinSpeedPercent=20, AccelDegPerSec2=800, DecelDegPerSec2=800,
        YawKp=1.2, YawKd=0.15, TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)
    return



# ------------------------------------------------------------
# Mission: C
# FLL Missions: Reaching Roots & Lucky Leaves
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_C():
    print("Mission C")
    global rig, log    

    # 0. Calibrate arms to zero degress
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
# FLL Missions: Exploding Seeds
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_D():
    print("Mission D")
    global rig, log    

    # 0. Calibrate arms to zero degress
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    a1 = rig.arms.post(
        Action="ArmsSpinTo", PrimaryTargetDeg=-20, SecondaryTargetDeg=0, MaxSpeedPercent=80, AccelDegPerSec2=900,
        TimeoutMs=3000,  StopMode="Hold"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)

    # 1. Forward gyro drive with obstacle stop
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
        TimeoutMs=5000,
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
        TimeoutMs=5000,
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
        Action="ArmsSpinTo", PrimaryTargetDeg=-55, SecondaryTargetDeg=0, MaxSpeedPercent=80, AccelDegPerSec2=900,
        TimeoutMs=3000,  StopMode="Hold"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)

    # Reverse gyro drive
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-320,
        TargetYaw="Keep",
        MaxSpeedPercent=100,
        MinSpeedPercent=20,
        AccelDegPerSec2=800,
        DecelDegPerSec2=800,
        YawKp=1.2,
        YawKd=0.15,
        TimeoutMs=5000,
        StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    
    a1 = rig.arms.post(
        Action="ArmsSpinTo", PrimaryTargetDeg=-90, SecondaryTargetDeg=0, MaxSpeedPercent=80, AccelDegPerSec2=900,
        TimeoutMs=3000,  StopMode="Hold"
    )
    await rig.arms.wait(a1)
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

    #end of exploding seeds mission
    
        # 1. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=570,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # turn left 60 degrees
    d1 = rig.drive.post(
        Action="TurnSpin",  TargetYaw="Add:-55",
        MaxSpeedPercent=70, MinSpeedPercent=0, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)

    # turn 
    d1 = rig.drive.post(
        Action="TurnSpin", TargetYaw="Add:55",
        MaxSpeedPercent=70, MinSpeedPercent=0, SettleDeg=0.6, SettleMs=100, TimeoutMs=4500, StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # Reverse gyro drive
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-730, TargetYaw="Keep",
        MaxSpeedPercent=100, MinSpeedPercent=20, AccelDegPerSec2=800, DecelDegPerSec2=800,
        YawKp=1.2, YawKd=0.15, TimeoutMs=2000, StopMode="Brake",
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 100}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)
    
    return
    
# ------------------------------------------------------------
# Mission: E
# FLL Missions: LEFT: Research Platform and Tangled
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_E():
    print("Mission E")
    global rig, log    

    # What are the goals?
    #2 1/4 left home base
    
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    # 1. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=600,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)
    
    
    # 2. Turn 65 degrees to the left
    d1 = rig.drive.post(
            Action="TurnSpin",
            TargetYaw="Add:65",
            MaxSpeedPercent=22,
            MinSpeedPercent=0,
            SettleDeg=0.6,
            SettleMs=100,
            TimeoutMs=4500,
            StopMode="Brake"
        )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    
    # 3. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=230,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)
    
    # 4. Turn 65 degrees to the left
    d1 = rig.drive.post(
            Action="TurnSpin",
            TargetYaw="Add:-65",
            MaxSpeedPercent=22,
            MinSpeedPercent=0,
            SettleDeg=0.6,
            SettleMs=100,
            TimeoutMs=4500,
            StopMode="Brake"
        )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)
    
    # 5. Arms spin to position for research platform
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=-360, SecondaryByDeg=0, MaxSpeedPercent=40, AccelDegPerSec2=900,
        TimeoutMs=3000,  StopMode="Break"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)

    # 6. Arms spin to position for tangled
    a1 = rig.arms.post(
        Action="ArmsSpinBy", PrimaryByDeg=180, SecondaryByDeg=0, MaxSpeedPercent=60, AccelDegPerSec2=900,
        TimeoutMs=3000,  StopMode="Break"
    )
    await rig.arms.wait(a1)
    await runloop.sleep_ms(300)
    
    # 7. Turn 65 degrees to the left
    d1 = rig.drive.post(
            Action="TurnSpin",
            TargetYaw="Add:65",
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
        Action="DriveGyroDistance", DistanceMm=-20,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)


    # 9. Turn 45 degrees to the left
    d1 = rig.drive.post(
            Action="TurnSpin",
            TargetYaw="Add:-60",
            MaxSpeedPercent=22,
            MinSpeedPercent=0,  
            SettleDeg=0.6,
            SettleMs=100,
            TimeoutMs=4500,
            StopMode="Brake"
        )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    # 10. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=-650,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)

    return

# ------------------------------------------------------------
# Mission: F
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_F():
    print("Mission F")
    global rig, log    

    # 0. Calibrate arms to zero degress
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    return


# ------------------------------------------------------------
# Mission: G
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_G():
    print("Mission G")
    global rig, log    

    # 0. Calibrate arms to zero degress
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    return


# ------------------------------------------------------------
# Mission: H
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_H():
    print("Mission H")
    global rig, log    

    # What are the goals?
    # 2. Turn 45 degrees to the right
    # 1. Forward drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance", DistanceMm=830,  TargetYaw="Keep",
        MaxSpeedPercent=40, MinSpeedPercent=20, AccelDegPerSec2=900,  DecelDegPerSec2=900,
        YawKp=1.2, YawKd=0.15,  TimeoutMs=2000,  StopMode="Brake",
        ObstacleStop={ "Enable": True, "StopDistanceMm": 100,  "ClosingSamples": 3, "ClosingToleranceMm": 5},
        Stall={"Enable": True, "CheckEveryMs": 250, "MinProgressDeg": 10, "MinCommandDegPerSec": 120}
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(10)

    # 0. Calibrate arms to zero degress
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    return

# ------------------------------------------------------------
# Mission: I
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_I():
    print("Mission I")
    global rig, log    

    # 0. Calibrate arms to zero degress
    a0 = rig.arms.post(Action="ArmsCalibrateZero")
    await rig.arms.wait(a0)

    return
# ------------------------------------------------------------
