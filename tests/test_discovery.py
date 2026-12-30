import asyncio
from bleak import BleakScanner

REMOTE_MAC = "14:9D:99:2C:74:79"


async def main():
    print("Scanning for Siri Remote...")

    device = await BleakScanner.find_device_by_address(
        REMOTE_MAC,
        timeout=20.0
    )

    if device is None:
        print("Remote not found during scan")
        return

    print("Found remote:")
    print("Name:", device.name)
    print("Address:", device.address)


if __name__ == "__main__":
    asyncio.run(main())