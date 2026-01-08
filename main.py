# LEGO slot:4 autostart
default_mission = 'G'    # can be 'A', 'B', ... or -1 for auto

return_to_homebase = 0   # 0 - Goes to alternate home base, 1 - return to home base

###
# A, Slot 5 - Salvage Operation
# B, Slot 6 - Surface Brushing, Mineshaft Explorer, Statue Rebuild
# C, Slot 7 - Left Flag and Map Reveal
# D, Slot X - Arena Drop
# 
# E, Slot 2 - Tip the Scales
# F, Slot 3 - Whats on Sale
# G, Slot 4 - Angler Artifacts
# H -
# I, Slot 0 - Rotate wheels for cleanup
###

from hub_mgr import *

# ------------------------------------------------------------
# RUN LOOP  
# ------------------------------------------------------------

runloop.run(
    hub_events_handler(),
    mission_task_loop()
    )
