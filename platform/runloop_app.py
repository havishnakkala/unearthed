print("BOOT 010 APP START")
import hub
import sys

###
# 
###

# Setup Logger
from platform.logger import *
log = Logger(buffer_size=512, flush_interval_ms=30, min_interval_s=0.001)
log.set_level(Logger.INFO)
print("BOOT 020 LOGGER OK")

# Setup Robot Rig
# Preload DriveBot's source dependencies at the entry-file level. The SPIKE
# single-file assembler resolves these direct imports before it expands
# robot_rig.py; nested duplicate imports are then removed from the bundle.
from platform.math_utils import *
from platform.pid import *
from platform.motion_profile import *
from platform.credits import *
from platform.robot_rig import *
import gc

print("BOOT 030 IMPORTS OK")
print("BOOT 031 MEMORY alloc={} free={}".format(gc.mem_alloc(), gc.mem_free()))


# robot_rig bundles robot_config into the assembled SPIKE program.
print("BOOT 040 SOFTWARE name={} version={}".format(
    RobotConfig.get("SoftwareName", "Robot Software"),
    RobotConfig.get("SoftwareVersion", "dev")
))
print("BOOT 041 TEAM {}".format(Credits.get("Team", "DAR#17423 AuraTurtles")))

print("BOOT 042 CONFIG wheels={}/{} polarity={}/{} rightYawSign={} arms={}/{} colors={}/{} distance={}".format(
    RobotConfig.get("LeftWheelPort"), RobotConfig.get("RightWheelPort"),
    RobotConfig.get("LeftWheelPolarity"), RobotConfig.get("RightWheelPolarity"),
    RobotConfig.get("RightTurnYawSign", 1),
    RobotConfig.get("PrimaryArmPort"), RobotConfig.get("SecondaryArmPort"),
    RobotConfig.get("LeftColorSensorPort"), RobotConfig.get("RightColorSensorPort"),
    RobotConfig.get("FrontDistanceSensorPort")))

allowed_device_uuids = RobotConfig.get("AllowedHubDeviceUuids", [])
allowed_hardware_ids = RobotConfig.get("AllowedHubHardwareIds", [])
allowed_machine_ids = RobotConfig.get("AllowedHubMachineIds", [])
try:
    current_device_uuid = hub.device_uuid()
    current_hardware_id = hub.hardware_id()
    try:
        import machine
        machine_unique_id = getattr(machine, "unique_id", None)
    except ImportError:
        machine_unique_id = None

    if machine_unique_id is not None:
        if not callable(machine_unique_id):
            raise RuntimeError("machine.unique_id is not callable")
        current_machine_id = "".join(
            "{:02X}".format(byte) for byte in machine_unique_id()
        )
    else:
        # LEGO hub UUIDs embed the machine ID after the fixed 03970000 prefix.
        uuid_prefix = "03970000-"
        normalized_uuid = current_device_uuid.upper()
        if not normalized_uuid.startswith(uuid_prefix):
            raise RuntimeError("machine.unique_id unavailable and hub UUID format is unknown")
        current_machine_id = normalized_uuid[len(uuid_prefix):].replace("-", "")
except Exception as exc:
    print("BOOT 049 HUB ID FAIL", repr(exc))
    try:
        sys.print_exception(exc)
    except Exception:
        pass
    raise

print("BOOT 050 HUB device_uuid={} hardware_id={}".format(
    current_device_uuid, current_hardware_id))

device_uuid_allowed = (not allowed_device_uuids) or (current_device_uuid in allowed_device_uuids)
hardware_id_allowed = (not allowed_hardware_ids) or (current_hardware_id in allowed_hardware_ids)
machine_id_allowed = (not allowed_machine_ids) or (current_machine_id in allowed_machine_ids)

if not (device_uuid_allowed and hardware_id_allowed and machine_id_allowed):
    print("BOOT 059 HUB REJECTED uuidAllowed={} hardwareAllowed={} machineIdAllowed={}".format(
        device_uuid_allowed, hardware_id_allowed, machine_id_allowed))
    try:
        from hub import light_matrix, sound
        light_matrix.write("LOCKED")
        sound.beep(220, 800, 80)
    except Exception:
        pass
    raise SystemExit

try:
    print("BOOT 060 RIG BUILD BEGIN")
    rig = RobotRig.FromConfig(RobotConfig)
except Exception as exc:
    print("BOOT 069 RIG BUILD FAIL", type(exc).__name__, repr(exc))
    try:
        sys.print_exception(exc)
    except Exception:
        pass
    raise
print("BOOT 070 RIG BUILD OK")

# Setup Hub Manager
from platform.hub_mgr import *
print("BOOT 080 HUB MANAGER OK")

# ------------------------------------------------------------
# TASK ISOLATION
# ------------------------------------------------------------
# runloop.run() cancels every sibling when one task raises. Keep failures
# local, stop motion immediately, and stop restarting a repeatedly failing
# subsystem so its traceback remains readable.
async def safe_task(name, coro_factory, use_logger=True, max_failures=3):
    failures = 0
    while True:
        try:
            await coro_factory()
            raise RuntimeError("task returned unexpectedly")
        except Exception as exc:
            failures += 1
            print("TASK {} FAIL {}/{} {} {}".format(
                name, failures, max_failures, type(exc).__name__, repr(exc)))
            try:
                sys.print_exception(exc)
            except Exception:
                pass

            stop_errors = rig.emergencyStop()
            for component, stop_exc in stop_errors:
                print("TASK {} STOP FAIL {} {}".format(
                    name, component, repr(stop_exc)))

            if use_logger:
                try:
                    log.exception(name, exc)
                except Exception as log_exc:
                    print("TASK {} LOG FAIL {}".format(name, repr(log_exc)))

            if failures >= max_failures:
                print("TASK {} DISABLED after {} failures".format(name, failures))
                try:
                    hub.light_matrix.write("ERR")
                except Exception:
                    pass
                while True:
                    await runloop.sleep_ms(1000)

            await runloop.sleep_ms(500)

# ------------------------------------------------------------
# RUN LOOP  
# ------------------------------------------------------------
print("BOOT PLATFORM runloop_app.py LOADED | modified __SOURCE_MODIFIED_UTC__")
print("BOOT 090 RUNLOOP BEGIN")

try:
    runloop.run(
            safe_task("hub", hub_events_task),
            safe_task("mission", mission_task),
            safe_task("drive", rig.drive.task),
            safe_task("arms", rig.arms.task),
            safe_task("sensors", rig.sensors.task),
            safe_task("logger", log.task, use_logger=False),
        )
except Exception as exc:
    print("FATAL 900 RUNLOOP FAIL", type(exc).__name__, repr(exc))
    try:
        sys.print_exception(exc)
    except Exception:
        pass
    for component, stop_exc in rig.emergencyStop():
        print("FATAL 901 STOP FAIL", component, repr(stop_exc))
    try:
        hub.light_matrix.write("ERR")
        hub.sound.beep(220, 800, 80)
    except Exception:
        pass
    raise
finally:
    rig.emergencyStop()
    print("FATAL 999 RUNLOOP EXIT")
