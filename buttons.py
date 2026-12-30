try:
    from evdev import ecodes
except ImportError:
    ecodes = None

class Buttons:
    def handle_button(self, name, pressed):
        action = "PRESSED" if pressed else "RELEASED"
        print(f"Button {name}: {action}")

    def handle_button(self, name, pressed):
        action = "PRESSED" if pressed else "RELEASED"
        print(f"Button {name}: {action}")