"""
fake_pygame.py - Bản pygame GIẢ tối thiểu, chỉ dùng để chạy test khi máy không có pygame (hoặc không có màn hình).

Nó KHÔNG vẽ gì cả, nhưng giữ đúng giao diện (Surface, Rect, draw, transform, font, mixer, event...) và kiểm tra dữ liệu
đưa vào (toạ độ phải là số hữu hạn, kích thước dương...) nên vẫn bắt được lỗi gõ sai tên, lỗi kiểu dữ liệu, NaN khi vẽ.
Tên không tồn tại sẽ ném AttributeError thay vì im lặng như MagicMock.
"""
import math
import types
import zlib


class Rect:
    def __init__(self, x=0, y=0, w=0, h=0):
        if hasattr(x, "__len__"):
            x, y, w, h = x
        for v in (x, y, w, h):
            assert math.isfinite(v), f"Rect có giá trị không hợp lệ: {(x, y, w, h)}"
        self.x, self.y, self.width, self.height = int(x), int(y), int(w), int(h)

    w = property(lambda s: s.width)
    h = property(lambda s: s.height)
    left = property(lambda s: s.x)
    top = property(lambda s: s.y)
    right = property(lambda s: s.x + s.width)
    bottom = property(lambda s: s.y + s.height)
    centerx = property(lambda s: s.x + s.width // 2)
    centery = property(lambda s: s.y + s.height // 2)
    center = property(lambda s: (s.centerx, s.centery))
    topleft = property(lambda s: (s.x, s.y))
    size = property(lambda s: (s.width, s.height))

    def collidepoint(self, *pos):
        x, y = pos[0] if len(pos) == 1 else pos
        return self.x <= x < self.right and self.y <= y < self.bottom

    def inflate(self, dx, dy):
        return Rect(self.x - dx // 2, self.y - dy // 2, self.width + dx, self.height + dy)

    def copy(self):
        return Rect(self.x, self.y, self.width, self.height)

    def move(self, dx, dy):
        return Rect(self.x + dx, self.y + dy, self.width, self.height)


class Surface:
    def __init__(self, size=(1, 1), flags=0):
        w, h = size
        assert w >= 0 and h >= 0 and math.isfinite(w) and math.isfinite(h), f"Surface kích thước sai: {size}"
        self.size = (int(w), int(h))
        self.alpha = None

    def get_size(self):
        return self.size

    def get_width(self):
        return self.size[0]

    def get_height(self):
        return self.size[1]

    def get_rect(self, **kw):
        return Rect(0, 0, *self.size)

    def blit(self, source, dest=(0, 0), area=None, special_flags=0):
        assert isinstance(source, Surface), f"blit nguồn không phải Surface: {type(source)}"
        if not isinstance(dest, Rect):
            assert len(dest) == 2 and all(math.isfinite(v) for v in dest), f"blit đích sai: {dest}"
        return Rect(0, 0, *source.size)

    def fill(self, color, rect=None, special_flags=0):
        assert len(color) in (3, 4) and all(0 <= c <= 255 for c in color), f"fill màu sai: {color}"
        return Rect(0, 0, *self.size)

    def set_at(self, pos, color):
        assert len(color) in (3, 4) and all(0 <= c <= 255 for c in color), f"set_at màu sai: {color}"

    def get_at(self, pos):
        return (0, 0, 0, 255)

    def set_alpha(self, a, flags=0):
        assert a is None or 0 <= a <= 255, f"alpha sai: {a}"
        self.alpha = a

    def get_alpha(self):
        return self.alpha

    def copy(self):
        return Surface(self.size)

    def convert(self, *a):
        return self

    convert_alpha = convert

    def set_colorkey(self, *a):
        pass

    def subsurface(self, *a):
        return Surface((1, 1))


def _check_color(c):
    assert len(c) in (3, 4) and all(isinstance(v, (int, float)) and 0 <= v <= 255 for v in c), f"màu sai: {c}"


def _check_pts(pts):
    pts = list(pts)
    assert len(pts) >= 2, "cần >= 2 điểm"
    for p in pts:
        assert len(p) == 2 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in p), f"điểm sai: {p}"


def _circle(surf, color, center, radius, width=0, **kw):
    _check_color(color)
    assert all(math.isfinite(v) for v in center) and math.isfinite(radius), f"circle sai: {center} {radius}"
    return Rect(0, 0, 1, 1)


def _rect(surf, color, rect, width=0, **kw):
    _check_color(color)
    Rect(rect) if not isinstance(rect, Rect) else None
    return Rect(0, 0, 1, 1)


def _line(surf, color, a, b, width=1):
    _check_color(color)
    _check_pts([a, b])
    assert width >= 1, f"line width sai: {width}"
    return Rect(0, 0, 1, 1)


def _lines(surf, color, closed, pts, width=1):
    _check_color(color)
    _check_pts(pts)
    assert width >= 1
    return Rect(0, 0, 1, 1)


def _polygon(surf, color, pts, width=0):
    _check_color(color)
    _check_pts(pts)
    assert len(list(pts)) >= 3, "polygon cần >= 3 điểm"
    return Rect(0, 0, 1, 1)


def _ellipse(surf, color, rect, width=0):
    _check_color(color)
    r = rect if isinstance(rect, Rect) else Rect(rect)
    return r


draw = types.SimpleNamespace(circle=_circle, rect=_rect, line=_line, lines=_lines, polygon=_polygon, ellipse=_ellipse)


def _smoothscale(surf, size, *a):
    return Surface(size)


transform = types.SimpleNamespace(
    smoothscale=_smoothscale, scale=_smoothscale,
    rotate=lambda surf, angle: Surface((surf.get_width() + 4, surf.get_height() + 4)))


class Font:
    def __init__(self, size):
        self.px = size

    def render(self, text, aa, color, bg=None):
        assert isinstance(text, str), f"render cần str: {type(text)}"
        _check_color(color)
        return Surface((max(1, len(text) * self.px // 2), self.px))

    def size(self, text):
        return (max(1, len(text) * self.px // 2), self.px)


font = types.SimpleNamespace(SysFont=lambda name, size, bold=False: Font(size), init=lambda: None)


class _Channel:
    def __init__(self, *a):
        pass

    def __getattr__(self, name):
        return lambda *a, **k: None


mixer = types.SimpleNamespace(
    get_init=lambda: None, pre_init=lambda *a: None, init=lambda *a: None, set_reserved=lambda n: None, Channel=_Channel,
    Sound=lambda **k: None,
    music=types.SimpleNamespace(load=lambda p: None, play=lambda *a, **k: None, stop=lambda: None,
                                set_volume=lambda v: None, pause=lambda: None, unpause=lambda: None))


class _Clock:
    frames_left = 10 ** 9                      # test đặt giá trị này để dừng vòng lặp sau N khung hình
    now_ms = 0

    def tick(self, fps=0):
        if _Clock.frames_left <= 0:
            raise StopLoop()
        _Clock.frames_left -= 1
        _Clock.now_ms += 16
        return 16


class StopLoop(Exception):
    """Ném ra khi hết số khung hình test muốn chạy."""


time = types.SimpleNamespace(get_ticks=lambda: _Clock.now_ms, Clock=_Clock)


class _Keys:
    pressed = set()

    def __getitem__(self, key):
        return key in _Keys.pressed


key = types.SimpleNamespace(get_pressed=lambda: _Keys())
mouse = types.SimpleNamespace(get_pos=lambda: (0, 0))

_NAMED = {"K_UP": "up", "K_DOWN": "down", "K_LEFT": "left", "K_RIGHT": "right", "K_LSHIFT": "left shift", "K_RSHIFT": "right shift",
          "K_RETURN": "return", "K_SPACE": "space", "K_ESCAPE": "escape", "K_F11": "f11", "K_BACKSPACE": "backspace",
          "K_DELETE": "delete", "K_KP_ENTER": "enter"}
for _ch in "abcdefghijklmnopqrstuvwxyz0123456789":
    _NAMED["K_" + _ch] = _ch
for _d in "0123456789":
    _NAMED["K_KP" + _d] = "[" + _d + "]"
_REV = {zlib.crc32(k.encode()) % 100000: v for k, v in _NAMED.items()}
assert len(_REV) == len(_NAMED), "va chạm mã phím trong fake_pygame"
key.name = lambda code: _REV.get(code, "")
class error(Exception):
    """pygame.error"""


def _set_mode(size, *a, **k):
    return Surface((1920, 1080) if tuple(size) == (0, 0) else size)       # (0, 0) = kích thước màn hình desktop


display = types.SimpleNamespace(set_mode=_set_mode, set_caption=lambda *a: None, flip=lambda: None,
                                toggle_fullscreen=lambda: 1)
event_queue = []


class Event:
    def __init__(self, type, **kw):
        self.type = type
        self.__dict__.update(kw)


def _event_get():
    out = list(event_queue)
    event_queue.clear()
    return out


event = types.SimpleNamespace(get=_event_get, pump=lambda: None, Event=Event)

QUIT, KEYDOWN, KEYUP, MOUSEMOTION, MOUSEBUTTONDOWN, MOUSEBUTTONUP = 256, 768, 769, 1024, 1025, 1026
SRCALPHA = 65536
FULLSCREEN, SCALED = 0x80000000, 0x200
BLEND_RGBA_ADD, BLEND_RGBA_SUB, BLEND_RGBA_MULT, BLEND_RGBA_MIN, BLEND_RGBA_MAX = 6, 7, 8, 9, 10


class _Module(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("K_"):                       # K_a, K_RETURN... -> số ổn định
            return zlib.crc32(name.encode()) % 100000
        raise AttributeError(f"pygame giả không có '{name}' (nếu pygame thật có thì hãy thêm vào fake_pygame.py)")


def install():
    """Đưa bản giả vào sys.modules["pygame"]."""
    import sys
    mod = _Module("pygame")
    for name, value in globals().items():
        if not name.startswith("_") and name not in ("install", "math", "types", "zlib"):
            setattr(mod, name, value)
    mod.init = lambda: None
    mod.error = error
    mod.quit = lambda: None
    mod.version = types.SimpleNamespace(ver="fake")
    sys.modules["pygame"] = mod
    return mod
