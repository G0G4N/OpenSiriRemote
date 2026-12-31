from buttons import BUTTON_MASKS


class HIDReports:
    def __init__(
        self,
        button_handler=None,
        trackpad_handler=None,
        multitouch_handler=None
    ):
        self.last_buttons = 0

        self.button_handler = button_handler
        self.trackpad_handler = trackpad_handler
        self.multitouch_handler = multitouch_handler

        self.two_finger_active = False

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
        """Release all finger contacts without releasing physical clicks."""

        if self.multitouch_handler is not None:
            self.multitouch_handler.release()

        if self.trackpad_handler is not None:
            if self.two_finger_active:
                self.trackpad_handler.tap_candidate = False

            self.trackpad_handler.handle_touch(0, 0, 0)

        self.two_finger_active = False

    def decode_touch(self, data):
        """Decode and route one-finger or two-finger touch reports."""

        finger_count = data[0]
        buttons = data[1]

        print(
            f"\nTRACKPAD RAW ({len(data)} bytes): "
            f"{data.hex(' ')}"
        )

        # Preserve physical click handling
        if self.trackpad_handler is not None:
            self.trackpad_handler.process_click(buttons)

        print(f" Fingers: {finger_count}")
        print(f" Click: {bool(buttons & 0x80)}")
        print(f" Buttons: 0x{buttons:02X}")
        print(f" Constant: 0x{data[2]:02X}")
        print(f" Counter?: {data[3:6].hex(' ')}")

        active_fingers = []

        for i in range(finger_count):
            offset = 6 + i * 7
            finger = data[offset:offset + 7]

            x = finger[0] + 255 * (finger[1] & 0x07)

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

            if pressure > 0:
                # Convert signed Y to a nonnegative range
                active_fingers.append((x, y + 128))

        # Two fingers: native multitouch
        if len(active_fingers) == 2:
            if not self.two_finger_active:
                print("MULTITOUCH: Two fingers detected")

                if self.trackpad_handler is not None:
                    self.trackpad_handler.tap_candidate = False
                    self.trackpad_handler.tap_start_time = None
                    self.trackpad_handler.handle_touch(0, 0, 0)

                self.two_finger_active = True

            if self.multitouch_handler is not None:
                self.multitouch_handler.update(active_fingers)

            return

        # Transition out of multitouch
        if self.two_finger_active:
            print("MULTITOUCH: Gesture ended")

            if self.multitouch_handler is not None:
                self.multitouch_handler.release()

            self.two_finger_active = False

            if self.trackpad_handler is not None:
                self.trackpad_handler.tap_candidate = False

        # One finger: existing mouse behavior
        if len(active_fingers) == 1:
            if self.trackpad_handler is not None:
                x, shifted_y = active_fingers[0]

                self.trackpad_handler.handle_touch(
                    x,
                    shifted_y - 128,
                    1
                )

        else:
            self.release_touch()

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