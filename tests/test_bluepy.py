#!/usr/bin/env python3
"""Standalone Siri Remote BLE input diagnostic."""

import sys
from bluepy.btle import Peripheral, DefaultDelegate, BTLEException

MAC = "14:9D:99:2C:74:79"

# Handles observed on this Siri Remote
FEATURE_HANDLE = 0x001D
INPUT_HANDLE = 0x0023
INPUT_CCCD = 0x0024


class InputListener(DefaultDelegate):
    def __init__(self):
        super().__init__()

    def handleNotification(self, handle, data):
        if handle == INPUT_HANDLE:
            print(f"INPUT: {data.hex(' ')}", flush=True)
        else:
            print(
                f"NOTIFY 0x{handle:04X}: {data.hex(' ')}",
                flush=True
            )


def main():
    remote = None

    try:
        print(f"Connecting to {MAC}...")
        remote = Peripheral(MAC, addrType="public")
        remote.setDelegate(InputListener())
        print("Connected!")

        print("Enabling input notifications...")
        remote.writeCharacteristic(
            INPUT_CCCD,
            b"\x01\x00",
            withResponse=True
        )
        print("Notifications enabled!")

        print("Sending 0xAF initialization...")
        remote.writeCharacteristic(
            FEATURE_HANDLE,
            b"\xAF",
            withResponse=True
        )
        print("Initialization sent!")

        print("Press buttons or touch the trackpad.")
        print("Press Ctrl+C to stop.")

        while True:
            remote.waitForNotifications(1.0)

    except KeyboardInterrupt:
        print("\nStopping...")

    except BTLEException as error:
        print(f"\nBluetooth error: {error}", file=sys.stderr)

    finally:
        if remote is not None:
            try:
                remote.disconnect()
            except BTLEException:
                pass
        print("Disconnected.")


if __name__ == "__main__":
    main()
