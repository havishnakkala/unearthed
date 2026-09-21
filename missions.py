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
    log.debug("utest", "Running UnitTest_DriveStraightGyro")

    # Goal 
    # 1. forward 10cm 
    # 2. left 40 (spin turn)
    # 3. Forward 10cm 
    # 4. left 30 
    # 5. right 30 
    # 6. reverse 10cm 
    # 7. right 40 
    # 8. reverse 10

    # 1. Forward gyro drive with obstacle stop
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=600,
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

    d1 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:-40",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=600,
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

    d1 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:-30",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)


    d1 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:30",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    # Reverse gyro drive
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-600,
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

    # turn right 40
    d1 = rig.drive.post(
        Action="TurnSpin",
        TargetYaw="Add:40",
        MaxSpeedPercent=22,
        MinSpeedPercent=0,
        SettleDeg=0.6,
        SettleMs=100,
        TimeoutMs=4500,
        StopMode="Brake"
    )
    await rig.drive.wait(d1)
    await runloop.sleep_ms(300)

    # Reverse gyro drive
    d1 = rig.drive.post(
        Action="DriveGyroDistance",
        DistanceMm=-600,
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

    return


# ------------------------------------------------------------
# Mission: C
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_C():
    print("Mission C")
    return

# ------------------------------------------------------------
# Mission: D
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_D():
    print("Mission D")
    return


# ------------------------------------------------------------
# Mission: E
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_E():
    print("Mission E")
    return


# ------------------------------------------------------------
# Mission: F
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_F():
    print("Mission F")
    return


# ------------------------------------------------------------
# Mission: G
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_G():
    print("Mission G")
    return


# ------------------------------------------------------------
# Mission: H
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_H():
    print("Mission H")
    return


# ------------------------------------------------------------
# Mission: I
# FLL Missions: To be assigned
# Contributors: Downingtown Area Robotics Team #17423
# ------------------------------------------------------------
@register
async def mission_I():
    print("Mission I")
    return
# ------------------------------------------------------------
