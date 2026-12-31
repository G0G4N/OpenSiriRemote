from evdev import ecodes


BUTTON_MASKS = {
    0x01: "AIRPLAY",
    0x02: "VOLUME_UP",
    0x04: "VOLUME_DOWN",
    0x08: "PLAY_PAUSE",
    0x10: "SIRI",
    0x20: "MENU",
}


BUTTON_ACTIONS = {
    "AIRPLAY": ecodes.KEY_LEFTMETA,
    "VOLUME_UP": ecodes.KEY_VOLUMEUP,
    "VOLUME_DOWN": ecodes.KEY_VOLUMEDOWN,
    "PLAY_PAUSE": ecodes.KEY_PLAYPAUSE,
    "MENU": ecodes.KEY_ESC,
}


class Buttons:
    def __init__(self, keyboard):
        self.keyboard = keyboard

    def handle_button(self, name, pressed):
        print(
            f"Button {name}: "
            f"{'PRESSED' if pressed else 'RELEASED'}"
        )

        keycode = BUTTON_ACTIONS.get(name)

        if keycode is None:
            return

        self.keyboard.write(
            ecodes.EV_KEY,
            keycode,
            1 if pressed else 0
        )
        self.keyboard.syn()