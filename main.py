# LEGO slot:16 autostart

from hub_mgr import *

# ------------------------------------------------------------
# RUN LOOP  
# ------------------------------------------------------------

runloop.run(
    hub_events_handler(),
    mission_task_loop()
    )
