# LEGO slot:0 autostart
print("BOOT 1: main.py started")  # TEMP diagnostic - bypasses async Logger entirely
import hub

default_mission = 'A'    # can be 'A', 'B', ... or -1 for auto

###
# 
###

# Setup Logger
from logger import *
log = Logger(buffer_size=512, flush_interval_ms=30, min_interval_s=0.001)
log.set_level(Logger.INFO)
print("BOOT 2: logger constructed")  # TEMP diagnostic

# Setup Robot Rig
# Preload DriveBot's source dependencies at the entry-file level. The SPIKE
# single-file assembler resolves these direct imports before it expands
# robot_rig.py; nested duplicate imports are then removed from the bundle.
from math_utils import *
from pid import *
from motion_profile import *
from credits import *
from robot_rig import *
from micropython import *
from gc import *

print("BOOT 3: robot_rig import")  # TEMP diagnostic
print("BOOT 3: MEMORY")
print("{}".format(mem_info()))


# robot_rig bundles robot_config into the assembled SPIKE program.
print("\nBOOT 3v: software={} version={} owner={}".format(
    RobotConfig.get("SoftwareName", "Robot Software"),
    RobotConfig.get("SoftwareVersion", "dev"),
    RobotConfig.get("SoftwareOwner", "Unknown")
))
print("BOOT 3t: Team: {}".format(Credits.get("Team", "Unknown")))

allowed_device_uuids = RobotConfig.get("AllowedHubDeviceUuids", [])
allowed_hardware_ids = RobotConfig.get("AllowedHubHardwareIds", [])
current_device_uuid = hub.device_uuid()
current_hardware_id = hub.hardware_id()

print("BOOT 3a: device_uuid={}".format(current_device_uuid))
print("BOOT 3b: hardware_id={}".format(current_hardware_id))

device_uuid_allowed = (not allowed_device_uuids) or (current_device_uuid in allowed_device_uuids)
hardware_id_allowed = (not allowed_hardware_ids) or (current_hardware_id in allowed_hardware_ids)

if not (device_uuid_allowed and hardware_id_allowed):
    print("BOOT STOP: Incompatible Hub, Check Whitelisting")
    try:
        from hub import light_matrix, sound
        light_matrix.write("LOCKED")
        sound.beep(220, 800, 80)
    except Exception:
        pass
    raise SystemExit

try:
    rig = RobotRig.FromConfig(RobotConfig)
except Exception as exc:
    print("BOOT 3b: RobotRig.FromConfig FAILED:", repr(exc))  # TEMP diagnostic - short line, survives garbling
    import sys
    sys.print_exception(exc)
    raise
print("\nBOOT 4: RobotRig.FromConfig done")  # TEMP diagnostic

# Setup Hub Manager
from hub_mgr import *
print("BOOT 5: hub_mgr imported")  # TEMP diagnostic

# ------------------------------------------------------------
# TASK ISOLATION
# ------------------------------------------------------------
# runloop.run() cancels ALL sibling tasks the instant ONE task raises an
# unhandled exception. safe_task() contains that failure to just the one
# subsystem: it logs the full traceback, waits briefly, then restarts that
# task so the rest of the robot keeps running.
async def safe_task(name, coro_factory):
    while True:
        try:
            await coro_factory()
        except Exception as exc:
            try:
                log.exception(name, exc)
            except Exception:
                print("FATAL in task:", name, exc)
            await runloop.sleep_ms(200)

# ------------------------------------------------------------
# RUN LOOP  
# ------------------------------------------------------------
print("BOOT 6: entering runloop.run")  # TEMP diagnostic

runloop.run(
        safe_task("hub", hub_events_task),      # detect and process hub controller events
        safe_task("mission", mission_task),     # process mission related activities
        safe_task("drive", rig.drive.task),     # process bot movement related activities
        safe_task("arms", rig.arms.task),       # process bot arms related activities
        safe_task("sensors", rig.sensors.task), # periodically sample all sensors
        log.task(),             # manage logging from all modules
    )
