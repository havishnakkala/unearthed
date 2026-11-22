# LEGO slot:0 autostart

# =========================
# port_scan.py - standalone hardware discovery tool
# =========================
# Run THIS file directly (open it, use the file-actions Run button) - it does
# NOT touch main.py or RobotConfig, so it can never crash on a wrong/guessed
# port. It probes each port A-F defensively (every hardware call is wrapped
# in try/except) to report what's actually plugged in where.

import runloop
from hub import port as hub_port, light_matrix, sound, motion_sensor, button
import hub
import sys
import motor
import color_sensor
import distance_sensor
import device

_PORTS = [("A", hub_port.A), ("B", hub_port.B), ("C", hub_port.C),
          ("D", hub_port.D), ("E", hub_port.E), ("F", hub_port.F)]

# Physical-perspective button mapping. Test c updates these if the hub API's
# LEFT/RIGHT names do not match the user's view of the upright display.
_PHYSICAL_LEFT_BUTTON = button.LEFT
_PHYSICAL_RIGHT_BUTTON = button.RIGHT


def _hex_id(value):
    """Format bytes-like hardware identifiers without requiring binascii."""
    try:
        return "".join("{:02X}".format(byte) for byte in value)
    except Exception:
        return repr(value)


def _optional_call(module, name):
    """Return (available, value) for a zero-argument firmware API."""
    try:
        fn = getattr(module, name)
    except Exception:
        return False, None
    try:
        return True, fn() if callable(fn) else fn
    except Exception as exc:
        return True, "FAILED: " + repr(exc)


async def _print_hub_info(state=None):
    """Test a: print every stable hub/runtime identifier exposed by firmware."""
    print("== TEST a: HUB INFO ==")

    available, value = _optional_call(hub, "device_uuid")
    print("Hub device UUID:", value if available else "not exposed")
    available, value = _optional_call(hub, "hardware_id")
    print("Hub hardware ID:", value if available else "not exposed")

    print("sys.version:", sys.version)
    print("sys.platform:", getattr(sys, "platform", "not exposed"))
    print("sys.byteorder:", getattr(sys, "byteorder", "not exposed"))
    implementation = getattr(sys, "implementation", None)
    print("sys.implementation:", implementation if implementation is not None else "not exposed")
    if implementation is not None:
        print("MicroPython implementation name:", getattr(implementation, "name", "unknown"))
        print("MicroPython implementation version:", getattr(implementation, "version", "unknown"))
        print("Board/MCU:", getattr(implementation, "_machine", "not exposed"))
        print("MPY ABI:", getattr(implementation, "_mpy", "not exposed"))

    try:
        import os
        uname = getattr(os, "uname", None)
        print("OS uname:", uname() if uname else "not exposed")
        statvfs = getattr(os, "statvfs", None)
        if statvfs:
            fs = statvfs("/")
            block_size = fs[0]
            print("Filesystem size:", block_size * fs[2], "bytes")
            print("Filesystem free:", block_size * fs[3], "bytes")
        else:
            print("Filesystem capacity: not exposed")
    except Exception as exc:
        print("OS uname: unavailable", repr(exc))

    try:
        import machine
        unique_id = getattr(machine, "unique_id", None)
        if unique_id:
            print("Machine unique ID:", _hex_id(unique_id()))
        else:
            print("Machine unique ID: not exposed")
        available, value = _optional_call(machine, "freq")
        print("CPU frequency:", value if available else "not exposed")
        available, reset_cause = _optional_call(machine, "reset_cause")
        print("Reset cause:", reset_cause if available else "not exposed")
        if available and isinstance(reset_cause, int):
            reset_name = "unknown"
            for name in ("PWRON_RESET", "HARD_RESET", "WDT_RESET",
                         "DEEPSLEEP_RESET", "SOFT_RESET", "BROWN_OUT_RESET"):
                if getattr(machine, name, None) == reset_cause:
                    reset_name = name
                    break
            print("Reset cause name:", reset_name)
    except Exception as exc:
        print("Machine unique ID: unavailable", repr(exc))

    try:
        import time
        ticks_ms = getattr(time, "ticks_ms", None)
        if ticks_ms:
            print("Uptime:", ticks_ms(), "ms")
        else:
            print("Uptime: not exposed")
    except Exception as exc:
        print("Uptime: unavailable", repr(exc))

    try:
        import gc
        print("Heap allocated:", gc.mem_alloc(), "bytes")
        print("Heap free:", gc.mem_free(), "bytes")
    except Exception as exc:
        print("Heap information: unavailable", repr(exc))

    # API names vary across LEGO firmware releases. Probe known read-only
    # names and report absence instead of assuming they exist.
    version_found = False
    for name in ("firmware_version", "os_version", "version"):
        available, value = _optional_call(hub, name)
        if available:
            print("hub." + name + ":", value)
            version_found = True
    if not version_found:
        print("LEGO firmware version: host RPC only (see VS Code Connected status)")
        print("Hub RPC protocol version: host RPC only (see VS Code Connected status)")
        print("Hub-side build versions: use sys.version and OS uname above")

    # SPIKE application firmware normally does not expose Bluetooth/Wi-Fi
    # MAC addresses to user programs.
    mac_found = False
    for name in ("bluetooth_address", "mac_address", "mac"):
        available, value = _optional_call(hub, name)
        if available:
            print("hub." + name + ":", _hex_id(value) if not isinstance(value, str) else value)
            mac_found = True
    if not mac_found:
        print("MAC/Bluetooth address: not exposed by hub API")

    print("== END HUB INFO ==")
    print("")
    await runloop.sleep_ms(100)

# LEGO Motor Device Type ids (from the SPIKE Prime protocol enums docs).
MOTOR_TYPE_BY_ID = {
    0x30: "Medium",
    0x31: "Large",
    0x41: "Small",
}

# A wheel motor spinning forward pivots the robot around the OTHER (still)
# wheel, so yaw changes; an arm motor doesn't touch the ground and yaw stays flat.
WHEEL_YAW_THRESHOLD_DEG = 3.0

# Standalone fallback when yaw calibration is skipped or inconclusive.
# Copy a confirmed value into RobotConfig["RightTurnYawSign"] for production.
RIGHT_TURN_YAW_SIGN = 1


def _readYawDeg():
    try:
        return motion_sensor.tilt_angles()[0] * -1 / 10.0  # deci-deg -> deg, same convention as SensorHub
    except Exception:
        return None


async def _wait_for_button_press():
    """Waits for LEFT or RIGHT to be pressed, then released (a full click) -
    lets YOU control timing instead of guessing a reaction-time delay."""
    while not (button.pressed(button.LEFT) or button.pressed(button.RIGHT)):
        await runloop.sleep_ms(20)
    while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
        await runloop.sleep_ms(20)


async def _wait_for_button_choice():
    """Waits for LEFT or RIGHT to be pressed, then released, and reports
    WHICH one was pressed - used for a 2-way question (not just "continue")."""
    while not (button.pressed(button.LEFT) or button.pressed(button.RIGHT)):
        await runloop.sleep_ms(20)
    choice = "LEFT" if button.pressed(_PHYSICAL_LEFT_BUTTON) else "RIGHT"
    while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
        await runloop.sleep_ms(20)
    return choice


