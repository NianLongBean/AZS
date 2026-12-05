"""
shop.py - Giao diện cửa hàng của Lão Thương Nhân.

Mở bằng phím E khi đứng gần NPC. Giá lấy từ ls.price_of(món) (theo độ khó; Pin Plasma luôn 500). Điều khiển:
    A/D hoặc mũi tên : chọn món        ENTER/SPACE : mua món đang chọn      1-5 : mua nhanh
    Chuột        : rê để chọn, bấm để mua
    ESC hoặc E   : đóng cửa hàng
Mọi hoa văn (dây leo vàng, xoắn ốc, viền vàng kim) đều vẽ bằng code.
"""
import math

import pygame

import sprites as spr
from config import WINDOW_W
from keybinds import KeyBindings
from sprites import T

# Vật phẩm chỉ bán ở cửa hàng (không rơi trong rương): tên, mô tả, giá gốc (chế độ ÁC MỘNG đắt hơn 25%).
# Màn nào bán món nào do cfg["stock"] của màn đó quyết định (xem LEVELS trong zombie_maze.py).
SHOP_ITEMS = {
    "cloak": ("Áo choàng tàng hình", "5 giây: chạy nhanh hơn, đi xuyên qua zombie; zombie đứng im ngó nghiêng 2 bên.", 200),
    "drill": ("Khoan tường siêu hạng", "Xuyên qua 1 ô tường thật mượt, có đá vụn bắn tung tóe. Dùng một lần.", 250),
    "holy": ("Nước thánh", "Biến thành linh mục 5 giây: zombie hoảng sợ chạy xa bạn với tốc độ gấp đôi bình thường.", 300),
    "horcrux": ("Trường sinh linh giá", "Bị zombie bắt sẽ tự kích hoạt: ánh sáng loé lên rồi nổ, hất zombie tới nơi xa bạn nhất.", 777),
    "boots": ("Giày lặng", "3 giây bước chân êm: đi gần zombie cũng không gây tiếng động, zombie không nổi cuồng.", 200),
    "plasma": ("Pin Plasma", "Đèn xuyên thấu tự sạc lại sau mỗi 7 giây rồi dùng tiếp được. Mua 1 lần, dùng mãi. Chỉ bán ở shop trước màn tối.", 500),
}

