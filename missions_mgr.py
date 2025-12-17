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


# ---------------------------
# Broadcast helpers
# ---------------------------
def broadcast(name: str):
    print("Broadcasting:", name)
    pending_messages.append(name)


def broadcast_next_mission():
    """
    Broadcast next mission in round-robin order.
    """
    global mission_index

    if not MISSIONS:
        return

    broadcast(MISSIONS[mission_index][0])


def get_mission_number():
    """
    Get next mission letter in round-robin order.
    """
    global mission_index

    if not MISSIONS:
        logger.log(Logger.WARNING, on_message.__name__, "No missions registered")
        return '0'

    mission_index = (mission_index + 1) % len(MISSIONS)
    print("Current mission index:", mission_index)
    mission_name = MISSIONS[mission_index][0]
    mission_letter = mission_name.split('_')[-1]  # Assumes names like "mission_A"
    return mission_letter


# ---------------------------
# Event loop
# ---------------------------
async def task_loop():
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
    print("Mission Map:", MISSION_MAP)
    if fn:
        await fn()
    else:
        # Unknown broadcast, ignore politely
        await runloop.sleep_ms(50)

    light.color(light.POWER, color.GREEN)
    logger.log(Logger.WARNING, on_message.__name__, "ends")


def register(fn):
    register_mission(fn.__name__, fn)
    return fn