async def _wait_for_api_button_choice():
    """Return the raw firmware button name, ignoring physical calibration."""
    while not (button.pressed(button.LEFT) or button.pressed(button.RIGHT)):
        await runloop.sleep_ms(20)
    choice = "LEFT" if button.pressed(button.LEFT) else "RIGHT"
    while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
        await runloop.sleep_ms(20)
    return choice


# How much yaw must change during the manual-turn calibration to trust it.
YAW_CALIBRATION_THRESHOLD_DEG = 3.0


async def _calibrate_yaw_orientation():
    """Firmware doesn't document the yaw sign convention, so this asks a
    human to turn the robot a known way (unambiguous) and derives it."""
    print("== YAW CHECK ==")
    print("By hand, turn robot's front toward its own RIGHT.")
    print("Don't turn yet. Press LEFT/RIGHT to start.")
    await _wait_for_button_press()
    yawBefore = _readYawDeg()
    sound.beep(500, 100, 70)

    print("Turn RIGHT now. Press LEFT/RIGHT when done.")
    await _wait_for_button_press()
    yawAfter = _readYawDeg()
    sound.beep(900, 150, 90)
    print("Put it back down.")

    if yawBefore is None or yawAfter is None:
        print("Yaw read failed. Using default sign.")
        print("== END YAW CHECK ==")
        print("")
        return None

    yawDelta = yawAfter - yawBefore
    print("Yaw delta:", round(yawDelta, 1), "deg")

    if abs(yawDelta) < YAW_CALIBRATION_THRESHOLD_DEG:
        print("No clear turn detected. Using default sign.")
        print("== END YAW CHECK ==")
        print("")
        return None

    derivedSign = -1 if yawDelta < 0 else 1
    print("Right turn -> yaw",
          "down" if yawDelta < 0 else "up")
    print("Sign =", derivedSign,
            "(file has", RIGHT_TURN_YAW_SIGN, ")")
    print("== END YAW CHECK ==")
    print("")
    return derivedSign


def _probe_motor(p):
    try:
        motor.relative_position(p)
        return True
    except Exception:
        return False


def _probe_color(p):
    try:
        color_sensor.reflection(p)
        return True
    except Exception:
        return False


def _probe_distance(p):
    try:
        distance_sensor.distance(p)
        return True
    except Exception:
        return False


def _classify(p):
    tags = []
    if _probe_motor(p):
        tags.append("Motor")
    if _probe_color(p):
        tags.append("Color/Light")
    if _probe_distance(p):
        tags.append("Distance")
    return "+".join(tags) if tags else "Empty/Unknown"


def _motor_info(p):
    """Returns (typeName, deviceId) for a motor port, or None if unreadable."""
    try:
        devId = device.id(p)
    except Exception:
        return None
    return MOTOR_TYPE_BY_ID.get(devId, "Unknown"), devId


async def _identify_types():
    await runloop.sleep_ms(150)  # let any prior print burst settle first
    print("== DEVICE SCAN ==")
    results = {}
    motor_info = {}
    for letter, p in _PORTS:
        kind = _classify(p)
        results[letter] = kind
        if "Motor" in kind:
            info = _motor_info(p)
            motor_info[letter] = info
            if info:
                print("Port", letter, ":", kind,
                      info[0], "Motor id", info[1])
            else:
                print("Port", letter, ":", kind, "(id unknown)")
        else:
            print("Port", letter, ":", kind)
        await runloop.sleep_ms(150)  # pace prints - avoid BLE desync

    print("== SCAN DONE ==")
    print("")
    return results, motor_info


def _show_button_reference(x, fallback):
    """Light one display-edge cell; fall back to a letter on older firmware."""
    try:
        light_matrix.clear()
        light_matrix.set_pixel(x, 2, 100)
    except Exception:
        light_matrix.write(fallback)


async def _identify_button_orientation(state):
    """Test c: map API button constants to the user's physical perspective."""
    global _PHYSICAL_LEFT_BUTTON, _PHYSICAL_RIGHT_BUTTON

    print("== BUTTON ORIENTATION TEST ==")
    print("Hold the hub so its display is upright/readable.")
    print("A cell will light on one edge of the display.")

    _show_button_reference(0, "L")
    print("Press the physical button nearest the LIT LEFT edge.")
    left_api = await _wait_for_api_button_choice()
    sound.beep(550, 80, 70)

    _show_button_reference(4, "R")
    print("Press the physical button nearest the LIT RIGHT edge.")
    right_api = await _wait_for_api_button_choice()
    sound.beep(750, 80, 70)
    try:
        light_matrix.clear()
    except Exception:
        pass

    print("Physical LEFT reported API", left_api)
    print("Physical RIGHT reported API", right_api)
    if left_api == right_api:
        print("INVALID: both sides reported the same button. Retry test c.")
        return

    _PHYSICAL_LEFT_BUTTON = button.LEFT if left_api == "LEFT" else button.RIGHT
    _PHYSICAL_RIGHT_BUTTON = button.LEFT if right_api == "LEFT" else button.RIGHT
    state["physicalLeftApi"] = left_api
    state["physicalRightApi"] = right_api
    print("Button mapping saved for all following tests.")
    print("== END BUTTON ORIENTATION ==")
    print("")


async def _wiggle_motors(results, rightTurnYawSign):
    """Pulses each detected motor, one at a time, with its port letter on
    the display, so you can visually match port -> physical motor. Also
    measures the hub's yaw change during each spin: a wheel motor pivots the
    robot (yaw changes), an arm motor doesn't (yaw stays flat)."""
    motor_letters = [letter for letter, kind in results.items() if "Motor" in kind]
    if not motor_letters:
        print("No motors found.")
        return None, None, {}, {}

    print("== WHEEL TEST ==")
    print("Keep robot free on ground.")
    portMap = dict(_PORTS)
    wheel_candidates = []  # [(letter, yawDeltaDeg), ...]
    motor_kinds = {}  # letter -> ("WHEEL"/"ARM", yawDeltaDeg)
    for letter, p in _PORTS:
        if letter not in motor_letters:
            continue
        # Hold every OTHER motor still so it acts as a fixed pivot point -
        # otherwise an un-held wheel free-rolls and the robot translates
        # instead of pivoting, making yaw reflect chassis friction bias
        # rather than which side is actually spinning.
        for otherLetter in motor_letters:
            if otherLetter != letter:
                try:
                    motor.stop(portMap[otherLetter], stop=motor.HOLD)
                except Exception:
                    pass
        light_matrix.write(letter)
        yawBefore = _readYawDeg()
        print("Spin port", letter, "...")
        sound.beep(600, 100, 80)
        try:
            motor.run(p, 300)
            await runloop.sleep_ms(400)
        except Exception as exc:
            print("Port", letter, "spin FAILED:", repr(exc))
        finally:
            motor.stop(p)
        await runloop.sleep_ms(300)  # let the robot settle before reading yaw
        yawAfter = _readYawDeg()

        yawDelta = None
        if yawBefore is not None and yawAfter is not None:
            yawDelta = yawAfter - yawBefore

        if yawDelta is not None and abs(yawDelta) >= WHEEL_YAW_THRESHOLD_DEG:
            wheel_candidates.append((letter, yawDelta))
            motor_kinds[letter] = ("WHEEL", yawDelta)
            print("Port", letter, ": WHEEL", round(yawDelta, 1), "deg")
        else:
            motor_kinds[letter] = ("ARM", yawDelta)
            print("Port", letter, ": ARM")
        await runloop.sleep_ms(400)

    leftLetter, rightLetter, wheelSigns = await _resolve_left_right(
        wheel_candidates, portMap, rightTurnYawSign)
    print("== WHEEL TEST DONE ==")
    print("")
    return leftLetter, rightLetter, motor_kinds, wheelSigns


