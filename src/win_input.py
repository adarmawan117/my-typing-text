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
SHIFT, ENTER, SPACE = 0x10, 0x0D, 0x20
KEY_UP, UNICODE = 0x0002, 0x0004


def native_key(key, flags=0):
    """Build a native key event with its Windows scan code."""
    return Input(1, Payload(Keyboard(key, user.MapVirtualKeyW(key, 0), flags)))


def events(char):
    """Send Shift+Enter as one batch; tabs are expanded before scheduling."""
    if char in ('\n', '\r'):
        return (Input * 4)(native_key(SHIFT), native_key(ENTER),
                           native_key(ENTER, KEY_UP), native_key(SHIFT, KEY_UP))
    if char == ' ':
        return (Input * 2)(native_key(SPACE), native_key(SPACE, KEY_UP))
    data = char.encode('utf-16-le')
    units = (w.WORD * (len(data) // 2)).from_buffer_copy(data)
    return (Input * (2 * len(units)))(*(
        Input(1, Payload(Keyboard(0, unit, UNICODE | direction)))
        for unit in units for direction in (0, KEY_UP)
    ))


def send(char):
    """Send one character and reject partial writes."""
    batch = events(char)
    size = c.sizeof(Input)
    sent = user.SendInput(len(batch), batch, size)
    if 0 < sent < len(batch) and char in ('\n', '\r'):
        # Release only the keys left down by a partial chord.
        pending = batch[2 if sent == 2 else 3:]
        user.SendInput(len(pending), (Input * len(pending))(*pending), size)
    return sent == len(batch)
