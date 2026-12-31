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
                ],
            },
            name="OpenSiriRemote Trackpad"
        )
    
        # Initialize trackpad handler
        self.trackpad = Trackpad(self.mouse)
    
        # Initialize HID decoder
        self.decoder = HIDReports(
            button_handler=self.buttons,
            trackpad_handler=self.trackpad
        )

    def connect(self):
        if self.remote is not None:
            return

        print("Connecting to Siri Remote...")

        remote = None

        try:
            remote = Peripheral(
                self.mac,
                addrType="public"
            )

            remote.setDelegate(
                _InputDelegate(self.on_input)
            )

            # Enable HID notifications
            remote.writeCharacteristic(
                0x0024,
                b"\x01\x00",
                withResponse=True
            )

            # Initialize Siri Remote input
            remote.writeCharacteristic(
                0x001D,
                b"\xAF",
                withResponse=True
            )

            self.remote = remote

            print("Siri Remote connected and ready!")

        except Exception:
            if remote is not None:
                try:
                    remote.disconnect()
                except Exception:
                    pass

            raise
        
    def on_input(self, data):
        self.decoder.handle_packet(data)

    def listen(self):
        failures = 0
        initial_reset_done = False

        while True:
            try:
                if self.remote is None:
                    print("Attempting Siri Remote connection...")
                    self.connect()
                    failures = 0

                self.remote.waitForNotifications(1.0)

            except (BTLEDisconnectError, BTLEException, OSError) as error:
                failures += 1

                print(f"Bluetooth connection error: {error}")

                try:
                    self.disconnect()
                except Exception as cleanup_error:
                    print(f"Cleanup error: {cleanup_error}")

                # Reset BlueZ only after the first failed attempt
                if not initial_reset_done:
                    print("First connection failed. Resetting BlueZ connection...")
                    self.reset_bluetooth_connection()
                    initial_reset_done = True

                    # Allow the disconnect to finish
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