GOLD_DK, GOLD, GOLD_HI = (146, 100, 22), (232, 184, 62), (255, 238, 160)
PANEL = pygame.Rect((WINDOW_W - 780) // 2, 40, 780, 640)
CARD_W, CARD_H, CARD_GAP, CARD_TOP = 160, 360, 18, 140


# ---------------------------------------------------------------- VẼ HOA VĂN VÀNG KIM
def gold_line(surf, pts, width=3):
    """Đường vàng kim: viền tối + thân vàng + vệt sáng để có cảm giác kim loại."""
    ip = [(int(round(x)), int(round(y))) for x, y in pts]
    if len(ip) < 2:
        return
    pygame.draw.lines(surf, GOLD_DK, False, ip, width + 2)
    pygame.draw.lines(surf, GOLD, False, ip, width)
    pygame.draw.lines(surf, GOLD_HI, False, [(x, y - 1) for x, y in ip], max(1, width // 3))


def spiral_pts(cx, cy, r0, turns, start, direction=1, n=44):
    pts = []
    for i in range(n + 1):
        f = i / n
        a = start + direction * f * turns * 2 * math.pi
        r = r0 * (1 - f) ** 0.9 + 1
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def leaf(surf, x, y, angle, length, color=GOLD):
    px, py = -math.sin(angle), math.cos(angle)
    w = length * 0.32
    mx, my = x + math.cos(angle) * length * 0.5, y + math.sin(angle) * length * 0.5
    pts = [(x, y), (mx + px * w, my + py * w), (x + math.cos(angle) * length, y + math.sin(angle) * length),
           (mx - px * w, my - py * w)]
    ip = [(int(round(a)), int(round(b))) for a, b in pts]
    pygame.draw.polygon(surf, GOLD_DK, ip)
    inner = [(int(round(x + (a - x) * 0.82 + 0.5)), int(round(y + (b - y) * 0.82 + 0.5))) for a, b in pts]
    pygame.draw.polygon(surf, color, inner)


def vine(surf, x_from, x_to, y, amp, waves):
    """Dây leo uốn lượn từ x_from tới x_to (biên độ giảm dần), kết thúc bằng xoắn ốc. Trả về đường để vẽ lá."""
    n = 70
    d = 1 if x_to > x_from else -1
    pts = []
    for i in range(n + 1):
        f = i / n
        pts.append((x_from + (x_to - x_from) * f, y + math.sin(f * waves * math.pi * 2) * amp * (1 - 0.55 * f)))
    gold_line(surf, pts, 3)
    ex, ey = pts[-1]
    curl = spiral_pts(ex, ey - 12, 13, 1.35, math.pi / 2, -d, 40)
    gold_line(surf, curl, 3)
    spr.circle(surf, GOLD_HI, curl[-1][0], curl[-1][1], 3)
    for i in range(6, n - 6, 9):                          # lá mọc dọc dây
        x, y2 = pts[i]
        side = -1 if (i // 9) % 2 == 0 else 1
        leaf(surf, x, y2, d * 0.4 + side * 1.15, 17 * (1 - 0.3 * i / n))
    return pts


def corner_ornament(surf, x, y, sx, sy):
    """Hoa văn góc: cung tròn + xoắn ốc kép. (sx, sy) = hướng ra khỏi góc (±1)."""
    for r, w in ((54, 3), (40, 2)):
        angles = [i / 20 * math.pi / 2 for i in range(21)]
        gold_line(surf, [(x + sx * (14 + r - math.sin(a) * r), y + sy * (14 + r - math.cos(a) * r))
                         for a in angles], w)
    gold_line(surf, spiral_pts(x + sx * 36, y + sy * 36, 11, 1.5, math.pi / 4, sx * sy), 2)
    spr.circle(surf, GOLD_HI, x + sx * 14, y + sy * 14, 4)
    spr.circle(surf, GOLD_DK, x + sx * 14, y + sy * 14, 2)


def gradient_round_rect(w, h, top, bottom, radius):
    """Bề mặt bo góc có nền chuyển màu dọc."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for yy in range(h):
        k = yy / max(1, h - 1)
        col = tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3))
        off = 0
        if yy < radius:
            off = radius - int(math.sqrt(max(0, radius * radius - (radius - yy) ** 2)))
        elif yy >= h - radius:
            off = radius - int(math.sqrt(max(0, radius * radius - (yy - (h - radius - 1)) ** 2)))
        pygame.draw.line(surf, col + (255,), (off, yy), (w - 1 - off, yy))
    return surf


def wrap(font, text, width):
    lines, cur = [], ""
    for word in T(text).split():
        test = (cur + " " + word).strip()
        if font.size(test)[0] <= width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- GIAO DIỆN
class ShopUI:
    def __init__(self, fonts, bindings=None):
        self.f = fonts                    # dict: small, font, mid, big
        self.keys = bindings or KeyBindings()
        self.sel = 0
        self.msg, self.msg_color, self.msg_t = "", (255, 255, 255), 0.0
        self.card_rects = []
        self._bg = None
        self.mouse_active = False

    # ---- logic
    def say(self, text, color):
        self.msg, self.msg_color, self.msg_t = text, color, 1.6

    def try_buy(self, ls, idx):
        stock = ls.cfg["stock"]
        if idx >= len(stock):
            return False
        kind = stock[idx]
        name, price = SHOP_ITEMS[kind][0], ls.price_of(kind)
        if kind == "plasma" and ls.inventory[kind] >= 1:
            self.say("Bạn đã có Pin Plasma rồi (chỉ mua được 1)!", (255, 200, 120))
            ls.events.append(("deny", ls.player.pos))
            return False
        if ls.gold < price:
            self.say("Không đủ vàng!", (255, 120, 100))
            ls.events.append(("deny", ls.player.pos))
            return False
        ls.gold -= price
        ls.inventory[kind] += 1
        ls.events.append(("buy", ls.player.pos, kind))
        self.say(f"Đã mua {name}!", (140, 255, 170))
        return True

    def handle_key(self, key, ls):
        """Trả về 'close' nếu cần đóng cửa hàng."""
        if key == pygame.K_ESCAPE or key in self.keys.codes("interact"):
            return "close"
        n = len(ls.cfg["stock"])
        self.sel = min(self.sel, n - 1)
        if key in (pygame.K_LEFT, pygame.K_a):
            self.sel = (self.sel - 1) % n
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.sel = (self.sel + 1) % n
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.try_buy(ls, self.sel)
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
            idx = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5).index(key)
            if idx < n:
                self.sel = idx
                self.try_buy(ls, idx)
        return None

    def handle_mouse(self, pos, click, ls):
        for i, r in enumerate(self.card_rects):
            if r.collidepoint(pos):
                self.sel = i
                if click:
                    self.try_buy(ls, i)
                return None
        if click and not PANEL.collidepoint(pos):
            return "close"
        return None

    # ---- vẽ
    def _text(self, screen, font, s, color, x, y, align="left", shadow=True):
        s = T(s)
        img = font.render(s, True, color)
        if align == "center":
            x -= img.get_width() // 2
        elif align == "right":
            x -= img.get_width()
        if shadow:
            screen.blit(font.render(s, True, (0, 0, 0)), (x + 1, y + 2))
        screen.blit(img, (x, y))

    def _build_background(self):
        """Nền nhung đỏ rượu + hoa văn lưới thoi mờ + viền vàng. Dựng một lần rồi cache."""
        bg = pygame.Surface((PANEL.width + 40, PANEL.height + 40), pygame.SRCALPHA)
        ox = oy = 20
        body = gradient_round_rect(PANEL.width, PANEL.height, (66, 20, 44), (26, 10, 28), 26)
        bg.blit(body, (ox, oy))
        for k in range(-PANEL.height, PANEL.width, 36):                   # lưới thoi
            pygame.draw.line(bg, (110, 40, 70, 60), (ox + k, oy), (ox + k + PANEL.height, oy + PANEL.height), 1)
            pygame.draw.line(bg, (110, 40, 70, 60), (ox + k + PANEL.height, oy), (ox + k, oy + PANEL.height), 1)
        for rr, col, wd in ((0, GOLD_DK, 5), (1, GOLD, 3), (6, GOLD_DK, 2), (7, GOLD, 1)):
            pygame.draw.rect(bg, col, (ox + rr, oy + rr, PANEL.width - 2 * rr, PANEL.height - 2 * rr), wd, border_radius=26 - rr)

        # --- ĐẦU: hoa văn vàng kim uốn lượn
        cx, cy = ox + PANEL.width // 2, oy + 30
        vine(bg, cx - 150, ox + 70, cy, 11, 2.5)
        vine(bg, cx + 150, ox + PANEL.width - 70, cy, 11, 2.5)
        corner_ornament(bg, ox + 8, oy + 8, 1, 1)
        corner_ornament(bg, ox + PANEL.width - 8, oy + 8, -1, 1)
        for sx in (-1, 1):                                                  # đường chỉ vàng dưới tiêu đề
            gold_line(bg, [(cx + sx * 24, oy + 76), (cx + sx * 340, oy + 76)], 2)
            for k in range(1, 15):
                spr.circle(bg, GOLD, cx + sx * (24 + k * 22), oy + 76, 2.2 if k % 3 else 3.4)
        plaque = gradient_round_rect(300, 60, (252, 214, 100), (180, 126, 30), 18)
        bg.blit(plaque, (cx - 150, oy - 6))
        pygame.draw.rect(bg, GOLD_DK, (cx - 150, oy - 6, 300, 60), 3, border_radius=18)
        pygame.draw.rect(bg, GOLD_HI, (cx - 144, oy, 288, 48), 1, border_radius=14)
        for sx in (-1, 1):
            spr.circle(bg, GOLD_HI, cx + sx * 132, oy + 24, 5)
            spr.circle(bg, (150, 40, 60), cx + sx * 132, oy + 24, 3)

        # --- ĐÁY: đường bo vàng kim
        by = oy + PANEL.height - 46
        bar = gradient_round_rect(PANEL.width - 56, 20, (252, 220, 110), (170, 116, 26), 10)
        bg.blit(bar, (ox + 28, by))
        pygame.draw.rect(bg, GOLD_DK, (ox + 28, by, PANEL.width - 56, 20), 3, border_radius=10)
        pygame.draw.line(bg, GOLD_HI, (ox + 44, by + 5), (ox + PANEL.width - 44, by + 5), 2)
        for sx in (-1, 1):
            gold_line(bg, spiral_pts(ox + PANEL.width // 2 + sx * 130, by - 8, 9, 1.4, math.pi / 2, -sx, 30), 2)
            gold_line(bg, [(ox + PANEL.width // 2 + sx * 30, by - 2), (ox + PANEL.width // 2 + sx * 120, by - 2)], 2)
        diamond = [(ox + PANEL.width // 2, by - 10), (ox + PANEL.width // 2 + 14, by + 10),
                   (ox + PANEL.width // 2, by + 30), (ox + PANEL.width // 2 - 14, by + 10)]
        pygame.draw.polygon(bg, GOLD_DK, diamond)
        pygame.draw.polygon(bg, GOLD, [(x + (ox + PANEL.width // 2 - x) * 0.2, y + (by + 10 - y) * 0.2) for x, y in diamond])
        spr.circle(bg, (200, 40, 70), ox + PANEL.width // 2, by + 10, 4.5)
        spr.circle(bg, (255, 170, 190), ox + PANEL.width // 2 - 1, by + 8, 1.6)
        self._bg = bg

    def draw(self, screen, ls, t, dt):
        if self._bg is None:
            self._build_background()
        self.msg_t = max(0.0, self.msg_t - dt)

        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 185))
        screen.blit(veil, (0, 0))
        screen.blit(self._bg, (PANEL.x - 20, PANEL.y - 20))

        cx = PANEL.centerx
        self._text(screen, self.f["big"], "CỬA HÀNG", (92, 34, 12), cx, PANEL.y - 2, "center", shadow=False)
        self._text(screen, self.f["font"], "Lão Thương Nhân: “Hàng hiếm đây, không có trong rương nào đâu!”",
                   (244, 226, 190), cx, PANEL.y + 90, "center")

        gx = PANEL.right - 40                                              # số vàng
        txt = f"{ls.gold}"
        w = self.f["mid"].size(txt)[0]
        spr.draw_coin(screen, gx - w - 22, PANEL.y + 120, 12)
        self._text(screen, self.f["mid"], txt, GOLD_HI, gx, PANEL.y + 104, "right")

        # --- thẻ hàng (2 tới 5 món tuỳ cửa hàng)
        stock = ls.cfg["stock"]
        n = len(stock)
        self.sel = min(self.sel, n - 1)
        gap = CARD_GAP if n <= 4 else 12
        card_w = 230 if n <= 2 else min(CARD_W, (PANEL.width - 40 - gap * (n - 1)) // n)
        narrow = card_w < 150
        desc_font = self.f["tiny"] if narrow else self.f["small"]
        line_h = 15 if narrow else 17
        total = n * card_w + (n - 1) * gap
        x0 = PANEL.x + (PANEL.width - total) // 2
        self.card_rects = []
        for i, kind in enumerate(stock):
            name, desc, _ = SHOP_ITEMS[kind]
            price = ls.price_of(kind)
            r = pygame.Rect(x0 + i * (card_w + gap), PANEL.y + CARD_TOP, card_w, CARD_H)
            self.card_rects.append(r)
            selected = (i == self.sel)
            owned = kind == "plasma" and ls.inventory[kind] >= 1
            afford = ls.gold >= price and not owned
            if selected:
                spr.blit_glow(screen, r.centerx, r.centery, 150, GOLD, 70 + 24 * math.sin(t * 5))
            card = gradient_round_rect(r.width, r.height, (60, 26, 56) if selected else (44, 18, 42),
                                       (34, 14, 36) if selected else (28, 12, 30), 16)
            screen.blit(card, r.topleft)
            pygame.draw.rect(screen, GOLD_HI if selected else GOLD_DK, r, 3 if selected else 2, border_radius=16)

            cy = r.y + 74
            spr.blit_glow(screen, r.centerx, cy, 56, spr.ITEM_COLORS[kind], 90)
            spr.draw_item_icon(screen, kind, r.centerx, cy + math.sin(t * 3 + i) * 2 * selected, 76)
            for k, ln in enumerate(wrap(self.f["font"], name, card_w - 12)[:2]):          # tên món (xuống dòng nếu dài)
                self._text(screen, self.f["font"], ln, (255, 240, 205), r.centerx, r.y + 120 + k * 22, "center")
            self._text(screen, self.f["small"], f"Đang có: {ls.inventory[kind]}", (190, 170, 200), r.centerx, r.y + 168, "center", shadow=False)
            desc_y = r.y + 192
            max_lines = (CARD_H - 50 - 8 - 192) // line_h
            for k, ln in enumerate(wrap(desc_font, desc, card_w - 20)[:max_lines]):
                self._text(screen, desc_font, ln, (222, 210, 226), r.centerx, desc_y + k * line_h, "center", shadow=False)

            by = r.bottom - 50
            btn = pygame.Rect(r.x + 14, by, r.width - 28, 34)
            pygame.draw.rect(screen, (46, 128, 74) if afford else (80, 70, 84), btn, border_radius=10)
            pygame.draw.rect(screen, (130, 230, 160) if afford else (120, 110, 124), btn, 2, border_radius=10)
            spr.draw_coin(screen, btn.x + 22, btn.centery, 9)
            self._text(screen, self.f["font"], f"{price}", (255, 246, 210), btn.x + 36, btn.y + 5)
            if afford:
                label = "MUA"
            elif owned:
                label = "Đã có"
            else:
                label = "Thiếu" if narrow else "Hết vàng"
            self._text(screen, self.f["small"], label, (240, 255, 244) if afford else (200, 190, 200),
                       btn.right - 10, btn.y + 9, "right", shadow=False)

        self._text(screen, self.f["small"], f"A/D hoặc mũi tên: chọn  ·  ENTER: mua  ·  1-5: mua nhanh  ·  chuột: bấm để mua  ·  ESC/{self.keys.label('interact')}: đóng",
                   (214, 196, 214), cx, PANEL.y + CARD_TOP + CARD_H + 14, "center", shadow=False)
        if self.msg_t > 0:
            img = self.f["mid"].render(T(self.msg), True, self.msg_color)
            img.set_alpha(int(255 * min(1.0, self.msg_t / 0.5)))
            screen.blit(img, (cx - img.get_width() // 2, PANEL.y + CARD_TOP + CARD_H + 38 - int((1.6 - self.msg_t) * 6)))
