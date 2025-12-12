from hub import port, motion_sensor, light_matrix, sound, light, button
import color
import runloop
import time
import motor_pair
import motor

# ------------------------------------------------------------
# TROUBLESHOOT LOGGING
# ------------------------------------------------------------
DEBUG = True
def log(*args, **kwargs):
    if DEBUG:
        print(*args, **kwargs)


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
# TANK MOVEMENT
# ------------------------------------------------------------

def init_drivebase():
    motor_pair.pair(motor_pair.PAIR_1, LEFT_MOTOR_PORT, RIGHT_MOTOR_PORT)# Pair motors A (left) and B (right) as PAIR_1
    motion_sensor.reset_yaw(0)# Use current heading as 0°


async def drive_straight_cm(distance_cm, velocity_pct=30):
    """
    Drive straight for distance_cm (can be + or -) using yaw correction.
    velocity: deg/sec magnitude for the pair.
    """
    # Decide forward (+1) vs reverse (-1)
    relative_pos_motor_port = LEFT_MOTOR_PORT if distance_cm < 0 else RIGHT_MOTOR_PORT
    direction = -1 if distance_cm < 0 else 1
    distance_cm = abs(distance_cm)

    # Reset current yaw and current relative position of left wheel
    motion_sensor.reset_yaw(0)
    motor.reset_relative_position(relative_pos_motor_port, 0)
    await runloop.sleep_ms(100) # let finish resetting the yaw
    await runloop.until(motion_sensor.stable)

    # compute distances
    rel_pos = motor.relative_position(relative_pos_motor_port)
    total_distance_cm = abs(int(distance_cm * WHEEL_DEG_PER_CM)) # Convert to motor degrees (per wheel)

    # speed ratings of movement motors
    velocity = int( velocity_pct * MOVE_MOTORS_MAX_DPS / 100 )

    while rel_pos < total_distance_cm:
        # Compure remainig distance based on right wheel relative position
        rel_pos = motor.relative_position(relative_pos_motor_port)
        remaining = total_distance_cm - rel_pos
        step = MOVE_STEP_DEGREES if remaining > MOVE_STEP_DEGREES else remaining
        motor_stop = motor.CONTINUE if remaining > MOVE_STEP_DEGREES else motor.BRAKE

        if abs(remaining) < 2:
            break

        # Read current yaw (decidegrees)
        yaw, pitch, roll = motion_sensor.tilt_angles() # yaw, pitch, roll

        # target yaw = 0 degrees
        steering = int(direction * MOVE_GYRO_KP * yaw)    # Tune robot (may need to add factor -1)
        if steering > MOVE_MAX_STEERING:    # Clamp limits
            steering = MOVE_MAX_STEERING
        elif steering < -MOVE_MAX_STEERING:
            steering = -MOVE_MAX_STEERING

        log("yaw=", yaw, "steering=", steering, "rel_pos=", rel_pos, "total_distance_cm=", total_distance_cm)

        # Move this small step with steering correction.
        # degrees is always positive; velocity sign sets direction.
        await motor_pair.move_for_degrees(
            motor_pair.PAIR_1,
            step,
            steering,
            velocity=direction * velocity,
            stop=motor_stop
        )

    # At the very end, stop and brake
    motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)


async def drive_cm(distance_cm, velocity_pct=30):
    """
    Drive for distance_cm (can be + or -) without correction.
    velocity: deg/sec magnitude for the pair.
    """
    # Decide forward (+1) vs reverse (-1)
    relative_pos_motor_port = LEFT_MOTOR_PORT if distance_cm < 0 else RIGHT_MOTOR_PORT
    direction = -1 if distance_cm < 0 else 1
    distance_cm = abs(distance_cm)

    # Reset current yaw and current relative position of left wheel
    motor.reset_relative_position(relative_pos_motor_port, 0)
    await runloop.sleep_ms(40) # let finish resetting the yaw
    await runloop.until(motion_sensor.stable)

    # compute distances
    rel_pos = motor.relative_position(relative_pos_motor_port)
    total_distance_cm = abs(int(distance_cm * WHEEL_DEG_PER_CM)) # Convert to motor degrees (per wheel)

    # speed ratings of movement motors
    velocity = int( velocity_pct * MOVE_MOTORS_MAX_DPS / 100 )

    while rel_pos < total_distance_cm:
        remaining = total_distance_cm - rel_pos

        await motor_pair.move_for_degrees(
            motor_pair.PAIR_1,
            remaining,
            0,
            velocity=direction * velocity,
            stop=motor.BRAKE
        )

        rel_pos = motor.relative_position(relative_pos_motor_port)
        log("rel_pos=", rel_pos, "total_distance_cm=", total_distance_cm)


async def drive_forward_cm(distance_cm, velocity_pct=30, straight=0):
    if straight:
        await drive_straight_cm(abs(distance_cm), velocity_pct)
    else:
        await drive_cm(abs(distance_cm), velocity_pct)


async def drive_reverse_cm(distance_cm, velocity_pct=30, straight=0):
    if straight:
        await drive_straight_cm(-abs(distance_cm), velocity_pct)
    else:
        await drive_cm(-abs(distance_cm), velocity_pct)


