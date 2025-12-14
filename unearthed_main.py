# LEGO slot:0 autostart

from hub import port, motion_sensor, light_matrix, sound, light, button
import runloop
import time
import motor_pair
import motor

from logger import *
from drivebot import *
from missions import *

# ------------------------------------------------------------
# COMMON SETUP
# ------------------------------------------------------------
# Approximate: 1 cm ≈ 20 motor degrees for SPIKE Prime wheels.
WHEEL_DEG_PER_CM = 20.45    # Smaller Wheel 360 / 17.6cm, tune on your robot

# Proportional gain for heading correction
MOVE_GYRO_KP        = 0.6   # tune between ~0.2 and 1.0
MOVE_MAX_STEERING   = 50    # clamp steering (-100..100 allowed)
MOVE_STEP_DEGREES   = 40    # how many degrees per correction step (1/8th of circumference)
TURN_STEP_DEGREES   = 10

LEFT_MOTOR_PORT = port.A
RIGHT_MOTOR_PORT = port.C
FRONT_MOTOR_PORT = port.B
REAR_MOTOR_PORT = port.E

# ------------------------------------------------------------
# Speed
#- Small motor: -600 to 660
#- Medium motor: -1110 to 1110 (arms)
#- Large motor: -1050 to 1050 (movement)
# ------------------------------------------------------------
MOVE_MOTORS_MAX_DPS = 1050
ARM_MOTORS_MAX_DPS = 1110
# ------------------------------------------------------------

# ------------------------------------------------------------
# ARMS MOVEMENT
# ------------------------------------------------------------
async def move_arm_motor(motor_port, angle_deg, velocity_pct=50):
    """
    runloop coroutine: relative movement by degrees.
    This yields while the motor is busy.
    """
    start_angle = motor.relative_position(motor_port)
    await runloop.sleep_ms(100) # let finish resetting the yaw

    # clamp limits of the velocity in terms of max rating percentage
    velocity = int( velocity_pct * ARM_MOTORS_MAX_DPS / 100 )

    status = await motor.run_for_degrees(motor_port, angle_deg, velocity, stop=motor.BRAKE, acceleration=800, deceleration=800)

    if status == motor.STALLED:
        log("arm motor: stalled!")
    elif status == motor.CANCELLED:
        log("arm motor: cancelled!")
    elif status == motor.ERROR:
        log("arm motor: error!")
    elif status == motor.DISCONNECTED:
        log("arm motor: disconnected!")

    end_angle = motor.relative_position(motor_port)
    actual_movement = end_angle - start_angle
    log("arm motor: requested=", angle_deg, "actual=", actual_movement,
        "start=", start_angle, "end=", end_angle)


async def move_front_arm_motor(angle_deg, velocity_pct=50):
    log("move_front_arm_motor angle_deg=", angle_deg, "velocity=", velocity_pct)
    await move_arm_motor(FRONT_MOTOR_PORT, angle_deg, velocity_pct)


async def move_rear_arm_motor(angle_deg, velocity=50):
    log("move_rear_arm_motor angle_deg=", -angle_deg, "velocity=", velocity)
    await move_arm_motor(REAR_MOTOR_PORT, -angle_deg, velocity)


# ------------------------------------------------------------
# SIMPLE MESSAGE SYSTEM (for broadcast / when I receive)
# ------------------------------------------------------------
pending_messages = []    # FIFO queue of messages
waiting_for = {}        # name -> True/False for "broadcast and wait"
def broadcast(name):
    """
    Equivalent of 'broadcast [name]' in word blocks.
    """
    pending_messages.append(name)


# ------------------------------------------------------------
# EVENT HANDLERS
# ------------------------------------------------------------
async def on_tilt(face):
    """
    WHEN TILTED <face>
    """
    sound.beep(800, 200, 100);
    if face == motion_sensor.FRONT:
        log("tilt: front, stop")
    elif face == motion_sensor.BACK:
        log("tilt: back, stop")
    elif face == motion_sensor.LEFT:
        log("tilt: left, stop")
    elif face == motion_sensor.RIGHT:
        log("tilt: right, stop")
    else:
        log("tilt: unknown, stop")

    motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)


async def on_tap(gesture):
    """
    WHEN TAPPED / WHEN DOUBLE TAPPED / WHEN SHAKEN
    """
    log("on_tap")
    sound.beep(640, 200, 100);
    if gesture == motion_sensor.TAPPED:
        log("tap: single")
    elif gesture == motion_sensor.DOUBLE_TAPPED:
        log("tap: double, stop")
        motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)
    elif gesture == motion_sensor.SHAKEN:
        log("tap: shaken, stop")
        motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)
    elif gesture == motion_sensor.FALLING:
        log("tap: falling, stop")
        motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)
    else:
        log("tap: unknown, stop")
        motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)

    motion_sensor.reset_tap_count()


timer_pixel = 0
async def on_timer():
    """
    WHEN TIMER > X (time-based event)
    Example: every N seconds, flash something or change speed.
    """
    # log("on_timer")
    sound.beep(440, 200, 100);
    global timer_pixel
    x = timer_pixel % 5
    y = timer_pixel // 5
    # log("x =", x, "y =", y)
    light_matrix.set_pixel(x, y, 100)      # heartbeat indicator
    await runloop.sleep_ms(100)
    light_matrix.set_pixel(x, y, 0)        # heartbeat indicator
    timer_pixel = (timer_pixel + 1) % 25    # Wrap 0-24


mission_number = 0
async def on_left_press():
    """
    WHEN LEFT BUTTON is pressed
    """
    global mission_number
    mission_number = (mission_number + 1) % total_missions
    mission_letter = chr(ord('A') + (mission_number % 26))
    light_matrix.write(mission_letter);


async def on_right_press():
    """
    WHEN RIGHT BUTTON is pressed
    """
    log("right_pressed")
    mission_letter = chr(ord('A') + (mission_number % 26))
    broadcast("mission_" + str(mission_letter))


# ------------------------------------------------------------
# HUB EVENTs HANDLING
# ------------------------------------------------------------
async def hub_events_control():
    # Initial state
    last_face = motion_sensor.up_face()
    last_gesture = motion_sensor.gesture()
    last_left_button = False
    last_right_button = False

    # Stop Timer Event
    TIMER_PERIOD_MS = 3000
    last_timer_ms = time.ticks_ms()

    while True:
        #log("Hub Events")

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

        await runloop.sleep_ms(10)


# ------------------------------------------------------------
# MISSIONs EXECUTION
# ------------------------------------------------------------

async def missions_execution():
    while True:
        # ---------- WHEN I RECEIVE [message] ----------
        # log("missions_execution")
        if pending_messages:
            msg = pending_messages.pop(0)
            await on_message(msg)

        await runloop.sleep_ms(10)


# ------------------------------------------------------------
# MAIN RUNLOOPS
# ------------------------------------------------------------
runloop.run(
    hub_events_control(),
    missions_execution()
    )
