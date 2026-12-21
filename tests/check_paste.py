"""Run explicitly on an unlocked Windows desktop: python -m tests.check_paste."""
import ctypes
import unittest
from unittest.mock import patch

from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QPlainTextEdit

from src import win_input as win
from src.main import Panel


class Editor(QPlainTextEdit):
    """Count native paste requests without reading the system clipboard."""

    def __init__(self):
        """Create an isolated target for Windows input."""
        super().__init__()
        self.pastes = 0

    def keyPressEvent(self, event):
        """Intercept native Ctrl+V before it accesses real clipboard data."""
        if event.key() == Qt.Key_V and event.modifiers() == Qt.ControlModifier:
            self.pastes += 1
            event.accept()
            return
        super().keyPressEvent(event)


class PasteCheck(unittest.TestCase):
    """Exercise the Windows shortcut and real Unicode delivery together."""

    def press_paste(self, editor):
        """Only send the shortcut when the test editor owns focus."""
        handle = int(editor.winId())
        self.assertEqual(win.target(), (handle, handle))
        self.assertFalse(win.held(16, 17, 18, 86, 91, 92))
        batch = (win.Input * 4)(*(win.Input(1, win.Payload(win.Keyboard(key, 0, flags)))
                                  for key, flags in [(17, 0), (86, 0), (86, 2), (17, 2)]))
        self.assertEqual(win.user.SendInput(4, batch, ctypes.sizeof(win.Input)), 4)

    def test_takeover(self):
        """Require incremental text once while active, normal Ctrl+V after STOP."""
        self.app = QApplication.instance() or QApplication([])
        panel = Panel()
        editor = Editor()
        self.addCleanup(editor.close)
        self.addCleanup(panel.close)
        changes = []
        editor.textChanged.connect(lambda: changes.append(editor.toPlainText()))
        expected = 'a    b\n\n\tc  '
        panel.show()
        panel.start()
        self.assertTrue(panel.active, panel.lbl_hint.text())
        editor.show()
        editor.raise_()
        editor.activateWindow()
        win.user.SetForegroundWindow(win.w.HWND(int(editor.winId())))
        editor.setFocus()
        self.assertTrue(QTest.qWaitForWindowActive(editor))
        QTest.qWait(250)
        with patch('src.main.QApplication') as qt:
            qt.clipboard.return_value.text.return_value = expected.replace('\n', '\r\n')
            self.press_paste(editor)
            for _ in range(50 * len(expected)):
                if len(changes) >= len(expected):
                    break
                QTest.qWait(20)
            self.assertEqual(editor.pastes, 0)
            self.assertEqual(changes, [expected[:i] for i in range(1, len(expected) + 1)])
            qt.clipboard.return_value.text.assert_called_once_with()
            panel.stop()
            self.press_paste(editor)
            QTest.qWait(150)
            self.assertEqual(editor.pastes, 1)
            self.assertEqual(editor.toPlainText(), expected)
        self.app.processEvents()



if __name__ == '__main__':
    unittest.main()
