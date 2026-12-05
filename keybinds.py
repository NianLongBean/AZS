"""
keybinds.py - Phím tắt TUỲ CHỈNH (không vẽ gì). Mỗi hành động có 2 ô phím (phím chính + phím phụ).

Mặc định:  WASD hoặc mũi tên đi · SHIFT chạy · 1-7 vật phẩm (kể cả bàn phím số) · Q đèn xuyên thấu · E thương nhân ·
           V làn hương máu · M tiếng · R chơi lại · G map khác · B đổi thuật toán · N hiện đường đi · ESC tạm dừng.
Phím cố định (không đổi được): ENTER / SPACE (xác nhận, sang màn), F11 (toàn màn hình), và trong menu: WASD / mũi tên để chọn.
Cài đặt lưu trong zombie_maze_save.json (savedata.py). File này chỉ cần thư viện pygame để lấy mã phím.
"""
import pygame

SLOTS = 2
# Phím dành riêng cho giao diện: không gán được cho hành động nào (ESC chỉ để huỷ khi đang gán phím).
RESERVED = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_F11, pygame.K_ESCAPE)

# (id, nhãn hiển thị, (phím chính, phím phụ))
ACTIONS = (
    ("up", "Đi lên", (pygame.K_w, pygame.K_UP)),
    ("down", "Đi xuống", (pygame.K_s, pygame.K_DOWN)),
    ("left", "Đi sang trái", (pygame.K_a, pygame.K_LEFT)),
    ("right", "Đi sang phải", (pygame.K_d, pygame.K_RIGHT)),
    ("sprint", "Chạy nước rút", (pygame.K_LSHIFT, pygame.K_RSHIFT)),
    ("shield", "Khiên", (pygame.K_1, pygame.K_KP1)),
    ("speed", "Thuốc tăng tốc", (pygame.K_2, pygame.K_KP2)),
    ("trap", "Đặt bẫy", (pygame.K_3, pygame.K_KP3)),
    ("cloak", "Áo choàng tàng hình", (pygame.K_4, pygame.K_KP4)),
    ("drill", "Khoan tường", (pygame.K_5, pygame.K_KP5)),
    ("holy", "Nước thánh", (pygame.K_6, pygame.K_KP6)),
    ("boots", "Giày lặng", (pygame.K_7, pygame.K_KP7)),
    ("flashlight", "Đèn xuyên thấu", (pygame.K_q, None)),
    ("interact", "Thương nhân (mua đồ)", (pygame.K_e, None)),
    ("scent", "Làn hương máu", (pygame.K_v, None)),
    ("mute", "Bật/tắt tiếng", (pygame.K_m, None)),
    ("restart", "Chơi lại màn", (pygame.K_r, None)),
    ("newmap", "Đổi sang map khác", (pygame.K_g, None)),
    ("ai", "Đổi thuật toán AI", (pygame.K_b, None)),
    ("debug", "Hiện đường đi AI", (pygame.K_n, None)),
    ("pause", "Tạm dừng", (pygame.K_ESCAPE, None)),
)
ACTION_IDS = tuple(a[0] for a in ACTIONS)
ACTION_LABELS = {a[0]: a[1] for a in ACTIONS}
DEFAULTS = {a[0]: list(a[2]) for a in ACTIONS}
USE_ITEM = {"shield": "use_shield", "speed": "use_speed", "trap": "place_trap", "cloak": "use_cloak", "drill": "use_drill",
            "holy": "use_holy", "boots": "use_boots", "flashlight": "use_flashlight"}      # hành động -> hàm của LevelState

_PRETTY = {"up": "↑", "down": "↓", "left": "←", "right": "→", "left shift": "Shift trái", "right shift": "Shift phải",
           "left ctrl": "Ctrl trái", "right ctrl": "Ctrl phải", "left alt": "Alt trái", "right alt": "Alt phải",
           "space": "Space", "return": "Enter", "escape": "Esc", "tab": "Tab", "backspace": "Backspace",
           "caps lock": "Caps Lock", "delete": "Delete", "insert": "Insert", "home": "Home", "end": "End",
           "page up": "PgUp", "page down": "PgDn"}


def key_label(code):
    """Tên hiển thị của một phím ("W", "↑", "Shift trái", "Numpad 1"...)."""
    if code is None:
        return "—"
    try:
        name = pygame.key.name(code)
    except Exception:
        name = ""
    if not name:
        return f"#{code}"
    if name in _PRETTY:
        return _PRETTY[name]
    if name.startswith("[") and name.endswith("]"):
        return "Numpad " + name[1:-1]
    return name.upper() if len(name) <= 2 else name.capitalize()


