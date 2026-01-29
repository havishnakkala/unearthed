# LEGO slot:0 autostart

default_mission = 'A'    # can be 'A', 'B', ... or -1 for auto

###
# 
###

# Setup Logger
from logger import *
log = Logger(buffer_size=512, flush_interval_ms=30, min_interval_s=0.001)
log.set_level(Logger.INFO)

# Setup Robot Rig
from robot_rig import *
rig = RobotRig.FromConfig(RobotConfig)

# Setup Hub Manager
from hub_mgr import *

# ------------------------------------------------------------
# RUN LOOP  
# ------------------------------------------------------------

runloop.run(
        hub_events_task(),      # detect and process hub controller events
        mission_task(),         # process mission related activities
        rig.drive.task(),       # process bot movement related activities 
        rig.arms.task(),        # process bot arms related activities
        log.task(),             # manage logging from all modules
    )
