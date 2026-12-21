"""Floating clipboard typist for Windows."""
from pathlib import Path
import sys
from ctypes import wintypes as w

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QIcon
from PyQt5.QtWidgets import (QApplication, QFrame, QGraphicsDropShadowEffect,
                             QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget)
import src.win_input as win
from src.rhythm import TypingRhythm


class Panel(QWidget):
    """Own the global shortcut only while the listener is enabled."""

    def __init__(self):
        """Build the fixed-size floating panel."""
        super().__init__(flags=Qt.Window | Qt.FramelessWindowHint |
                         Qt.WindowMinimizeButtonHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle('My Typing Text')
        self.setWindowIcon(QIcon(str(Path(__file__).with_name('assets') / 'icon.ico')))
        self.setFixedSize(320, 270)
        self.active = False
        self.destination = None
        self.text = ''
        self.index = 0
        self.rhythm = TypingRhythm()
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.tick)
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        self.card = QFrame()
        root.addWidget(self.card)
        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 3)
        shadow.setColor(QColor(0, 0, 0, 160))
        self.card.setGraphicsEffect(shadow)
        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(10)
        header = QHBoxLayout()
        header.setSpacing(8)
        layout.addLayout(header)
        self.lbl_icon = QLabel()
        self.lbl_icon.setPixmap(self.windowIcon().pixmap(22, 22))
        header.addWidget(self.lbl_icon)
        header.addWidget(QLabel('My Typing Text', styleSheet='color:white;font:bold 12px "Segoe UI"'), 1)
        for symbol, action, hover in [('−', self.showMinimized, '#203457'), ('×', self.close, '#e63946')]:
            button = QPushButton(symbol)
            button.setFixedSize(26, 26)
            button.setStyleSheet('QPushButton{color:#8fa0bc;border:none;font-size:18px;border-radius:6px}'
                                 'QPushButton:hover{color:white;background:' + hover + '}')
            button.clicked.connect(action)
            header.addWidget(button)
        layout.addStretch()
        self.btn_start = QPushButton('START')
        self.btn_start.setFixedSize(86, 86)
        self.btn_start.setStyleSheet('''QPushButton{color:white;font:bold 16px "Segoe UI";
            border:2px solid #1e75ff;border-radius:43px;
            background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #101c33,stop:1 #142442)}
            QPushButton:hover{background:#1a62f5;border-color:#00d2ff}''')
        self.btn_start.clicked.connect(self.start)
        layout.addWidget(self.btn_start, 0, Qt.AlignCenter)
        self.lbl_title = QLabel(alignment=Qt.AlignCenter)
        self.lbl_title.setStyleSheet('color:white;font:bold 15px "Segoe UI"')
        self.lbl_hint = QLabel(alignment=Qt.AlignCenter)
        self.lbl_hint.setStyleSheet('color:#8fa0bc;font-size:11px')
        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_hint)
        layout.addStretch()
        self.btn_stop = QPushButton('■   STOP')
        self.btn_stop.setFixedHeight(44)
        self.btn_stop.setStyleSheet('''QPushButton{color:white;font:bold 14px "Segoe UI";border-radius:12px;
            background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #e63946,stop:1 #ff4757)}
            QPushButton:hover{background:#f04855}''')
        self.btn_stop.clicked.connect(self.stop)
        layout.addWidget(self.btn_stop)
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
        self.render_state()

    def render_state(self):
        """Switch between idle and listening views."""
        border = '#ff4757' if self.active else '#1b2e50'
        self.card.setStyleSheet(' .QFrame{background:#0c1322;border:1px solid ' + border + ';border-radius:18px}')
        self.btn_start.setVisible(not self.active)
        self.btn_stop.setVisible(self.active)
        self.finish()

    def finish(self, hint=''):
        """Discard pending text without disabling an active listener."""
        self.timer.stop()
        self.destination = None
        self.text = ''
        self.index = 0
        self.lbl_title.setText('Listening...' if self.active else 'Ready to Type')
        self.lbl_hint.setText(hint or ('Ctrl + V → ketik otomatis, bukan paste' if self.active else 'Klik Start untuk mengaktifkan Ctrl + V'))

    def start(self):
        """Reserve Ctrl+V with MOD_NOREPEAT, without a keyboard hook."""
        if not win.user.RegisterHotKey(w.HWND(int(self.winId())), win.HOTKEY, 0x4002, ord('V')):
            self.finish('Ctrl + V tidak tersedia. Cek aplikasi lain.')
            return
        self.active = True
        self.render_state()

    def stop(self):
        """Cancel typing and restore native paste."""
        if self.active:
            if not win.user.UnregisterHotKey(w.HWND(int(self.winId())), win.HOTKEY):
                self.finish('Ctrl + V masih aktif. Coba STOP lagi.')
                return
            self.active = False
            self.render_state()

    def nativeEvent(self, kind, message):
        """Accept only our registered WM_HOTKEY."""
        msg = w.MSG.from_address(int(message))
        if msg.message == 0x312 and msg.wParam == win.HOTKEY:
            if self.active and not self.text:
                self.begin()
            return True, 0
        return super().nativeEvent(kind, message)

    def begin(self):
        """Snapshot clipboard text and destination once per shortcut."""
        self.destination = win.target()
        if not self.destination or self.destination[0] == int(self.winId()):
            return self.finish('Pilih kolom teks di aplikasi tujuan.')
        text = QApplication.clipboard().text()
        self.text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\t', '    ')
        if not self.text:
            return self.finish('Clipboard tidak berisi teks.')
        self.lbl_title.setText('Typing...')
        self.lbl_hint.setText('Lepaskan Ctrl + V • Esc untuk batal')
        self.rhythm = TypingRhythm()
        self.timer.start(35)

    def tick(self):
        """Send at most one character per tick so STOP stays responsive."""
        if not self.text:
            return
        if win.target() != self.destination or win.held(27, 1, 2):
            return self.finish('Dibatalkan • Siap untuk Ctrl + V')
        if win.held(16, 17, 18, 91, 92) or (not self.index and win.held(86)):
            self.timer.start(30)
            return
        char = self.text[self.index]
        if not win.send(char):
            return self.finish('Windows menolak input ke aplikasi tujuan.')
        self.index += 1
        if self.index == len(self.text):
            return self.finish()
        self.lbl_hint.setText(f'{self.index} / {len(self.text)}   •   Esc untuk batal')
        self.timer.start(self.rhythm.interval(char, self.text[self.index]))

    def mousePressEvent(self, event):
        """Delegate dragging to the Windows window manager."""
        if event.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()

    def closeEvent(self, event):
        """Release the shortcut before destroying the window."""
        self.stop()
        event.accept()


if __name__ == '__main__':
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    app.setFont(QFont('Segoe UI', 9))
    panel = Panel()
    panel.show()
    sys.exit(app.exec_())