async def gyro_turn_deg(angle_deg, velocity_pct=20):
    # reset the yaw
    motion_sensor.reset_yaw(0)
    await runloop.sleep_ms(100) # let finish resetting the yaw
    await runloop.until(motion_sensor.stable)

    start_yaw, start_pitch, start_roll = motion_sensor.tilt_angles()
    target_yaw = start_yaw + angle_deg * 10
    elapsed = 0

    # clamp limits of the velocity in terms of max rating percentage
    velocity = int( velocity_pct * MOVE_MOTORS_MAX_DPS / 100 )

    while True:
        yaw, pitch, roll = motion_sensor.tilt_angles()
        error = target_yaw - yaw

        # error tolerance
        if abs(error) <= 1:
            break

        # time limit
        if elapsed >= 3000:
            break

        # translate error into the speed, correct the speed
        speed = 1.5 * error

        # clamp the speed
        if speed > velocity:
            speed = velocity
        elif speed < -velocity:
            speed = -velocity

        speed = int(speed)

        # Turn in place: motors in opposite directions
        motor.run(LEFT_MOTOR_PORT, speed)
        motor.run(RIGHT_MOTOR_PORT, speed)

        # Small delay
        await runloop.sleep_ms(10)
        elapsed += 10
        log("error=", error, "yaw=", yaw, "speed=", speed,"elapsed=", elapsed, "target_yaw=", target_yaw, "velocity=", velocity)

    # Stop both motors at the end
    motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)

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
# MISSIONS
# ------------------------------------------------------------

async def mission_A():
    log("mission_A")
    while True:
        await drive_forward_cm(40, velocity_pct=40, straight=1)    # Drive forward 40%
        await runloop.sleep_ms(50)                                # Short pause
        # await gyro_turn_deg(90, velocity_pct=20)
        # await runloop.sleep_ms(100)
        await drive_reverse_cm(-40, velocity_pct=40, straight=1)    # Drive forward 40%
        await runloop.sleep_ms(50)                                # Short pause
        # await gyro_turn_deg(90, velocity_pct=20)
        # await runloop.sleep_ms(100)
        await drive_forward_cm(40, velocity_pct=40)    # Drive forward 40%
        await runloop.sleep_ms(50)                    # Short pause
        # await gyro_turn_deg(90, velocity_pct=20)
        # await runloop.sleep_ms(100)
        await drive_reverse_cm(-40, velocity_pct=40)    # Drive forward 40%
        await runloop.sleep_ms(50)                    # Short pause
        # await gyro_turn_deg(90, velocity_pct=20)
        # await runloop.sleep_ms(100)
        # await drive_forward_cm(60, velocity_pct=60)    # Drive forward 40%
        # await runloop.sleep_ms(100)                    # Short pause
        # await gyro_turn_deg(90, velocity_pct=20)
        # await runloop.sleep_ms(100)


async def mission_B():
    log("mission_B")
    await gyro_turn_deg(90, velocity_pct=20)
    await runloop.sleep_ms(100)
    await gyro_turn_deg(-90, velocity_pct=30)


async def mission_C():
    log("mission_C")
    while True:
        await move_front_arm_motor(270)
        await runloop.sleep_ms(50)
        await move_front_arm_motor(-270)
        await runloop.sleep_ms(50)
        await move_rear_arm_motor(120)
        await runloop.sleep_ms(50)
        await move_rear_arm_motor(-120)
        await runloop.sleep_ms(50)


async def mission_D():
    log("mission_D: TipTheScales")
    #await drive_reverse_cm(10, velocity_pct=40)
    await drive_forward_cm(30, velocity_pct=40, straight=1)
    await runloop.sleep_ms(100)
    await gyro_turn_deg(-90, velocity_pct=20)
    await runloop.sleep_ms(100)
    await drive_forward_cm(96, velocity_pct=40, straight=1)
    await gyro_turn_deg(90, velocity_pct=20)
    await runloop.sleep_ms(100)
    await drive_forward_cm(2, velocity_pct=40, straight=1)
    await move_front_arm_motor(180)
    await runloop.sleep_ms(50)
    await move_front_arm_motor(-180)
    await runloop.sleep_ms(50)
    # Mission Accomplished
    await drive_reverse_cm(2, velocity_pct=40)
    await gyro_turn_deg(-90, velocity_pct=20)
    await runloop.sleep_ms(50)
    await drive_forward_cm(30, velocity_pct=40)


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
total_missions = 4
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


# On Message Event
async def on_message(name):
    """
    WHEN I RECEIVE [name]
    Handle all named broadcasts in one place.
    """
    light.color(light.POWER, color.RED)
    log("mission begins")

    if name == "mission_A":
        await mission_A()
    elif name == "mission_B":
        await mission_B()
    elif name == "mission_C":
        await mission_C()
    elif name == "mission_D":
        await mission_D()
    else:
        await runloop.sleep_ms(50)

    light.color(light.POWER, color.GREEN)
    log("mission ends")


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

    init_drivebase()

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
