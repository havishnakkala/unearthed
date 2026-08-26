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
import motor
import color_sensor
import distance_sensor
import device

_PORTS = [("A", hub_port.A), ("B", hub_port.B), ("C", hub_port.C),
          ("D", hub_port.D), ("E", hub_port.E), ("F", hub_port.F)]

# LEGO Motor Device Type ids (from the SPIKE Prime protocol enums docs).
MOTOR_TYPE_BY_ID = {
    0x30: "Medium",
    0x31: "Large",
    0x41: "Small",
}

# A wheel motor spinning forward pivots the robot around the OTHER (still)
# wheel, so yaw changes; an arm motor doesn't touch the ground and yaw stays flat.
WHEEL_YAW_THRESHOLD_DEG = 3.0

# Sign of the yaw delta produced when the LEFT wheel alone spins forward.
# Best-guess default based on sensors.py's yaw inversion (CCW-positive
# "standard" convention): spinning the left wheel forward pivots the nose
# toward the robot's right (clockwise) -> yaw DEcreases. If the printed
# Left/Right labels come out swapped on your robot, flip this to +1.
FORWARD_SPIN_LEFT_WHEEL_YAW_SIGN = -1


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
          "(file has", FORWARD_SPIN_LEFT_WHEEL_YAW_SIGN, ")")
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


async def _wiggle_motors(results, forwardSpinLeftWheelYawSign):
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
        wheel_candidates, portMap, forwardSpinLeftWheelYawSign)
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


async def _resolve_left_right(wheel_candidates, portMap, forwardSpinLeftWheelYawSign):
    """Returns (leftLetter, rightLetter, wheelSigns). wheelSigns maps each
    wheel letter to the command sign (+1/-1) needed for it to behave like a
    normal wheel that opposes its partner. Same-signed yaw deltas mean one
    wheel is mechanically reversed - this retests it with an inverted
    command to confirm and correct for that instead of just giving up.
    forwardSpinLeftWheelYawSign should come from _calibrate_yaw_orientation()
    (falls back to the FORWARD_SPIN_LEFT_WHEEL_YAW_SIGN constant if that
    calibration was inconclusive)."""
    if len(wheel_candidates) != 2:
        print("Expected 2 wheels, found",
              len(wheel_candidates))
        return None, None, {}

    (letterA, deltaA), (letterB, deltaB) = wheel_candidates
    signA, signB = 1, 1

    if not ((deltaA > 0 and deltaB < 0) or (deltaB > 0 and deltaA < 0)):
        print("Same yaw sign - port", letterB)
        print("may be reversed. Retesting...")
        try:
            motor.stop(portMap[letterA], stop=motor.HOLD)
        except Exception:
            pass
        deltaB_inv = await _retest_inverted_yaw(letterB, portMap)
        await runloop.sleep_ms(100)  # pace prints - avoid BLE desync
        if deltaB_inv is not None and ((deltaA > 0 and deltaB_inv < 0) or (deltaA < 0 and deltaB_inv > 0)):
            print("Confirmed: port", letterB, "reversed.")
            print("Now opposes port", letterA, "OK.")
            deltaB = deltaB_inv
            signB = -1
        else:
            print("Still can't confirm sides.")
            print("Retry the wheel test.")
            return None, None, {}

    if deltaA > 0 and deltaB < 0:
        positiveLetter, negativeLetter = letterA, letterB
    else:
        positiveLetter, negativeLetter = letterB, letterA

    if forwardSpinLeftWheelYawSign > 0:
        leftLetter, rightLetter = positiveLetter, negativeLetter
    else:
        leftLetter, rightLetter = negativeLetter, positiveLetter

    wheelSigns = {letterA: signA, letterB: signB}

    print("== WHEEL SIDES ==")
    print("LEFT  =", repr(leftLetter))
    print("RIGHT =", repr(rightLetter))
    await runloop.sleep_ms(100)
    if signA == -1 or signB == -1:
        reversedLetter = letterA if signA == -1 else letterB
        print("Port", reversedLetter, "needs an inverted command (reversed).")
        await runloop.sleep_ms(100)
    print("If backwards, yaw sign or calibration may be wrong.")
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
    elif abs(yawDelta) <= STRAIGHT_YAW_THRESHOLD_DEG:
        if leftSign != 1 or rightSign != 1:
            print("OK: straight after fix.")
            print("Apply fix in DriveBot.")
        else:
            print("OK: drives straight.")
        verdict = "OK"

        # Straight != forward. Only a human watching can say which way it
        # actually went, so ask - and flip both signs if it was backward.
        print("Which way did it move?")
        print("Press LEFT=FORWARD, RIGHT=BACK.")
        choice = await _wait_for_button_choice()
        if choice == "RIGHT":
            leftSign, rightSign = -leftSign, -rightSign
            wheelSigns = {leftLetter: leftSign, rightLetter: rightSign}
            print("Was backward - signs flipped.")
            print("LEFT sign =", leftSign, " RIGHT sign =", rightSign)
        else:
            print("Confirmed forward - signs kept.")
    else:
        print("MISMATCH: not straight.")
        print("Port", leftLetter, "or", rightLetter, "is likely reversed. Fix gearing or invert in DriveBot.")
        verdict = "MISMATCH"
    await runloop.sleep_ms(100)
    print("== END STRAIGHT CHECK ==")
    print("")
    return verdict, yawDelta, wheelSigns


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


