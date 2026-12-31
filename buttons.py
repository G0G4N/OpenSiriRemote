BUTTON_MASKS = {
    0x01: "AIRPLAY",
    0x02: "VOLUME_UP",
    0x04: "VOLUME_DOWN",
    0x08: "PLAY_PAUSE",
    0x10: "SIRI",
    0x20: "MENU",
}


class Buttons:
    def handle_button(self, name, pressed):
        action = "PRESSED" if pressed else "RELEASED"
        print(f"Button {name}: {action}")