# LEGO slot:0 autostart

default_mission = 'A'    # can be 'A', 'B', ... or -1 for auto

# return_to_homebase = 0   # 0 - Goes to alternate home base, 1 - return to home base

###
# E, Slot 2 - Tip the Scales
# F, Slot 3 - Whats on Sale
# G, Slot 4 - Angler Artifacts
# A, Slot 5 - Salvage Operation
# B, Slot 16 - Surface Brushing, Mineshaft Explorer, Statue Rebuild
# C, Slot 9 - Left Flag and Map Reveal
# 
###

from hub_mgr import *
from robot_rig import *

rig = RobotRig.FromConfig(RobotConfig)

# ------------------------------------------------------------
# RUN LOOP  
# ------------------------------------------------------------

runloop.run(
    hub_events_handler(),
    mission_task_loop(),
    rig.drive.UpdateForever(),
    rig.arms.UpdateForever()
    )