LIGHT_CALIB_SURFACES = ("BLACK", "WHITE", "FLOOR")


async def _light_calibration(state):
    """Records reflection readings on BLACK, WHITE, and the actual FLOOR
    surface for every connected light sensor (works with either 1 or 2,
    whichever is wired) - useful reference for line-following/color
    thresholds later."""
    results = state.get("results") or {}
    light_letters = [l for l, k in results.items() if "Color/Light" in k]
    if not light_letters:
        print("No light sensor found.")
        print("Run Rescan Ports first.")
        return

    portMap = dict(_PORTS)

    def _readings():
        out = {}
        for l in light_letters:
            try:
                out[l] = color_sensor.reflection(portMap[l])
            except Exception:
                out[l] = None
        return out

    print("== LIGHT CALIBRATION ==")
    print("Sensors:", light_letters)
    lines = ["ports=" + ",".join(light_letters)]
    for surface in LIGHT_CALIB_SURFACES:
        print("Place sensor(s) over", surface, "then press LEFT or RIGHT.")
        await _wait_for_button_press()
        readings = _readings()
        sound.beep(600, 80, 70)
        print(surface, ":", readings)
        for l in light_letters:
            lines.append("{},{},{}".format(surface, l, readings.get(l)))
        await runloop.sleep_ms(100)  # pace prints - avoid BLE desync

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
        yawSignForRightTurn = FORWARD_SPIN_LEFT_WHEEL_YAW_SIGN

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
        "calibratedYawSign": None, "yawSign": None,
        "leftWheel": None, "rightWheel": None,
        "motor_kinds": {}, "wheelSigns": {},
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


async def _menu_wheels(state):
    if not state.get("results"):
        print("Run Rescan Ports first.")
        return
    yawSign = state.get("calibratedYawSign")
    if yawSign is None:
        yawSign = FORWARD_SPIN_LEFT_WHEEL_YAW_SIGN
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


async def _menu_distance(state):
    if not state.get("results"):
        print("Run Rescan Ports first.")
        return
    state["distancePort"] = await _test_distance_sensor(state["results"])


async def _menu_summary(state):
    await _print_summary(state)


async def _menu_run_all(state):
    await _menu_rescan(state)
    await _menu_yaw(state)
    await _menu_wheels(state)
    await _menu_light(state)
    await _menu_distance(state)
    await _print_summary(state)


_MENU_ITEMS = [
    ("Rescan Ports", _menu_rescan),
    ("Yaw Calib", _menu_yaw),
    ("Wheel Test", _menu_wheels),
    ("Light Sides", _menu_light),
    ("Light Calib", _light_calibration),
    ("Distance", _menu_distance),
    ("Drive Calib", _drive_distance_calibration),
    ("Turn Calib", _turn_calibration),
    ("Summary", _menu_summary),
    ("Run All", _menu_run_all),
]


async def _show_menu(items, index):
    await runloop.sleep_ms(150)  # let any prior print burst settle first
    name, _ = items[index]
    print("---- MENU:", name, "(", index + 1, "/", len(items), ") ----")
    await runloop.sleep_ms(100)
    print("Tap LEFT/RIGHT = change. Hold either")
    print("(or press BOTH) = run.")
    light_matrix.write(str(index + 1))


async def _run_selected(items, index, state):
    name, fn = items[index]
    await runloop.sleep_ms(150)  # let any prior print burst settle first
    print("")
    print("==== RUN:", name, "====")
    await runloop.sleep_ms(100)
    await fn(state)
    print("==== BACK TO MENU ====")
    await _print_test_list()


# How long a single button must be held to count as "select/run" instead
# of a quick navigation tap.
LONG_PRESS_MS = 600


async def _menu_loop(state):
    """Top-level test picker. Quick tap LEFT/RIGHT cycles the selection.
    Holding either button (or pressing BOTH together) runs the highlighted
    test. Loops forever - use the hub's own Stop control to end the program,
    as with any slot program."""
    items = _MENU_ITEMS
    index = 0
    await _show_menu(items, index)
    while True:
        left = button.pressed(button.LEFT)
        right = button.pressed(button.RIGHT)

        if left and right:
            while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                await runloop.sleep_ms(20)
            sound.beep(700, 100, 90)
            await _run_selected(items, index, state)
            await _show_menu(items, index)

        elif left or right:
            pressedButton = button.LEFT if left else button.RIGHT
            heldMs = 0
            longPress = False
            bothPressed = False
            while button.pressed(pressedButton):
                if button.pressed(button.LEFT) and button.pressed(button.RIGHT):
                    bothPressed = True
                    break
                await runloop.sleep_ms(20)
                heldMs += 20
                if heldMs >= LONG_PRESS_MS:
                    longPress = True
                    break

            if bothPressed or longPress:
                sound.beep(700, 100, 90)
                while button.pressed(button.LEFT) or button.pressed(button.RIGHT):
                    await runloop.sleep_ms(20)
                await _run_selected(items, index, state)
                await _show_menu(items, index)
            else:
                while button.pressed(pressedButton):
                    await runloop.sleep_ms(20)
                index = (index + 1) % len(items) if pressedButton == button.RIGHT \
                    else (index - 1) % len(items)
                sound.beep(600, 60, 60)
                await _show_menu(items, index)

        await runloop.sleep_ms(30)


async def _print_test_list():
    print("== AVAILABLE TESTS ==")
    for i, (name, _) in enumerate(_MENU_ITEMS):
        print(i + 1, ":", name)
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
