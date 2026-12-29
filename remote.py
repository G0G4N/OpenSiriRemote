import time
import subprocess
from evdev import InputDevice, list_devices, ecodes

from evdev import InputDevice, list_devices, ecodes

from evdev import UInput
 
mouse = UInput({
    ecodes.EV_REL: [
        ecodes.REL_X,
        ecodes.REL_Y
    ],
    ecodes.EV_KEY: [
        ecodes.BTN_LEFT
    ]
}, name="Siri Remote Virtual Mouse")

remote = None

for path in list_devices():
    device = InputDevice(path)
    caps = device.capabilities()

    if device.name == "bluez-hog-device" and ecodes.EV_ABS in caps:
        remote = device
        break

if remote is None:
    raise RuntimeError("Siri Remote not connected")

print("Reading movement from", remote.path)

x = None
y = None
last_x = None
last_y = None
touching = False

for event in remote.read_loop():

    if event.type == ecodes.EV_ABS:
        if event.code == ecodes.ABS_MT_TRACKING_ID:
            if event.value == -1:
                touching = False
                last_x = None
                last_y = None
                print("Finger lifted")
            else:
                touching = True
                last_x = None
                last_y = None
                x = None
                y = None
                print("Finger down")

        elif event.code == ecodes.ABS_MT_POSITION_X:
            x = event.value

        elif event.code == ecodes.ABS_MT_POSITION_Y:
            y = event.value

    elif event.type == ecodes.EV_SYN and event.code == ecodes.SYN_REPORT:
        if touching and x is not None and y is not None:
            if last_x is not None and last_y is not None:
                dx = x - last_x
                dy = y - last_y

                if dx != 0 or dy != 0:
                    mouse.write(ecodes.EV_REL, ecodes.REL_X, dx)
                    mouse.write(ecodes.EV_REL, ecodes.REL_Y, dy)
                    mouse.syn()

            last_x = x
            last_y = y



REMOTE_MAC = "14:9D:99:2C:74:79"

def connect_remote():
    print("Connecting Siri Remote...")

    result = subprocess.run(
        ["bluetoothctl", "connect", REMOTE_MAC],
        capture_output=True,
        text=True,
        timeout=15
    )

    print(result.stdout.strip())
    return result.returncode == 0


def find_remote():
    for path in list_devices():
        device = InputDevice(path)
        caps = device.capabilities()

        if (
            device.name == "bluez-hog-device"
            and ecodes.EV_ABS in caps
        ):
            return device

        device.close()

    return None