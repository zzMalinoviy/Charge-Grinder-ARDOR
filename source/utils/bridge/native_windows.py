"""Native Windows input backend based on user32.SendInput.

This backend does not require Logitech G HUB, Razer Synapse, or bridge.dll.
It injects standard Windows mouse and keyboard input. Some games that consume
only hardware-originated Raw Input may ignore injected events.
"""
import ctypes
import os
import atexit
from ctypes import wintypes


if os.name != "nt":
    raise OSError("The native input backend is available on Windows only.")


ULONG_PTR = ctypes.c_size_t
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_XDOWN = 0x0080
MOUSEEVENTF_XUP = 0x0100
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_EXTENDEDKEY = 0x0001
WHEEL_DELTA = 120

# USB HID keyboard usage -> Windows virtual-key code.
_HID_TO_VK = {
    **{i: ord("A") + i - 4 for i in range(4, 30)},
    **{0x1E + i: ord("1") + i for i in range(9)},
    0x27: ord("0"),
    0x28: 0x0D, 0x29: 0x1B, 0x2A: 0x08, 0x2B: 0x09,
    0x2C: 0x20, 0x2D: 0xBD, 0x2E: 0xBB, 0x2F: 0xDB,
    0x30: 0xDD, 0x31: 0xDC, 0x33: 0xBA, 0x34: 0xDE,
    0x35: 0xC0, 0x36: 0xBC, 0x37: 0xBE, 0x38: 0xBF,
    0x3A: 0x70, 0x3B: 0x71, 0x3C: 0x72, 0x3D: 0x73,
    0x3E: 0x74, 0x3F: 0x75, 0x40: 0x76, 0x41: 0x77,
    0x42: 0x78, 0x43: 0x79, 0x44: 0x7A, 0x45: 0x7B,
    0x49: 0x2D, 0x4A: 0x24, 0x4B: 0x21, 0x4C: 0x2E,
    0x4D: 0x23, 0x4E: 0x22, 0x4F: 0x27, 0x50: 0x25,
    0x51: 0x28, 0x52: 0x26,
    0x59: 0x61, 0x5A: 0x62, 0x5B: 0x63, 0x5C: 0x64,
    0x5D: 0x65, 0x5E: 0x66, 0x5F: 0x67, 0x60: 0x68,
    0x61: 0x69, 0x62: 0x60,
    0xE0: 0xA2, 0xE1: 0xA0, 0xE2: 0xA4, 0xE3: 0x5B,
    0xE4: 0xA3, 0xE5: 0xA1, 0xE6: 0xA5, 0xE7: 0x5C,
}
_KEY_NAMES = {
    "enter": 0x28, "return": 0x28, "esc": 0x29, "escape": 0x29,
    "backspace": 0x2A, "tab": 0x2B, "space": 0x2C,
    "minus": 0x2D, "equal": 0x2E, "[": 0x2F, "]": 0x30,
    "\\": 0x31, ";": 0x33, "quote": 0x34, "`": 0x35,
    ",": 0x36, ".": 0x37, "/": 0x38,
    "insert": 0x49, "home": 0x4A, "pageup": 0x4B, "pgup": 0x4B,
    "delete": 0x4C, "del": 0x4C, "end": 0x4D,
    "pagedown": 0x4E, "pgdn": 0x4E, "right": 0x4F,
    "left": 0x50, "down": 0x51, "up": 0x52,
    "ctrl": 0xE0, "lctrl": 0xE0, "shift": 0xE1, "lshift": 0xE1,
    "alt": 0xE2, "lalt": 0xE2, "win": 0xE3, "lwin": 0xE3,
    "rctrl": 0xE4, "rshift": 0xE5, "ralt": 0xE6, "rwin": 0xE7,
}
for _i in range(1, 13):
    _KEY_NAMES[f"f{_i}"] = 0x39 + _i
for _i in range(10):
    _KEY_NAMES[f"numpad_{_i}"] = 0x62 if _i == 0 else 0x58 + _i


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG), ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("union",)
    _fields_ = [("type", wintypes.DWORD), ("union", INPUT_UNION)]


class NativeBridgeError(RuntimeError):
    pass


