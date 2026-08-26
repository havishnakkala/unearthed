# LEGO slot:0 autostart
print("BOOT 1: main.py started")  # TEMP diagnostic - bypasses async Logger entirely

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
from robot_rig import *
print("BOOT 3: robot_rig imported")  # TEMP diagnostic
try:
    rig = RobotRig.FromConfig(RobotConfig)
except Exception as exc:
    print("BOOT 3b: RobotRig.FromConfig FAILED:", repr(exc))  # TEMP diagnostic - short line, survives garbling
    import sys
    sys.print_exception(exc)
    raise
print("BOOT 4: RobotRig.FromConfig done")  # TEMP diagnostic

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
