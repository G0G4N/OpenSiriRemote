from evdev import ecodes


class Trackpad:
    def __init__(self, mouse):
        self.mouse = mouse

        self.x = None
        self.y = None
        self.last_x = None
        self.last_y = None
        self.touching = False

    def handle_event(self, event):
        if event.type == ecodes.EV_ABS:
            if event.code == ecodes.ABS_MT_TRACKING_ID:
                if event.value == -1:
                    self.touching = False
                    self.last_x = None
                    self.last_y = None
                    print("Finger lifted")
                else:
                    self.touching = True
                    self.last_x = None
                    self.last_y = None
                    self.x = None
                    self.y = None
                    print("Finger down")

            elif event.code == ecodes.ABS_MT_POSITION_X:
                self.x = event.value

            elif event.code == ecodes.ABS_MT_POSITION_Y:
                self.y = event.value

        elif (
            event.type == ecodes.EV_SYN
            and event.code == ecodes.SYN_REPORT
        ):
            if (
                self.touching
                and self.x is not None
                and self.y is not None
            ):
                if self.last_x is not None and self.last_y is not None:
                    dx = self.x - self.last_x
                    dy = self.y - self.last_y

                    if dx != 0 or dy != 0:
                        self.mouse.write(ecodes.EV_REL, ecodes.REL_X, dx)
                        self.mouse.write(ecodes.EV_REL, ecodes.REL_Y, dy)
                        self.mouse.syn()

                self.last_x = self.x
                self.last_y = self.y