async def _retest_inverted_yaw(letter, portMap):
    """Re-spins one wheel alone with the OPPOSITE command sign, to confirm
    (and correct for) a mechanically reversed motor."""
    p = portMap[letter]
    yawBefore = _readYawDeg()
    try:
        motor.run(p, -300)
        await runloop.sleep_ms(400)
    except Exception as exc:
        print("Port", letter, "inverted re-test FAILED:", repr(exc))
        return None
    finally:
        motor.stop(p)
    await runloop.sleep_ms(300)
    yawAfter = _readYawDeg()
    if yawBefore is None or yawAfter is None:
        return None
    return yawAfter - yawBefore


async def _resolve_left_right(wheel_candidates, portMap, rightTurnYawSign):
    """Visually map wheel sides, then derive each wheel's forward sign."""
    if len(wheel_candidates) != 2:
        print("Expected 2 wheels, found",
              len(wheel_candidates))
        return None, None, {}

    print("== WHEEL SIDE MAPPING ==")
    print("Watch which physical wheel moves.")
    side_by_letter = {}
    delta_by_letter = {}
    for letter, yaw_delta in wheel_candidates:
        delta_by_letter[letter] = yaw_delta
        while True:
            print("Watch port", letter, "now.")
            light_matrix.write(letter)
            try:
                motor.run(portMap[letter], 250)
                await runloop.sleep_ms(300)
            finally:
                motor.stop(portMap[letter])
            print("Tap LEFT/RIGHT for the wheel that moved.")
            print("Hold either button = jog again.")

            while True:
                left_pressed = button.pressed(_PHYSICAL_LEFT_BUTTON)
                right_pressed = button.pressed(_PHYSICAL_RIGHT_BUTTON)
                if left_pressed or right_pressed:
                    pressed_button = (_PHYSICAL_LEFT_BUTTON if left_pressed
                                      else _PHYSICAL_RIGHT_BUTTON)
                    held_ms = 0
                    while button.pressed(pressed_button):
                        await runloop.sleep_ms(20)
                        held_ms += 20
                        if held_ms >= LONG_PRESS_MS:
                            break
                    if held_ms >= LONG_PRESS_MS:
                        side = "RETRY"
                    elif pressed_button == _PHYSICAL_LEFT_BUTTON:
                        side = "LEFT"
                    else:
                        side = "RIGHT"
                    break
                await runloop.sleep_ms(20)
            while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                await runloop.sleep_ms(20)

            if side == "RETRY":
                continue
            if side in side_by_letter.values():
                print(side, "is already assigned. Try again.")
                continue
            side_by_letter[letter] = side
            print("Port", letter, "=", side)
            break

    leftLetter = None
    rightLetter = None
    for letter, side in side_by_letter.items():
        if side == "LEFT":
            leftLetter = letter
        elif side == "RIGHT":
            rightLetter = letter

    # A forward-moving left wheel turns the robot right when run alone;
    # a forward-moving right wheel turns it left. Compare each raw-positive
    # yaw measurement with the calibrated right-turn sign to derive polarity.
    leftSign = 1 if delta_by_letter[leftLetter] * rightTurnYawSign > 0 else -1
    rightSign = -1 if delta_by_letter[rightLetter] * rightTurnYawSign > 0 else 1
    wheelSigns = {leftLetter: leftSign, rightLetter: rightSign}

    print("== WHEEL SIDES ==")
    print("LEFT  =", repr(leftLetter))
    print("RIGHT =", repr(rightLetter))
    await runloop.sleep_ms(100)
    print("Forward command signs:", wheelSigns)
    print("== END WHEEL SIDES ==")
    print("")
    return leftLetter, rightLetter, wheelSigns


# Max yaw change (deg) allowed while both wheels spin the same direction
# before we call it "turning/spinning" instead of "driving straight".
STRAIGHT_YAW_THRESHOLD_DEG = 8.0


async def _check_forward_polarity(leftLetter, rightLetter, wheelSigns=None):
    """Absolute clockwise-to-front/back per wheel needs an external reference
    (distance sensor on a wall, or a human watching) that this build doesn't
    have. What actually matters for driving is checked here instead:
    commanding BOTH wheels the same direction (as DriveBot does for
    'forward') should drive STRAIGHT. If the robot spins/curves hard instead,
    one wheel's motor is mounted/geared in reverse relative to the other.
    If _resolve_left_right already found a reversed wheel, its corrected
    sign is used here to confirm the fix actually drives straight."""
    if not leftLetter or not rightLetter:
        print("Skip: sides not known.")
        return "SKIPPED", None, (wheelSigns or {})

    wheelSigns = wheelSigns or {}
    leftSign = wheelSigns.get(leftLetter, 1)
    rightSign = wheelSigns.get(rightLetter, 1)

    portMap = dict(_PORTS)
    leftP = portMap[leftLetter]
    rightP = portMap[rightLetter]

    print("== STRAIGHT DRIVE CHECK ==")
    if leftSign != 1 or rightSign != 1:
        print("Using corrected signs.")
    yawDelta = None
    while True:
        light_matrix.write("FW")
        sound.beep(700, 100, 80)
        yawBefore = _readYawDeg()
        try:
            motor.run(leftP, 300 * leftSign)
            motor.run(rightP, 300 * rightSign)
            await runloop.sleep_ms(600)
        except Exception as exc:
            print("Check FAILED:", repr(exc))
        finally:
            motor.stop(leftP)
            motor.stop(rightP)
        await runloop.sleep_ms(300)
        yawAfter = _readYawDeg()

        yawDelta = None
        if yawBefore is not None and yawAfter is not None:
            yawDelta = yawAfter - yawBefore

        print("Yaw delta:", yawDelta, "deg")
        await runloop.sleep_ms(100)  # pace prints - avoid BLE desync
        if yawDelta is None:
            print("Yaw read failed.")
            verdict = "UNKNOWN"
            break
        if abs(yawDelta) > STRAIGHT_YAW_THRESHOLD_DEG:
            print("MISMATCH: not straight.")
            print("Port", leftLetter, "or", rightLetter,
                  "is likely reversed. Fix gearing or invert in DriveBot.")
            verdict = "MISMATCH"
            break

        if leftSign != 1 or rightSign != 1:
            print("OK: straight after fix.")
            print("Apply fix in DriveBot.")
        else:
            print("OK: drives straight.")
        verdict = "OK"

        # Straight != forward. Only a human watching can say which way it
        # actually went, so ask - and flip both signs if it was backward.
        print("Which way did it move?")
        print("Tap LEFT=FORWARD, RIGHT=BACK.")
        print("Hold either button = drive again.")
        while True:
            left_pressed = button.pressed(_PHYSICAL_LEFT_BUTTON)
            right_pressed = button.pressed(_PHYSICAL_RIGHT_BUTTON)
            if left_pressed or right_pressed:
                pressed_button = (_PHYSICAL_LEFT_BUTTON if left_pressed
                                  else _PHYSICAL_RIGHT_BUTTON)
                held_ms = 0
                while button.pressed(pressed_button):
                    await runloop.sleep_ms(20)
                    held_ms += 20
                    if held_ms >= LONG_PRESS_MS:
                        break
                if held_ms >= LONG_PRESS_MS:
                    choice = "RETRY"
                elif pressed_button == _PHYSICAL_LEFT_BUTTON:
                    choice = "LEFT"
                else:
                    choice = "RIGHT"
                break
            await runloop.sleep_ms(20)
        while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
            await runloop.sleep_ms(20)

        if choice == "RETRY":
            print("Repeating straight drive check.")
            continue
        if choice == "RIGHT":
            leftSign, rightSign = -leftSign, -rightSign
            wheelSigns = {leftLetter: leftSign, rightLetter: rightSign}
            print("Was backward - signs flipped.")
            print("LEFT sign =", leftSign, " RIGHT sign =", rightSign)
        else:
            print("Confirmed forward - signs kept.")
        break
    await runloop.sleep_ms(100)
    print("== END STRAIGHT CHECK ==")
    print("")
    return verdict, yawDelta, wheelSigns


