import math
from evdev import UInput, ecodes, AbsInfo


class MultiTouch:
    def __init__(
        self,
        pinch_threshold=25.0,
        y_scale=11.5275,
        pinch_ratio=1.5
    ):
        capabilities = {
            ecodes.EV_KEY: [
                ecodes.BTN_TOUCH,
                ecodes.BTN_TOOL_FINGER,
                ecodes.BTN_TOOL_DOUBLETAP,
                ecodes.BTN_LEFT,
            ],
            ecodes.EV_ABS: [
                (ecodes.ABS_X, AbsInfo(0, 0, 2047, 0, 0, 20)),
                (ecodes.ABS_Y, AbsInfo(0, 0, 255, 0, 0, 20)),
                (ecodes.ABS_MT_SLOT, AbsInfo(0, 0, 1, 0, 0, 0)),
                (ecodes.ABS_MT_TRACKING_ID,
                 AbsInfo(0, 0, 65535, 0, 0, 0)),
                (ecodes.ABS_MT_POSITION_X,
                 AbsInfo(0, 0, 2047, 0, 0, 20)),
                (ecodes.ABS_MT_POSITION_Y,
                 AbsInfo(0, 0, 255, 0, 0, 20)),
            ],
        }

        self.device = UInput(
            capabilities,
            name="OpenSiriRemote MultiTouch"
        )

        self.active = [False, False]
        self.next_id = 1

        # Pinch detection
        self.pinch_threshold = pinch_threshold
        self.y_scale = y_scale
        self.pinch_ratio = pinch_ratio

        self.start_fingers = None
        self.previous_fingers = None
        self.pinch_active = False

        # Fixed-center virtual pinch
        self.virtual_center_x = 1024
        self.virtual_center_y = 128
        self.virtual_base_distance = 400.0
        self.virtual_start_distance = None

    def order_fingers(self, fingers):
        """Keep finger ordering consistent between reports."""
        if self.previous_fingers is None:
            return list(fingers)

        a, b = fingers
        p0, p1 = self.previous_fingers

        def distance(first, second):
            dx = first[0] - second[0]
            dy = (first[1] - second[1]) * self.y_scale
            return math.hypot(dx, dy)

        normal = distance(a, p0) + distance(b, p1)
        swapped = distance(a, p1) + distance(b, p0)

        return [b, a] if swapped < normal else [a, b]

    def update(self, fingers):
        """Detect intentional pinches and ignore shared movement."""
        if len(fingers) != 2:
            self.release()
            return

        fingers = self.order_fingers(fingers)

        if self.start_fingers is None:
            self.start_fingers = list(fingers)
            self.previous_fingers = list(fingers)
            return

        self.previous_fingers = list(fingers)

        (x1, y1), (x2, y2) = fingers
        (sx1, sy1), (sx2, sy2) = self.start_fingers

        start_distance = math.hypot(
            sx2 - sx1,
            (sy2 - sy1) * self.y_scale
        )

        current_distance = math.hypot(
            x2 - x1,
            (y2 - y1) * self.y_scale
        )

        separation_change = abs(
            current_distance - start_distance
        )

        # Calculate midpoint movement
        start_mid_x = (sx1 + sx2) / 2
        start_mid_y = (sy1 + sy2) / 2

        current_mid_x = (x1 + x2) / 2
        current_mid_y = (y1 + y2) / 2

        midpoint_movement = math.hypot(
            current_mid_x - start_mid_x,
            (current_mid_y - start_mid_y) * self.y_scale
        )

        # Require a deliberate pinch before sending anything
        if not self.pinch_active:
            if separation_change < self.pinch_threshold:
                return

            if separation_change < (
                midpoint_movement * self.pinch_ratio
            ):
                return

            self.pinch_active = True
            self.virtual_start_distance = current_distance

            print("PINCH START")

        # Translate real finger separation into virtual separation
        distance_change = (
            current_distance - self.virtual_start_distance
        )

        virtual_distance = (
            self.virtual_base_distance + distance_change
        )

        # Keep contacts inside virtual device bounds
        virtual_distance = max(
            40.0,
            min(virtual_distance, 1800.0)
        )

        half_distance = virtual_distance / 2.0

        # Two fingers always move symmetrically
        virtual_fingers = [
            (
                self.virtual_center_x - half_distance,
                self.virtual_center_y
            ),
            (
                self.virtual_center_x + half_distance,
                self.virtual_center_y
            ),
        ]

        self.send_contacts(virtual_fingers)

    def send_contacts(self, fingers):
        """Send two virtual contacts using Linux Type B multitouch."""
        for slot in range(2):
            x, y = fingers[slot]

            self.device.write(
                ecodes.EV_ABS,
                ecodes.ABS_MT_SLOT,
                slot
            )

            if not self.active[slot]:
                self.device.write(
                    ecodes.EV_ABS,
                    ecodes.ABS_MT_TRACKING_ID,
                    self.next_id
                )
                self.next_id += 1
                self.active[slot] = True

            self.device.write(
                ecodes.EV_ABS,
                ecodes.ABS_MT_POSITION_X,
                int(x)
            )
            self.device.write(
                ecodes.EV_ABS,
                ecodes.ABS_MT_POSITION_Y,
                int(y)
            )

        self.device.write(
            ecodes.EV_KEY,
            ecodes.BTN_TOUCH,
            1
        )
        self.device.write(
            ecodes.EV_KEY,
            ecodes.BTN_TOOL_FINGER,
            0
        )
        self.device.write(
            ecodes.EV_KEY,
            ecodes.BTN_TOOL_DOUBLETAP,
            1
        )

        self.device.write(
            ecodes.EV_ABS,
            ecodes.ABS_X,
            int(fingers[0][0])
        )
        self.device.write(
            ecodes.EV_ABS,
            ecodes.ABS_Y,
            int(fingers[0][1])
        )

        self.device.syn()

    def release(self):
        """End virtual contacts and reset pinch detection."""
        if self.pinch_active:
            print("PINCH END")

        for slot in range(2):
            if self.active[slot]:
                self.device.write(
                    ecodes.EV_ABS,
                    ecodes.ABS_MT_SLOT,
                    slot
                )
                self.device.write(
                    ecodes.EV_ABS,
                    ecodes.ABS_MT_TRACKING_ID,
                    -1
                )
                self.active[slot] = False

        self.device.write(
            ecodes.EV_KEY,
            ecodes.BTN_TOUCH,
            0
        )
        self.device.write(
            ecodes.EV_KEY,
            ecodes.BTN_TOOL_FINGER,
            0
        )
        self.device.write(
            ecodes.EV_KEY,
            ecodes.BTN_TOOL_DOUBLETAP,
            0
        )

        self.device.syn()

        self.start_fingers = None
        self.previous_fingers = None
        self.pinch_active = False
        self.virtual_start_distance = None

    def close(self):
        self.release()
        self.device.close()