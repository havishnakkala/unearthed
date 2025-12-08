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
def log(args, kwargs)
    if DEBUG
        print(args, kwargs)


# ------------------------------------------------------------
# COMMON SETUP
# ------------------------------------------------------------
# Approximate 1 cm ≈ 20 motor degrees for SPIKE Prime wheels.
WHEEL_DEG_PER_CM = 20 # tune on your robot

# Proportional gain for heading correction
MOVE_GYRO_KP        = 0.2   # tune between ~0.2 and 1.0
MOVE_MAX_STEERING   = 50    # clamp steering (-100..100 allowed)
MOVE_STEP_DEGREES   = 90    # how many degrees per correction step

LEFT_MOTOR_PORT = port.A
RIGHT_MOTOR_PORT = port.C
FRONT_MOTOR_PORT = port.B
REAR_MOTOR_PORT = port.E

def init_drivebase()
    motor_pair.pair(motor_pair.PAIR_1, LEFT_MOTOR_PORT, RIGHT_MOTOR_PORT)  # Pair motors A (left) and B (right) as PAIR_1    
    motion_sensor.reset_yaw(0)  # Use current heading as 0°


# ------------------------------------------------------------
# TANK MOVEMENT
# ------------------------------------------------------------

async def drive_straight_cm(distance_cm, velocity=360)
    
    Drive straight for distance_cm (can be + or -) using yaw correction.
    velocity degsec magnitude for the pair.
    
    motion_sensor.reset_yaw(0)

    # Decide forward (+1) vs reverse (-1)
    direction = 1
    if distance_cm  0
        direction = -1
        distance_cm = -distance_cm

    # Convert to motor degrees (per wheel)
    total_degrees = int(distance_cm  WHEEL_DEG_PER_CM)
    done_degrees = 0

    # Use current yaw as the target heading
    motion_sensor.reset_yaw(0)

    while done_degrees  total_degrees
        # How far is left to go in degrees
        remaining = total_degrees - done_degrees
        step = MOVE_STEP_DEGREES if remaining  MOVE_STEP_DEGREES else remaining

        # Read current yaw (decidegrees → 10 = 1 degree)
        yaw, pitch, roll = motion_sensor.tilt_angles() # yaw, pitch, roll

        # Simple P-controller on yaw
        error = yaw        # target yaw = 0 decidegrees
        steering = int(direction  MOVE_GYRO_KP  error)
        log(yaw=, yaw, pitch=, pitch, roll=, roll)

        # Clamp steering into allowed range
        if steering  MOVE_MAX_STEERING
            steering = MOVE_MAX_STEERING
        elif steering  -MOVE_MAX_STEERING
            steering = -MOVE_MAX_STEERING

        # Move this small step with steering correction.
        # degrees is always positive; velocity sign sets direction.
        await motor_pair.move_for_degrees(
            motor_pair.PAIR_1,
            step,
            steering,
            velocity=direction  velocity,
            stop=motor.CONTINUE # don't fully brake between steps
        )

        done_degrees += step

    # At the very end, stop and brake
    motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)

async def drive_forward_cm(distance_cm, velocity=360)
    # positive distance
    await drive_straight_cm(abs(distance_cm), velocity)

async def drive_reverse_cm(distance_cm, velocity=360)
    # positive distance, but drive backwards
    await drive_straight_cm(-abs(distance_cm), velocity)


# ---------------- GLOBALS USED BY TURN LOGIC ---------------------

DEFAULT_VELOCITY = 200    # degsec, ~150–300 is a good range
TOLERANCE_DEG = 1        # how close to target is “good enough”

