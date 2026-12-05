"""
ending.py - Màn hình CHÚC MỪNG PHÁ ĐẢO.

Cảnh do code tự vẽ: người chơi bước ra khỏi chiếc cổng đá của cơn ác mộng, đi về phía bình minh
(mặt trời mọc sau đồi, tia nắng quay chậm), pháo hoa nổ trên trời, giấy hoa rơi. Trong bóng tối
sau lưng chỉ còn đôi mắt đỏ của zombie bị bỏ lại. Xích trên cổng đã đứt.

handle_key / handle_mouse trả về: "again" (chơi lại từ màn 1) | "menu" | None
"""
import math
import random
import types

import pygame

import sprites as spr
import themes
from config import WINDOW_H as H, WINDOW_W as W
from shop import GOLD, GOLD_DK, GOLD_HI, gold_line, gradient_round_rect
from sprites import T

HORIZON = 470
SUN = (int(W * 0.76), 468)                                    # vị trí theo tỉ lệ bề ngang để cảnh vẫn cân đối ở canvas 16:9
GATE_X, GATE_BASE = int(W * 0.30), 592
CONFETTI = [(255, 90, 100), (255, 210, 80), (110, 220, 255), (150, 255, 160), (230, 140, 255), (255, 255, 255)]
WALK_TIME = 4.2                      # giây người chơi đi ra khỏi cổng


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class VictoryScene:
    def __init__(self, fonts):
        self.f = fonts
        self.t0 = 0.0
        self.sel = 0
        self.rects = []
        self._sky = self._land = None
        self._btn = {}
        rng = random.Random(23)
        self.stars = [(rng.randint(0, W), rng.randint(0, 300), rng.random() * 6, rng.choice((1, 1, 2))) for _ in range(90)]
        self.confetti = [[rng.random() * W, rng.uniform(-H, 0), rng.uniform(50, 120), rng.uniform(0, 6.28),
                          rng.choice(CONFETTI), rng.uniform(5, 10), rng.uniform(1.5, 4.0)] for _ in range(80)]
        self.bursts, self.next_burst = [], 0.4
        self.player = types.SimpleNamespace(vx=0.0, vy=0.0, fx=0, fy=1, moving=True, speed_left=0,
                                            shield=False, torch=False)

    def start(self, now):
        """Gọi khi bắt đầu hiển thị màn chúc mừng để cảnh diễn lại từ đầu."""
        self.t0, self.sel, self.bursts, self.next_burst = now, 0, [], 0.4

    # ---------------------------------------------------------------- ĐIỀU KHIỂN
    def handle_key(self, key):
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r, pygame.K_SPACE):
            return "again"
        if key == pygame.K_ESCAPE:
            return "menu"
        if key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN, pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s):
            self.sel = 1 - self.sel
        return None

    def handle_mouse(self, pos, click):
        for rect, act in self.rects:
            if rect.collidepoint(pos):
                self.sel = 0 if act == "again" else 1
                return act if click else None
        return None

    # ---------------------------------------------------------------- NỀN TĨNH
    def _build_static(self):
        sky = pygame.Surface((W, H))
        for y in range(H):
            k = min(1.0, y / HORIZON)
            a, b, kk = ((14, 12, 52), (120, 60, 124), k / 0.55) if k < 0.55 else ((120, 60, 124), (255, 176, 104), (k - 0.55) / 0.45)
            pygame.draw.line(sky, tuple(int(a[i] + (b[i] - a[i]) * kk) for i in range(3)), (0, y), (W, y))
        self._sky = sky

        land = pygame.Surface((W, H), pygame.SRCALPHA)
        for i, col in enumerate(((70, 44, 100), (46, 34, 78), (30, 26, 58))):             # ba lớp đồi xa dần
            base = 452 + i * 20
            pts = [(0, H)] + [(x, base + 16 * math.sin(x * 0.009 + i * 1.7) + 9 * math.sin(x * 0.027 + i)) for x in range(0, W + 20, 20)] + [(W, H)]
            pygame.draw.polygon(land, col, [(int(a), int(b)) for a, b in pts])
        for y in range(500, H):                                                           # bãi cỏ trước mặt
            k = (y - 500) / (H - 500)
            pygame.draw.line(land, (int(64 - 34 * k), int(112 - 56 * k), int(72 - 38 * k), 255), (0, y), (W, y))
        pygame.draw.polygon(land, (214, 190, 150), [(GATE_X - 48, GATE_BASE), (GATE_X + 48, GATE_BASE), (W * 0.84, H), (W * 0.36, H)])   # con đường
        pygame.draw.line(land, (176, 148, 108), (GATE_X - 48, GATE_BASE), (int(W * 0.36), H), 4)
        pygame.draw.line(land, (176, 148, 108), (GATE_X + 48, GATE_BASE), (int(W * 0.84), H), 4)
        rng = random.Random(5)
        for _ in range(60):                                                               # cỏ và hoa dại hai bên đường
            x, y = rng.randint(0, W), rng.randint(520, H - 4)
            pygame.draw.line(land, (100, 170, 96, 255), (x, y), (x + rng.randint(-3, 3), y - rng.randint(6, 14)), 2)
            if rng.random() < 0.25:
                pygame.draw.circle(land, rng.choice(((255, 240, 250), (255, 210, 90), (255, 150, 190))), (x, y - 14), 3)
        self._land = land

    # ---------------------------------------------------------------- CỔNG ĐÁ
    def _gate(self, screen, t):
        cx, base = GATE_X, GATE_BASE
        spring, rx_o, ry_o, rx_i, ry_i = base - 250, 122, 112, 76, 76
        stone, stone_dk, stone_hi = (112, 102, 124), (66, 58, 78), (150, 140, 162)

        def arc(rx, ry, flip=False):
            pts = [(cx + math.cos(math.pi + k / 24 * math.pi) * rx, spring + math.sin(math.pi + k / 24 * math.pi) * ry) for k in range(25)]
            return pts[::-1] if flip else pts

        # phần mở cổng: bóng tối tím pha sương đỏ
        opening = arc(rx_i, ry_i) + [(cx + rx_i, base), (cx - rx_i, base)]
        spr.poly(screen, (16, 6, 26), opening)
        spr.blit_glow(screen, cx, base - 60, 130, (150, 20, 50), 70)
        for ex in (-17, 15):                                                              # mắt zombie bị bỏ lại
            spr.blit_glow(screen, cx + ex, base - 110, 22, (255, 40, 40), 150)
            spr.circle(screen, (255, 70, 60), cx + ex, base - 110, 4.5)
        spr.ellipse(screen, (10, 2, 16), cx - 40, base - 92, 80, 92)                      # dáng zombie
        spr.ellipse(screen, (10, 2, 16), cx - 22, base - 142, 44, 44)

        pillar_w = rx_o - rx_i
        for sx in (-1, 1):                                                                # hai trụ đá
            x0 = cx + sx * rx_i if sx > 0 else cx - rx_o
            spr.rrect(screen, (30, 24, 40), x0 - 3, spring - 4, pillar_w + 6, base - spring + 10, 4)
            spr.rrect(screen, stone, x0, spring - 2, pillar_w, base - spring + 4, 3)
            for yy in range(spring + 16, base, 26):
                pygame.draw.line(screen, stone_dk, (x0, yy), (x0 + pillar_w, yy), 2)
                off = pillar_w // 2 if (yy // 26) % 2 else pillar_w // 4
                pygame.draw.line(screen, stone_dk, (x0 + off, yy), (x0 + off, yy + 26), 2)
            pygame.draw.line(screen, stone_hi, (x0 + 2, spring), (x0 + 2, base), 3)
            spr.rrect(screen, stone_dk, x0 - 8, base - 10, pillar_w + 16, 14, 4)
        outer, inner = arc(rx_o, ry_o), arc(rx_i, ry_i, True)                             # vòm cổng
        spr.poly(screen, (30, 24, 40), [(a, b - 3) for a, b in outer] + inner)
        spr.poly(screen, stone, outer + inner)
        pygame.draw.lines(screen, stone_hi, False, [(int(a), int(b)) for a, b in outer], 3)
        for k in range(1, 12):                                                            # khe đá trên vòm
            a = math.pi + k / 12 * math.pi
            pygame.draw.line(screen, stone_dk, (int(cx + math.cos(a) * rx_i), int(spring + math.sin(a) * ry_i)),
                             (int(cx + math.cos(a) * rx_o), int(spring + math.sin(a) * ry_o)), 2)
        ky = spring - ry_o + 6                                                            # đá chốt khắc mặt trời
        spr.poly(screen, (30, 24, 40), [(cx - 24, ky - 4), (cx + 24, ky - 4), (cx + 17, ky + 46), (cx - 17, ky + 46)])
        spr.poly(screen, stone_hi, [(cx - 21, ky), (cx + 21, ky), (cx + 14, ky + 42), (cx - 14, ky + 42)])
        spr.circle(screen, GOLD_DK, cx, ky + 20, 12)
        spr.circle(screen, GOLD_HI, cx, ky + 20, 9)
        for k in range(8):
            a = k * math.pi / 4
            spr.line(screen, GOLD, (cx + math.cos(a) * 11, ky + 20 + math.sin(a) * 11), (cx + math.cos(a) * 16, ky + 20 + math.sin(a) * 16), 2)

        for sx in (-1, 1):                                                                # xích đã đứt, đung đưa
            sway = math.sin(t * 1.3 + sx) * 3
            x0 = cx + sx * (rx_i + 6)
            for k in range(6):
                spr.ellipse(screen, (40, 38, 46), x0 - 4 + sway * k / 6, spring + 8 + k * 9, 8, 11)
                spr.ellipse(screen, (140, 144, 158), x0 - 3 + sway * k / 6, spring + 9 + k * 9, 6, 9)
            spr.circle(screen, (200, 60, 50), x0 + sway, spring + 66, 3)

        themes.draw_lights(screen, [(cx - rx_o - 14, base - 120, "torch"), (cx + rx_o + 14, base - 120, "torch")], 70, t, {})

    # ---------------------------------------------------------------- HIỆU ỨNG
    def _sun(self, screen, t):
        sx, sy = SUN
        spr.blit_glow(screen, sx, sy, 330, (255, 214, 130), 120 + 20 * math.sin(t * 0.7))
        rays = pygame.Surface((W, H), pygame.SRCALPHA)
        for k in range(14):
            a = t * 0.07 + k * math.tau / 14
            pts = [(sx, sy), (sx + math.cos(a - 0.05) * 900, sy + math.sin(a - 0.05) * 900), (sx + math.cos(a + 0.05) * 900, sy + math.sin(a + 0.05) * 900)]
            pygame.draw.polygon(rays, (255, 232, 170, 30), [(int(x), int(y)) for x, y in pts])
        screen.blit(rays, (0, 0))
        spr.circle(screen, (255, 240, 190), sx, sy, 80)
        spr.circle(screen, (255, 252, 226), sx, sy, 62)

    def _fireworks(self, screen, age, dt):
        self.next_burst -= dt
        if self.next_burst <= 0:
            self.next_burst = random.uniform(0.7, 1.4)
            self.bursts.append([random.randint(130, W - 130), random.randint(90, 250), 0.0, random.choice(CONFETTI[:5])])
        for b in self.bursts:
            b[2] += dt
        self.bursts = [b for b in self.bursts if b[2] < 1.5]
        for x, y, a, col in self.bursts:
            k = a / 1.5
            r = 110 * (1 - (1 - k) ** 2)
            if k < 0.12:
                spr.blit_glow(screen, x, y, 70, (255, 255, 255), 200 * (1 - k / 0.12))
            for j in range(20):
                ang = j * math.tau / 20
                px, py = x + math.cos(ang) * r, y + math.sin(ang) * r + a * a * 34
                spr.alpha_circle(screen, (col[0], col[1], col[2], int(255 * (1 - k))), px, py, 3.4 * (1 - 0.5 * k))
                spr.alpha_circle(screen, (255, 255, 255, int(160 * (1 - k))), x + math.cos(ang) * r * 0.62, y + math.sin(ang) * r * 0.62 + a * a * 22, 2)

    def _confetti(self, screen, t, dt):
        for c in self.confetti:
            c[1] += c[2] * dt
            c[0] += math.sin(c[3] + t * c[6]) * 26 * dt
            if c[1] > H + 12:
                c[0], c[1] = random.random() * W, -12.0
            ang = t * c[6] + c[3]
            w, h = c[5], c[5] * 0.5
            ca, sa = math.cos(ang), math.sin(ang)
            pts = [(c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
            spr.poly(screen, c[4], pts)

    def _player(self, screen, t, age):
        e = _smooth(age / WALK_TIME)
        tile = 78 + 128 * e                                   # đi ra phía trước nên to dần
        foot_x, foot_y = GATE_X + 262 * e, GATE_BASE - 4 + 112 * e
        cy = foot_y - 17 * tile / 48.0
        p = self.player
        p.vx, p.vy = foot_x / tile - 0.5, cy / tile - 0.5
        p.moving = age < WALK_TIME
        p.fx, p.fy = (0, 1)
        spr.blit_glow(screen, foot_x + 40, cy - 10, tile * 0.9, (255, 210, 130), 70)       # ánh nắng viền sau lưng
        spr.draw_player(screen, p, t, tile)

    # ---------------------------------------------------------------- VẼ
    def _text(self, screen, font, s, color, x, y, align="center", shadow=True):
        s = T(s)
        img = font.render(s, True, color)
        if align == "center":
            x -= img.get_width() // 2
        elif align == "right":
            x -= img.get_width()
        if shadow:
            screen.blit(font.render(s, True, (0, 0, 0)), (x + 2, y + 2))
        screen.blit(img, (x, y))

    def _button(self, w, h, selected):
        key = (w, h, selected)
        if key not in self._btn:
            top, bot = ((120, 72, 24), (66, 34, 12)) if selected else ((52, 30, 40), (26, 14, 26))
            self._btn[key] = gradient_round_rect(w, h, top, bot, 14)
        return self._btn[key]

    def draw(self, screen, t, dt, stats):
        if self._sky is None:
            self._build_static()
        age = max(0.0, t - self.t0)
        screen.blit(self._sky, (0, 0))
        for x, y, ph, sz in self.stars:                       # sao mờ dần khi bình minh lên
            c = max(0, min(255, int((150 + 100 * math.sin(t * 1.5 + ph)) * (1 - y / 320))))
            if c > 30:
                pygame.draw.circle(screen, (c, c, min(255, c + 20)), (x, y), sz)
        self._sun(screen, t)
        screen.blit(self._land, (0, 0))
        spr.blit_glow(screen, SUN[0], SUN[1] + 30, 280, (255, 200, 120), 56)
        self._gate(screen, t)
        self._fireworks(screen, age, dt)
        self._player(screen, t, age)
        self._confetti(screen, t, dt)

        # ---- tiêu đề
        spr.blit_glow(screen, W // 2, 92, 300, (255, 210, 90), 70 + 20 * math.sin(t * 2))
        title = T("CHÚC MỪNG!")
        img = self.f["title"].render(title, True, GOLD_HI)
        black = self.f["title"].render(title, True, (60, 26, 8))
        x, y = W // 2 - img.get_width() // 2, 28
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-3, 3), (3, 3), (0, 7)):
            screen.blit(black, (x + ox, y + oy))
        screen.blit(img, (x, y))
        for k in range(7):                                    # lấp lánh quanh tiêu đề
            ph = (t * 0.9 + k * 0.37) % 1.0
            spr.star(screen, (255, 255, 255), x - 30 + k * (img.get_width() + 60) / 6, y + 20 + 60 * ((k * 0.61) % 1.0), 9 * math.sin(ph * math.pi))
        self._text(screen, self.f["big"], "Bạn đã PHÁ ĐẢO Zombie Maze!", (255, 244, 220), W // 2, 138)
        for sx in (-1, 1):
            gold_line(screen, [(W // 2 + sx * 250, 160), (W // 2 + sx * 400, 160)], 2)
            spr.circle(screen, GOLD, W // 2 + sx * 408, 160, 4)

        # ---- bảng thống kê (vàng kim)
        pr = pygame.Rect(W - 332, 196, 308, 178)
        panel = gradient_round_rect(pr.width, pr.height, (58, 22, 44), (26, 10, 26), 16)
        screen.blit(panel, pr.topleft)
        pygame.draw.rect(screen, GOLD_DK, pr, 4, border_radius=16)
        pygame.draw.rect(screen, GOLD, pr.inflate(-10, -10), 1, border_radius=12)
        self._text(screen, self.f["font"], "Thành tích của bạn", GOLD_HI, pr.centerx, pr.y + 10)
        self._text(screen, self.f["small"], f"Độ khó: {stats['diff']}", tuple(stats["diff_color"]), pr.x + 22, pr.y + 46, "left", shadow=False)
        self._text(screen, self.f["small"], f"Đã vượt qua: {stats['levels']} màn", (236, 226, 232), pr.x + 22, pr.y + 72, "left", shadow=False)
        self._text(screen, self.f["small"], f"Tổng thời gian: {stats['time']}", (236, 226, 232), pr.x + 22, pr.y + 98, "left", shadow=False)
        if stats.get("ranked", True):                           # kỷ lục (lưu trong zombie_maze_save.json)
            best, rank = stats.get("best"), stats.get("rank")
            if rank == 1:
                col = tuple(int(c * (0.8 + 0.2 * math.sin(t * 6))) for c in GOLD_HI)
                self._text(screen, self.f["small"], f"KỶ LỤC MỚI! Kỷ lục: {best}", col, pr.x + 22, pr.y + 124, "left", shadow=False)
            elif rank:
                self._text(screen, self.f["small"], f"Hạng {rank} trong top 5  ·  Kỷ lục: {best}", (236, 226, 232), pr.x + 22, pr.y + 124, "left", shadow=False)
            else:
                self._text(screen, self.f["small"], f"Kỷ lục: {best}" if best else "", (236, 226, 232), pr.x + 22, pr.y + 124, "left", shadow=False)
        else:
            self._text(screen, self.f["small"], "Không tính kỷ lục (đã đổi thuật toán AI)", (255, 150, 130), pr.x + 22, pr.y + 124, "left", shadow=False)
        spr.draw_coin(screen, pr.right - 88, pr.y + 56, 11)
        self._text(screen, self.f["mid"], f"{stats['gold']}", GOLD_HI, pr.right - 24, pr.y + 40, "right")

        # ---- nút
        self.rects = []
        for i, (label, act) in enumerate((("CHƠI LẠI", "again"), ("VỀ MENU", "menu"))):
            r = pygame.Rect(W - 332, 398 + i * 62, 308, 50)
            self.rects.append((r, act))
            selected = (i == self.sel)
            if selected:
                spr.blit_glow(screen, r.centerx, r.centery, 120, GOLD, 60 + 20 * math.sin(t * 5))
            screen.blit(self._button(r.width, r.height, selected), r.topleft)
            pygame.draw.rect(screen, GOLD_HI if selected else GOLD_DK, r, 3 if selected else 2, border_radius=14)
            self._text(screen, self.f["mid"], label, (255, 244, 214) if selected else (212, 196, 200), r.centerx, r.y + 9)
        self._text(screen, self.f["tiny"], "ENTER / R: chơi lại từ màn 1   ·   ESC: về menu   ·   chuột: bấm trực tiếp",
                   (255, 240, 220), W // 2, H - 26)
