from hub import light
import color
import runloop
import time

# ---------------------------
# Mission registry
# ---------------------------
MISSIONS = []          # ordered list of (name, coroutine)
MISSION_MAP = {}       # name -> coroutine

mission_index = -1
pending_messages = []  # FIFO queue
mission_state = {"active": False}


def register_mission(name, fn):
    """
    Register a mission coroutine.
    One-line addition for new missions.
    """
    if name in MISSION_MAP:
        raise ValueError("Mission already registered: " + name)

    MISSIONS.append((name, fn))
    MISSION_MAP[name] = fn


def register(fn):
    register_mission(fn.__name__, fn)
    return fn


# ---------------------------
# Broadcast helpers
# ---------------------------
def queue_mission(name: str):
    """
    queue the mission in fifo 
    """
    pending_messages.append(name)


def run_mission():
    """
    Run the selected mission.
    """
    global mission_index
    if not MISSIONS:
        return
    resolve_mission_index()
    queue_mission(MISSIONS[mission_index][0])


def resolve_mission_index():
    global mission_index
    global default_mission

    if mission_index != -1:
        return

    log.warn("msnmgr", "invalid mission index, resolve default_mission {}".format(default_mission))
    if isinstance(default_mission, str) and len(default_mission) == 1:
        m = default_mission.upper()
        if 'A' <= m <= 'Z':
            log.info("msnmgr", "Acceptable default mission")
            mission_index = (ord(m) - ord('A')) % len(MISSIONS)
            return
    
    # Invalid defaults fall back to the first registered mission.
    mission_index = 0


def navigate_mission(direction):
    """Move backward/forward through missions without running one."""
    global mission_index

    if not MISSIONS or pending_messages or mission_state["active"]:
        return False

    resolve_mission_index()
    mission_index = (mission_index + int(direction)) % len(MISSIONS)
    return True


def get_mission_number():
    """
    Get the currently selected mission display character.
    """
    global mission_index

    if not MISSIONS:
        log.error("msnmgr", "No missions registered")
        return ' '

    resolve_mission_index()    
    log.warn("msnmgr", "Current Mission {}".format(MISSIONS[mission_index][0]))
    mission_name = MISSIONS[mission_index][0]
    mission_letter = mission_name.split('_')[-1]
    return mission_letter


# ---------------------------
# Event loop
# ---------------------------
async def mission_task():
    while True:
        if pending_messages:
            msg = pending_messages.pop(0)
            if msg:
                await on_message(msg)
        await runloop.sleep_ms(10)


async def on_message(name: str):
    """
    WHEN I RECEIVE [name]
    Central dispatcher for all broadcasts.
    """
    light.color(light.POWER, color.RED)
    log.debug("msnmgr", "on_message")

    fn = MISSION_MAP.get(name)
    if fn:
        mission_state["active"] = True
        try:
            start_ms = time.ticks_ms()      # start time
            await fn()                      # invoke mission
            end_ms = time.ticks_ms()        # end time

            elapsed_ms = time.ticks_diff(end_ms, start_ms)
            elapsed_sec = elapsed_ms / 1000
            log.warn("msnmgr", "Mission Duration : {:.3f} s".format(elapsed_sec))
            light_matrix.write(str(elapsed_sec))
        finally:
            mission_state["active"] = False
    else:
        # Unknown broadcast, ignore politely
        await runloop.sleep_ms(10)

    light.color(light.POWER, color.GREEN)


print("BOOT PLATFORM missions_mgr.py LOADED | modified __SOURCE_MODIFIED_UTC__")
