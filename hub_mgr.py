from hub import motion_sensor, light_matrix, sound, button, battery_current
import motor_pair
import motor
import runloop
import time
import sys
import distance_sensor

from logger import *
logger = Logger(min_interval_s=0.10, level=Logger.INFO)
logger.set_level(Logger.WARNING)
 
from missions import *

# ------------------------------------------------------------
# EVENT HANDLERS
# ------------------------------------------------------------
async def on_tilt(face):
    """
    WHEN TILTED <face>
    """
    sound.beep(800, 200, 100)
    if face == motion_sensor.FRONT:
        logger.log(Logger.WARNING, on_tilt.__name__, "FRONT")
    elif face == motion_sensor.BACK:
        logger.log(Logger.WARNING, on_tilt.__name__, "BACK")
    elif face == motion_sensor.LEFT:
        logger.log(Logger.WARNING, on_tilt.__name__, "LEFT")
    elif face == motion_sensor.RIGHT:
        logger.log(Logger.WARNING, on_tilt.__name__, "RIGHT")
    else:
        logger.log(Logger.WARNING, on_tilt.__name__, "UNKNOWN")

bot_shaken = 0
async def on_tap(gesture):
    """
    WHEN TAPPED / WHEN DOUBLE TAPPED / WHEN SHAKEN
    """
    global bot_shaken
    logger.log(Logger.WARNING, on_tap.__name__)
    sound.beep(640, 200, 100)
    if gesture == motion_sensor.TAPPED:
        logger.log(Logger.WARNING, on_tap.__name__, "single")
    elif gesture == motion_sensor.DOUBLE_TAPPED:
        logger.log(Logger.WARNING, on_tap.__name__, "double")
    elif gesture == motion_sensor.SHAKEN:
        logger.log(Logger.WARNING, on_tap.__name__, "shaken")
        bot_shaken = 1
    elif gesture == motion_sensor.FALLING:
        logger.log(Logger.WARNING, on_tap.__name__, "falling")
    else:
        logger.log(Logger.WARNING, on_tap.__name__, "unknown")

    hub.motion_sensor.reset_tap_count()


timer_pixel = 0
async def on_timer():
    """
    WHEN TIMER > X (time-based event)
    Example: every N seconds, flash something or change speed.
    """
    logger.log(Logger.INFO, on_timer.__name__, "timer event")
    sound.beep(440, 200, 100)
    global timer_pixel
    x = timer_pixel % 5
    y = timer_pixel // 5
    # logger.log("x =", x, "y =", y)
    light_matrix.set_pixel(x, y, 100)      # heartbeat indicator
    await runloop.sleep_ms(100)
    light_matrix.set_pixel(x, y, 0)        # heartbeat indicator
    timer_pixel = (timer_pixel + 1) % 25    # Wrap 0-24
    logger.log(Logger.INFO, on_timer.__name__, "battery_voltage: {} mV".
               format(hub.battery_current(), hub.battery_voltage()))


async def on_left_press():
    """
    WHEN LEFT BUTTON is pressed
    """
    logger.log(Logger.INFO, on_left_press.__name__)
    light_matrix.write(get_mission_number())


async def on_right_press():
    """
    WHEN RIGHT BUTTON is pressed
    """
    logger.log(Logger.INFO, on_right_press.__name__)
    run_mission()


def battery_percent_from_mv(mv: int) -> int:
    """
    Predict SPIKE Prime battery percent from battery voltage (mV)
    using piecewise-linear interpolation based on your calibration table.

    - Clamps output to 0..100
    - Clamps below lowest point to 10% (per your table)
    - Clamps above highest point to 90% (per your table)
    """

    # Sorted ascending by mV
    pts = [
        (6892, 10),
        (7147, 40),
        (7190, 50),
        (7201, 50),
        (7249, 60),
        (7286, 60),
        (7299, 60),
        (7402, 70),
        (7429, 70),
        (7607, 80),
        (7705, 90),
        (7769, 90),
        (7821, 100),
        (7953, 100),
    ]

    # Clamp to ends (based on your table)
    if mv <= pts[0][0]:
        return pts[0][1]
    if mv >= pts[-1][0]:
        return pts[-1][1]

    # Find segment [x0,x1] that contains mv
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]

        if x0 <= mv <= x1:
            # Avoid divide-by-zero if duplicate x
            if x1 == x0:
                return int(y1)

            # Linear interpolation
            y = y0 + (mv - x0) * (y1 - y0) / (x1 - x0)

            # Round to nearest int and clamp
            y = int(y + 0.5)
            if y < 0:
                y = 0
            elif y > 100:
                y = 100
            return y

    # Fallback (shouldn't happen)
    return 0


# ------------------------------------------------------------
# HUB EVENTs HANDLING
# ------------------------------------------------------------
async def hub_events_handler():
    # Initial state
    last_face = motion_sensor.up_face()
    last_gesture = motion_sensor.gesture()
    last_left_button = False
    last_right_button = False

    # Stop Timer Event
    TIMER_PERIOD_MS = 10000
    last_timer_ms = time.ticks_ms()

    # print("hub.__name__: {}".format(hub.__name__))
    print("sys.version: {}".format(sys.version))
    print("battery_voltage: {} mV -> {}%, battery_temperature: {} C".
          format(hub.battery_voltage(), battery_percent_from_mv(hub.battery_voltage()), hub.battery_temperature()))
    print("battery_current: {} mA, usb_charge_current: {} mA".
          format(hub.battery_current(), hub.usb_charge_current()))
    # print("{}".format(distance_sensor.__dict__))
    # print("")
    # print("{}".format(hub.__dict__))
    # print("")
    # print("{}".format(motor.__dict__))

    light_matrix.write(get_mission_number())
    
    while True:
        # ---------- WHEN TILTED ----------
        face = motion_sensor.up_face()
        if face != last_face:
            await on_tilt(face)
            last_face = face

        # ---------- WHEN TAPPED / SHAKEN ----------
        gesture = motion_sensor.gesture()
        if gesture != last_gesture and gesture != 0:
            await on_tap(gesture)
            last_gesture = gesture

        # ---------- WHEN TIME (timer event) ----------
        now = time.ticks_ms()
        if time.ticks_diff(now, last_timer_ms) >= TIMER_PERIOD_MS:
            await on_timer()
            last_timer_ms = now

        # --------- Detect rising edge on LEFT ----------
        now_left_button = button.pressed(button.LEFT)
        if not now_left_button and last_left_button:
            await on_left_press()
        last_left_button = now_left_button

        # --------- Detect rising edge on RIGHT ----------
        now_right_button = button.pressed(button.RIGHT)
        if not now_right_button and last_right_button:
            await on_right_press()
        last_right_button = now_right_button

        await runloop.sleep_ms(20)

    return