from hub import light
import color
import runloop

from logger import *

logger = Logger()

# ---------------------------
# Mission registry
# ---------------------------
MISSIONS = []          # ordered list of (name, coroutine)
MISSION_MAP = {}       # name -> coroutine

mission_index = -1
pending_messages = []  # FIFO queue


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
    queue_mission(MISSIONS[mission_index][0])


def resolve_mission_index():
    global mission_index
    global default_mission

    # Only auto-resolve if mission_index is unset
    if mission_index == -1:
        print(f"invalid mission index {mission_index}, default_mission {default_mission}, resolving...")
        if isinstance(default_mission, str) and len(default_mission) == 1:
            print(f"valid default mission")
            m = default_mission.upper()
            if 'A' <= m <= 'Z':
                print(f"acceptable default mission")
                mission_index = (ord(m) - ord('A')) % len(MISSIONS)
                return
    
    print(f"valid mission_index {mission_index}, incrementing")
    mission_index = (mission_index + 1) % len(MISSIONS)
    return


def get_mission_number():
    """
    Get next mission letter in round-robin order.
    """
    global mission_index
    global missions_separator

    if not MISSIONS:
        logger.log(Logger.WARNING, on_message.__name__, "No missions registered")
        return ' '

    resolve_mission_index()    
    logger.log(Logger.WARNING, on_message.__name__, "Current Mission {}".format(MISSIONS[mission_index][0]))
    mission_name = MISSIONS[mission_index][0]
    mission_letter = mission_name.split('_')[-1]
    
    if missions_separator == mission_letter:
        return "*"
    
    return mission_letter


# ---------------------------
# Event loop
# ---------------------------
async def mission_task_loop():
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
    logger.log(Logger.WARNING, on_message.__name__, name)

    fn = MISSION_MAP.get(name)
    if fn:
        start_ms = time.ticks_ms()      # start time
        await fn()                      # invoke mission
        end_ms = time.ticks_ms()        # end time

        elapsed_ms = time.ticks_diff(end_ms, start_ms)
        elapsed_sec = elapsed_ms / 1000
        print("Mission Duration : {:.3f} s".format(elapsed_sec))
        light_matrix.write(str(elapsed_sec))
    else:
        # Unknown broadcast, ignore politely
        await runloop.sleep_ms(10)

    light.color(light.POWER, color.GREEN)
    logger.log(Logger.WARNING, on_message.__name__, "ends")
