"""Exercise Qt state transitions without sending input to the desktop."""
import ctypes
import unittest
from unittest.mock import call, patch
from PyQt5.QtWidgets import QApplication
from src.main import Panel
import src.win_input as win

app = QApplication([])


class PanelTests(unittest.TestCase):
    """Use a synthetic destination and clipboard."""

    def setUp(self):
        """Isolate desktop APIs from test cases."""
        self.panel = Panel()

        self.api = self.enterContext(patch('src.win_input.user'))
        self.focus = self.enterContext(patch('src.win_input.target', return_value=(12, 13)))
        self.keys = self.enterContext(patch('src.win_input.held', return_value=False))
        self.send = self.enterContext(patch('src.win_input.send', return_value=True))
        self.clipboard = self.enterContext(patch('src.main.QApplication')).clipboard.return_value
        self.addCleanup(self.panel.close)
        self.clipboard.text.return_value = 'A\r\n😀'
        self.api.RegisterHotKey.return_value = 1
        self.message = win.w.MSG(message=0x312, wParam=win.HOTKEY)

    def press_hotkey(self):
        """Deliver WM_HOTKEY directly without registering a real shortcut."""
        result = self.panel.nativeEvent(b'windows_generic_MSG', ctypes.addressof(self.message))
        self.assertEqual(result, (True, 0))

    def start_typing(self):
        """Start through the UI and dispatch one simulated paste."""
        self.panel.btn_start.click()
        self.press_hotkey()
        self.assertTrue(self.panel.timer.isActive())

    def assert_listening(self):
        """Ensure no character or destination remains queued."""
        self.assertTrue(self.panel.active)
        self.assertFalse(self.panel.timer.isActive())
        self.assertEqual(self.panel.text, '')
        self.assertEqual(self.panel.index, 0)
        self.assertIsNone(self.panel.destination)

    def test_typing(self):
        """Normalize line endings and return to listening."""
        self.start_typing()
        for _ in range(3):
            self.panel.tick()
        self.assertEqual([call.args[0] for call in self.send.call_args_list], list('A\n😀'))
        self.assert_listening()

    def test_focus(self):
        """Do not continue into another control."""
        self.start_typing()
        self.focus.return_value = (12, 14)
        self.panel.tick()
        self.send.assert_not_called()
        self.assert_listening()

    def test_stop(self):
        """Cancel queued input and unregister the shortcut."""
        self.start_typing()
        self.panel.btn_stop.click()
        self.panel.tick()
        self.send.assert_not_called()
        self.api.UnregisterHotKey.assert_called_once()
        self.assertFalse(self.panel.active)

    def test_registration_conflict(self):
        """A reserved shortcut must leave the panel idle."""
        self.api.RegisterHotKey.return_value = 0
        self.panel.btn_start.click()
        self.press_hotkey()
        self.assertFalse(self.panel.active)
        self.assertIn('tidak tersedia', self.panel.lbl_hint.text())
        self.clipboard.text.assert_not_called()
        self.api.UnregisterHotKey.assert_not_called()

    def test_invalid_destination(self):
        """Reject absent focus and the panel itself before reading text."""
        self.panel.start()
        for target in (None, (int(self.panel.winId()), 13)):
            with self.subTest(target=target):
                self.focus.return_value = target
                self.press_hotkey()
                self.assert_listening()
                self.clipboard.text.assert_not_called()

    def test_empty_clipboard(self):
        """An empty paste must not prevent the next valid paste."""
        self.clipboard.text.side_effect = ['', 'B']
        self.panel.start()
        self.press_hotkey()
        self.assert_listening()
        self.send.assert_not_called()
        self.press_hotkey()
        self.panel.tick()
        self.send.assert_called_once_with('B')
        self.assert_listening()

    def test_input_denied(self):
        """Abort after a failed write rather than retrying the suffix."""
        self.send.side_effect = [True, False]
        self.start_typing()
        for _ in range(3):
            self.panel.tick()
        self.assertEqual(self.send.call_args_list, [call('A'), call('\n')])
        self.assertIn('menolak', self.panel.lbl_hint.text())
        self.assert_listening()

    def test_repeat_hotkey(self):
        """A second shortcut cannot replace text in progress."""
        self.start_typing()
        self.panel.tick()
        self.clipboard.text.return_value = 'new'
        self.press_hotkey()
        self.panel.tick()
        self.clipboard.text.assert_called_once_with()
        self.assertEqual(self.send.call_args_list, [call('A'), call('\n')])

    def test_cancel(self):
        """Escape and mouse presses cancel before another write."""
        for key in (27, 1, 2):
            with self.subTest(key=key):
                self.keys.side_effect = lambda *keys: key in keys
                self.start_typing()
                self.panel.tick()
                self.assert_listening()
                self.send.assert_not_called()
                self.panel.stop()

    def test_wait_for_release(self):
        """Wait for Ctrl and V without losing the first character."""
        self.start_typing()
        for key in (17, 86):
            self.keys.side_effect = lambda *keys: key in keys
            self.panel.tick()
            self.assertEqual(self.panel.timer.interval(), 30)
            self.send.assert_not_called()
        self.keys.side_effect = None
        self.panel.tick()
        self.send.assert_called_once_with('A')

    def test_context_delay(self):
        """Schedule the actual adjacent characters without waiting in tests."""
        self.start_typing()
        with patch.object(self.panel.rhythm, 'interval', side_effect=[120, 420]) as delay:
            self.panel.tick()
            self.assertEqual(self.panel.timer.interval(), 120)
            self.panel.tick()
            self.assertEqual(self.panel.timer.interval(), 420)
            self.assertEqual(delay.call_args_list, [call('A', '\n'), call('\n', '\U0001f600')])

    def test_close(self):
        """Closing during typing releases the shortcut only once."""
        self.start_typing()
        self.panel.close()
        self.panel.stop()
        self.panel.tick()
        self.api.UnregisterHotKey.assert_called_once()
        self.send.assert_not_called()
        self.assertFalse(self.panel.timer.isActive())

    def test_stop_failure(self):
        """Do not claim normal paste has returned until Windows releases Ctrl+V."""
        self.start_typing()
        self.api.UnregisterHotKey.side_effect = [0, 1]
        self.panel.stop()
        self.assert_listening()
        self.assertIn('masih aktif', self.panel.lbl_hint.text())
        self.panel.stop()
        self.assertFalse(self.panel.active)

    def test_preserve_whitespace(self):
        """Preserve leading, repeated and trailing whitespace across blank lines."""
        self.clipboard.text.return_value = '  A    B\r\n\r\n\t\tC\r  '
        expected = '  A    B\n\n        C\n  '
        self.start_typing()
        for _ in expected:
            self.panel.tick()
        self.assertEqual(self.send.call_args_list, [call(char) for char in expected])
        self.assert_listening()
