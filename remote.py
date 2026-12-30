import subprocess

from evdev import InputDevice, list_devices, ecodes, UInput

from trackpad import Trackpad
from buttons import Buttons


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


def main():
    remote = find_remote()

    if remote is None:
        raise RuntimeError("Siri Remote not connected")

    print("Reading input from", remote.path)

    with remote:
        with UInput({
            ecodes.EV_REL: [
                ecodes.REL_X,
                ecodes.REL_Y
            ],
            ecodes.EV_KEY: [
                ecodes.BTN_LEFT
            ]
        }, name="Siri Remote Virtual Mouse") as mouse:

            trackpad = Trackpad(mouse)
            buttons = Buttons()

            for event in remote.read_loop():
                trackpad.handle_event(event)
                buttons.handle_event(event)


if __name__ == "__main__":
    main()