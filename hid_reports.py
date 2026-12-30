BUTTON_MASKS = {
    0x01: "AIRPLAY",
    0x02: "VOLUME_UP",
    0x04: "VOLUME_DOWN",
    0x08: "PLAY_PAUSE",
    0x10: "SIRI",
    0x20: "MENU",
}


class HIDReports:
    def __init__(self, button_handler=None):
        self.last_buttons = 0
        self.button_handler = button_handler

    def handle_packet(self, data):
        if len(data) != 2:
            return

        buttons = data[1]
        changed = buttons ^ self.last_buttons

        for mask, name in BUTTON_MASKS.items():
            if changed & mask:
                pressed = bool(buttons & mask)

                if self.button_handler is not None:
                    self.button_handler.handle_button(name, pressed)
                else:
                    action = "PRESSED" if pressed else "RELEASED"
                    print(f"{name}: {action}")

        self.last_buttons = buttons