class Bridge:
    """Drop-in subset of the existing Bridge API, implemented with SendInput."""

    def __init__(self, dll_path=None, auto_open=True, **_kwargs):
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
        self._user32.SendInput.restype = wintypes.UINT
        self._opened = False
        self._pressed_keys = set()
        self._pressed_buttons = set()
        if auto_open:
            self.open()
        atexit.register(self._safe_close)

    def _send(self, item):
        sent = self._user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(INPUT))
        if sent != 1:
            error = ctypes.get_last_error()
            raise NativeBridgeError(f"SendInput failed (WinError {error})")

    def open(self):
        self._opened = True

    def _safe_close(self):
        try:
            self.close()
        except Exception:
            pass

    def close(self):
        # Best-effort cleanup: one failed release must not prevent the others.
        try:
            try:
                self.key_release_all()
            except Exception:
                pass
            for button in tuple(self._pressed_buttons):
                try:
                    self.mouse_release(button)
                except Exception:
                    self._pressed_buttons.discard(button)
        finally:
            self._opened = False

    def is_open(self):
        return self._opened

    def mouse_move_relative(self, dx, dy):
        item = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(int(dx), int(dy), 0, MOUSEEVENTF_MOVE, 0, 0))
        self._send(item)

    def mouse_settings_apply(self):
        # Do not change the user's global Windows pointer settings.
        return None

    def mouse_settings_restore(self):
        return None

    def mouse_scroll(self, wheel):
        # mouseData is an unsigned DWORD; encode negative wheel deltas as two's complement.
        wheel_data = (int(wheel) * WHEEL_DELTA) & 0xFFFFFFFF
        item = INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(0, 0, wheel_data, MOUSEEVENTF_WHEEL, 0, 0))
        self._send(item)

    def mouse_press(self, button="left"):
        flags = {"left": MOUSEEVENTF_LEFTDOWN, "right": MOUSEEVENTF_RIGHTDOWN,
                 "middle": MOUSEEVENTF_MIDDLEDOWN, "x1": MOUSEEVENTF_XDOWN,
                 "x2": MOUSEEVENTF_XDOWN}
        if button not in flags:
            raise NativeBridgeError(f"Unsupported mouse button: {button}")
        data = 1 if button == "x1" else 2 if button == "x2" else 0
        self._send(INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(0, 0, data, flags[button], 0, 0)))
        self._pressed_buttons.add(button)

    def mouse_release(self, button="left"):
        flags = {"left": MOUSEEVENTF_LEFTUP, "right": MOUSEEVENTF_RIGHTUP,
                 "middle": MOUSEEVENTF_MIDDLEUP, "x1": MOUSEEVENTF_XUP,
                 "x2": MOUSEEVENTF_XUP}
        if button not in flags:
            raise NativeBridgeError(f"Unsupported mouse button: {button}")
        data = 1 if button == "x1" else 2 if button == "x2" else 0
        self._send(INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(0, 0, data, flags[button], 0, 0)))
        self._pressed_buttons.discard(button)

    def mouse_click(self, button="left", delay_ms=30):
        import time
        self.mouse_press(button)
        try:
            time.sleep(max(0, int(delay_ms)) / 1000)
        finally:
            self.mouse_release(button)

    def _key_code(self, key):
        key = str(key).lower()
        usage = _KEY_NAMES.get(key)
        if usage is None and len(key) == 1:
            if "a" <= key <= "z":
                usage = ord(key) - ord("a") + 4
            elif "1" <= key <= "9":
                usage = ord(key) - ord("1") + 0x1E
            elif key == "0":
                usage = 0x27
        if usage not in _HID_TO_VK:
            raise NativeBridgeError(f"Unsupported key: {key}")
        return usage, _HID_TO_VK[usage]

    def _key_event(self, key, released=False):
        usage, vk = self._key_code(key)
        extended = usage in (0x49, 0x4A, 0x4B, 0x4C, 0x4D, 0x4E, 0x4F, 0x50, 0x51, 0x52, 0xE3, 0xE4, 0xE6, 0xE7)
        flags = (KEYEVENTF_KEYUP if released else 0) | (KEYEVENTF_EXTENDEDKEY if extended else 0)
        item = INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(vk, 0, flags, 0, 0))
        self._send(item)
        return key.lower()

    def key_press(self, key):
        normalized = self._key_event(key)
        self._pressed_keys.add(normalized)

    def key_release(self, key):
        normalized = self._key_event(key, released=True)
        self._pressed_keys.discard(normalized)

    def key_release_all(self):
        # Only release keys this instance actually pressed; never disturb unrelated input.
        for key in tuple(self._pressed_keys):
            try:
                self._key_event(key, released=True)
            finally:
                self._pressed_keys.discard(key)

    def key_tap(self, key, delay_ms=35):
        import time
        self.key_press(key)
        try:
            time.sleep(max(0, int(delay_ms)) / 1000)
        finally:
            self.key_release(key)

    def key_multi_press(self, keys):
        pressed = []
        try:
            for key in keys:
                self.key_press(key)
                pressed.append(key)
        finally:
            for key in reversed(pressed):
                self.key_release(key)

    def shutdown(self, force=False):
        self.close()
