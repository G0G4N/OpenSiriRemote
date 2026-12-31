from dbm import error
import time

import subprocess

from bluepy.btle import (
    Peripheral,
    DefaultDelegate,
    BTLEException,
    BTLEDisconnectError,
)
from hid_reports import HIDReports
from buttons import BUTTON_ACTIONS, Buttons

from evdev import UInput, ecodes
from trackpad import Trackpad

from multitouch import MultiTouch

from buttons import BUTTON_MASKS

class _InputDelegate(DefaultDelegate):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    def handleNotification(self, handle, data):
        if handle == 0x0023:
            self.callback(bytes(data))


class SiriBluetooth:
    def __init__(self, mac):
        self.mac = mac
        self.remote = None

    
    
        self.keyboard = UInput(
            {
                ecodes.EV_KEY: list(BUTTON_ACTIONS.values())
            },
            name="OpenSiriRemote Buttons"
        )
        
        self.buttons = Buttons(self.keyboard)
    
        # Create virtual mouse with movement and scrolling
        self.mouse = UInput(
            {
                ecodes.EV_REL: [
                    ecodes.REL_X,
                    ecodes.REL_Y,
                    ecodes.REL_WHEEL,
                    ecodes.REL_HWHEEL,
                    ecodes.REL_WHEEL_HI_RES,
                    ecodes.REL_HWHEEL_HI_RES,
                ],
                ecodes.EV_KEY: [
                    ecodes.BTN_LEFT,
                    ecodes.BTN_RIGHT,
                ],
            },
            name="OpenSiriRemote Trackpad"
        )
    
        # Initialize trackpad handler
        self.trackpad = Trackpad(self.mouse)
        self.multitouch = MultiTouch()
    
        # Initialize HID decoder
        self.decoder = HIDReports(
            button_handler=self.buttons,
            trackpad_handler=self.trackpad,
            multitouch_handler=self.multitouch
        )

    def connect(self):
        if self.remote is not None:
            return

        print("Connecting to Siri Remote...", flush=True)

        remote = None
        stage = "creating BLE connection"

        try:
            remote = Peripheral(
                self.mac,
                addrType="public"
            )

            print("BLE connection established!", flush=True)

            stage = "setting notification delegate"
            remote.setDelegate(
                _InputDelegate(self.on_input)
            )

            print("Notification delegate installed", flush=True)

            stage = "enabling HID notifications"
            remote.writeCharacteristic(
                0x0024,
                b"\x01\x00",
                withResponse=True
            )

            print("HID notifications enabled!", flush=True)

            stage = "initializing remote input"
            remote.writeCharacteristic(
                0x001D,
                b"\xAF",
                withResponse=True
            )

            print("Remote input initialized!", flush=True)

            self.remote = remote

            print("Siri Remote connected and ready!", flush=True)

        except Exception as error:
            print(
                f"CONNECTION FAILED during {stage}: "
                f"{type(error).__name__}: {error}",
                flush=True
            )

            if remote is not None:
                try:
                    remote.disconnect()
                except Exception as cleanup_error:
                    print(f"Cleanup warning: {cleanup_error}")

            raise
        
    def on_input(self, data):
        self.decoder.handle_packet(data)


    def listen(self):
        failures = 0
        reset_done = False

        while True:
            try:
                if self.remote is None:
                    print("Attempting Siri Remote connection...")
                    self.connect()

                    # Successful connection
                    failures = 0
                    reset_done = False

                self.trackpad.process_pending_tap()
                self.remote.waitForNotifications(0.05)

            except (BTLEDisconnectError, BTLEException, OSError) as error:
                failures += 1

                print(f"Bluetooth connection error: {error}")

                try:
                    self.disconnect()
                except Exception as cleanup_error:
                    print(f"Cleanup error: {cleanup_error}")
                    self.remote = None

                # Try normally first, then reset after 5 failures
                if failures >= 5 and not reset_done:
                    print(
                        "Repeated connection failures. "
                        "Resetting BlueZ connection once..."
                    )

                    self.reset_bluetooth_connection()
                    reset_done = True

                    # Give Bluetooth time to settle
                    time.sleep(2)

                else:
                    print(
                        f"Retrying in 2 seconds "
                        f"(failure #{failures})..."
                    )
                    time.sleep(2)

    def reset_bluetooth_connection(self):
        """Clear a potentially stale BlueZ connection."""

        print("Attempting Bluetooth connection recovery...")

        try:
            result = subprocess.run(
                [
                    "bluetoothctl",
                    "disconnect",
                    self.mac
                ],
                capture_output=True,
                text=True,
                timeout=10
            )

            print(
                "BlueZ disconnect:",
                result.stdout.strip()
                or result.stderr.strip()
            )

        except subprocess.TimeoutExpired:
            print("BlueZ disconnect timed out")

        except OSError as error:
            print(f"BlueZ recovery unavailable: {error}")

    def disconnect(self):
        # Disconnect Bluetooth, but keep the virtual mouse alive
        # so automatic reconnection continues working.
        if self.remote is not None:
            try:
                self.remote.disconnect()
            finally:
                self.remote = None


    def close(self):
        try:
            self.disconnect()
        finally:
            if self.mouse is not None:
                self.mouse.close()
                self.mouse = None

            if self.keyboard is not None:
                self.keyboard.close()
                self.keyboard = None