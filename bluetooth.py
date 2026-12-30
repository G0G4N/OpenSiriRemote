import time

from bluepy.btle import (
    Peripheral,
    DefaultDelegate,
    BTLEException,
    BTLEDisconnectError,
)
from hid_reports import HIDReports
from buttons import Buttons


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
        self.buttons = Buttons()
        self.decoder = HIDReports(button_handler=self.buttons)

    def connect(self):
        if self.remote is not None:
            return

        remote = None

        # Retry connection up to 10 times
        for attempt in range(1, 11):
            try:
                print(f"Bluetooth connection attempt {attempt}/10...")
                remote = Peripheral(self.mac, addrType="public")
                print("Bluetooth connected!")
                break

            except BTLEException as error:
                print(f"Connection failed: {error}")

                if attempt == 10:
                    raise

                time.sleep(2)

        try:
            remote.setDelegate(_InputDelegate(self.on_input))

            # Enable HID input notifications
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

        except Exception:
            remote.disconnect()
            raise

        self.remote = remote
        print("Siri Remote Bluetooth ready")

    def on_input(self, data):
        self.decoder.handle_packet(data)

    def listen(self):
        while True:
            try:
                if self.remote is None:
                    self.connect()

                self.remote.waitForNotifications(1.0)

            except BTLEDisconnectError:
                print("Siri Remote disconnected. Waiting to reconnect...")

                try:
                    self.disconnect()
                except Exception:
                    pass

                time.sleep(2)

            except BTLEException as error:
                print(f"Bluetooth error: {error}")
                self.disconnect()
                time.sleep(2)

    def disconnect(self):
        if self.remote is not None:
            try:
                self.remote.disconnect()
            finally:
                self.remote = None