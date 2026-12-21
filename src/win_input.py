"""Windows hotkey and Unicode input primitives."""
import ctypes as c
from ctypes import wintypes as w

user = c.WinDLL('user32', use_last_error=True)
user.GetForegroundWindow.restype = w.HWND
user.GetWindowThreadProcessId.argtypes = (w.HWND, c.POINTER(w.DWORD))
user.GetAsyncKeyState.restype = w.SHORT
HOTKEY = 101


class Focus(c.Structure):
    """GUITHREADINFO with the unused window fields grouped together."""
    _fields_ = [('size', w.DWORD), ('flags', w.DWORD), ('active', w.HWND),
                ('focus', w.HWND), ('other', w.HWND * 4), ('rect', w.RECT)]


class Keyboard(c.Structure):
    """KEYBDINPUT payload."""
    _fields_ = [('key', w.WORD), ('scan', w.WORD), ('flags', w.DWORD),
                ('time', w.DWORD), ('extra', c.c_size_t)]


class Mouse(c.Structure):
    """Largest INPUT variant determines native union alignment and size."""
    _fields_ = [('data', w.DWORD * 5), ('extra', c.c_size_t)]


class Payload(c.Union):
    """Native input union."""
    _fields_ = [('keyboard', Keyboard), ('mouse', Mouse)]


class Input(c.Structure):
    """Win32 INPUT record."""
    _fields_ = [('kind', w.DWORD), ('payload', Payload)]


def target():
    """Identify both the foreground window and its focused control."""
    window = user.GetForegroundWindow()
    thread = user.GetWindowThreadProcessId(window, None)
    info = Focus(c.sizeof(Focus))
    if thread and user.GetGUIThreadInfo(thread, c.byref(info)) and info.focus:
        return window, info.focus
    return None


def held(*keys):
    """Check current physical state, not the latched press bit."""
    return any(user.GetAsyncKeyState(key) & 0x8000 for key in keys)


# Editors often handle whitespace on key-down rather than VK_PACKET.
WHITESPACE_KEYS = {'\n': 0x0D, '\r': 0x0D, '\t': 0x09, ' ': 0x20}


def events(char):
    """Send whitespace as native keys and other text as UTF-16 units."""
    key = WHITESPACE_KEYS.get(char, 0)
    if key:
        scans = (user.MapVirtualKeyW(key, 0),)
    else:
        data = char.encode('utf-16-le')
        scans = (w.WORD * (len(data) // 2)).from_buffer_copy(data)
    flags = 0 if key else 0x0004  # KEYEVENTF_UNICODE
    return (Input * (2 * len(scans)))(*(
        Input(1, Payload(Keyboard(key, scan, flags | direction)))
        for scan in scans for direction in (0, 0x0002)  # key down, key up
    ))


def send(char):
    """Send one character and reject partial writes."""
    batch = events(char)
    return user.SendInput(len(batch), batch, c.sizeof(Input)) == len(batch)