async def _identify_arm_roles(state):
    """Jog each non-wheel motor and let the user map it by observation."""
    motor_kinds = state.get("motor_kinds") or {}
    arm_letters = [letter for letter, info in motor_kinds.items()
                   if info[0] == "ARM"]
    if not arm_letters:
        print("No arm candidates known.")
        print("Run Wheel Test first with the robot on the floor.")
        return
    if len(arm_letters) != 2:
        print("Expected 2 arm motors, found", len(arm_letters), arm_letters)
        print("Check wiring or rerun Wheel Test.")
        return

    print("== ARM MAPPING TEST ==")
    print("Each arm motor will jog briefly at low speed.")
    print("Keep hands and loose parts clear.")
    port_map = dict(_PORTS)
    assignments = {}

    for letter in arm_letters:
        while True:
            print("Watch port", letter, "now.")
            light_matrix.write(letter)
            sound.beep(550, 80, 70)
            try:
                motor.run(port_map[letter], 180)
                await runloop.sleep_ms(300)
                motor.run(port_map[letter], -180)
                await runloop.sleep_ms(300)
            except Exception as exc:
                print("Port", letter, "jog FAILED:", repr(exc))
                break
            finally:
                try:
                    motor.stop(port_map[letter])
                except Exception:
                    pass

            await runloop.sleep_ms(200)
            print("Which configured arm moved?")
            print("Tap LEFT = PRIMARY, RIGHT = SECONDARY")
            print("Hold either button = jog again")

            while True:
                left = button.pressed(_PHYSICAL_LEFT_BUTTON)
                right = button.pressed(_PHYSICAL_RIGHT_BUTTON)
                if left or right:
                    pressed_button = _PHYSICAL_LEFT_BUTTON if left else _PHYSICAL_RIGHT_BUTTON
                    held_ms = 0
                    while button.pressed(pressed_button):
                        await runloop.sleep_ms(20)
                        held_ms += 20
                        if held_ms >= LONG_PRESS_MS:
                            break
                    if held_ms >= LONG_PRESS_MS:
                        choice = "RETRY"
                    elif pressed_button == _PHYSICAL_LEFT_BUTTON:
                        choice = "PRIMARY"
                    else:
                        choice = "SECONDARY"
                    break
                await runloop.sleep_ms(20)
            while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                await runloop.sleep_ms(20)

            if choice == "RETRY":
                print("Jogging port", letter, "again.")
                continue
            if choice in assignments.values():
                print(choice, "is already assigned. Try again.")
                continue
            assignments[letter] = choice
            print("Port", letter, "=", choice)
            break

    primary = None
    secondary = None
    for letter, role in assignments.items():
        if role == "PRIMARY":
            primary = letter
        elif role == "SECONDARY":
            secondary = letter
    state["primaryArm"] = primary
    state["secondaryArm"] = secondary

    print("== ARM MAPPING RESULT ==")
    print("Primary arm port:", repr(primary))
    print("Secondary arm port:", repr(secondary))
    if primary and secondary:
        print('"PrimaryArmPort": "' + primary + '",')
        print('"SecondaryArmPort": "' + secondary + '",')
    print("== END ARM MAPPING ==")
    print("")


# A covered sensor's reflection change must be at least this much (works
# even in low-ambient-light environments where readings are already near 0)
# AND clearly bigger than the OTHER port's change for the same cover action -
# otherwise it's likely noise, not a real reaction.
LIGHT_COVER_MIN_ABS_CHANGE = 3
LIGHT_COVER_MIN_RATIO = 1.5


def _pick_reacted_port(changes):
    """Returns the letter whose reading changed clearly more than its
    partner's, or None if the signal is too weak/ambiguous to trust."""
    letters = list(changes.keys())
    if len(letters) != 2:
        return None
    a, b = letters
    if changes[a] >= changes[b]:
        bestLetter, otherLetter = a, b
    else:
        bestLetter, otherLetter = b, a
    bestVal, otherVal = changes[bestLetter], changes[otherLetter]
    if bestVal < LIGHT_COVER_MIN_ABS_CHANGE:
        return None
    if otherVal > 0 and bestVal < otherVal * LIGHT_COVER_MIN_RATIO:
        return None
    return bestLetter


