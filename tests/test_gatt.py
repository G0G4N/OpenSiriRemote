import asyncio
from bleak import BleakClient, BleakScanner

REMOTE_MAC = "14:9D:99:2C:74:79"

FEATURE_HANDLE = 0x001C
INPUT_HANDLE = 0x0022

SCAN_TIMEOUT = 20.0
CONNECT_TIMEOUT = 30.0
LISTEN_SECONDS = 30


def on_input(characteristic, data):
    payload = bytes(data)
    print(
        f"Input handle 0x{characteristic.handle:04X} "
        f"({len(payload)} bytes): {payload.hex(' ')}",
        flush=True
    )


async def main():
    print("Scanning for Siri Remote...")

    device = await BleakScanner.find_device_by_address(
        REMOTE_MAC,
        timeout=SCAN_TIMEOUT
    )

    if device is None:
        print("Siri Remote not found during discovery.")
        print("Try waking the remote and run the test again.")
        return

    print(f"Found: {device.name} ({device.address})")
    print("Connecting to Siri Remote...")

    try:
        async with BleakClient(
            device,
            timeout=CONNECT_TIMEOUT
        ) as client:

            print("Connected:", client.is_connected)

            feature = client.services.get_characteristic(
                FEATURE_HANDLE
            )
            input_report = client.services.get_characteristic(
                INPUT_HANDLE
            )

            if feature is None or input_report is None:
                print("Expected HID characteristics not found.")
                print("Available characteristics:")

                for service in client.services:
                    for characteristic in service.characteristics:
                        print(
                            f"0x{characteristic.handle:04X}: "
                            f"{characteristic.uuid} "
                            f"{characteristic.properties}"
                        )
                return

            print("Feature:", feature.uuid, feature.properties)
            print("Input:", input_report.uuid, input_report.properties)

            print("Enabling input notifications...")

            await client.start_notify(
                input_report,
                on_input
            )

            print("Notifications enabled.")

            print("Sending input initialization byte 0xAF...")

            try:
                await client.write_gatt_char(
                    feature,
                    bytes([0xAF]),
                    response=True
                )
                print("Initialization write succeeded.")
            except Exception as error:
                print(
                    "Initialization write failed:",
                    repr(error)
                )

            print(f"Listening for {LISTEN_SECONDS} seconds...")
            print("Press Menu, Play/Pause, or move the touchpad.")

            await asyncio.sleep(LISTEN_SECONDS)

            if client.is_connected:
                await client.stop_notify(input_report)

            print("Test finished.")

    except Exception as error:
        print("Bluetooth test failed:", repr(error))


if __name__ == "__main__":
    asyncio.run(main())