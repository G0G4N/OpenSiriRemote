
import time
from evdev import ecodes


TRACKPAD_CLICK_MASK = 0x80


class Trackpad:
    def __init__(
        self,
        mouse,
        x_sensitivity=0.75,
        y_sensitivity=11.5275,
        smoothing=0.35,
        deadzone=0.5,
        vertical_scroll_step=4.0,
        horizontal_scroll_step=80.0,
        scroll_smoothing=0.35,
        tap_max_duration=0.25,
        tap_max_movement=35,
        double_tap_max_interval=0.30,
        double_tap_max_movement=400,
    ):
        self.mouse = mouse

        # Mouse settings
        self.x_sensitivity = x_sensitivity
        self.y_sensitivity = y_sensitivity
        self.smoothing = smoothing
        self.deadzone = deadzone

        # Scroll settings
        self.vertical_scroll_step = vertical_scroll_step
        self.horizontal_scroll_step = horizontal_scroll_step
        self.scroll_smoothing = scroll_smoothing

        # Touch state
        self.touching = False
        self.edge_mode = False
        self.last_edges = set()

        # Mouse movement state
        self.smooth_x = None
        self.smooth_y = None
        self.remainder_x = 0.0
        self.remainder_y = 0.0

        # Scroll state
        self.scroll_x = None
        self.scroll_y = None
        self.scroll_remainder = 0.0
        self.scroll_axis = None
        self.smooth_scroll_x = None
        self.smooth_scroll_y = None
        self.scroll_hi_remainder = 0.0
        self.scroll_legacy_remainder = 0

        # Physical click state
        self.last_click = False

        # Tap settings
        self.tap_max_duration = tap_max_duration
        self.tap_max_movement = tap_max_movement
        self.double_tap_max_interval = double_tap_max_interval
        self.double_tap_max_movement = double_tap_max_movement

        # Current tap state
        self.tap_start_time = None
        self.tap_start_x = None
        self.tap_start_y = None
        self.tap_candidate = False

        # Pending single tap
        self.pending_tap_time = None
        self.pending_tap_x = None
        self.pending_tap_y = None

    def reset_movement(self):
        """Reset mouse movement tracking."""
        self.smooth_x = None
        self.smooth_y = None
        self.remainder_x = 0.0
        self.remainder_y = 0.0

    def reset_scroll(self):
        """Reset scrolling state."""
        self.scroll_x = None
        self.scroll_y = None
        self.scroll_remainder = 0.0
        self.scroll_axis = None
        self.smooth_scroll_x = None
        self.smooth_scroll_y = None
        self.scroll_hi_remainder = 0.0
        self.scroll_legacy_remainder = 0

    def detect_edge(self, x, y):
        """Detect left, right, and top edge zones."""
        edges = set()

        if x <= 235:
            edges.add("LEFT")

        if x >= 1854:
            edges.add("RIGHT")

        if y >= 35:
            edges.add("TOP")

        return edges

    def handle_edge(self, edges, x, y):
        """Handle smooth edge scrolling."""
        for edge in sorted(edges - self.last_edges):
            print(f"EDGE ENTER: {edge}")

        for edge in sorted(self.last_edges - edges):
            print(f"EDGE EXIT: {edge}")

        self.last_edges = edges

        if not edges:
            self.reset_scroll()
            return

        # Top edge takes priority at corners
        axis = "horizontal" if "TOP" in edges else "vertical"

        if axis != self.scroll_axis:
            self.reset_scroll()
            self.scroll_axis = axis

        if self.smooth_scroll_x is None:
            self.smooth_scroll_x = float(x)
            self.smooth_scroll_y = float(y)
            return

        old_x = self.smooth_scroll_x
        old_y = self.smooth_scroll_y
        alpha = self.scroll_smoothing

        self.smooth_scroll_x += alpha * (x - self.smooth_scroll_x)
        self.smooth_scroll_y += alpha * (y - self.smooth_scroll_y)

        dx = self.smooth_scroll_x - old_x
        dy = self.smooth_scroll_y - old_y

        if axis == "horizontal":
            delta = dx / self.horizontal_scroll_step
            hi_code = ecodes.REL_HWHEEL_HI_RES
            legacy_code = ecodes.REL_HWHEEL
        else:
            delta = dy / self.vertical_scroll_step
            hi_code = ecodes.REL_WHEEL_HI_RES
            legacy_code = ecodes.REL_WHEEL

        self.scroll_hi_remainder += delta * 120

        hi_steps = int(self.scroll_hi_remainder)
        self.scroll_hi_remainder -= hi_steps

        if hi_steps == 0:
            return

        self.mouse.write(ecodes.EV_REL, hi_code, hi_steps)

        self.scroll_legacy_remainder += hi_steps
        legacy_steps = int(self.scroll_legacy_remainder / 120)

        if legacy_steps != 0:
            self.mouse.write(
                ecodes.EV_REL,
                legacy_code,
                legacy_steps
            )
            self.scroll_legacy_remainder -= legacy_steps * 120

        self.mouse.syn()

    def handle_movement(self, x, y):
        """Handle smoothed mouse movement."""
        if self.smooth_x is None or self.smooth_y is None:
            self.smooth_x = float(x)
            self.smooth_y = float(y)
            return

        old_x = self.smooth_x
        old_y = self.smooth_y

        self.smooth_x += self.smoothing * (x - self.smooth_x)
        self.smooth_y += self.smoothing * (y - self.smooth_y)

        dx = (self.smooth_x - old_x) * self.x_sensitivity
        dy = (self.smooth_y - old_y) * -self.y_sensitivity

        if abs(dx) < self.deadzone:
            dx = 0.0

        if abs(dy) < self.deadzone:
            dy = 0.0

        self.remainder_x += dx
        self.remainder_y += dy

        move_x = int(self.remainder_x)
        move_y = int(self.remainder_y)

        self.remainder_x -= move_x
        self.remainder_y -= move_y

        if move_x != 0 or move_y != 0:
            self.mouse.write(ecodes.EV_REL, ecodes.REL_X, move_x)
            self.mouse.write(ecodes.EV_REL, ecodes.REL_Y, move_y)
            self.mouse.syn()

    def handle_click(self, pressed):
        """Send a left mouse button event."""
        self.mouse.write(
            ecodes.EV_KEY,
            ecodes.BTN_LEFT,
            1 if pressed else 0
        )
        self.mouse.syn()

        print(
            f"MOUSE LEFT: {'PRESSED' if pressed else 'RELEASED'}"
        )

    def handle_right_click(self):
        """Send a right mouse click."""
        self.mouse.write(ecodes.EV_KEY, ecodes.BTN_RIGHT, 1)
        self.mouse.syn()
        self.mouse.write(ecodes.EV_KEY, ecodes.BTN_RIGHT, 0)
        self.mouse.syn()

        print("MOUSE RIGHT: CLICK")

    def clear_pending_tap(self):
        """Clear a queued single tap."""
        self.pending_tap_time = None
        self.pending_tap_x = None
        self.pending_tap_y = None

    def process_pending_tap(self):
        """Emit a left-click after the double-tap window expires."""
        if self.pending_tap_time is None:
            return

        if (
            time.monotonic() - self.pending_tap_time
            >= self.double_tap_max_interval
        ):
            self.handle_click(True)
            self.handle_click(False)
            print("SINGLE TAP: LEFT CLICK")
            self.clear_pending_tap()

    def process_click(self, buttons):
        """Handle physical trackpad click transitions."""
        clicked = bool(buttons & TRACKPAD_CLICK_MASK)

        if clicked != self.last_click:
            self.last_click = clicked

            if clicked:
                self.tap_candidate = False
                self.clear_pending_tap()

            self.handle_click(clicked)

    def start_tap(self, x, y):
        """Start tracking a possible tap."""
        self.tap_start_time = time.monotonic()
        self.tap_start_x = x
        self.tap_start_y = y
        self.tap_candidate = True

    def update_tap(self, x, y):
        """Cancel tap if finger moves too far."""
        if not self.tap_candidate:
            return

        dx = x - self.tap_start_x
        dy = (y - self.tap_start_y) * 15.37

        if dx * dx + dy * dy > self.tap_max_movement ** 2:
            self.tap_candidate = False

    def finish_tap(self):
        """Recognize single and double taps."""
        now = time.monotonic()

        if self.tap_start_time is None:
            return

        duration = now - self.tap_start_time

        if (
            self.tap_candidate
            and duration <= self.tap_max_duration
            and not self.last_click
        ):
            if self.pending_tap_time is not None:
                elapsed = now - self.pending_tap_time
                dx = self.tap_start_x - self.pending_tap_x
                dy = (self.tap_start_y - self.pending_tap_y) * 15.37
                distance = (dx * dx + dy * dy) ** 0.5

                if (
                    elapsed <= self.double_tap_max_interval
                    and distance <= self.double_tap_max_movement
                ):
                    self.clear_pending_tap()
                    self.handle_right_click()
                    print("DOUBLE TAP: RIGHT CLICK")
                else:
                    self.handle_click(True)
                    self.handle_click(False)
                    self.clear_pending_tap()

                    self.pending_tap_time = now
                    self.pending_tap_x = self.tap_start_x
                    self.pending_tap_y = self.tap_start_y
            else:
                self.pending_tap_time = now
                self.pending_tap_x = self.tap_start_x
                self.pending_tap_y = self.tap_start_y

        self.tap_candidate = False
        self.tap_start_time = None
        self.tap_start_x = None
        self.tap_start_y = None

    def handle_touch(self, x, y, pressure):
        """Handle mouse movement, edge scrolling, and tap gestures."""
        self.process_pending_tap()

        # Finger released
        if pressure <= 0:
            if self.touching:
                print("Finger lifted")
                self.finish_tap()

            self.handle_edge(set(), x, y)
            self.touching = False
            self.edge_mode = False
            self.reset_movement()
            self.reset_scroll()
            return

        # New finger detected
        if not self.touching:
            self.touching = True
            print("Finger down")

            if not self.detect_edge(x, y) and not self.last_click:
                self.start_tap(x, y)
            else:
                self.tap_candidate = False

        edges = self.detect_edge(x, y)

        if edges:
            self.tap_candidate = False

            if not self.edge_mode:
                self.reset_movement()

            self.edge_mode = True
            self.handle_edge(edges, x, y)
            return

        # Leaving edge mode
        if self.edge_mode:
            self.edge_mode = False
            self.reset_movement()
            self.tap_candidate = False

        self.update_tap(x, y)
        self.handle_edge(set(), x, y)
        self.handle_movement(x, y)