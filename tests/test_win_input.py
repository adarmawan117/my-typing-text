"""Test native input encoding without touching the real keyboard."""
import unittest
from unittest.mock import patch

import src.win_input as win


class InputTests(unittest.TestCase):
    """Validate the event stream at the Win32 boundary."""

    def test_unicode_pairs(self):
        """Every UTF-16 unit must have matching down and up events."""
        for char, units in [('é', [0xE9]), ('😀', [0xD83D, 0xDE00])]:
            with self.subTest(char=char):
                actual = [(e.kind, e.payload.keyboard.scan, e.payload.keyboard.flags)
                          for e in win.events(char)]
                expected = [(1, unit, flag) for unit in units for flag in (4, 6)]
                self.assertEqual(actual, expected)

    @patch('src.win_input.user')
    def test_write_count(self, api):
        """Only a complete SendInput batch counts as success."""
        for count in (0, 1, 2, 3, 4):
            with self.subTest(count=count):
                api.SendInput.return_value = count
                self.assertEqual(win.send('😀'), count == 4)
                self.assertEqual(api.SendInput.call_args.args[0], 4)

    @patch('src.win_input.user')
    def test_key_state(self, api):
        """Ignore a previous press unless the high bit is set."""
        api.GetAsyncKeyState.side_effect = [1, 0, -32768]
        self.assertFalse(win.held(17))
        self.assertTrue(win.held(17, 86))

    def test_native_whitespace(self):
        """Check key order and Shift release for both newline conventions."""
        chord = [(16, 0), (13, 0), (13, 2), (16, 2)]
        for char, expected in [('\n', chord), ('\r', chord), (' ', [(32, 0), (32, 2)])]:
            with self.subTest(char=char):
                keys = [item.payload.keyboard for item in win.events(char)]
                self.assertEqual([(k.key, k.flags) for k in keys], expected)
                self.assertTrue(all(k.scan > 0 for k in keys))
                self.assertEqual(keys[0].scan, keys[-1].scan)

    @patch('src.win_input.user.SendInput')
    def test_partial_chord(self, send_input):
        """A partial shortcut must not retry Enter or leave Shift pressed."""
        for count, released in [(1, [16]), (2, [13, 16]), (3, [16])]:
            with self.subTest(count=count):
                send_input.side_effect = [count, len(released)]
                self.assertFalse(win.send('\n'))
                keys = [item.payload.keyboard for item in send_input.call_args.args[1]]
                self.assertEqual([(k.key, k.flags) for k in keys], [(k, 2) for k in released])