async def gyro_turn_deg(angle_deg, velocity=DEFAULT_VELOCITY)
    
    Turn the robot by angle_deg degrees using the gyro.
    angle_deg  0- turn one way (clockwise)
    angle_deg  0- turn the other way (counterclockwise)
    Works best for angle_deg = ~170.
    

    log(turn angle=, angle_deg)

    # No turn requested
    if angle_deg == 0
        return

    # Reset yaw to 0 and wait until the hub is stable
    motion_sensor.reset_yaw(0)
    await runloop.until(motion_sensor.stable)

    # Target and tolerance in decidegrees (tilt_angles() uses x10)
    target_dd = int(angle_deg  10)
    tol_dd = int(TOLERANCE_DEG  10)

    # Decide steering direction based on sign of angle
    # NOTE with standard SPIKE, steering = -100 tends to make yaw increase,
    # and steering = +100 tends to make yaw decrease. If your robot spins
    # the “wrong” direction, just swap these two.
    if angle_deg  0
        steering = -100    # spin until yaw goes positive towards +target
    else
        steering = 100    # spin until yaw goes negative towards -target

    # Condition function for runloop.until
    def reached_target()
        yaw_dd = motion_sensor.tilt_angles()[0]                         # decidegrees
        if angle_deg  0
            # stop once yaw = (target - tolerance)
            return yaw_dd = (target_dd - tol_dd)
        else
            # stop once yaw = (target + tolerance)
            return yaw_dd = (target_dd + tol_dd)
    
    motor_pair.move(motor_pair.PAIR_1, steering, velocity=velocity)     # Start spinning
    await runloop.until(reached_target)         # Wait until gyro says we’re close enough    
    motor_pair.stop(motor_pair.PAIR_1)          # Stop motors


# ------------------------------------------------------------
# ARMS MOVEMENT
# ------------------------------------------------------------
async def move_arm_motor(motor_port, angle_deg, velocity=300)
    
    runloop coroutine relative movement by degrees.
    This yields while the motor is busy.
    
    start_angle = motor.relative_position(motor_port)

    status = await motor.run_for_degrees(motor_port, angle_deg, velocity)
    motor.stop(motor.HOLD)    
    if status == motor.STALLED
        log(⚠️ arm motor stalled!)
    elif status == motor.CANCELLED
        log(⚠️ arm motor cancelled!)
    elif status == motor.ERROR
        log(⚠️ arm motor error!)
    elif status == motor.DISCONNECTED
        log(⚠️ arm motor disconnected!)

    end_angle = motor.relative_position(motor_port)
    actual_movement = end_angle - start_angle
    log(arm motor requested=, angle_deg, actual=, actual_movement, 
        start=, start_angle, end=, end_angle)


async def move_front_arm_motor(angle_deg, velocity=300)
    log(move_front_arm_motor angle_deg=, angle_deg, velocity=, velocity)
    await move_arm_motor(FRONT_MOTOR_PORT, angle_deg, velocity)


async def move_rear_arm_motor(angle_deg, velocity=300)
    log(move_rear_arm_motor angle_deg=, -angle_deg, velocity=, velocity)
    await move_arm_motor(REAR_MOTOR_PORT, -angle_deg, velocity)


# ------------------------------------------------------------
# MISSIONS
# ------------------------------------------------------------

async def mission_A()
    log(mission_A)     
    await drive_forward_cm(30, velocity=400)    # Drive forward 40 cm
    await runloop.sleep_ms(500)                 # Short pause
    await drive_reverse_cm(28, velocity=500)    # Drive back 40 cm


async def mission_B()
    log(mission_B)
    while True
        await gyro_turn_deg(90, 200)
        await runloop.sleep_ms(100)
        await gyro_turn_deg(90, 200)
        await runloop.sleep_ms(100)
    

async def mission_C()
    log(mission_C)
    await move_front_arm_motor(120)
    await runloop.sleep_ms(50)
    await move_front_arm_motor(-120)
    await runloop.sleep_ms(50)
    await move_rear_arm_motor(120)
    await runloop.sleep_ms(50)
    await move_rear_arm_motor(-120)
    await runloop.sleep_ms(50)

# ------------------------------------------------------------
# SIMPLE MESSAGE SYSTEM (for broadcast  when I receive)
# ------------------------------------------------------------
pending_messages = []    # FIFO queue of messages
waiting_for = {}         # name - TrueFalse for broadcast and wait
def broadcast(name)
    
    Equivalent of 'broadcast [name]' in word blocks. Just enqueue a message name.
    
    pending_messages.append(name)


# ------------------------------------------------------------
# EVENT HANDLERS
# ------------------------------------------------------------
async def on_tilt(face)
    
    WHEN TILTED face
    
    sound.beep(800, 200, 100);
    if face == motion_sensor.FRONT
        log(tilt front, stop)
    elif face == motion_sensor.BACK
        log(tilt back, stop)
    elif face == motion_sensor.LEFT
        log(tilt left, stop)
    elif face == motion_sensor.RIGHT
        log(tilt right, stop)
    else
        log(tilt unknown, stop)

    motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)


