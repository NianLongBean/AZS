"""
sprites.py - Toàn bộ đồ họa được vẽ bằng code (không cần file ảnh, không lo bản quyền asset).

Mọi hàm vẽ nhận tham số `tile` (kích thước 1 ô, pixel). Nhân vật được thiết kế trên ô 48px
rồi co giãn theo u = tile / 48, nên map lớn hay nhỏ đều vẽ đúng tỉ lệ.
"""
import bisect
import math
import random
import unicodedata

import pygame

OUTLINE = (24, 20, 30)
ACCENTS = True                 # zombie_maze.py gán lại theo VIETNAMESE_ACCENTS


def T(s):
    """Bỏ dấu tiếng Việt nếu ACCENTS = False (dùng khi font không hiển thị được chữ có dấu)."""
    if ACCENTS:
        return s
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

ITEM_COLORS = {"shield": (110, 170, 255), "speed": (90, 230, 150), "trap": (235, 100, 90),
               "key": (255, 215, 90), "chest": (255, 200, 70), "cloak": (150, 170, 255), "drill": (210, 214, 226),
               "holy": (200, 236, 255), "horcrux": (190, 110, 255), "boots": (190, 140, 255),
               "flashlight": (255, 236, 150), "plasma": (110, 230, 255)}


# ---------------------------------------------------------------- HÀM VẼ CƠ BẢN
def _i(v):
    return int(round(v))


def circle(surf, color, x, y, r):
    pygame.draw.circle(surf, color, (_i(x), _i(y)), max(1, _i(r)))


def ellipse(surf, color, x, y, w, h):
    pygame.draw.ellipse(surf, color, pygame.Rect(_i(x), _i(y), max(1, _i(w)), max(1, _i(h))))


def rrect(surf, color, x, y, w, h, radius=0):
    pygame.draw.rect(surf, color, pygame.Rect(_i(x), _i(y), max(1, _i(w)), max(1, _i(h))),
                     border_radius=_i(radius))


def line(surf, color, p1, p2, width=1):
    pygame.draw.line(surf, color, (_i(p1[0]), _i(p1[1])), (_i(p2[0]), _i(p2[1])), max(1, _i(width)))


def poly(surf, color, pts):
    pygame.draw.polygon(surf, color, [(_i(a), _i(b)) for a, b in pts])


def alpha_circle(surf, rgba, x, y, r, width=0):
    """Vẽ hình tròn có độ trong suốt (rgba)."""
    r = max(1, _i(r))
    tmp = pygame.Surface((2 * r + 4, 2 * r + 4), pygame.SRCALPHA)
    pygame.draw.circle(tmp, rgba, (r + 2, r + 2), r, width)
    surf.blit(tmp, (_i(x) - r - 2, _i(y) - r - 2))


def star(surf, color, cx, cy, r):
    """Ngôi sao 4 cánh."""
    pts = []
    for k in range(8):
        a = k * math.pi / 4
        rad = r if k % 2 == 0 else r * 0.35
        pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
    poly(surf, color, pts)


_GLOW_CACHE = {}