async def _identify_light_sides(results):
    """Sensors are passive - there's no yaw trick like for wheels. With 2
    sensors: one baseline (both uncovered), then cover LEFT then RIGHT one
    at a time, and find which port reacted most to each. With only 1
    sensor, there's no partner to differentially compare against - ask
    directly which side it's mounted on (you can see that, we can't)."""
    light_letters = [l for l, k in results.items() if "Color/Light" in k]

    if len(light_letters) == 1:
        letter = light_letters[0]
        portMap = dict(_PORTS)
        print("== LIGHT SENSOR TEST ==")
        print("Only 1 light sensor found: port", letter)
        try:
            print("Reading:", color_sensor.reflection(portMap[letter]))
        except Exception:
            pass
        print("Which side is it mounted on?")
        print("Press LEFT for LEFT, RIGHT for RIGHT.")
        choice = await _wait_for_button_choice()
        print("== LIGHT SENSOR SIDES ==")
        if choice == "LEFT":
            print("LEFT  =", repr(letter))
            print("== END LIGHT SIDES ==")
            print("")
            return letter, None
        print("RIGHT =", repr(letter))
        print("== END LIGHT SIDES ==")
        print("")
        return None, letter

    if len(light_letters) != 2:
        print("Need 1 or 2 light sensors, found", len(light_letters))
        return None, None

    portMap = dict(_PORTS)

    def _readings():
        out = {}
        for l in light_letters:
            try:
                out[l] = color_sensor.reflection(portMap[l])
            except Exception:
                out[l] = None
        return out

    def _changes(covered):
        out = {}
        for l in light_letters:
            b, c = baseline.get(l), covered.get(l)
            out[l] = abs(c - b) if (b is not None and c is not None) else 0
        return out

    print("== LIGHT SENSOR TEST ==")
    print("Keep BOTH sensors uncovered. Press LEFT or RIGHT for baseline.")
    await _wait_for_button_press()
    baseline = _readings()
    sound.beep(500, 100, 70)
    print("Baseline:", baseline)
    await runloop.sleep_ms(100)  # pace prints - avoid BLE desync

    print("Cover the LEFT sensor now, then press LEFT or RIGHT.")
    await _wait_for_button_press()
    coveredLeft = _readings()
    sound.beep(900, 150, 90)
    print("Covered (LEFT):", coveredLeft)
    await runloop.sleep_ms(100)

    print("Uncover it. Cover the RIGHT sensor, then press a button.")
    await _wait_for_button_press()
    coveredRight = _readings()
    sound.beep(900, 150, 90)
    print("Covered (RIGHT):", coveredRight)
    print("You can uncover it now.")
    await runloop.sleep_ms(100)

    changesLeft = _changes(coveredLeft)
    changesRight = _changes(coveredRight)
    print("Change on cover: LEFT=", changesLeft, " RIGHT=", changesRight)
    await runloop.sleep_ms(100)

    leftPort = _pick_reacted_port(changesLeft)
    if leftPort is None:
        print("No clear reaction for LEFT.")
    rightPort = _pick_reacted_port(changesRight)
    if rightPort is None:
        print("No clear reaction for RIGHT.")
    if leftPort and rightPort and leftPort == rightPort:
        print("Both picked the same port. Retry, cover it more fully.")
        leftPort, rightPort = None, None

    print("== LIGHT SENSOR SIDES ==")
    if leftPort:
        print("LEFT  =", repr(leftPort))
    if rightPort:
        print("RIGHT =", repr(rightPort))
    print("== END LIGHT SIDES ==")
    print("")
    return leftPort, rightPort


LIGHT_CALIB_SURFACES = ("BLACK", "WHITE", "BOUNDARY")
LIGHT_CALIB_SAMPLE_COUNT = 25
LIGHT_CALIB_SAMPLE_INTERVAL_MS = 20