async def on_tap(gesture)
    
    WHEN TAPPED  WHEN DOUBLE TAPPED  WHEN SHAKEN
    
    log(on_tap)
    sound.beep(640, 200, 100);
    if gesture == motion_sensor.TAPPED
        log(tap single)
    elif gesture == motion_sensor.DOUBLE_TAPPED
        log(tap double, stop)
        motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)
    elif gesture == motion_sensor.SHAKEN
        log(tap shaken, stop)
        motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)
    elif gesture == motion_sensor.FALLING
        log(tap falling, stop)
        motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)
    else
        log(tap unknown, stop)
        motor_pair.stop(motor_pair.PAIR_1, stop=motor.BRAKE)

    motion_sensor.reset_tap_count()


timer_pixel = 0
async def on_timer()
    
    WHEN TIMER  X (time-based event)
    Example every N seconds, flash something or change speed.
    
    # log(on_timer)
    sound.beep(440, 200, 100);
    global timer_pixel
    x = timer_pixel % 5
    y = timer_pixel  5
    # log(x =, x, y =, y)
    light_matrix.set_pixel(x, y, 100)       # heartbeat indicator
    await runloop.sleep_ms(100)
    light_matrix.set_pixel(x, y, 0)         # heartbeat indicator
    timer_pixel = (timer_pixel + 1) % 25    # Wrap 0-24


mission_number = 0
total_missions = 3
async def on_left_press()
    
    WHEN LEFT BUTTON is pressed
    
    global mission_number
    mission_number = (mission_number + 1) % total_missions
    mission_letter = chr(ord('A') + (mission_number % 26))
    light_matrix.write(mission_letter);


async def on_right_press()
    
    WHEN RIGHT BUTTON is pressed
    
    log(right_pressed)
    mission_letter = chr(ord('A') + (mission_number % 26))
    broadcast(mission_ + str(mission_letter))


# On Message Event
async def on_message(name)
    
    WHEN I RECEIVE [name]
    Handle all named broadcasts in one place.
    
    light.color(light.POWER, color.RED)
    log(mission begins)

    if name == mission_A
        await mission_A()
    elif name == mission_B
        await mission_B()
    elif name == mission_C
        await mission_C()
    else
        await runloop.sleep_ms(50)

    light.color(light.POWER, color.GREEN)
    log(mission ends)


# ------------------------------------------------------------
# HUB EVENTs HANDLING
# ------------------------------------------------------------
async def hub_events_control()
    # Initial state
    last_face = motion_sensor.up_face()
    last_gesture = motion_sensor.gesture()
    last_left_button = False
    last_right_button = False

    # Stop Timer Event
    TIMER_PERIOD_MS = 3000
    last_timer_ms = time.ticks_ms()

    init_drivebase()

    while True
        #log(Hub Events)

        # ---------- WHEN TILTED ----------
        face = motion_sensor.up_face()
        if face != last_face
            await on_tilt(face)
            last_face = face

        # ---------- WHEN TAPPED  SHAKEN ----------
        gesture = motion_sensor.gesture()
        if gesture != last_gesture and gesture != 0
            await on_tap(gesture)
            last_gesture = gesture

        # ---------- WHEN TIME (timer event) ----------
        now = time.ticks_ms()
        if time.ticks_diff(now, last_timer_ms) = TIMER_PERIOD_MS
            await on_timer()
            last_timer_ms = now

        # --------- Detect rising edge on LEFT ----------
        now_left_button = button.pressed(button.LEFT)
        if not now_left_button and last_left_button
            await on_left_press()
        last_left_button = now_left_button

        # --------- Detect rising edge on RIGHT ----------
        now_right_button = button.pressed(button.RIGHT)
        if not now_right_button and last_right_button
            await on_right_press()
        last_right_button = now_right_button

        await runloop.sleep_ms(10)


# ------------------------------------------------------------
# MISSIONs EXECUTION
# ------------------------------------------------------------
async def missions_execution()
    while True
        # ---------- WHEN I RECEIVE [message] ----------
        # log(missions_execution)
        if pending_messages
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