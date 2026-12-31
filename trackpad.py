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
        horizontal_scroll_step=40.0,
        scroll_smoothing=0.35,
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

        # Trackpad click state
        self.last_click = False

    def reset_movement(self):
        """Reset mouse movement tracking."""
        self.smooth_x = None
        self.smooth_y = None
        self.remainder_x = 0.0
        self.remainder_y = 0.0

    def reset_scroll(self):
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

        if x <= 230:
            edges.add("LEFT")

        if x >= 1859:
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

        # Initialize filtered position
        if self.smooth_scroll_x is None:
            self.smooth_scroll_x = float(x)
            self.smooth_scroll_y = float(y)
            return

        old_x = self.smooth_scroll_x
        old_y = self.smooth_scroll_y

        alpha = self.scroll_smoothing

        self.smooth_scroll_x += alpha * (
            x - self.smooth_scroll_x
        )
        self.smooth_scroll_y += alpha * (
            y - self.smooth_scroll_y
        )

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

        # Convert to high-resolution wheel units
        self.scroll_hi_remainder += delta * 120

        hi_steps = int(self.scroll_hi_remainder)
        self.scroll_hi_remainder -= hi_steps

        if hi_steps == 0:
            return

        # High-resolution scroll
        self.mouse.write(
            ecodes.EV_REL,
            hi_code,
            hi_steps
        )

        # Legacy wheel ticks for compatibility
        self.scroll_legacy_remainder += hi_steps

        legacy_steps = int(
            self.scroll_legacy_remainder / 120
        )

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

    def process_click(self, buttons):
        """Decode the trackpad click bit and detect transitions."""
        clicked = bool(buttons & TRACKPAD_CLICK_MASK)

        if clicked != self.last_click:
            self.last_click = clicked
            self.handle_click(clicked)

    def handle_click(self, pressed):
        """Send a real left mouse button event."""
        self.mouse.write(
            ecodes.EV_KEY,
            ecodes.BTN_LEFT,
            1 if pressed else 0
        )
        self.mouse.syn()

        print(
            f"MOUSE LEFT: {'PRESSED' if pressed else 'RELEASED'}"
        )

    def handle_touch(self, x, y, pressure):
        """Route touch to mouse movement or edge scrolling."""

        # Finger released
        if pressure <= 0:
            if self.touching:
                print("Finger lifted")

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

        edges = self.detect_edge(x, y)

        # Edge scrolling mode
        if edges:
            if not self.edge_mode:
                self.reset_movement()

            self.edge_mode = True
            self.handle_edge(edges, x, y)
            return

        # Leaving edge mode
        if self.edge_mode:
            self.edge_mode = False
            self.reset_movement()

        # Normal mouse movement
        self.handle_edge(set(), x, y)
        self.handle_movement(x, y)