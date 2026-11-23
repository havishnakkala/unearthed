from hub import motion_sensor, light_matrix, sound, button, battery_current, light
import color
import motor_pair
import motor
import runloop
import time
import sys
import distance_sensor

# The single-file SPIKE assembler may preload RobotConfig but leave this nested
# import in the generated program. Import only when running this module standalone.
try:
    RobotConfig
except NameError:
    from platform.robot_config import *
from platform.unit_tests import * 
# <xxx>_missions.py registers missions before loading the robot application.

# ------------------------------------------------------------
# EVENT HANDLERS
# ------------------------------------------------------------
async def on_tilt(face):
    """
    WHEN TILTED <face>
    """
    note_activity()
    sound.beep(800, 200, 100)
    if face == motion_sensor.FRONT:
        log.warn("hub", "tilt:front")
    elif face == motion_sensor.BACK:
        log.warn("hub", "tilt:back")
    elif face == motion_sensor.LEFT:
        log.warn("hub", "tilt:left")
    elif face == motion_sensor.RIGHT:
        log.warn("hub", "tilt:right")
    else:
        log.warn("hub", "tilt:unknown")

bot_shaken = 0
INACTIVITY_TIMEOUT_MS = 5 * 60 * 1000
last_activity_ms = 0


def note_activity():
    """Record a deliberate hub interaction for the idle shutdown timer."""
    global last_activity_ms
    last_activity_ms = time.ticks_ms()


async def on_tap(gesture):
    """
    WHEN TAPPED / WHEN DOUBLE TAPPED / WHEN SHAKEN
    """
    global bot_shaken

    note_activity()
    sound.beep(640, 200, 100)
    if gesture == motion_sensor.TAPPED:
        log.warn("hub", "tap:single")
    elif gesture == motion_sensor.DOUBLE_TAPPED:
        log.warn("hub", "tap:double")
    elif gesture == motion_sensor.SHAKEN:
        log.warn("hub", "tap:shaken")
        bot_shaken = 1
    elif gesture == motion_sensor.FALLING:
        log.warn("hub", "tap:falling")
    else:
        log.warn("hub", "tap:unknown")

    hub.motion_sensor.reset_tap_count()


timer_pixel = 0


def update_charge_indicator():
    """Show red on the Bluetooth connect-button LED when charging is needed."""
    battery_percent = battery_percent_from_mv(hub.battery_voltage())
    if battery_percent < 60:
        light.color(light.CONNECT, color.RED)


async def on_timer():
    """
    WHEN TIMER > X (time-based event)
    Example: every N seconds, flash something or change speed.
    """
    update_charge_indicator()
    sound.beep(440, 200, 100)
    return # intentional short-circuit to skip heartbeat indicator
    global timer_pixel
    x = timer_pixel % 5
    y = timer_pixel // 5
    light_matrix.set_pixel(x, y, 100)      # heartbeat indicator
    await runloop.sleep_ms(100)
    light_matrix.set_pixel(x, y, 0)        # heartbeat indicator
    timer_pixel = (timer_pixel + 1) % 25    # Wrap 0-24


LONG_PRESS_MS = RobotConfig.get("LongPressMs", 600)


async def on_mission_button_release(direction, heldMs):
    note_activity()

    # Mission A's unit-test menu owns the buttons while it is active.
    if pending_messages or mission_state["active"]:
        return

    if heldMs >= LONG_PRESS_MS:
        log.warn("hub", "long {} press: run mission".format(direction))
        run_mission()
        sound.beep(700, 100, 90)
        return

    step = -1 if direction == "LEFT" else 1
    log.warn("hub", "short {} press: navigate mission".format(direction))
    if navigate_mission(step):
        light_matrix.write(get_mission_number())
        sound.beep(600, 60, 60)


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
async def hub_events_task():
    global last_activity_ms

    # Initial state
    last_face = motion_sensor.up_face()
    last_gesture = motion_sensor.gesture()
    last_left_button = False
    last_right_button = False
    left_press_start_ms = None
    right_press_start_ms = None
    buttons_chorded = False

    # Stop Timer Event
    TIMER_PERIOD_MS = 10000
    last_timer_ms = time.ticks_ms()
    last_activity_ms = last_timer_ms
    
    print("Hub: sys.version: {}".format(sys.version))
    print("Hub: battery_voltage: {} mV -> {}%, battery_temperature: {} C".
        format(hub.battery_voltage(), battery_percent_from_mv(hub.battery_voltage()), hub.battery_temperature()))
    print("Hub: battery_current: {} mA, usb_charge_current: {} mA".
        format(hub.battery_current(), hub.usb_charge_current()))
    
    update_charge_indicator()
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

        # The heartbeat does not reset this timer. Do not shut down while a
        # selected mission is queued or executing.
        if (time.ticks_diff(now, last_activity_ms) >= INACTIVITY_TIMEOUT_MS
                and not pending_messages
                and not mission_state["active"]):
            print("POWER OFF: five minutes of inactivity")
            light_matrix.write("BYE")
            await runloop.sleep_ms(250)
            hub.power_off()
            last_activity_ms = now

        # --------- Track LEFT/RIGHT press duration ----------
        now_left_button = button.pressed(button.LEFT)
        now_right_button = button.pressed(button.RIGHT)

        if now_left_button and not last_left_button:
            left_press_start_ms = now
        if now_right_button and not last_right_button:
            right_press_start_ms = now

        if now_left_button and now_right_button:
            buttons_chorded = True

        if not now_left_button and last_left_button:
            if not buttons_chorded and left_press_start_ms is not None:
                heldMs = time.ticks_diff(now, left_press_start_ms)
                await on_mission_button_release("LEFT", heldMs)
            left_press_start_ms = None

        if not now_right_button and last_right_button:
            if not buttons_chorded and right_press_start_ms is not None:
                heldMs = time.ticks_diff(now, right_press_start_ms)
                await on_mission_button_release("RIGHT", heldMs)
            right_press_start_ms = None

        if not now_left_button and not now_right_button:
            buttons_chorded = False

        last_left_button = now_left_button
        last_right_button = now_right_button

        await runloop.sleep_ms(20)

    return


print("BOOT PLATFORM hub_mgr.py LOADED | modified __SOURCE_MODIFIED_UTC__")
