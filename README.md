# OpenSiriRemote

Open-source software for controlling computers with Apple Siri Remotes over Bluetooth, featuring touchpad gestures, mouse input, keyboard shortcuts, and media controls.

Development is currently focused on Linux, with cross-platform support planned for the future.

## Features

### Touchpad Controls

OpenSiriRemote converts the Siri Remote's touchpad input into mouse movement, scrolling, clicking, and multitouch gestures.

| Gesture | Action |
|---|---|
| One-finger movement | Move the mouse cursor |
| Single-finger tap | Left-click |
| Physical trackpad press | Left-click |
| Physical press and hold | Hold the left mouse button for dragging |
| Swipe along the left edge | Vertical scrolling |
| Swipe along the right edge | Vertical scrolling |
| Swipe along the top edge | Horizontal scrolling |
| Two-finger pinch inward | Zoom out in compatible applications |
| Two-finger spread outward | Zoom in in compatible applications |

**Multitouch:** OpenSiriRemote exposes a virtual Linux multitouch device for native application-level pinch gestures.

Pinch detection includes movement filtering to reduce accidental horizontal swipe navigation. Actual gesture behavior depends on the application and desktop environment.

### Physical Button Controls

The current Linux implementation maps the Siri Remote's physical buttons to keyboard and media events.

| Siri Remote button | Current action |
|---|---|
| Menu | Escape (`Esc`) |
| TV / AirPlay | Super (`Meta`) |
| Play/Pause | Media play/pause |
| Volume Up | System volume up |
| Volume Down | System volume down |
| Siri | Reserved, no assigned action |
| Trackpad press | Left mouse button |

Button mappings are defined in `buttons.py`.

### Mouse and Scrolling

- Adjustable X and Y movement sensitivity
- Smoothed cursor movement
- Movement deadzone
- Smooth edge scrolling
- Vertical and horizontal scrolling
- High-resolution scroll events with legacy wheel compatibility
- Separate touchpad movement and scrolling modes
- Tap-to-click with movement and duration thresholds

### Bluetooth Connectivity

- Bluetooth Low Energy communication using Bluepy
- HID report decoding for touchpad and physical button input
- Automatic reconnection attempts after connection loss
- Bluetooth connection recovery handling
- Virtual mouse and keyboard devices through Linux `uinput`

Bluetooth reconnection is under active development and may occasionally require manual intervention.

## Hardware Support

Development is currently focused on the following Apple Siri Remote models:

| Model | Status |
|---|---|
| **A1962** | Available for development and testing; current implementation target |
| **A1513** | On the way; testing planned once it arrives |
| Other models | Untested |

I currently don't have access to other Siri Remote models or the funds to purchase them for testing. Support for additional models may be considered in the future, but compatibility cannot be guaranteed without hardware testing.

## Platform Support

| Platform | Status |
| --- | --- |
| Linux | Active development and testing |
| Windows | Future support planned |
| macOS | Long-term goal; no Mac currently available for development or testing |

Cross-platform support is a long-term goal. Development currently focuses on Linux, and macOS support may be explored when suitable testing hardware becomes available.

The current implementation relies on Linux input interfaces and is not directly portable to other operating systems without additional platform-specific work.

## Project Structure

| File | Purpose |
|---|---|
| `bluetooth.py` | Bluetooth connections, reconnection, and virtual input device initialization |
| `hid_reports.py` | Decodes incoming Siri Remote HID reports |
| `trackpad.py` | Mouse movement, tap-to-click, physical clicking, and edge scrolling |
| `multitouch.py` | Native two-finger pinch detection and multitouch output |
| `buttons.py` | Physical button mappings and keyboard/media events |

## Current Limitations

- Hardware testing is currently focused on the A1962.
- Native pinch-to-zoom requires application support.
- Multitouch gesture filtering is still being refined.
- Bluetooth reconnection may not always succeed automatically.
- Siri voice input is not implemented.
- Double-tap-specific actions and two-finger tap-to-right-click are not yet implemented as dedicated features.
- Cross-platform support is not yet available.

## Development Roadmap

Planned improvements include:

- More reliable Bluetooth reconnection
- Improved pinch gesture filtering and sensitivity
- Double-tap and tap-and-drag support
- Two-finger tap for right-click
- Customizable button mappings
- Additional Siri Remote model testing
- Broader Linux compatibility
- Future Windows and macOS support

## Acknowledgments

This project draws heavily on the research and technical findings of [Yanndroid](https://github.com/Yanndroid), particularly from his [SiriRemote-Linux](https://github.com/Yanndroid/SiriRemote-Linux) and [siri-remote-lkm](https://github.com/Yanndroid/siri-remote-lkm) repositories.

I'm using his research as a foundation for developing my own independent implementation rather than directly reusing his driver code.

## Project Status

OpenSiriRemote is an experimental, actively developed project. Features and behavior may change as hardware testing and development continue.

Contributions, testing, and feedback are welcome.