async def _light_calibration(state):
    """Records stable reflection ranges and boundary targets for every
    connected light sensor (works with either 1 or 2)."""
    results = state.get("results") or {}
    light_letters = [l for l, k in results.items() if "Color/Light" in k]
    if not light_letters:
        print("No light sensor found.")
        print("Run Rescan Ports first.")
        return

    portMap = dict(_PORTS)

    async def _sample_stats():
        samples = {}
        for l in light_letters:
            samples[l] = []
        for _ in range(LIGHT_CALIB_SAMPLE_COUNT):
            for l in light_letters:
                try:
                    samples[l].append(color_sensor.reflection(portMap[l]))
                except Exception:
                    pass
            await runloop.sleep_ms(LIGHT_CALIB_SAMPLE_INTERVAL_MS)

        stats = {}
        for l in light_letters:
            values = samples[l]
            if values:
                stats[l] = {
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
            else:
                stats[l] = None
        return stats

    print("== LIGHT CALIBRATION ==")
    print("3 steps. Move the whole robot between steps.")
    print("After each button press, do not move it until the beep.")
    await runloop.sleep_ms(300)
    lines = ["ports=" + ",".join(light_letters)]
    surfaceStats = {}
    for step, surface in enumerate(LIGHT_CALIB_SURFACES):
        print("")
        if surface == "BLACK":
            light_matrix.write("B")
            instruction = "Both sensor windows fully on BLACK"
        elif surface == "WHITE":
            light_matrix.write("W")
            instruction = "Both sensor windows fully on WHITE"
        elif surface == "BOUNDARY":
            light_matrix.write("E")
            instruction = "Straight black/white EDGE through both window centers"
        print("STEP {}/3 {}: {}.".format(step + 1, surface, instruction))
        print("Tap either button, release it, then keep still.")
        await runloop.sleep_ms(300)
        await _wait_for_button_press()
        readings = await _sample_stats()
        surfaceStats[surface] = readings
        sound.beep(600, 80, 70)
        print(surface, "results:")
        for l in light_letters:
            stats = readings.get(l)
            if stats is None:
                print(" port {}: INVALID".format(l))
                lines.append("{},{},INVALID".format(surface, l))
            else:
                print(" port {}: avg={:.1f} min={} max={} samples={}".format(
                    l, stats["avg"], stats["min"], stats["max"], stats["count"]))
                lines.append("{},{},avg={:.1f},min={},max={},n={}".format(
                    surface, l, stats["avg"], stats["min"], stats["max"], stats["count"]))
            await runloop.sleep_ms(100)  # avoid merging BLE terminal output
        await runloop.sleep_ms(200)

    print("Recommended reflection targets:")
    for l in light_letters:
        black = surfaceStats["BLACK"].get(l)
        white = surfaceStats["WHITE"].get(l)
        boundary = surfaceStats["BOUNDARY"].get(l)
        if black is None or white is None:
            print("Port", l, ": invalid BLACK/WHITE samples")
            continue
        midpoint = (black["avg"] + white["avg"]) / 2.0
        target = boundary["avg"] if boundary is not None else midpoint
        print("Port", l, "black={:.1f} white={:.1f} midpoint={:.1f} boundaryTarget={:.1f}".format(
            black["avg"], white["avg"], midpoint, target))
        lines.append("TARGET,{},black={:.1f},white={:.1f},midpoint={:.1f},boundary={:.1f}".format(
            l, black["avg"], white["avg"], midpoint, target))

    print("== END LIGHT CALIBRATION ==")
    _print_log_block("light_calibration", lines)
    print("")


def _read_distance(p):
    try:
        return distance_sensor.distance(p)
    except Exception:
        return None


async def _test_distance_sensor(results):
    """Finds the distance sensor, confirms it's alive with a near/far
    sanity check, then steps the target 5cm at a time (YOU move the object
    and confirm each step with a button, since there's no ruler input) and
    logs every (cm, reading) pair for later reference."""
    distance_letters = [l for l, k in results.items() if "Distance" in k]
    if not distance_letters:
        print("No distance sensor found.")
        print("")
        return None

    portMap = dict(_PORTS)
    letter = distance_letters[0]
    p = portMap[letter]
    if len(distance_letters) > 1:
        print("Found", len(distance_letters), "distance sensors:", distance_letters)
        print("Testing port", letter, "only.")

    print("== DISTANCE SENSOR TEST ==")
    print("Port", letter, "= Distance sensor.")
    try:
        print("Device id:", device.id(p))
    except Exception:
        print("Device id: unknown")
    try:
        print("Ready:", device.ready(p))
    except Exception:
        pass

    try:
        distance_sensor.show(p, [100, 100, 100, 100])
        await runloop.sleep_ms(300)
        distance_sensor.clear(p)
    except Exception:
        pass

    baseline = _read_distance(p)
    print("Baseline (clear path):", baseline, "mm")
    await runloop.sleep_ms(100)  # pace prints - avoid BLE desync

    print("Place an object CLOSE (~5-10cm), then press LEFT or RIGHT.")
    await _wait_for_button_press()
    nearReading = _read_distance(p)
    sound.beep(500, 100, 70)
    print("Near reading:", nearReading, "mm")

    print("Move it FARTHER (~30-40cm),")
    print("then press LEFT or RIGHT.")
    await _wait_for_button_press()
    farReading = _read_distance(p)
    sound.beep(900, 150, 90)
    print("Far reading:", farReading, "mm")
    await runloop.sleep_ms(100)

    print("== DISTANCE SENSOR RESULT ==")
    if nearReading is None or farReading is None or nearReading < 0 or farReading < 0:
        print("No valid reading - check it's unobstructed and retry.")
    elif farReading > nearReading:
        print("OK: farther reads bigger - sensor behaves correctly.")
    else:
        print("WARNING: far reading wasn't bigger than near.")
        print("Retry with clearer, more different distances.")
    print("== END DISTANCE SENSOR TEST ==")
    print("")

    print("== DISTANCE CALIBRATION ==")
    print("Port", letter, "- step every 5cm.")
    print("Move object to next mark, then:")
    print("LEFT = record, RIGHT = finish.")

    calibLines = ["port={}".format(letter)]
    stepCm = 0
    while True:
        print("At", stepCm, "cm - LEFT=record, RIGHT=finish.")
        choice = await _wait_for_button_choice()
        if choice == "RIGHT":
            break
        reading = _read_distance(p)
        sound.beep(600, 80, 70)
        print("cm=", stepCm, " reading=", reading, "mm")
        calibLines.append("{},{}".format(stepCm, reading))
        stepCm += 5
        await runloop.sleep_ms(100)

    print("== END DISTANCE CALIBRATION ==")
    if len(calibLines) > 1:
        _print_log_block("distance_calibration", calibLines)
    print("")
    return letter


# SPIKE Prime battery percent from voltage (mV), piecewise-linear estimate
# (same calibration table as hub_mgr.py's battery_percent_from_mv).
_BATTERY_MV_TO_PCT = [
    (6892, 10), (7147, 40), (7190, 50), (7201, 50), (7249, 60),
    (7286, 60), (7299, 60), (7402, 70), (7429, 70), (7607, 80),
    (7705, 90), (7769, 90), (7821, 100), (7953, 100),
]

# Nominal capacity of the official SPIKE Prime rechargeable battery pack.
# Used only for a rough remaining-charge/runtime estimate, not exact.
BATTERY_CAPACITY_MAH = 2100


def _battery_percent_from_mv(mv):
    pts = _BATTERY_MV_TO_PCT
    if mv <= pts[0][0]:
        return pts[0][1]
    if mv >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 <= mv <= x1:
            if x1 == x0:
                return int(y1)
            y = y0 + (mv - x0) * (y1 - y0) / (x1 - x0)
            return int(max(0, min(100, y + 0.5)))
    return 0


async def _print_battery_info():
    print("== BATTERY ==")
    pct = None
    try:
        mv = hub.battery_voltage()
        pct = _battery_percent_from_mv(mv)
        print("Voltage:", mv, "mV (~", pct, "%)")
    except Exception as exc:
        print("Voltage read failed:", repr(exc))

    current = None
    try:
        current = hub.battery_current()
        print("Battery current:", current, "mA")
    except Exception:
        pass

    try:
        print("Battery temperature:", hub.battery_temperature(), "C")
    except Exception:
        print("Battery temperature: not exposed")

    charging = False
    try:
        usbCurrent = hub.usb_charge_current()
        charging = usbCurrent is not None and usbCurrent > 0
        print("USB charge current:", usbCurrent, "mA")
        print("Charging:", "YES" if charging else "NO")
    except Exception:
        pass

    if pct is not None:
        remainingMah = BATTERY_CAPACITY_MAH * pct / 100.0
        print("Est. remaining charge:", round(remainingMah), "mAh",
              "(of ~", BATTERY_CAPACITY_MAH, "mAh full - rough estimate)")
        # Only estimate runtime with a meaningful, non-charging draw -
        # near-zero idle current would make the estimate wildly optimistic.
        if not charging and current is not None and abs(current) > 20:
            hours = remainingMah / abs(current)
            print("Est. runtime at current draw:",
                  round(hours, 1), "h (~", round(hours * 60), "min)")
    print("== END BATTERY ==")
    print("")


def _print_log_block(test_name, lines):
    """No file-write-to-laptop channel exists for a running hub program
    (only print() streams to the LEGO Hub Terminal) - so instead of writing
    to the hub's own storage, print the data as a clean, copy-pasteable
    block. Select it in the terminal and paste it into a file yourself."""
    print("---8<--- BEGIN LOG", test_name, "---")
    for line in lines:
        print(line)
    print("---8<--- END LOG ---")


# Rated max speed (deg/sec) per LEGO motor type, same table as DriveBot.
MOTOR_MAX_DEG_PER_SEC = {"Small": 660, "Medium": 1110, "Large": 1050}

DRIVE_CALIB_TARGETS_CM = [5, 10, 20, 30, 40, 50]
DRIVE_CALIB_SPEED_PERCENT = 30


def _motor_deg_per_sec(motor_info, letter):
    info = motor_info.get(letter)
    if not info:
        return 1000  # generic fallback if type/id wasn't readable
    return MOTOR_MAX_DEG_PER_SEC.get(info[0], 1000)


async def _drive_distance_calibration(state):
    """Drives forward continuously while YOU mark/watch the physical
    distance and press a button as the robot passes each mark (5/10/20/30/
    40/50cm), logging encoder degrees at that instant, then reverses back
    down to the 5cm mark the same way. No ruler input channel exists, so
    marks must be placed on the floor beforehand and confirmed by you."""
    leftLetter, rightLetter = state.get("leftWheel"), state.get("rightWheel")
    wheelSigns = state.get("wheelSigns") or {}
    motor_info = state.get("motor_info") or {}
    if not leftLetter or not rightLetter:
        print("Run Wheel Test first.")
        return

    portMap = dict(_PORTS)
    leftP, rightP = portMap[leftLetter], portMap[rightLetter]
    leftSign = wheelSigns.get(leftLetter, 1)
    rightSign = wheelSigns.get(rightLetter, 1)
    leftSpeed = int(_motor_deg_per_sec(motor_info, leftLetter) * DRIVE_CALIB_SPEED_PERCENT / 100.0)
    rightSpeed = int(_motor_deg_per_sec(motor_info, rightLetter) * DRIVE_CALIB_SPEED_PERCENT / 100.0)

    print("== DRIVE DISTANCE CALIBRATION ==")
    print("Mark the floor at 5/10/20/30/40/50cm ahead.")
    print("Press LEFT or RIGHT to start driving FORWARD.")
    await _wait_for_button_press()

    lines = ["leftPort={},rightPort={}".format(leftLetter, rightLetter)]
    try:
        motor.reset_relative_position(leftP, 0)
        motor.reset_relative_position(rightP, 0)
    except Exception:
        pass
    motor.run(leftP, leftSpeed * leftSign)
    motor.run(rightP, rightSpeed * rightSign)

    for targetCm in DRIVE_CALIB_TARGETS_CM:
        print("Press LEFT/RIGHT at the", targetCm, "cm mark.")
        await _wait_for_button_press()
        sound.beep(600, 80, 70)
        try:
            leftDeg = abs(motor.relative_position(leftP))
            rightDeg = abs(motor.relative_position(rightP))
        except Exception:
            leftDeg = rightDeg = 0
        print("FORWARD", targetCm, "cm: leftDeg=", leftDeg, "rightDeg=", rightDeg)
        lines.append("FORWARD,{},{},{}".format(targetCm, leftDeg, rightDeg))

    motor.stop(leftP)
    motor.stop(rightP)
    await runloop.sleep_ms(200)

    print("Press LEFT or RIGHT to start driving REVERSE")
    print("back down to the 5cm mark.")
    await _wait_for_button_press()
    try:
        motor.reset_relative_position(leftP, 0)
        motor.reset_relative_position(rightP, 0)
    except Exception:
        pass
    motor.run(leftP, -leftSpeed * leftSign)
    motor.run(rightP, -rightSpeed * rightSign)

    print("Press LEFT/RIGHT when back at the 5cm mark.")
    await _wait_for_button_press()
    sound.beep(600, 80, 70)
    try:
        leftDeg = abs(motor.relative_position(leftP))
        rightDeg = abs(motor.relative_position(rightP))
    except Exception:
        leftDeg = rightDeg = 0
    print("REVERSE to 5cm: leftDeg=", leftDeg, "rightDeg=", rightDeg)
    lines.append("REVERSE,5,{},{}".format(leftDeg, rightDeg))
    motor.stop(leftP)
    motor.stop(rightP)

    print("== END DRIVE DISTANCE CALIBRATION ==")
    _print_log_block("drive_distance_calibration", lines)
    print("")


# Cumulative target heading (deg from start, positive=right) - sweeps
# right then back through center to the left side.
TURN_CALIB_ANGLES_DEG = [45, 90, 135, 90, 45, 0, -45, -90, -135]
TURN_CALIB_SPEED_PERCENT = 40


async def _turn_calibration(state):
    """Sweeps through each cumulative target heading continuously - YOU
    watch an external reference (e.g. a floor protractor) and press a
    button the instant the robot reaches each target, since there's no
    ground-truth angle input on the hub. Logs the yaw sensor's own reading
    at that moment for you to record/compare against your observation."""
    leftLetter, rightLetter = state.get("leftWheel"), state.get("rightWheel")
    wheelSigns = state.get("wheelSigns") or {}
    motor_info = state.get("motor_info") or {}
    if not leftLetter or not rightLetter:
        print("Run Wheel Test first.")
        return

    yawSignForRightTurn = state.get("calibratedYawSign")
    if yawSignForRightTurn is None:
        yawSignForRightTurn = RIGHT_TURN_YAW_SIGN

    portMap = dict(_PORTS)
    leftP, rightP = portMap[leftLetter], portMap[rightLetter]
    leftSign = wheelSigns.get(leftLetter, 1)
    rightSign = wheelSigns.get(rightLetter, 1)
    leftSpeedDps = _motor_deg_per_sec(motor_info, leftLetter) * TURN_CALIB_SPEED_PERCENT / 100.0
    rightSpeedDps = _motor_deg_per_sec(motor_info, rightLetter) * TURN_CALIB_SPEED_PERCENT / 100.0

    print("== TURN CALIBRATION ==")
    print("Keep robot free on ground, 0deg = current heading.")
    lines = ["leftPort={},rightPort={}".format(leftLetter, rightLetter)]

    yawStart = _readYawDeg()
    current = 0
    for target in TURN_CALIB_ANGLES_DEG:
        delta = target - current
        if delta == 0:
            current = target
            continue
        if delta > 0:
            leftCmd = int(leftSpeedDps * leftSign)
            rightCmd = int(rightSpeedDps * -rightSign)
        else:
            leftCmd = int(leftSpeedDps * -leftSign)
            rightCmd = int(rightSpeedDps * rightSign)

        print("Target", target, "deg - press LEFT/RIGHT")
        print("when the robot reaches it.")
        motor.run(leftP, leftCmd)
        motor.run(rightP, rightCmd)
        await _wait_for_button_press()
        motor.stop(leftP)
        motor.stop(rightP)
        sound.beep(600, 80, 70)

        yawNow = _readYawDeg()
        achieved = None
        if yawStart is not None and yawNow is not None:
            achieved = (yawNow - yawStart) * yawSignForRightTurn
        print("Target", target, "yaw sensor reading:",
              round(achieved, 1) if achieved is not None else "n/a")
        lines.append("{},{}".format(
            target, round(achieved, 1) if achieved is not None else "NA"))
        current = target
        await runloop.sleep_ms(200)

    print("== END TURN CALIBRATION ==")
    _print_log_block("turn_calibration", lines)
    print("")


def _new_state():
    return {
        "results": {}, "motor_info": {},
        "physicalLeftApi": None, "physicalRightApi": None,
        "calibratedYawSign": None, "yawSign": None,
        "leftWheel": None, "rightWheel": None,
        "motor_kinds": {}, "wheelSigns": {},
        "primaryArm": None, "secondaryArm": None,
        "polarityVerdict": None, "polarityYawDelta": None,
        "leftLight": None, "rightLight": None,
        "distancePort": None,
    }


async def _print_summary(state):
    results = state.get("results") or {}
    motor_info = state.get("motor_info") or {}
    motor_kinds = state.get("motor_kinds") or {}
    wheelSigns = state.get("wheelSigns") or {}

    print("== SUMMARY ==")
    yawSign = state.get("yawSign")
    if yawSign is not None:
        print("Yaw sign:", yawSign,
              "(calibrated)" if state.get("calibratedYawSign") is not None else "(default)")
    else:
        print("Yaw sign: not yet checked.")
    await runloop.sleep_ms(100)  # pace prints - avoid BLE desync

    physical_left_api = state.get("physicalLeftApi")
    physical_right_api = state.get("physicalRightApi")
    if physical_left_api and physical_right_api:
        print("Physical buttons: LEFT=API", physical_left_api,
              "RIGHT=API", physical_right_api)
    else:
        print("Physical buttons: not calibrated (run test c).")
    await runloop.sleep_ms(100)

    if not results:
        print("No port scan yet - run Rescan Ports.")
    for letter, _ in _PORTS:
        if letter not in results:
            continue
        kind = results.get(letter, "Empty")
        if letter in motor_kinds:
            motorKind, yawDelta = motor_kinds[letter]
            info = motor_info.get(letter)
            if info:
                print("Port", letter, kind, "->", motorKind,
                      info[0], "id", info[1])
            else:
                print("Port", letter, kind, "->", motorKind)
        else:
            print("Port", letter, kind)
        await runloop.sleep_ms(100)

    print("--")
    leftWheel, rightWheel = state.get("leftWheel"), state.get("rightWheel")
    if leftWheel and rightWheel:
        print("LEFT wheel  =", repr(leftWheel))
        print("RIGHT wheel =", repr(rightWheel))
        for letter, sign in wheelSigns.items():
            if sign == -1:
                print("Port", letter, "needs inverted cmd.")
                await runloop.sleep_ms(100)
    else:
        print("Wheels: not determined.")
    await runloop.sleep_ms(100)

    primary_arm = state.get("primaryArm")
    secondary_arm = state.get("secondaryArm")
    print("Primary arm =", repr(primary_arm) if primary_arm else "not determined")
    print("Secondary arm =", repr(secondary_arm) if secondary_arm else "not determined")
    await runloop.sleep_ms(100)

    polarityVerdict = state.get("polarityVerdict")
    polarityYawDelta = state.get("polarityYawDelta")
    if polarityVerdict is not None:
        if polarityYawDelta is not None:
            print("Polarity:", polarityVerdict, round(polarityYawDelta, 1), "deg")
        else:
            print("Polarity:", polarityVerdict)
    else:
        print("Polarity: not checked.")
    await runloop.sleep_ms(100)

    leftLight, rightLight = state.get("leftLight"), state.get("rightLight")
    if leftLight:
        print("LEFT sensor  =", repr(leftLight))
    else:
        print("LEFT sensor: not determined.")
    if rightLight:
        print("RIGHT sensor =", repr(rightLight))
    else:
        print("RIGHT sensor: not determined.")
    await runloop.sleep_ms(100)

    distancePort = state.get("distancePort")
    if distancePort:
        print("Distance sensor =", repr(distancePort))
    else:
        print("Distance sensor: not found.")
    print("== END SUMMARY ==")
    print("")


async def _menu_rescan(state):
    state["results"], state["motor_info"] = await _identify_types()


async def _menu_yaw(state):
    state["calibratedYawSign"] = await _calibrate_yaw_orientation()


async def _menu_buttons(state):
    await _identify_button_orientation(state)


async def _menu_wheels(state):
    if not state.get("results"):
        print("Run Rescan Ports first.")
        return
    yawSign = state.get("calibratedYawSign")
    if yawSign is None:
        yawSign = RIGHT_TURN_YAW_SIGN
    state["yawSign"] = yawSign
    lw, rw, mk, ws = await _wiggle_motors(state["results"], yawSign)
    state["leftWheel"], state["rightWheel"] = lw, rw
    state["motor_kinds"], state["wheelSigns"] = mk, ws
    verdict, delta, ws2 = await _check_forward_polarity(lw, rw, ws)
    state["polarityVerdict"], state["polarityYawDelta"], state["wheelSigns"] = verdict, delta, ws2


async def _menu_light(state):
    if not state.get("results"):
        print("Run Rescan Ports first.")
        return
    l, r = await _identify_light_sides(state["results"])
    state["leftLight"], state["rightLight"] = l, r


async def _menu_arms(state):
    await _identify_arm_roles(state)


async def _menu_distance(state):
    if not state.get("results"):
        print("Run Rescan Ports first.")
        return
    state["distancePort"] = await _test_distance_sensor(state["results"])


async def _menu_summary(state):
    await _print_summary(state)


async def _menu_run_all(state):
    await _print_hub_info(state)
    await _menu_rescan(state)
    await _menu_buttons(state)
    await _menu_yaw(state)
    await _menu_wheels(state)
    await _menu_arms(state)
    await _menu_light(state)
    await _menu_distance(state)
    await _print_summary(state)


_MENU_ITEMS = [
    ("Hub Info", _print_hub_info),
    ("Rescan Ports", _menu_rescan),
    ("Button Orientation", _menu_buttons),
    ("Yaw Calib", _menu_yaw),
    ("Wheel Test", _menu_wheels),
    ("Arm Mapping", _menu_arms),
    ("Light Sides", _menu_light),
    ("Light Calib", _light_calibration),
    ("Distance", _menu_distance),
    ("Drive Calib", _drive_distance_calibration),
    ("Turn Calib", _turn_calibration),
    ("Summary", _menu_summary),
    ("Run All", _menu_run_all),
]


def _menu_label(index):
    return chr(ord("a") + index)


async def _show_menu(items, index):
    await runloop.sleep_ms(150)  # let any prior print burst settle first
    name, _ = items[index]
    label = _menu_label(index)
    print("MENU {}: {} | tap=change, hold=run".format(label, name))
    light_matrix.write(label)


async def _run_selected(items, index, state):
    name, fn = items[index]
    await runloop.sleep_ms(150)  # let any prior print burst settle first
    print("")
    print("==== RUN:", name, "====")
    await runloop.sleep_ms(100)
    await fn(state)
    print("==== BACK TO MENU ====")
    await runloop.sleep_ms(300)


# How long a single button must be held to count as "select/run" instead
# of a quick navigation tap.
LONG_PRESS_MS = 600


async def _menu_loop(state):
    """Top-level test picker. Quick tap LEFT/RIGHT cycles the selection.
    Holding either button runs the highlighted test. Loops forever - use the
    hub's own Stop control to end the program, as with any slot program."""
    items = _MENU_ITEMS
    index = 0
    await _show_menu(items, index)
    while True:
        left = button.pressed(_PHYSICAL_LEFT_BUTTON)
        right = button.pressed(_PHYSICAL_RIGHT_BUTTON)

        if left or right:
            pressedButton = _PHYSICAL_LEFT_BUTTON if left else _PHYSICAL_RIGHT_BUTTON
            heldMs = 0
            longPress = False
            while button.pressed(pressedButton):
                await runloop.sleep_ms(20)
                heldMs += 20
                if heldMs >= LONG_PRESS_MS:
                    longPress = True
                    break

            if longPress:
                sound.beep(700, 100, 90)
                while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                    await runloop.sleep_ms(20)
                await _run_selected(items, index, state)
                await _show_menu(items, index)
            else:
                while button.pressed(pressedButton):
                    await runloop.sleep_ms(20)
                index = (index + 1) % len(items) if pressedButton == _PHYSICAL_RIGHT_BUTTON \
                    else (index - 1) % len(items)
                sound.beep(600, 60, 60)
                await _show_menu(items, index)

        await runloop.sleep_ms(30)


async def _print_test_list():
    print("== AVAILABLE TESTS ==")
    for i, (name, _) in enumerate(_MENU_ITEMS):
        print(_menu_label(i), ":", name)
        await runloop.sleep_ms(100)  # pace prints - avoid BLE desync
    print("== END AVAILABLE TESTS ==")
    print("")


async def main():
    await _print_test_list()
    await _print_battery_info()
    state = _new_state()
    state["results"], state["motor_info"] = await _identify_types()
    await _menu_loop(state)


runloop.run(main())