class KeyBindings:
    def __init__(self, data=None):
        self.slots = {k: list(v) for k, v in DEFAULTS.items()}
        if data:
            self.load(data)

    # ---- lưu / đọc
    def to_dict(self):
        return {k: list(v) for k, v in self.slots.items()}

    def load(self, data):
        """Đọc từ dict {hành động: [mã, mã]}. Dữ liệu sai (trùng phím, thiếu phím, kiểu lạ) thì giữ nguyên mặc định."""
        try:
            new = {k: list(v) for k, v in DEFAULTS.items()}
            for aid, codes in data.items():
                if aid not in new:
                    continue
                if not (isinstance(codes, list) and len(codes) == SLOTS and all(c is None or (isinstance(c, int) and not isinstance(c, bool)) for c in codes)):
                    return
                new[aid] = list(codes)
            used = [c for v in new.values() for c in v if c is not None]
            if len(used) != len(set(used)) or any(c in RESERVED and not (a == "pause" and c == pygame.K_ESCAPE)
                                                  for a, v in new.items() for c in v if c is not None):
                return
            if any(all(c is None for c in v) for v in new.values()):
                return
            self.slots = new
        except AttributeError:
            return

    def reset(self):
        self.slots = {k: list(v) for k, v in DEFAULTS.items()}

    # ---- tra cứu
    def codes(self, action):
        return tuple(c for c in self.slots[action] if c is not None)

    def action_for(self, code):
        """Hành động đang dùng phím `code` (hoặc None)."""
        for aid, codes in self.slots.items():
            if code in codes:
                return aid
        return None

    def held(self, action, pressed):
        """pressed = pygame.key.get_pressed(). True nếu một trong các phím của hành động đang được giữ."""
        for c in self.slots[action]:
            if c is None:
                continue
            try:
                if pressed[c]:
                    return True
            except (IndexError, KeyError):
                continue
        return False

    def label(self, action):
        """Tên phím chính của hành động (phím phụ nếu phím chính bị gỡ)."""
        codes = self.codes(action)
        return key_label(codes[0]) if codes else "—"

    def labels(self, action):
        return " / ".join(key_label(c) for c in self.codes(action))

    def move_label(self):
        """Ví dụ "WASD / ↑←↓→": phím chính rồi phím phụ của 4 hướng (lên, trái, xuống, phải)."""
        out = []
        for slot in range(SLOTS):
            keys = [self.slots[a][slot] for a in ("up", "left", "down", "right")]
            if all(k is not None for k in keys):
                out.append("".join(key_label(k) for k in keys))
        return " / ".join(out) if out else "/".join(self.label(a) for a in ("up", "left", "down", "right"))

    # ---- chỉnh sửa
    def rebind(self, action, slot, code):
        """Gán `code` vào ô `slot` của `action`. Trả về (thành_công, thông_báo). Phím đang dùng ở nơi khác thì đổi chỗ."""
        if code in RESERVED:
            return False, f"Phím {key_label(code)} dành riêng cho giao diện, hãy chọn phím khác."
        cur = self.slots[action][slot]
        if cur == code:
            return True, "Giữ nguyên."
        owner = self.action_for(code)
        if owner is None:
            self.slots[action][slot] = code
            return True, f"Đã gán {key_label(code)} cho '{ACTION_LABELS[action]}'."
        oslot = self.slots[owner].index(code)
        if owner != action and cur is None and len(self.codes(owner)) < 2:
            return False, f"{key_label(code)} là phím duy nhất của '{ACTION_LABELS[owner]}', không thể lấy đi."
        self.slots[owner][oslot] = cur
        self.slots[action][slot] = code
        if owner == action:
            return True, f"Đã gán {key_label(code)}."
        if cur is None:
            return True, f"Đã gán {key_label(code)} (gỡ khỏi '{ACTION_LABELS[owner]}')."
        return True, f"Đã đổi chỗ phím với '{ACTION_LABELS[owner]}' ({key_label(cur)})."

    def clear(self, action, slot):
        """Gỡ phím ở một ô (mỗi hành động phải còn ít nhất 1 phím)."""
        if self.slots[action][slot] is None:
            return False, "Ô này đang trống."
        if len(self.codes(action)) < 2:
            return False, "Mỗi hành động phải còn ít nhất một phím."
        self.slots[action][slot] = None
        return True, "Đã gỡ phím."
