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
        """Enter, Tab and Space need real virtual keys, not Unicode packets."""
        for char, key in [('\n', 13), ('\r', 13), ('\t', 9), (' ', 32)]:
            with self.subTest(char=char):
                batch = win.events(char)
                keys = [item.payload.keyboard for item in batch]
                self.assertEqual([(k.key, k.flags) for k in keys], [(key, 0), (key, 2)])
                self.assertGreater(keys[0].scan, 0)
                self.assertEqual(keys[0].scan, keys[1].scan)