def glow_surface(radius, color):
    """Quầng sáng mờ dần ra ngoài, có cache để không tạo lại mỗi frame."""
    r = max(4, (_i(radius) // 4) * 4)
    key = (r, color)
    s = _GLOW_CACHE.get(key)
    if s is None:
        s = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        steps = 12
        for k in range(steps, 0, -1):
            alpha = int(255 * (1 - k / steps) ** 1.8)
            pygame.draw.circle(s, (color[0], color[1], color[2], alpha), (r, r), _i(r * k / steps))
        _GLOW_CACHE[key] = s
    return s


def blit_glow(surf, cx, cy, radius, color, alpha):
    g = glow_surface(radius, color)
    g.set_alpha(max(0, min(255, _i(alpha))))
    surf.blit(g, (_i(cx) - g.get_width() // 2, _i(cy) - g.get_height() // 2))


def shadow(surf, cx, cy, u, w=30):
    sw, sh = _i(w * u), _i(11 * u)
    sh_surf = pygame.Surface((sw, sh), pygame.SRCALPHA)
    pygame.draw.ellipse(sh_surf, (0, 0, 0, 90), sh_surf.get_rect())
    surf.blit(sh_surf, (_i(cx - sw / 2), _i(cy + 11 * u)))


# ---------------------------------------------------------------- LỐI THOÁT / VẬT PHẨM
def draw_exit(surf, pos, tile, t, unlocked=True):
    """Cửa thoát. Chưa đủ chìa khoá: cửa gỗ đóng, có ổ khoá và quầng sáng đỏ mờ."""
    u = tile / 48.0
    cx, cy = (pos[0] + 0.5) * tile, (pos[1] + 0.5) * tile
    pulse = 0.5 + 0.5 * math.sin(t * 3)
    if unlocked:
        blit_glow(surf, cx, cy, 44 * u, (255, 215, 90), 70 + 40 * pulse)
        rrect(surf, OUTLINE, cx - 15 * u, cy - 21 * u, 30 * u, 40 * u, 13 * u)
        rrect(surf, (150, 138, 124), cx - 14 * u, cy - 20 * u, 28 * u, 38 * u, 12 * u)       # khung đá
        rrect(surf, (255, 240, 170), cx - 10 * u, cy - 16 * u, 20 * u, 33 * u, 9 * u)         # ánh sáng
        ellipse(surf, (255, 252, 225), cx - 6 * u, cy - 12 * u, 12 * u, 22 * u)
        for k in range(3):                                                                    # hạt sáng bay lên
            ph = (t * 0.7 + k * 0.33) % 1.0
            circle(surf, (255, 255, 235), cx + math.sin(ph * 6 + k) * 4 * u, cy + 12 * u - ph * 24 * u, 1.3 * u)
    else:
        blit_glow(surf, cx, cy, 40 * u, (255, 70, 60), 40 + 30 * pulse)
        rrect(surf, OUTLINE, cx - 15 * u, cy - 21 * u, 30 * u, 40 * u, 13 * u)
        rrect(surf, (120, 108, 98), cx - 14 * u, cy - 20 * u, 28 * u, 38 * u, 12 * u)         # khung đá
        rrect(surf, (104, 70, 44), cx - 10 * u, cy - 16 * u, 20 * u, 33 * u, 9 * u)           # cánh cửa gỗ
        for k in (-1, 0, 1):
            line(surf, (74, 48, 28), (cx + k * 6 * u, cy - 14 * u), (cx + k * 6 * u, cy + 15 * u), 1.2 * u)
        line(surf, (60, 60, 70), (cx - 10 * u, cy - 8 * u), (cx + 10 * u, cy - 8 * u), 2.4 * u)   # đai sắt
        line(surf, (60, 60, 70), (cx - 10 * u, cy + 9 * u), (cx + 10 * u, cy + 9 * u), 2.4 * u)
        pygame.draw.circle(surf, OUTLINE, (_i(cx), _i(cy - 3 * u)), max(2, _i(5.6 * u)), max(1, _i(3.4 * u)))
        pygame.draw.circle(surf, (236, 196, 80), (_i(cx), _i(cy - 3 * u)), max(2, _i(4.6 * u)), max(1, _i(1.8 * u)))
        rrect(surf, OUTLINE, cx - 6.4 * u, cy - 3 * u, 12.8 * u, 11 * u, 2 * u)
        rrect(surf, (236, 196, 80), cx - 5.4 * u, cy - 2 * u, 10.8 * u, 9 * u, 2 * u)
        circle(surf, OUTLINE, cx, cy + 1.6 * u, 1.5 * u)
        line(surf, OUTLINE, (cx, cy + 2 * u), (cx, cy + 5 * u), 1.4 * u)


def _icon_shield(surf, cx, cy, u):
    base = [(-11, -11), (11, -11), (11, 1), (6, 9), (0, 14), (-6, 9), (-11, 1)]
    poly(surf, OUTLINE, [(cx + a * 1.14 * u, cy + b * 1.12 * u) for a, b in base])
    poly(surf, (60, 112, 220), [(cx + a * u, cy + b * u) for a, b in base])
    poly(surf, (112, 172, 255), [(cx + a * 0.76 * u, cy + (b - 1) * 0.76 * u) for a, b in base])
    line(surf, (255, 255, 255), (cx, cy - 7 * u), (cx, cy + 8 * u), 3 * u)                 # chữ thập
    line(surf, (255, 255, 255), (cx - 6 * u, cy - 1 * u), (cx + 6 * u, cy - 1 * u), 3 * u)
    line(surf, (200, 230, 255), (cx - 8 * u, cy - 9 * u), (cx - 8 * u, cy - 2 * u), 1.4 * u)


def _icon_potion(surf, cx, cy, u):
    circle(surf, OUTLINE, cx, cy + 4 * u, 11.3 * u)
    rrect(surf, OUTLINE, cx - 4.8 * u, cy - 13 * u, 9.6 * u, 12 * u, 2 * u)
    circle(surf, (50, 196, 120), cx, cy + 4 * u, 9.6 * u)
    ellipse(surf, (120, 240, 170), cx - 6 * u, cy - 1 * u, 7 * u, 5 * u)
    rrect(surf, (205, 232, 232), cx - 3.6 * u, cy - 12 * u, 7.2 * u, 10 * u, 1.5 * u)
    rrect(surf, (140, 92, 52), cx - 4.4 * u, cy - 15.5 * u, 8.8 * u, 4.4 * u, 1.5 * u)
    poly(surf, (255, 255, 255), [(cx + 2 * u, cy - 3 * u), (cx - 3.5 * u, cy + 5 * u), (cx - 0.3 * u, cy + 5 * u),
                                 (cx - 2.2 * u, cy + 12 * u), (cx + 4 * u, cy + 3 * u), (cx + 0.6 * u, cy + 3 * u)])
    circle(surf, (190, 255, 215), cx + 5 * u, cy + 8 * u, 1.3 * u)


def _icon_trap(surf, cx, cy, u):
    ellipse(surf, OUTLINE, cx - 14 * u, cy - 4 * u, 28 * u, 16 * u)
    ellipse(surf, (96, 100, 112), cx - 13 * u, cy - 3 * u, 26 * u, 14 * u)
    ellipse(surf, (58, 60, 70), cx - 9 * u, cy - 0.5 * u, 18 * u, 9 * u)
    for k in range(7):                                                                   # răng kẹp
        tx = cx - 10.5 * u + k * 3.5 * u
        poly(surf, (225, 228, 235), [(tx - 1.8 * u, cy - 0.5 * u), (tx + 1.8 * u, cy - 0.5 * u), (tx, cy - 6 * u)])
        poly(surf, (190, 194, 204), [(tx - 1.8 * u, cy + 9 * u), (tx + 1.8 * u, cy + 9 * u), (tx, cy + 3.5 * u)])
    circle(surf, (200, 52, 52), cx, cy + 4.5 * u, 2.6 * u)
    circle(surf, (255, 150, 150), cx - 0.8 * u, cy + 3.7 * u, 0.9 * u)


def _icon_key(surf, cx, cy, u):
    gold, dark = (240, 200, 70), (150, 108, 24)
    line(surf, OUTLINE, (cx - 4 * u, cy), (cx + 12 * u, cy), 6 * u)
    circle(surf, OUTLINE, cx - 9 * u, cy, 8.2 * u)
    line(surf, gold, (cx - 4 * u, cy), (cx + 11 * u, cy), 3.4 * u)
    for tx in (cx + 6 * u, cx + 10.5 * u):
        rrect(surf, OUTLINE, tx - 2.2 * u, cy - 1 * u, 4.4 * u, 8 * u, 1 * u)
        rrect(surf, gold, tx - 1.4 * u, cy - 1 * u, 2.8 * u, 6.6 * u, 1 * u)
    circle(surf, gold, cx - 9 * u, cy, 6.8 * u)
    circle(surf, dark, cx - 9 * u, cy, 3 * u)
    circle(surf, (255, 240, 170), cx - 11 * u, cy - 2.4 * u, 1.6 * u)


def _icon_chest(surf, cx, cy, u):
    rrect(surf, OUTLINE, cx - 14 * u, cy - 12 * u, 28 * u, 25 * u, 5 * u)
    rrect(surf, (150, 98, 52), cx - 13 * u, cy - 1 * u, 26 * u, 13 * u, 3 * u)               # thân rương
    rrect(surf, (176, 120, 66), cx - 13 * u, cy - 11 * u, 26 * u, 12 * u, 6 * u)             # nắp rương
    for bx in (cx - 8 * u, cx + 8 * u):
        rrect(surf, (240, 200, 70), bx - 1.6 * u, cy - 11 * u, 3.2 * u, 22 * u, 1 * u)       # đai vàng
    line(surf, (240, 200, 70), (cx - 13 * u, cy), (cx + 13 * u, cy), 2 * u)
    rrect(surf, OUTLINE, cx - 3.6 * u, cy - 3.6 * u, 7.2 * u, 8 * u, 1.5 * u)
    rrect(surf, (255, 226, 110), cx - 2.8 * u, cy - 2.8 * u, 5.6 * u, 6.4 * u, 1.2 * u)
    circle(surf, OUTLINE, cx, cy, 1.1 * u)
    line(surf, (255, 240, 190), (cx - 11 * u, cy - 8 * u), (cx - 6 * u, cy - 9 * u), 1.4 * u)


def _icon_cloak(surf, cx, cy, u):
    """Áo choàng tàng hình: mũ trùm, bên trong là khoảng tối với đôi mắt sáng."""
    body = [(-5, -6), (5, -6), (12, 12), (6, 10), (0, 13.5), (-6, 10), (-12, 12)]
    poly(surf, OUTLINE, [(cx + a * 1.14 * u, cy + b * 1.1 * u) for a, b in body])
    poly(surf, (84, 98, 206), [(cx + a * u, cy + b * u) for a, b in body])
    poly(surf, (128, 146, 255), [(cx + a * u, cy + b * u) for a, b in [(-3, -5), (2, -5), (6, 9), (0, 11), (-6, 9)]])
    circle(surf, OUTLINE, cx, cy - 9 * u, 8.2 * u)
    circle(surf, (76, 88, 190), cx, cy - 9 * u, 7 * u)
    ellipse(surf, (16, 12, 36), cx - 4.2 * u, cy - 12.4 * u, 8.4 * u, 7.4 * u)
    for ex in (cx - 1.8 * u, cx + 1.8 * u):
        circle(surf, (190, 226, 255), ex, cy - 9 * u, 1 * u)
    star(surf, (255, 255, 255), cx + 11 * u, cy - 9 * u, 3.4 * u)
    star(surf, (210, 226, 255), cx - 12 * u, cy + 1 * u, 2.4 * u)


def _icon_drill(surf, cx, cy, u):
    """Khoan tường siêu hạng: tay cầm đỏ, thân thép, mũi khoan xoắn và tia lửa."""
    cx -= 3 * u
    rrect(surf, OUTLINE, cx - 15 * u, cy - 6 * u, 13 * u, 12 * u, 3 * u)
    rrect(surf, (214, 70, 60), cx - 14 * u, cy - 5 * u, 11 * u, 10 * u, 2.4 * u)
    rrect(surf, (255, 130, 110), cx - 13 * u, cy - 4 * u, 3 * u, 6 * u, 1 * u)
    rrect(surf, OUTLINE, cx - 4 * u, cy - 7.4 * u, 16 * u, 14.8 * u, 3 * u)
    rrect(surf, (146, 152, 168), cx - 3 * u, cy - 6.4 * u, 14 * u, 12.8 * u, 2.4 * u)
    rrect(surf, (202, 208, 222), cx - 2 * u, cy - 5.4 * u, 12 * u, 3.4 * u, 1.4 * u)
    rrect(surf, (96, 100, 114), cx + 11 * u, cy - 3.6 * u, 4.4 * u, 7.2 * u, 1 * u)
    poly(surf, OUTLINE, [(cx + 15 * u, cy - 4.6 * u), (cx + 27 * u, cy), (cx + 15 * u, cy + 4.6 * u)])
    poly(surf, (226, 230, 238), [(cx + 15.4 * u, cy - 3.4 * u), (cx + 25 * u, cy), (cx + 15.4 * u, cy + 3.4 * u)])
    for k in range(3):
        line(surf, (120, 126, 142), (cx + (17 + k * 3) * u, cy - 3 * u + k * 0.6 * u),
             (cx + (19 + k * 3) * u, cy + 3 * u - k * 0.6 * u), 1.2 * u)
    star(surf, (255, 226, 90), cx + 27 * u, cy - 5 * u, 3.6 * u)
    circle(surf, (255, 190, 60), cx + 25 * u, cy + 5 * u, 1.3 * u)


def _icon_holy(surf, cx, cy, u):
    """Nước thánh: bình trong xanh nhạt, thánh giá vàng và vầng hào quang."""
    blit_glow(surf, cx, cy, 22 * u, (200, 236, 255), 130)
    circle(surf, OUTLINE, cx, cy + 4 * u, 11.3 * u)
    rrect(surf, OUTLINE, cx - 4.8 * u, cy - 13 * u, 9.6 * u, 12 * u, 2 * u)
    circle(surf, (150, 206, 255), cx, cy + 4 * u, 9.6 * u)
    ellipse(surf, (220, 244, 255), cx - 6.5 * u, cy - 1 * u, 7 * u, 5 * u)
    rrect(surf, (214, 238, 255), cx - 3.6 * u, cy - 12 * u, 7.2 * u, 10 * u, 1.5 * u)
    rrect(surf, (240, 200, 80), cx - 4.4 * u, cy - 15.5 * u, 8.8 * u, 4.4 * u, 1.5 * u)
    rrect(surf, (255, 240, 170), cx - 1.2 * u, cy - 1 * u, 2.4 * u, 11 * u, 0.6 * u)
    rrect(surf, (255, 240, 170), cx - 4.4 * u, cy + 2.4 * u, 8.8 * u, 2.4 * u, 0.6 * u)
    pygame.draw.ellipse(surf, (255, 236, 150), pygame.Rect(_i(cx - 6.5 * u), _i(cy - 21 * u), max(1, _i(13 * u)), max(1, _i(4.4 * u))),
                        max(1, _i(1.6 * u)))


def _icon_horcrux(surf, cx, cy, u):
    """Trường sinh linh giá: mặt dây chuyền vàng khảm ngọc tím, ngọn lửa linh hồn bập bùng."""
    blit_glow(surf, cx, cy + 3 * u, 24 * u, (190, 110, 255), 130)
    line(surf, OUTLINE, (cx - 9 * u, cy - 14 * u), (cx, cy - 6 * u), 3.4 * u)
    line(surf, OUTLINE, (cx + 9 * u, cy - 14 * u), (cx, cy - 6 * u), 3.4 * u)
    line(surf, (240, 196, 80), (cx - 9 * u, cy - 14 * u), (cx, cy - 6 * u), 1.8 * u)
    line(surf, (240, 196, 80), (cx + 9 * u, cy - 14 * u), (cx, cy - 6 * u), 1.8 * u)
    circle(surf, OUTLINE, cx, cy + 4 * u, 11.6 * u)
    circle(surf, (230, 178, 64), cx, cy + 4 * u, 10.2 * u)
    circle(surf, (150, 100, 30), cx, cy + 4 * u, 7.6 * u)
    circle(surf, (136, 54, 224), cx, cy + 4 * u, 5.8 * u)
    circle(surf, (210, 160, 255), cx - 1.8 * u, cy + 2 * u, 1.9 * u)
    poly(surf, (200, 140, 255), [(cx + 8 * u, cy - 6 * u), (cx + 11 * u, cy - 12 * u), (cx + 6.4 * u, cy - 10 * u), (cx + 7 * u, cy - 16 * u),
                                 (cx + 4.4 * u, cy - 9 * u)])


def _icon_boots(surf, cx, cy, u):
    """Giày lặng: đôi giày tím êm ái, đế dày, lấp lánh."""
    shape = [(-7, -12), (5, -12), (5, 1), (13, 5), (13, 12), (-7, 12)]
    poly(surf, OUTLINE, [(cx + a * 1.12 * u, cy + b * 1.08 * u) for a, b in shape])
    poly(surf, (150, 100, 220), [(cx + a * u, cy + b * u) for a, b in shape])
    rrect(surf, (236, 226, 255), cx - 7 * u, cy - 12 * u, 12 * u, 4 * u, 1.5 * u)
    rrect(surf, (92, 56, 150), cx - 7 * u, cy + 8 * u, 20 * u, 4 * u, 1.5 * u)
    line(surf, (210, 180, 255), (cx - 4 * u, cy - 5 * u), (cx - 4 * u, cy + 5 * u), 1.6 * u)
    star(surf, (255, 255, 255), cx + 10 * u, cy - 8 * u, 3 * u)


def _icon_flashlight(surf, cx, cy, u):
    """Đèn xuyên thấu: đèn pin thép, mặt kính sáng và chùm tia hình quạt bắn ra phía trước."""
    cx -= 4 * u
    blit_glow(surf, cx + 14 * u, cy, 22 * u, (255, 236, 150), 120)
    poly(surf, (255, 244, 176), [(cx + 7 * u, cy - 7 * u), (cx + 22 * u, cy - 13 * u), (cx + 22 * u, cy + 13 * u), (cx + 7 * u, cy + 7 * u)])
    poly(surf, (255, 252, 226), [(cx + 7 * u, cy - 3.4 * u), (cx + 20 * u, cy - 6 * u), (cx + 20 * u, cy + 6 * u), (cx + 7 * u, cy + 3.4 * u)])
    rrect(surf, OUTLINE, cx - 16 * u, cy - 5.6 * u, 16 * u, 11.2 * u, 3 * u)                 # cán đèn
    rrect(surf, (92, 100, 122), cx - 15 * u, cy - 4.6 * u, 14 * u, 9.2 * u, 2.4 * u)
    rrect(surf, (146, 156, 180), cx - 14 * u, cy - 4 * u, 12 * u, 3 * u, 1.2 * u)
    for k in range(3):                                                                       # rãnh cầm
        line(surf, (60, 66, 84), (cx - 12 * u + k * 3.4 * u, cy - 0.4 * u), (cx - 12 * u + k * 3.4 * u, cy + 4 * u), 1.2 * u)
    poly(surf, OUTLINE, [(cx - 2 * u, cy - 6 * u), (cx + 8.4 * u, cy - 9.4 * u), (cx + 8.4 * u, cy + 9.4 * u), (cx - 2 * u, cy + 6 * u)])   # đầu đèn
    poly(surf, (116, 126, 150), [(cx - 1 * u, cy - 5 * u), (cx + 7.4 * u, cy - 8 * u), (cx + 7.4 * u, cy + 8 * u), (cx - 1 * u, cy + 5 * u)])
    ellipse(surf, (255, 250, 200), cx + 4.6 * u, cy - 7.4 * u, 4.6 * u, 14.8 * u)           # mặt kính phát sáng
    rrect(surf, (214, 70, 60), cx - 9 * u, cy - 7 * u, 4 * u, 2.4 * u, 1 * u)                # nút bật
    star(surf, (255, 255, 255), cx + 17 * u, cy - 8 * u, 3 * u)


def _icon_plasma(surf, cx, cy, u):
    """Pin Plasma: viên pin trụ, lõi xanh lơ phát sáng, tia điện quanh đầu cực."""
    blit_glow(surf, cx, cy, 24 * u, (110, 230, 255), 130)
    rrect(surf, OUTLINE, cx - 8.4 * u, cy - 11 * u, 16.8 * u, 24 * u, 4 * u)
    rrect(surf, (70, 80, 104), cx - 7.4 * u, cy - 10 * u, 14.8 * u, 22 * u, 3.4 * u)
    rrect(surf, (22, 40, 60), cx - 5.2 * u, cy - 7 * u, 10.4 * u, 16 * u, 2.4 * u)
    rrect(surf, (90, 226, 255), cx - 4.2 * u, cy - 6 * u, 8.4 * u, 14 * u, 2 * u)
    rrect(surf, (210, 248, 255), cx - 2.6 * u, cy - 5 * u, 2.6 * u, 8 * u, 1.2 * u)
    rrect(surf, OUTLINE, cx - 3.6 * u, cy - 14.4 * u, 7.2 * u, 4.4 * u, 1.4 * u)             # đầu cực
    rrect(surf, (190, 196, 214), cx - 2.8 * u, cy - 13.6 * u, 5.6 * u, 3.2 * u, 1 * u)
    poly(surf, (255, 255, 255), [(cx + 1.5 * u, cy - 5 * u), (cx - 2.6 * u, cy + 2 * u), (cx - 0.2 * u, cy + 2 * u),
                                 (cx - 1.8 * u, cy + 8 * u), (cx + 3 * u, cy + 0.5 * u), (cx + 0.6 * u, cy + 0.5 * u)])   # tia chớp
    star(surf, (190, 244, 255), cx + 11 * u, cy - 9 * u, 3.2 * u)
    star(surf, (150, 236, 255), cx - 12 * u, cy + 6 * u, 2.4 * u)


_ICONS = {"plasma": _icon_plasma, "flashlight": _icon_flashlight, "boots": _icon_boots, "shield": _icon_shield, "speed": _icon_potion, "trap": _icon_trap, "key": _icon_key, "chest": _icon_chest,
          "cloak": _icon_cloak, "drill": _icon_drill, "holy": _icon_holy, "horcrux": _icon_horcrux}


def draw_chest_open(surf, x, y, tile, k, glow=1.0):
    """Hiệu ứng rương bật nắp (k từ 0 đến 1): nắp nhấc lên, ánh vàng bắn ra."""
    u = tile / 48.0
    cx, cy = (x + 0.5) * tile, (y + 0.5) * tile
    if glow > 0.04:
        blit_glow(surf, cx, cy - 6 * u, 40 * u * (0.5 + 0.5 * k), (255, 228, 120), 190 * (1 - 0.35 * k) * glow)
    rrect(surf, OUTLINE, cx - 14 * u, cy - 3 * u, 28 * u, 17 * u, 4 * u)
    rrect(surf, (150, 98, 52), cx - 13 * u, cy - 2 * u, 26 * u, 14 * u, 3 * u)
    ellipse(surf, (60, 34, 20), cx - 11 * u, cy - 3 * u, 22 * u, 6 * u)
    for k2 in range(5 if glow > 0.04 else 0):                                            # tia sáng
        a = -math.pi / 2 + (k2 - 2) * 0.34
        line(surf, (255, 240, 170), (cx, cy - 4 * u), (cx + math.cos(a) * 22 * u * k, cy - 4 * u + math.sin(a) * 22 * u * k), 2 * u)
    lift = 12 * u * k
    poly(surf, OUTLINE, [(cx - 14 * u, cy - 3 * u), (cx + 14 * u, cy - 3 * u), (cx + 12 * u, cy - 3 * u - lift - 8 * u), (cx - 12 * u, cy - 3 * u - lift - 8 * u)])
    poly(surf, (176, 120, 66), [(cx - 13 * u, cy - 3.6 * u), (cx + 13 * u, cy - 3.6 * u), (cx + 11 * u, cy - 4 * u - lift - 6.6 * u), (cx - 11 * u, cy - 4 * u - lift - 6.6 * u)])
    for bx in (-8, 8):
        line(surf, (240, 200, 70), (cx + bx * u, cy - 3.6 * u), (cx + bx * 0.86 * u, cy - 4 * u - lift - 6.6 * u), 3 * u)
    if glow > 0.04:
        star(surf, (255, 255, 255), cx + 9 * u * k, cy - 14 * u * k, 4 * u * k)


def draw_coin(surf, cx, cy, r):
    """Đồng vàng (dùng trong thanh trang bị và cửa hàng)."""
    circle(surf, OUTLINE, cx, cy, r * 1.12)
    circle(surf, (240, 190, 50), cx, cy, r)
    circle(surf, (200, 140, 30), cx, cy, r * 0.74)
    circle(surf, (250, 214, 90), cx, cy, r * 0.62)
    line(surf, (200, 140, 30), (cx, cy - r * 0.34), (cx, cy + r * 0.34), max(1.0, r * 0.2))
    circle(surf, (255, 246, 190), cx - r * 0.4, cy - r * 0.4, r * 0.18)


def draw_item_icon(surf, kind, cx, cy, size):
    """Icon vật phẩm (dùng cho thanh túi đồ và vật phẩm trên map). size ~ chiều cao icon."""
    _ICONS[kind](surf, cx, cy, size / 38.0)


def draw_pickup(surf, kind, x, y, tile, t):
    """Vật phẩm nằm trên map: lơ lửng, có quầng sáng và bóng."""
    u = tile / 48.0
    cx, cy = (x + 0.5) * tile, (y + 0.5) * tile
    bob = math.sin(t * 3 + x * 7 + y * 13) * 2.2 * u
    blit_glow(surf, cx, cy, 24 * u, ITEM_COLORS[kind], 85 + 35 * math.sin(t * 4 + x))
    shadow(surf, cx, cy + 2 * u, u, 20)
    draw_item_icon(surf, kind, cx, cy - 1 * u + bob, 33 * u)
    ph = (t * 0.8 + x * 0.37 + y * 0.21) % 1.0                                            # lấp lánh
    star(surf, (255, 255, 255), cx + 10 * u, cy - 12 * u - ph * 4 * u, (1 - ph) * 3 * u)


def draw_trap(surf, x, y, tile, t):
    """Bẫy đã đặt trên sàn, đèn đỏ nhấp nháy."""
    u = tile / 48.0
    cx, cy = (x + 0.5) * tile, (y + 0.5) * tile
    _icon_trap(surf, cx, cy + 3 * u, u * 0.9)
    if math.sin(t * 6) > 0:
        blit_glow(surf, cx, cy + 6 * u, 14 * u, (255, 70, 70), 150)


def draw_search_overlay(surf, result, tile, tint):
    """Tô màu các ô thuật toán đã duyệt và vẽ đường đi zombie đang theo."""
    for (x, y) in result.visited:
        surf.blit(tint, (x * tile, y * tile))
    pts = [((x + 0.5) * tile, (y + 0.5) * tile) for (x, y) in result.path[1:]]
    for a, b in zip(pts, pts[1:]):
        line(surf, (225, 55, 55), a, b, max(2, tile // 16))
    for p in pts:
        circle(surf, (235, 70, 70), p[0], p[1], max(2, tile / 14))


# ---------------------------------------------------------------- NPC THƯƠNG NHÂN
def draw_npc(surf, pos, tile, t, near=False):
    """Lão thương nhân đội mũ trùm, râu bạc, đeo túi hàng và xách đèn lồng."""
    u = tile / 48.0
    cx, cy = (pos[0] + 0.5) * tile, (pos[1] + 0.5) * tile
    bob = math.sin(t * 2.0) * 1.0 * u
    shadow(surf, cx, cy, u, 34)

    sack = (cx + 15 * u, cy + 6 * u + bob)                                   # túi hàng
    circle(surf, OUTLINE, sack[0], sack[1], 9.6 * u)
    circle(surf, (150, 112, 66), sack[0], sack[1], 8.4 * u)
    circle(surf, (186, 146, 90), sack[0] - 2 * u, sack[1] - 2.4 * u, 3 * u)
    poly(surf, (110, 76, 40), [(sack[0] - 3 * u, sack[1] - 8 * u), (sack[0] + 3 * u, sack[1] - 8 * u), (sack[0], sack[1] - 13 * u)])

    robe = [(-12, 14), (12, 14), (9, -4), (-9, -4)]                          # áo choàng
    poly(surf, OUTLINE, [(cx + a * 1.12 * u, cy + b * 1.08 * u + bob) for a, b in robe])
    poly(surf, (102, 62, 150), [(cx + a * u, cy + b * u + bob) for a, b in robe])
    rrect(surf, (226, 184, 80), cx - 10 * u, cy + 4 * u + bob, 20 * u, 3 * u)          # thắt lưng vàng
    for sx in (-1, 1):
        rrect(surf, OUTLINE, cx + sx * 11 * u - 3.4 * u, cy - 3 * u + bob, 6.8 * u, 10 * u, 3 * u)
        rrect(surf, (82, 48, 128), cx + sx * 11 * u - 2.6 * u, cy - 2.4 * u + bob, 5.2 * u, 8.6 * u, 2.4 * u)

    hy = cy - 12 * u + bob                                                   # đầu
    circle(surf, OUTLINE, cx, hy, 10.4 * u)
    circle(surf, (232, 190, 150), cx, hy, 9 * u)
    ellipse(surf, (240, 238, 230), cx - 7.5 * u, hy + 1.5 * u, 15 * u, 12 * u)           # râu bạc
    ellipse(surf, (255, 255, 255), cx - 4 * u, hy + 3 * u, 8 * u, 5 * u)
    poly(surf, OUTLINE, [(cx - 11.5 * u, hy + 1 * u), (cx + 11.5 * u, hy + 1 * u), (cx + 7 * u, hy - 12 * u), (cx - 7 * u, hy - 12 * u)])
    poly(surf, (82, 48, 128), [(cx - 10.5 * u, hy), (cx + 10.5 * u, hy), (cx + 6.4 * u, hy - 11 * u), (cx - 6.4 * u, hy - 11 * u)])  # mũ trùm
    ellipse(surf, (232, 190, 150), cx - 6.5 * u, hy - 3 * u, 13 * u, 8 * u)
    for ex in (cx - 3.2 * u, cx + 3.2 * u):
        circle(surf, (40, 30, 40), ex, hy - 0.4 * u, 1.3 * u)
    line(surf, (160, 90, 80), (cx - 2 * u, hy + 3.2 * u), (cx + 2 * u, hy + 3.2 * u), 1.2 * u)

    lan = (cx - 17 * u, cy + 1 * u + math.sin(t * 2.6) * 1.6 * u)             # đèn lồng
    blit_glow(surf, lan[0], lan[1], 30 * u, (255, 190, 100), 110)
    line(surf, OUTLINE, (lan[0], lan[1] - 8 * u), (lan[0], lan[1] - 3 * u), 1.4 * u)
    rrect(surf, OUTLINE, lan[0] - 4.4 * u, lan[1] - 3 * u, 8.8 * u, 11 * u, 2 * u)
    rrect(surf, (255, 200, 100), lan[0] - 3.4 * u, lan[1] - 2 * u, 6.8 * u, 9 * u, 1.6 * u)

    if near:                                                                 # gợi ý tương tác
        bubble_y = cy - 34 * u + math.sin(t * 4) * 2 * u
        rrect(surf, OUTLINE, cx - 10 * u, bubble_y - 8 * u, 20 * u, 16 * u, 5 * u)
        rrect(surf, (255, 240, 190), cx - 9 * u, bubble_y - 7 * u, 18 * u, 14 * u, 4.4 * u)
        for oy, wd in ((-4.2, 6), (-0.2, 5), (3.8, 6)):                      # chữ E
            line(surf, (90, 56, 30), (cx - 3 * u, bubble_y + oy * u), (cx - 3 * u + wd * u, bubble_y + oy * u), 1.8 * u)
        line(surf, (90, 56, 30), (cx - 3 * u, bubble_y - 4.2 * u), (cx - 3 * u, bubble_y + 3.8 * u), 1.8 * u)


# ---------------------------------------------------------------- NGƯỜI CHƠI
P_SKIN, P_SKIN_SH = (246, 210, 172), (226, 180, 140)
P_HAIR, P_HAIR_HI = (92, 56, 30), (126, 84, 48)
P_SHIRT, P_SHIRT_DK, P_SHIRT_HI = (60, 120, 220), (42, 88, 172), (96, 156, 250)
P_PANTS, P_SHOE, P_BELT = (52, 60, 100), (40, 34, 34), (35, 45, 80)


PRIEST_ROBE, PRIEST_ROBE_DK, PRIEST_ROBE_HI = (34, 30, 46), (22, 18, 32), (74, 68, 92)


def draw_player(surf, p, t, tile):
    u = tile / 48.0
    cx, cy = (p.vx + 0.5) * tile, (p.vy + 0.5) * tile
    fx, fy = p.fx, p.fy
    sprinting = getattr(p, "sprinting", False)
    potion = getattr(p, "potion_t", 0) > 0
    priest = getattr(p, "priest_look", False)

    if p.moving:
        swing = math.sin(t * (24 if sprinting else 16))
        bob = -abs(swing) * (3.4 if sprinting else 2.5) * u
    else:
        swing = 0.0
        bob = math.sin(t * 3) * 0.8 * u
    lean = 2.6 * u if sprinting else 0.0                   # chạy nước rút thì chúi người về phía trước
    lx0, ly0 = fx * lean, fy * lean * 0.4

    if sprinting:                                          # vệt gió phía sau
        col = (150, 255, 200) if potion else (235, 240, 255)
        if potion:
            blit_glow(surf, cx, cy + 6 * u, 28 * u, (90, 230, 150), 90)
        for k in range(4):
            off = (k - 1.5) * 6 * u
            line(surf, col, (cx - fx * 15 * u + off * abs(fy), cy - fy * 15 * u + off * abs(fx)),
                 (cx - fx * (30 + 6 * (k % 2)) * u + off * abs(fy), cy - fy * (30 + 6 * (k % 2)) * u + off * abs(fx)), 1.6 * u)
    shadow(surf, cx, cy, u)
    if getattr(p, "silent_t", 0) > 0:                      # giày lặng: quầng tím êm dưới chân
        blit_glow(surf, cx, cy + 12 * u, 22 * u, (190, 140, 255), 90)

    shirt, shirt_dk, shirt_hi = (PRIEST_ROBE, PRIEST_ROBE_DK, PRIEST_ROBE_HI) if priest else (P_SHIRT, P_SHIRT_DK, P_SHIRT_HI)
    pants = PRIEST_ROBE_DK if priest else P_PANTS
    for side, sgn in ((-1, 1), (1, -1)):                    # chân + giày
        lift = max(0.0, swing * sgn) * (4 if sprinting else 3) * u
        lx = cx + side * 4.5 * u - 2.5 * u
        rrect(surf, OUTLINE, lx - 1 * u, cy + 7 * u - lift, 7 * u, 9 * u, 2 * u)
        rrect(surf, pants, lx, cy + 8 * u - lift, 5 * u, 6 * u, 2 * u)
        rrect(surf, P_SHOE, lx - 0.8 * u, cy + 12.5 * u - lift, 6.6 * u, 4 * u, 1.8 * u)

    bx, by = cx + lx0, cy + ly0
    rrect(surf, OUTLINE, bx - 10.2 * u, by - 6.2 * u + bob, 20.4 * u, 16.4 * u, 5 * u)      # thân áo
    rrect(surf, shirt, bx - 9 * u, by - 5 * u + bob, 18 * u, 14 * u, 4 * u)
    rrect(surf, shirt_hi, bx - 7 * u, by - 4 * u + bob, 4 * u, 8 * u, 2 * u)
    if not priest:
        rrect(surf, P_BELT, bx - 9 * u, by + 6 * u + bob, 18 * u, 3 * u)
        rrect(surf, (230, 200, 90), bx - 1.8 * u, by + 6 * u + bob, 3.6 * u, 3 * u)          # khóa thắt lưng
    else:                                                  # áo chùng đen dài của linh mục
        skirt = [(bx - 10 * u, by + 3 * u + bob), (bx + 10 * u, by + 3 * u + bob), (bx + 13 * u, cy + 14.5 * u), (bx - 13 * u, cy + 14.5 * u)]
        poly(surf, OUTLINE, [(a + (1.2 * u if a > bx else -1.2 * u), b + (1 * u if b > by else 0)) for a, b in skirt])
        poly(surf, PRIEST_ROBE, skirt)
        line(surf, (62, 56, 80), (bx, by - 4 * u + bob), (bx, cy + 14 * u), 1.3 * u)
        for k in range(5):
            circle(surf, (230, 200, 90), bx, by - 3 * u + bob + k * 3.6 * u, 0.9 * u)

    for side, sgn in ((-1, 1), (1, -1)):                    # tay
        off = swing * sgn * (3.4 if sprinting else 2.5) * u
        ax = bx + side * 11 * u - 2 * u
        ay = by - 4 * u + bob + off
        rrect(surf, OUTLINE, ax - 1 * u, ay - 1 * u, 6 * u, 11 * u, 3 * u)
        rrect(surf, shirt_dk, ax, ay, 4 * u, 9 * u, 2 * u)
        circle(surf, OUTLINE, ax + 2 * u, ay + 10 * u, 3.2 * u)
        circle(surf, P_SKIN, ax + 2 * u, ay + 10 * u, 2.3 * u)
        if priest and side == (1 if fx >= 0 else -1):       # cuốn kinh thánh phát sáng
            blit_glow(surf, ax + 2 * u + fx * 3 * u, ay + 9 * u, 11 * u, (255, 240, 170), 150)
            rrect(surf, OUTLINE, ax + fx * 3 * u - 3.4 * u, ay + 6 * u, 8.4 * u, 6.4 * u, 1 * u)
            rrect(surf, (120, 40, 40), ax + fx * 3 * u - 2.6 * u, ay + 6.8 * u, 6.8 * u, 4.8 * u, 0.8 * u)
            line(surf, (255, 226, 130), (ax + fx * 3 * u + 0.8 * u, ay + 7.4 * u), (ax + fx * 3 * u + 0.8 * u, ay + 11 * u), 1 * u)
        elif p.torch and side == (1 if fx >= 0 else -1):    # đèn pin cầm tay
            tx, ty = ax + 2 * u + fx * 5 * u, ay + 9 * u + fy * 4 * u
            rrect(surf, (50, 50, 58), tx - 2.2 * u, ty - 2.2 * u, 7 * u, 4.4 * u, 1.5 * u)
            blit_glow(surf, tx + fx * 5 * u, ty + fy * 3 * u, 12 * u, (255, 240, 170), 190)

    hx, hy = cx + lx0, cy - 13 * u + bob + ly0               # đầu
    circle(surf, OUTLINE, hx, hy, 10.2 * u)
    circle(surf, P_SKIN, hx, hy, 9 * u)
    ellipse(surf, P_SKIN_SH, hx - 3 * u, hy + 4 * u, 6 * u, 4 * u)
    if priest:                                             # cổ áo trắng + thánh giá vàng
        rrect(surf, (250, 250, 255), hx - 3.6 * u, by - 7 * u + bob, 7.2 * u, 3 * u, 0.8 * u)
        line(surf, (230, 200, 90), (hx, by - 3 * u + bob), (hx, by + 3 * u + bob), 1.4 * u)
        line(surf, (230, 200, 90), (hx - 2.4 * u, by - 0.6 * u + bob), (hx + 2.4 * u, by - 0.6 * u + bob), 1.4 * u)

    if fy < 0:                                              # quay lưng: chỉ thấy tóc
        circle(surf, P_HAIR, hx, hy, 9.3 * u)
        circle(surf, P_HAIR_HI, hx - 3 * u, hy - 3 * u, 2.6 * u)
    else:
        if fx != 0:
            circle(surf, P_SKIN_SH, hx - fx * 8 * u, hy + 1 * u, 2.4 * u)                    # tai
        ellipse(surf, P_HAIR, hx - 9.8 * u, hy - 11 * u, 19.6 * u, 10.5 * u)
        ellipse(surf, P_HAIR_HI, hx - 5 * u, hy - 10 * u, 6 * u, 3 * u)
        eyes = [hx - 3.6 * u, hx + 3.6 * u] if fx == 0 else [hx + fx * 1.2 * u, hx + fx * 6 * u]
        for ex in eyes:
            circle(surf, (255, 255, 255), ex, hy + 1 * u, 2.8 * u)
            circle(surf, (35, 30, 50), ex + fx * 1 * u, hy + 1 * u + fy * 0.7 * u, 1.5 * u)
            circle(surf, (255, 255, 255), ex + fx * 1 * u - 0.5 * u, hy + 0.3 * u, 0.5 * u)
        mx = hx + fx * 3.5 * u
        half = 2 * u if fx == 0 else 1.2 * u
        line(surf, (160, 80, 80), (mx - half, hy + 5.6 * u), (mx + half, hy + 5.6 * u), 1.5 * u)
    if priest:                                             # mũ tròn nhỏ của linh mục + vầng hào quang
        ellipse(surf, OUTLINE, hx - 7.4 * u, hy - 12 * u, 14.8 * u, 7.6 * u)
        ellipse(surf, PRIEST_ROBE, hx - 6.6 * u, hy - 11.4 * u, 13.2 * u, 6.2 * u)
        circle(surf, (230, 200, 90), hx, hy - 10.6 * u, 1.1 * u)
        blit_glow(surf, hx, hy - 17 * u, 18 * u, (255, 240, 170), 120)
        pygame.draw.ellipse(surf, (255, 236, 150), pygame.Rect(_i(hx - 8 * u), _i(hy - 20 * u), max(1, _i(16 * u)), max(1, _i(5 * u))),
                            max(1, _i(2 * u)))


# ---------------------------------------------------------------- ZOMBIE
Z_SKIN, Z_SKIN_DK, Z_SKIN_HI = (126, 176, 96), (86, 134, 68), (156, 204, 120)
Z_HAIR, Z_SHIRT, Z_SHIRT_DK = (44, 48, 36), (104, 78, 122), (78, 58, 96)
Z_PANTS, Z_SOCKET, Z_BLOOD, Z_SCAR = (66, 74, 88), (46, 26, 42), (150, 28, 34), (70, 100, 56)


def draw_zombie(surf, z, t, tile, threat=False):
    """threat = True khi zombie ở gần người chơi: mắt sáng đỏ hơn."""
    u = tile / 48.0
    cx, cy = (z.vx + 0.5) * tile, (z.vy + 0.5) * tile
    fx, fy = z.fx, z.fy
    stunned = getattr(z, "stun_t", 0) > 0
    confused = getattr(z, "confused", False) and not stunned     # người chơi đang tàng hình

    if z.moving:
        swing = math.sin(t * 10)
        bob = -abs(swing) * 2 * u
    else:
        swing = 0.0
        bob = math.sin(t * 2.5) * 1.0 * u
    lean = (math.sin(t * 3.0) * 1.4 * u) if not stunned else math.sin(t * 14) * 1.8 * u

    shadow(surf, cx, cy, u)
    for side, sgn, length in ((-1, 1, 8), (1, -1, 6)):      # chân (một dài, một ngắn), đi chân trần
        lift = max(0.0, swing * sgn) * 2.5 * u
        lx = cx + side * 4.5 * u - 2.5 * u
        rrect(surf, OUTLINE, lx - 1 * u, cy + 7 * u - lift, 7 * u, (length + 2) * u, 2 * u)
        rrect(surf, Z_PANTS, lx, cy + 8 * u - lift, 5 * u, length * u, 1 * u)
        ellipse(surf, Z_SKIN_DK, lx - 0.6 * u, cy + (6 + length) * u - lift, 6.2 * u, 3.6 * u)

    bx = cx + lean * 0.5                                    # áo rách
    top, bottom = cy - 5 * u + bob, cy + 8 * u + bob
    left, right = bx - 9 * u, bx + 9 * u
    pts = [(left, top), (right, top), (right, bottom)]
    for i in range(5):
        pts.append((right - (right - left) * i / 4, bottom + (3 * u if i % 2 == 0 else 0)))
    poly(surf, OUTLINE, [(a + (1.2 * u if a > bx else -1.2 * u), b + (1 * u if b > top else -1 * u)) for a, b in pts])
    poly(surf, Z_SHIRT, pts)
    ellipse(surf, Z_SKIN_DK, bx - 6 * u, top + 5 * u, 5 * u, 4 * u)
    line(surf, Z_SKIN_HI, (bx - 5.5 * u, top + 6 * u), (bx - 1.5 * u, top + 6 * u), 1 * u)  # xương sườn lộ ra
    circle(surf, Z_BLOOD, bx + 4 * u, top + 3 * u, 2.6 * u)
    circle(surf, Z_BLOOD, bx + 2 * u, top + 7 * u, 1.4 * u)

    shoulder_y = cy - 3 * u + bob                           # tay đưa ra phía trước
    for k, side in enumerate((-1, 1)):
        wob = math.sin(t * 5 + k * 1.7) * 1.6 * u * (0.3 if stunned else 1)
        if fx != 0:
            sx, sy = bx + fx * 6 * u, shoulder_y + (k * 4 - 1) * u
            elbow, hand = (sx + fx * 6 * u, sy + wob * 0.3), (sx + fx * 14 * u, sy + wob)
        elif fy > 0:
            sx, sy = bx + side * 9 * u, shoulder_y
            elbow, hand = (sx + side * 2 * u, sy + 5 * u), (sx + side * 3.5 * u, sy + 11 * u + wob)
        else:
            sx, sy = bx + side * 9 * u, shoulder_y
            elbow, hand = (sx + side * 2 * u, sy - 4 * u), (sx + side * 3.5 * u, sy - 10 * u + wob)
        line(surf, OUTLINE, (sx, sy), elbow, 6 * u)
        line(surf, OUTLINE, elbow, hand, 5.2 * u)
        line(surf, Z_SHIRT_DK, (sx, sy), elbow, 4.5 * u)
        line(surf, Z_SKIN, elbow, hand, 3.6 * u)
        circle(surf, OUTLINE, hand[0], hand[1], 3.4 * u)
        circle(surf, Z_SKIN, hand[0], hand[1], 2.4 * u)

    hx, hy = cx + lean, cy - 13 * u + bob                   # đầu
    circle(surf, OUTLINE, hx, hy, 10.2 * u)
    circle(surf, Z_SKIN, hx, hy, 9 * u)
    circle(surf, Z_SKIN_HI, hx - 3.5 * u, hy - 3.5 * u, 3 * u)
    circle(surf, Z_SKIN_DK, hx + 5 * u, hy + 3 * u, 3 * u)

    if fy < 0:                                              # quay lưng
        ellipse(surf, Z_HAIR, hx - 9 * u, hy - 10 * u, 18 * u, 15 * u)
        ellipse(surf, Z_SKIN, hx - 2 * u, hy - 3 * u, 5 * u, 4 * u)
    else:
        for ox in (-6, -3, 0, 3, 6):                        # tóc thưa từng chùm
            top_y = hy - math.sqrt(81 - ox * ox) * u
            line(surf, Z_HAIR, (hx + ox * u, top_y + 1 * u),
                 (hx + ox * 1.25 * u, top_y - (2 + abs(ox) % 2) * u), 2 * u)
        line(surf, Z_SCAR, (hx - 6 * u, hy - 4 * u), (hx - 1 * u, hy - 5 * u), 1.3 * u)      # sẹo khâu
        for sx in (-5, -3, -1):
            line(surf, Z_SCAR, (hx + sx * u, hy - 6.5 * u), (hx + (sx + 0.5) * u, hy - 2.5 * u), 1)

        eyes = [hx - 3.8 * u, hx + 3.8 * u] if fx == 0 else [hx + fx * 1.5 * u, hx + fx * 6 * u]
        glow = 0.86 + 0.08 * math.sin(t * 1.6)               # ánh mắt dịu, không nháy liên tục
        glow = min(1.0, glow + 0.4 * getattr(z, "rage", 0.0))   # cuồng bạo thì mắt sáng rực hơn
        if confused:
            glow *= 0.45
        red = (_i(255 * glow), _i(45 * glow), _i(45 * glow))
        for ex, r_socket in zip(eyes, (3.6, 2.8)):
            circle(surf, Z_SOCKET, ex, hy, r_socket * u)
            if stunned:                                     # choáng: mắt hình chữ X
                line(surf, (230, 230, 120), (ex - 1.8 * u, hy - 1.8 * u), (ex + 1.8 * u, hy + 1.8 * u), 1.4 * u)
                line(surf, (230, 230, 120), (ex - 1.8 * u, hy + 1.8 * u), (ex + 1.8 * u, hy - 1.8 * u), 1.4 * u)
            else:
                blit_glow(surf, ex, hy, 5 * u, (255, 60, 60), 62 * glow)
                circle(surf, red, ex + fx * 0.6 * u, hy + fy * 0.5 * u, 1.7 * u)
                circle(surf, (255, 200, 200), ex + fx * 0.6 * u - 0.5 * u, hy - 0.5 * u, 0.6 * u)

        mw = 8 * u if fx == 0 else 5 * u
        mx, my = hx + fx * 3.5 * u - mw / 2, hy + 5 * u
        rrect(surf, (62, 16, 22), mx, my, mw, 3.6 * u, 1 * u)
        for k in range(3 if fx == 0 else 2):
            rrect(surf, (236, 232, 205), mx + (1 + k * 2.6) * u, my, 1.6 * u, 1.7 * u)
        line(surf, Z_BLOOD, (mx + mw - 1 * u, my + 3.4 * u), (mx + mw - 1 * u, my + 7.5 * u + math.sin(t * 4) * u), 1.4 * u)

    if stunned:                                             # sao quay quanh đầu
        for k in range(3):
            a = t * 5 + k * 2.094
            star(surf, (255, 225, 80), hx + math.cos(a) * 11 * u, hy - 13 * u + math.sin(a) * 3.5 * u, 3.2 * u)

    if confused:                                            # dấu hỏi: không thấy người chơi đâu cả
        by = hy - 25 * u + math.sin(t * 3) * 1.4 * u
        circle(surf, OUTLINE, hx, by, 8.6 * u)
        circle(surf, (236, 240, 255), hx, by, 7.4 * u)
        pygame.draw.lines(surf, (60, 70, 130), False,
                          [(_i(hx - 2.8 * u), _i(by - 2.6 * u)), (_i(hx - 2.8 * u), _i(by - 4.6 * u)), (_i(hx + 2.8 * u), _i(by - 4.6 * u)),
                           (_i(hx + 2.8 * u), _i(by - 1.2 * u)), (_i(hx), _i(by + 0.6 * u)), (_i(hx), _i(by + 2.2 * u))], max(1, _i(2 * u)))
        circle(surf, (60, 70, 130), hx, by + 4.8 * u, 1.2 * u)

    if getattr(z, "fleeing", False):                        # nước thánh: hoảng sợ, mồ hôi bắn ra, dấu chấm than trắng
        for k in range(3):
            ph = (t * 2.4 + k * 0.33) % 1.0
            ellipse(surf, (170, 220, 255), hx + (k - 1) * 9 * u + (ph - 0.5) * 4 * u, hy - 8 * u - ph * 12 * u, 3.2 * u, 4.6 * u)
        by = hy - 26 * u + math.sin(t * 12) * 1.2 * u
        circle(surf, OUTLINE, hx, by, 8.0 * u)
        circle(surf, (255, 250, 230), hx, by, 6.8 * u)
        line(surf, (190, 40, 40), (hx, by - 4 * u), (hx, by + 1 * u), 2.2 * u)
        circle(surf, (190, 40, 40), hx, by + 4 * u, 1.2 * u)


def draw_heart(surf, cx, cy, size, state="full", t=0.0, k=0.0):
    """Trái tim (thanh mạng). state: full | empty | breaking (k chạy từ 0 đến 1: rung, nhạt màu rồi vỡ)."""
    u = size / 36.0
    shake = math.sin(k * 40) * 2.2 * u * (1 - k) if state == "breaking" else 0.0
    beat = 1.0 + (0.045 * math.sin(t * 6) if state == "full" else 0.0)
    scale = u * beat * ((1 - 0.3 * k) if state == "breaking" else 1.0)
    curve = []
    for i in range(48):
        a = i / 48 * math.tau
        curve.append((16 * math.sin(a) ** 3,
                      -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) - 2))
    if state == "full":
        fill, light = (226, 40, 66), (255, 150, 170)
    elif state == "empty":
        fill, light = (54, 38, 62), (84, 64, 92)
    else:
        fill = tuple(int(a + (b - a) * k) for a, b in zip((226, 40, 66), (54, 38, 62)))
        light = (255, 150, 170)
    poly(surf, OUTLINE, [(cx + shake + x * 1.14 * scale, cy + y * 1.14 * scale) for x, y in curve])
    poly(surf, fill, [(cx + shake + x * scale, cy + y * scale) for x, y in curve])
    ellipse(surf, light, cx + shake - 9 * scale, cy - 12 * scale, 7 * scale, 5 * scale)
    if state == "empty":
        pygame.draw.lines(surf, (30, 20, 38), True, [(_i(cx + x * 0.74 * scale), _i(cy + y * 0.74 * scale + 1)) for x, y in curve], 1)
    if state == "breaking" and k > 0.15:                    # vết nứt
        line(surf, OUTLINE, (cx + shake, cy - 10 * scale), (cx + shake - 3 * scale, cy), 2 * scale)
        line(surf, OUTLINE, (cx + shake - 3 * scale, cy), (cx + shake + 2 * scale, cy + 8 * scale), 2 * scale)


class _Shift:
    """Bao ngoài một nhân vật nhưng đổi vị trí hiển thị (dùng để vẽ vào bề mặt phụ)."""

    def __init__(self, base, vx, vy):
        self._base, self.vx, self.vy = base, vx, vy

    def __getattr__(self, name):
        return getattr(self._base, name)


def draw_player_translucent(surf, p, t, tile, alpha, color, bubble=False):
    """Vẽ người chơi nửa trong suốt (đi xuyên được qua zombie): áo tàng hình hoặc khiên."""
    u = tile / 48.0
    cx, cy = (p.vx + 0.5) * tile, (p.vy + 0.5) * tile
    size = tile * 3
    tmp = pygame.Surface((size, size), pygame.SRCALPHA)
    draw_player(tmp, _Shift(p, 1.0, 1.0), t, tile)
    tmp.set_alpha(_i(alpha + 24 * math.sin(t * 3)))
    blit_glow(surf, cx, cy - 2 * u, 30 * u, color, 70 + 24 * math.sin(t * 3))
    surf.blit(tmp, (_i(cx - tile * 1.5), _i(cy - tile * 1.5)))
    if bubble:                                             # bong bóng khiên
        pulse = 0.5 + 0.5 * math.sin(t * 5)
        alpha_circle(surf, (color[0], color[1], color[2], 50 + _i(26 * pulse)), cx, cy - 3 * u, 25 * u)
        alpha_circle(surf, (190, 225, 255, 190), cx, cy - 3 * u, 25 * u, max(1, _i(2 * u)))
        alpha_circle(surf, (255, 255, 255, 160), cx - 10 * u, cy - 14 * u, 4 * u)
    for k in range(3):
        a = t * 1.6 + k * 2.1
        star(surf, (214, 226, 255), cx + math.cos(a) * 15 * u, cy - 4 * u + math.sin(a * 1.3) * 15 * u, 2.2 * u)


def draw_player_cloaked(surf, p, t, tile):
    draw_player_translucent(surf, p, t, tile, 104, (150, 170, 255))


def draw_player_ghost(surf, p, t, tile):
    draw_player_translucent(surf, p, t, tile, 150, (110, 170, 255), bubble=True)


def draw_zombie_full(surf, z, t, tile, threat=False):
    """Vẽ zombie. z.rage > 0 (cuồng bạo): chuyển dần sang đỏ, bốc hơi nóng, để lại vệt tốc độ.
    z.tint (RGB hoặc None): màu nhuộm riêng của từng loại zombie (thợ săn xanh lam, lực sĩ cam)."""
    rage = getattr(z, "rage", 0.0)
    tint = getattr(z, "tint", None)
    raging = rage >= 0.04
    if not raging and not tint:
        draw_zombie(surf, z, t, tile, threat)
        return
    u = tile / 48.0
    cx, cy = (z.vx + 0.5) * tile, (z.vy + 0.5) * tile
    if raging:
        blit_glow(surf, cx, cy + 3 * u, 36 * u * (1 + 0.06 * math.sin(t * 5)), (255, 40, 30), 60 + 90 * rage)
        if z.moving:                                       # vệt tốc độ đỏ phía sau
            for k in range(3):
                off = (k - 1) * 7 * u
                line(surf, (255, 90, 70), (cx - z.fx * 14 * u + off * abs(z.fy), cy - z.fy * 14 * u + off * abs(z.fx)),
                     (cx - z.fx * (30 + 7 * k) * u + off * abs(z.fy), cy - z.fy * (30 + 7 * k) * u + off * abs(z.fx)), 2 * u * rage)
    size = tile * 3
    tmp = pygame.Surface((size, size), pygame.SRCALPHA)
    draw_zombie(tmp, _Shift(z, 1.0, 1.0), t, tile, threat or raging)
    if tint:
        tmp.fill((tint[0], tint[1], tint[2], 255), special_flags=pygame.BLEND_RGBA_MULT)
    if raging:
        red = tmp.copy()
        red.fill((255, 64, 52, 255), special_flags=pygame.BLEND_RGBA_MULT)       # nhuộm đỏ toàn bộ sprite
        red.set_alpha(_i(255 * min(1.0, rage)))
        tmp.blit(red, (0, 0))
    surf.blit(tmp, (_i(cx - tile * 1.5), _i(cy - tile * 1.5)))
    if raging:
        for k in range(3):                                 # hơi nóng bốc lên từ đầu
            ph = (t * 1.3 + k * 0.34) % 1.0
            alpha_circle(surf, (255, 190, 170, _i(110 * (1 - ph) * rage)), cx + (k - 1) * 6 * u + math.sin(t * 4 + k) * 2 * u,
                         cy - 28 * u - ph * 18 * u, (3 + 3 * ph) * u)


def _chaikin(P, rounds=3):
    """Làm tròn các góc vuông của đường đi (Chaikin corner cutting) để vệt mùi uốn mượt như vệt khói thật."""
    for _ in range(rounds):
        if len(P) < 3:
            break
        Q = [P[0]]
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            Q.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            Q.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        Q.append(P[-1])
        P = Q
    return P


def draw_scent_trail(surf, pts, tile, t=0.0):
    """Làn hương mùi máu kiểu chiêu "Mùi Máu" của Warwick (LMHT): MỘT vệt đỏ sẫm liên mạch, mượt, nằm TĨNH trên sàn,
    dẫn từ zombie tới người chơi. Không có hạt trôi, không lắc lư (tham số t giữ lại cho tương thích, không dùng).
    pts: danh sách (x, y) theo ô, từ zombie tới người chơi."""
    if len(pts) < 2:
        return
    P = _chaikin([((x + 0.5) * tile, (y + 0.5) * tile) for x, y in pts])
    cum = [0.0]
    for (a, b), (c, d) in zip(P, P[1:]):
        cum.append(cum[-1] + math.hypot(c - a, d - b))
    total = cum[-1]
    if total < tile * 0.6:
        return
    step = max(tile * 0.16, total / 320)                  # đóng dấu dày đặc -> vệt liền, không đứt đoạn
    n = int(total / step)
    for k in range(n + 1):
        s_ = min(total, k * step)
        seg = min(len(P) - 2, max(0, bisect.bisect_right(cum, s_) - 1))
        (x0, y0), (x1, y1) = P[seg], P[seg + 1]
        L = max(1e-6, cum[seg + 1] - cum[seg])
        f = (s_ - cum[seg]) / L
        x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        fade = min(1.0, 0.25 + s_ / (tile * 1.4), 0.3 + (total - s_) / (tile * 1.0))   # mờ dần ở hai đầu, giữa vệt đều
        blit_glow(surf, x, y, tile * 0.36, (120, 8, 22), 44 * fade)       # vầng khói đỏ sẫm rộng
        blit_glow(surf, x, y, tile * 0.22, (176, 14, 30), 62 * fade)      # thân vệt
        blit_glow(surf, x, y, tile * 0.10, (232, 56, 48), 84 * fade)      # lõi sáng ở giữa


def draw_holy_aura(surf, cx, cy, radius, t, fade=1.0):
    """Vòng hào quang thánh quanh người chơi (bán kính = phạm vi làm zombie hoảng sợ), có thánh giá xoay."""
    blit_glow(surf, cx, cy, radius * 1.05, (255, 240, 170), 48 * fade)
    alpha_circle(surf, (255, 236, 160, _i(120 * fade)), cx, cy, radius, max(2, _i(radius * 0.018)))
    alpha_circle(surf, (255, 255, 255, _i(60 * fade)), cx, cy, radius * 0.96, 1)
    s_ = max(4.0, radius * 0.032)
    for k in range(10):
        a = t * 0.6 + k * math.tau / 10
        x, y = cx + math.cos(a) * radius, cy + math.sin(a) * radius
        col = (255, 244, 190)
        line(surf, col, (x - s_, y), (x + s_, y), 2)
        line(surf, col, (x, y - s_ * 1.3), (x, y + s_ * 1.3), 2)


def draw_transform_fx(surf, cx, cy, tile, k, back=False):
    """Hoạt ảnh biến hình (k từ 0 tới 1): cột sáng giáng xuống, vòng sáng lan, tia sáng xoắn, thánh giá vàng trên đầu."""
    u = tile / 48.0
    w, h = _i(tile * 1.7), _i(tile * 6.4)
    beam = pygame.Surface((w, h), pygame.SRCALPHA)
    peak = math.sin(math.pi * min(1.0, k))
    for yy in range(h):
        edge = min(1.0, yy / (h * 0.25), (h - yy) / (h * 0.08))
        a = _i(170 * peak * edge)
        pygame.draw.line(beam, (255, 244, 200, a), (_i(w * 0.18), yy), (_i(w * 0.82), yy))
        pygame.draw.line(beam, (255, 255, 255, _i(a * 0.9)), (_i(w * 0.34), yy), (_i(w * 0.66), yy))
    surf.blit(beam, (_i(cx - w / 2), _i(cy + 4 * u - h)))
    blit_glow(surf, cx, cy - 8 * u, (30 + 70 * peak) * u, (255, 246, 214), 90 + 140 * peak)
    for j in range(2):
        r = (0.2 + 0.8 * ((k + j * 0.4) % 1.0)) * tile * 1.5
        alpha_circle(surf, (255, 240, 170, _i(190 * (1 - (k + j * 0.4) % 1.0))), cx, cy + 12 * u, r, max(1, _i(2.4 * u)))
    for j in range(14):                                    # tia sáng xoắn quanh người
        a = k * 9 + j * 0.45
        rr = (1 - k * 0.5) * 22 * u * (0.6 + 0.4 * math.sin(j))
        star(surf, (255, 250, 224), cx + math.cos(a) * rr, cy - 22 * u * (j / 14) * 1.6 - k * 14 * u + 4 * u, 2.6 * u * peak + 0.6 * u)
    if not back and k > 0.25:                              # thánh giá vàng xoay trên đầu
        gy = cy - 38 * u - 6 * u * k
        spread = abs(math.cos(k * 12))
        line(surf, OUTLINE, (cx, gy - 7 * u), (cx, gy + 7 * u), 4.6 * u)
        line(surf, OUTLINE, (cx - 5 * u * spread, gy - 2 * u), (cx + 5 * u * spread, gy - 2 * u), 4.6 * u)
        line(surf, (255, 226, 120), (cx, gy - 6 * u), (cx, gy + 6 * u), 2.6 * u)
        line(surf, (255, 226, 120), (cx - 4.4 * u * spread, gy - 2 * u), (cx + 4.4 * u * spread, gy - 2 * u), 2.6 * u)


def draw_stamina_pip(surf, cx, cy, tile, stamina, exhausted, t):
    """Thanh thể lực nhỏ dưới chân người chơi (chỉ hiện khi chưa đầy)."""
    if stamina > 0.995 and not exhausted:
        return
    u = tile / 48.0
    w, h = tile * 0.9, max(3.0, tile * 0.075)
    x, y = cx - w / 2, cy + 20 * u
    rrect(surf, OUTLINE, x - 1.5, y - 1.5, w + 3, h + 3, 2)
    rrect(surf, (36, 32, 44), x, y, w, h, 2)
    if exhausted:
        col = (255, 90, 80) if int(t * 6) % 2 == 0 else (150, 60, 60)
    else:
        col = (110, 230, 130) if stamina > 0.55 else (240, 210, 80) if stamina > 0.25 else (255, 110, 70)
    if stamina > 0.01:
        rrect(surf, col, x, y, w * stamina, h, 2)


def draw_rubble(surf, x, y, tile):
    """Đống đá vụn ở ô tường vừa bị khoan xuyên."""
    u = tile / 48.0
    cx, cy = (x + 0.5) * tile, (y + 0.5) * tile
    for ox, oy, r, c in ((-9, 8, 6, (120, 112, 106)), (7, 10, 7, (96, 90, 86)), (0, 3, 5, (138, 130, 124)), (-3, 13, 4, (82, 76, 72)),
                         (11, 3, 3.4, (150, 142, 134)), (-12, 0, 3, (110, 104, 98))):
        circle(surf, OUTLINE, cx + ox * u, cy + oy * u, (r + 1) * u)
        circle(surf, c, cx + ox * u, cy + oy * u, r * u)


# ---------------------------------------------------------------- HẠT VÀNG TRÊN SÀN
def build_pellet_frames(tile, n=8):
    """Dựng sẵn n khung đồng vàng xoay (ép bề ngang) + bóng dưới đất, để mỗi hạt chỉ tốn 2 lần blit mỗi khung hình."""
    u = tile / 48.0
    size = max(8, _i(18 * u))
    frames = []
    for k in range(n):
        squeeze = abs(math.cos(k / n * math.pi))                          # 1 -> 0 -> 1: đồng xoay quanh trục dọc
        w = max(2, _i(size * (0.22 + 0.78 * squeeze)))
        base = pygame.Surface((size + 8, size + 8), pygame.SRCALPHA)
        c = (size + 8) // 2
        alpha_circle(base, (255, 222, 110, 70), c, c, size * 0.62)
        coin = pygame.Surface((size, size), pygame.SRCALPHA)
        draw_coin(coin, size // 2, size // 2, size * 0.42)
        coin = pygame.transform.smoothscale(coin, (w, size)) if w != size else coin
        base.blit(coin, (c - w // 2, c - size // 2))
        frames.append(base)
    shadow_w, shadow_h = max(4, _i(10 * u)), max(2, _i(4 * u))
    sh = pygame.Surface((shadow_w, shadow_h), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 70), sh.get_rect())
    return frames, sh
