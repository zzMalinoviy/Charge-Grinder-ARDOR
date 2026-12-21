import unittest
from unittest.mock import Mock

from source.utils.bridge.native_windows import (
    Bridge, INPUT_MOUSE, MOUSEEVENTF_WHEEL, MOUSEEVENTF_XDOWN,
    MOUSEEVENTF_XUP, _HID_TO_VK,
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

    def test_x_buttons_are_encoded(self):
        bridge = self.make_bridge()
        bridge.mouse_press("x1")
        down = bridge._send.call_args.args[0]
        self.assertEqual(down.mi.dwFlags, MOUSEEVENTF_XDOWN)
        self.assertEqual(down.mi.mouseData, 1)
        bridge.mouse_release("x1")
        up = bridge._send.call_args.args[0]
        self.assertEqual(up.mi.dwFlags, MOUSEEVENTF_XUP)
        self.assertEqual(up.mi.mouseData, 1)


    def test_close_releases_mouse_even_if_key_cleanup_fails(self):
        bridge = self.make_bridge()
        bridge._pressed_buttons.add("left")
        bridge.key_release_all = Mock(side_effect=RuntimeError("key release failed"))
        bridge.close()
        self.assertEqual(bridge._send.call_count, 1)
        self.assertFalse(bridge._pressed_buttons)
        self.assertFalse(bridge.is_open())

    def test_key_multi_press_releases_keys_in_reverse_order(self):
        bridge = self.make_bridge()
        bridge.key_multi_press(["ctrl", "a"])
        self.assertEqual(bridge._send.call_count, 4)
        self.assertFalse(bridge._pressed_keys)


if __name__ == "__main__":
    unittest.main()
