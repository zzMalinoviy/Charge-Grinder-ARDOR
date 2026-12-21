import unittest
from unittest.mock import Mock

from source.utils.bridge.native_windows import (
    Bridge,
    INPUT_MOUSE,
    MOUSEEVENTF_WHEEL,
    _HID_TO_VK,
)


class NativeWindowsBridgeTests(unittest.TestCase):
    def make_bridge(self):
        bridge = Bridge.__new__(Bridge)
        bridge._opened = True
        bridge._pressed_keys = set()
        bridge._pressed_buttons = set()
        bridge._send = Mock()
        return bridge

    def test_letter_key_mapping(self):
        bridge = self.make_bridge()
        bridge.key_press("a")
        self.assertIn("a", bridge._pressed_keys)
        sent = bridge._send.call_args.args[0]
        self.assertEqual(sent.ki.wVk, _HID_TO_VK[0x04])

    def test_release_all_only_releases_pressed_keys(self):
        bridge = self.make_bridge()
        bridge.key_press("a")
        bridge.key_press("enter")
        bridge._send.reset_mock()
        bridge.key_release_all()
        self.assertEqual(bridge._send.call_count, 2)
        self.assertFalse(bridge._pressed_keys)

    def test_negative_wheel_delta_is_encoded_as_unsigned_dword(self):
        bridge = self.make_bridge()
        bridge.mouse_scroll(-1)
        sent = bridge._send.call_args.args[0]
        self.assertEqual(sent.type, INPUT_MOUSE)
        self.assertEqual(sent.mi.dwFlags, MOUSEEVENTF_WHEEL)
        self.assertEqual(sent.mi.mouseData, (-120) & 0xFFFFFFFF)

    def test_mouse_button_state_is_tracked(self):
        bridge = self.make_bridge()
        bridge.mouse_press("left")
        self.assertIn("left", bridge._pressed_buttons)
        bridge.mouse_release("left")
        self.assertNotIn("left", bridge._pressed_buttons)


if __name__ == "__main__":
    unittest.main()
