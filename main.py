# LEGO slot:0 autostart

from hub_mgr import *

# ------------------------------------------------------------
# RUN LOOP  
# ------------------------------------------------------------

runloop.run(
    hub_events_handler(),
    mission_task_loop()
    )
