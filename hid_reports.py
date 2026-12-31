from buttons import BUTTON_MASKS


class HIDReports:
    def __init__(self, button_handler=None, trackpad_handler=None):
        self.last_buttons = 0

        self.button_handler = button_handler
        self.trackpad_handler = trackpad_handler

    def emit_button(self, name, pressed):
        """Send physical remote button events."""
        if self.button_handler is not None:
            self.button_handler.handle_button(name, pressed)
        else:
            action = "PRESSED" if pressed else "RELEASED"
            print(f"{name}: {action}")

    def process_buttons(self, buttons):
        """Process physical remote buttons only."""
        buttons &= 0x3F
        changed = buttons ^ self.last_buttons

        for mask, name in BUTTON_MASKS.items():
            if changed & mask:
                pressed = bool(buttons & mask)
                self.emit_button(name, pressed)

        self.last_buttons = buttons

    def release_touch(self):
        """Release finger contact without releasing mouse clicks."""
        if self.trackpad_handler is not None:
            self.trackpad_handler.handle_touch(0, 0, 0)

    def decode_touch(self, data):
        """Decode trackpad coordinates, pressure and click state."""
        finger_count = data[0]
        buttons = data[1]

        # Full raw trackpad packet
        print(
            f"\nTRACKPAD RAW ({len(data)} bytes): "
            f"{data.hex(' ')}"
        )

        # Trackpad owns its click handling
        if self.trackpad_handler is not None:
            self.trackpad_handler.process_click(buttons)

        print(f" Fingers: {finger_count}")
        print(f" Click: {bool(buttons & 0x80)}")
        print(f" Buttons: 0x{buttons:02X}")
        print(f" Constant: 0x{data[2]:02X}")
        print(f" Counter?: {data[3:6].hex(' ')}")

        # Each finger uses a 7-byte block
        for i in range(finger_count):
            offset = 6 + i * 7
            finger = data[offset:offset + 7]

            # X coordinate: 8 zones
            x = finger[0] + 255 * (finger[1] & 0x07)

            # Y coordinate: signed 8-bit
            y = int.from_bytes(
                finger[2:3],
                "little",
                signed=True
            )

            pressure = finger[5]

            print(f" Finger {i + 1}:")
            print(f" Raw: {finger.hex(' ')}")
            print(f" X: {x}")
            print(f" Y: {y}")
            print(f" Pressure: {pressure}")
            print(
                f" Unknown: "
                f"{finger[3]:02X} "
                f"{finger[4]:02X} "
                f"{finger[6]:02X}"
            )

            # First finger controls cursor and edge scrolling
            if i == 0 and self.trackpad_handler is not None:
                self.trackpad_handler.handle_touch(
                    x, y, pressure
                )

    def handle_packet(self, data):
        """Route incoming HID packets to their handlers."""
        if not data:
            return

        report_id = data[0]
        length = len(data)

        # Physical button reports
        if length == 2:
            self.process_buttons(data[1])
            return

        # One-finger and two-finger trackpad reports
        if (
            (report_id == 0x01 and length == 13)
            or (report_id == 0x02 and length == 20)
        ):
            self.decode_touch(data)
            return

        # Trackpad button-state report without detected finger coordinates
        if report_id == 0x03 and length == 6:
            if self.trackpad_handler is not None:
                self.trackpad_handler.process_click(data[1])

            self.release_touch()

            print(
                f"TRACKPAD STATE RAW ({length} bytes): "
                f"{data.hex(' ')}"
            )
            return

        # Audio reports currently ignored
        if report_id == 0x10:
            return

        # Unknown HID reports
        print(
            f"UNKNOWN HID "
            f"(ID: 0x{report_id:02X}, {length} bytes): "
            f"{data.hex(' ')}"
        )