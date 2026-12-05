"""
menu.py - Menu khởi đầu: CHƠI · ĐỘ KHÓ · THOÁT (có TIẾP TỤC khi đang chơi dở).

Nền là cảnh đêm có trăng, sao nhấp nháy, nghĩa địa và một con zombie đang rượt người chơi,
vẽ bằng chính các hàm vẽ nhân vật trong sprites.py. Điều khiển bằng phím hoặc chuột.

handle_key / handle_mouse trả về: "play" | "continue" | "quit" | None
"""
import math
import random
import types

import pygame

import sprites as spr
from config import WINDOW_H as H, WINDOW_W as W
from shop import GOLD, GOLD_DK, GOLD_HI, gold_line, gradient_round_rect
from sprites import T

BTN_W, BTN_H, BTN_GAP, BTN_TOP = 340, 54, 12, 262
CARD_COLORS = {"easy": ((74, 56, 26), (30, 22, 12)), "hard": ((74, 16, 28), (28, 6, 14)),
               "nightmare": ((56, 18, 86), (14, 6, 30))}


class MainMenu:
    def __init__(self, fonts, difficulties, keys_ui=None):
        self.f = fonts                      # dict: tiny, small, font, mid, big, title
        self.diffs = difficulties           # {"easy": {...}, "hard": {...}} (name, color, lines)
        self.page, self.sel = "main", 0
        self.diff = "easy"
        self.has_game = False
        self.records = {}                   # {độ khó: thời gian phá đảo nhanh nhất (giây) hoặc None}
        self.keys_ui = keys_ui              # KeySettings (màn cài đặt phím tắt), dùng chung với menu tạm dừng
        self.rects = []                     # [(Rect, hành động)] của trang đang hiển thị
        self._bg, self._btn = None, {}

        rng = random.Random(7)
        self.stars = [(rng.randint(0, W), rng.randint(0, 330), rng.random() * 6, rng.choice((1, 1, 2))) for _ in range(80)]
        self.embers = [[rng.random() * W, rng.random() * H, rng.uniform(14, 34), rng.random() * 6] for _ in range(28)]
        self.graves = [(rng.randint(10, W - 30), rng.randint(0, 2)) for _ in range(16)]
        self.player = types.SimpleNamespace(vx=0.0, vy=0.0, fx=1, fy=0, moving=True, speed_left=0,
                                            shield=False, torch=True)
        self.zombie = types.SimpleNamespace(vx=0.0, vy=0.0, fx=1, fy=0, moving=True, stun=0, flee=0, confused=False)

    # ---------------------------------------------------------------- LOGIC
    def items(self):
        its = []
        if self.has_game:
            its.append(("continue", "TIẾP TỤC"))
        its.append(("play", "CHƠI MỚI" if self.has_game else "CHƠI"))
        its.append(("difficulty", "ĐỘ KHÓ: " + self.diffs[self.diff]["name"].upper()))
        if self.keys_ui is not None:
            its.append(("keys", "CÀI ĐẶT PHÍM TẮT"))
        its.append(("quit", "THOÁT"))
        return its

    def set_records(self, records):
        self.records = dict(records)

    @staticmethod
    def _fmt(seconds):
        s = int(seconds)
        return f"{s // 60}:{s % 60:02d}"

    def _activate(self, action):
        if action == "difficulty":
            self.page = "difficulty"
            return None
        if action == "keys":
            self.page = "keys"
            self.keys_ui.open()
            return None
        return action

    def _toggle_diff(self, step):
        keys = list(self.diffs)
        self.diff = keys[(keys.index(self.diff) + step) % len(keys)]

    def handle_key(self, key):
        if self.page == "keys":
            if self.keys_ui.handle_key(key) == "back":
                self.page = "main"
            return None
        if self.page == "difficulty":
            if key in (pygame.K_LEFT, pygame.K_a):
                self._toggle_diff(-1)
            elif key in (pygame.K_RIGHT, pygame.K_d):
                self._toggle_diff(1)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE):
                self.page = "main"
            return None

        its = self.items()
        self.sel = min(self.sel, len(its) - 1)
        if key in (pygame.K_UP, pygame.K_w):
            self.sel = (self.sel - 1) % len(its)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.sel = (self.sel + 1) % len(its)
        elif key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d) and its[self.sel][0] == "difficulty":
            self._toggle_diff(1 if key in (pygame.K_RIGHT, pygame.K_d) else -1)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            return self._activate(its[self.sel][0])
        elif key == pygame.K_ESCAPE and self.has_game:
            return "continue"
        return None

    def handle_mouse(self, pos, click):
        if self.page == "keys":
            if self.keys_ui.handle_mouse(pos, click) == "back":
                self.page = "main"
            return None
        for rect, act in self.rects:
            if not rect.collidepoint(pos):
                continue
            kind = act[0]
            if kind == "item":
                self.sel = act[1]
                if click:
                    return self._activate(self.items()[act[1]][0])
            elif kind == "diff" and click:
                self.diff = act[1]
            elif kind == "back" and click:
                self.page = "main"
            return None
        return None

    # ---------------------------------------------------------------- VẼ
    def _build_bg(self):
        bg = pygame.Surface((W, H))
        for y in range(H):
            k = y / H
            col = (int(8 + 40 * k ** 2), int(4 + 8 * k ** 2), int(18 + 14 * k))
            pygame.draw.line(bg, col, (0, y), (W, y))
        self._bg = bg

    def _background(self, screen, t, dt):
        if self._bg is None:
            self._build_bg()
        screen.blit(self._bg, (0, 0))
        for x, y, ph, sz in self.stars:
            c = max(40, min(255, int(150 + 100 * math.sin(t * 1.6 + ph))))
            pygame.draw.circle(screen, (c, c, min(255, c + 20)), (x, y), sz)

        mx = W - 170                                                                              # trăng
        spr.blit_glow(screen, mx, 150, 190, (255, 232, 180), 80 + 14 * math.sin(t * 0.8))
        spr.circle(screen, (250, 238, 212), mx, 150, 56)
        for ox, oy, r in ((-18, -12, 11), (16, 10, 14), (-6, 24, 7), (24, -22, 6)):
            spr.circle(screen, (232, 218, 188), mx + ox, 150 + oy, r)

        ridge = [(0, H)] + [(x, 560 + 26 * math.sin(x * 0.011) + 14 * math.sin(x * 0.031 + 1)) for x in range(0, W + 40, 40)] + [(W, H)]
        spr.poly(screen, (20, 10, 24), ridge)
        for i, (gx, kind) in enumerate(self.graves):                                              # bia mộ đen
            gy = 640 + (i % 3) * 8
            col = (12, 6, 16)
            spr.rrect(screen, col, gx, gy - 38, 26, 44, 10)
            if kind == 1:
                spr.rrect(screen, col, gx + 10, gy - 70, 6, 36)
                spr.rrect(screen, col, gx + 1, gy - 58, 24, 6)
        for i in range(4):                                                                         # sương
            x = W * (((i * 0.31 + t * 0.012) % 1.4) - 0.2)
            spr.blit_glow(screen, x, 560 + 30 * i, 260, (190, 170, 210), 38)

    def _actors(self, screen, t):
        tile = 120
        cy = 690 - 17 * tile / 48.0
        z, p = self.zombie, self.player
        zx, px = W * 0.31 + 16 * math.sin(t * 1.1), W * 0.68 + 6 * math.sin(t * 2.3)
        z.vx, z.vy = zx / tile - 0.5, cy / tile - 0.5
        p.vx, p.vy = px / tile - 0.5, cy / tile - 0.5
        spr.draw_zombie(screen, z, t, tile, True)
        spr.draw_player(screen, p, t, tile)
        pygame.draw.line(screen, (30, 14, 34), (0, 692), (W, 692), 3)
        pygame.draw.rect(screen, (8, 4, 10), (0, 693, W, H - 693))

    def _embers(self, screen, dt):
        for e in self.embers:
            e[1] -= e[2] * dt
            e[0] += math.sin(e[3] + e[1] * 0.02) * 12 * dt
            if e[1] < -10:
                e[0], e[1] = random.random() * W, H + 10
            spr.alpha_circle(screen, (255, 150, 60, 150), e[0], e[1], 2)

    def _button(self, w, h, selected):
        key = (w, h, selected)
        if key not in self._btn:
            top, bot = ((100, 34, 56), (54, 16, 36)) if selected else ((52, 18, 40), (28, 10, 28))
            self._btn[key] = gradient_round_rect(w, h, top, bot, 16)
        return self._btn[key]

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

    def _title(self, screen, t):
        spr.blit_glow(screen, W // 2, 108, 330, (220, 30, 44), 66 + 26 * math.sin(t * 3))
        flick = 0.55 if (int(t * 9) * 7919) % 17 == 0 else 1.0
        color = tuple(int(c * flick) for c in (206, 30, 42))
        txt = T("ZOMBIE MAZE")
        img = self.f["title"].render(txt, True, color)
        x, y = W // 2 - img.get_width() // 2, 54
        black = self.f["title"].render(txt, True, (0, 0, 0))
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-3, -3), (3, 3), (-3, 3), (3, -3), (0, 7)):
            screen.blit(black, (x + ox, y + oy))
        screen.blit(img, (x, y))
        hi = self.f["title"].render(txt, True, tuple(int(c * flick) for c in (255, 96, 86)))
        hi.set_alpha(90)
        screen.blit(hi, (x - 1, y - 2))
        self._text(screen, self.f["font"], "Mê cung  ·  Tiếng chân  ·  Chìa khóa", GOLD_HI, W // 2, 172)
        for sx in (-1, 1):
            gold_line(screen, [(W // 2 + sx * 190, 184), (W // 2 + sx * 330, 184)], 2)
            spr.circle(screen, GOLD, W // 2 + sx * 336, 184, 4)

    def draw(self, screen, t, dt):
        self.rects = []
        self._background(screen, t, dt)
        self._actors(screen, t)
        self._embers(screen, dt)
        if self.page == "main":
            self._title(screen, t)
            self._draw_main(screen, t)
        elif self.page == "keys":
            self.keys_ui.draw(screen, t)
        else:
            self._draw_difficulty(screen, t)

    def _draw_main(self, screen, t):
        its = self.items()
        self.sel = min(self.sel, len(its) - 1)
        for i, (action, label) in enumerate(its):
            r = pygame.Rect(W // 2 - BTN_W // 2, BTN_TOP + i * (BTN_H + BTN_GAP), BTN_W, BTN_H)
            self.rects.append((r, ("item", i)))
            selected = i == self.sel
            if selected:
                spr.blit_glow(screen, r.centerx, r.centery, 150, GOLD, 52 + 18 * math.sin(t * 5))
            screen.blit(self._button(r.width, r.height, selected), r.topleft)
            pygame.draw.rect(screen, GOLD_HI if selected else GOLD_DK, r, 3 if selected else 2, border_radius=16)
            color = (255, 244, 214) if selected else (206, 186, 190)
            if action == "difficulty":
                color = tuple(self.diffs[self.diff]["color"])
            self._text(screen, self.f["mid"], label, color, r.centerx, r.y + 9)
            if selected:                                                  # mũi tên vàng hai bên
                for sx in (-1, 1):
                    cx = r.centerx + sx * (BTN_W // 2 + 22 + 3 * math.sin(t * 6))
                    spr.poly(screen, GOLD, [(cx + sx * -8, r.centery - 9), (cx + sx * -8, r.centery + 9), (cx + sx * 6, r.centery)])
                if action == "difficulty":
                    self._text(screen, self.f["tiny"], "A/D hoặc mũi tên trái/phải để đổi", (190, 170, 180), r.centerx, r.bottom - 15, shadow=False)
        self._text(screen, self.f["tiny"], "W/S hoặc mũi tên lên/xuống: chọn  ·  ENTER: xác nhận  ·  chuột: bấm trực tiếp",
                   (176, 160, 176), W // 2, 12, shadow=False)

    def _icon(self, screen, key, cx, cy, t):
        if key == "easy":                                                 # mặt trời / đèn sáng
            spr.blit_glow(screen, cx, cy, 80, (255, 214, 90), 110)
            for k in range(12):
                a = k * math.pi / 6 + t * 0.4
                spr.line(screen, (255, 220, 110), (cx + math.cos(a) * 34, cy + math.sin(a) * 34),
                         (cx + math.cos(a) * 46, cy + math.sin(a) * 46), 4)
            spr.circle(screen, (255, 214, 90), cx, cy, 28)
            spr.circle(screen, (255, 240, 170), cx - 7, cy - 8, 9)
        elif key == "nightmare":                                          # đầu lâu trong quầng tím đỏ
            spr.blit_glow(screen, cx, cy, 100, (170, 40, 220), 90 + 30 * math.sin(t * 3))
            spr.circle(screen, (10, 4, 14), cx, cy - 4, 33)
            spr.circle(screen, (226, 220, 232), cx, cy - 5, 29)
            spr.rrect(screen, (226, 220, 232), cx - 15, cy + 12, 30, 20, 6)
            for sx in (-1, 1):
                spr.circle(screen, (16, 6, 22), cx + sx * 11, cy - 6, 9)
                spr.blit_glow(screen, cx + sx * 11, cy - 6, 14, (255, 40, 60), 160)
                spr.circle(screen, (255, 60, 70), cx + sx * 11, cy - 6, 3)
            spr.poly(screen, (16, 6, 22), [(cx, cy + 2), (cx - 4, cy + 10), (cx + 4, cy + 10)])
            for k in range(-2, 3):
                pygame.draw.line(screen, (60, 50, 70), (cx + k * 6, cy + 18), (cx + k * 6, cy + 31), 2)
        else:                                                             # con mắt trong bóng tối
            spr.blit_glow(screen, cx, cy, 90, (220, 30, 40), 100 + 30 * math.sin(t * 3))
            spr.ellipse(screen, (10, 4, 8), cx - 46, cy - 26, 92, 52)
            spr.ellipse(screen, (232, 220, 210), cx - 40, cy - 21, 80, 42)
            spr.circle(screen, (200, 24, 36), cx + 4 * math.sin(t * 1.4), cy, 17)
            spr.ellipse(screen, (10, 0, 4), cx - 3 + 4 * math.sin(t * 1.4), cy - 15, 7, 30)

    def _draw_difficulty(self, screen, t):
        self._text(screen, self.f["big"], "CHỌN ĐỘ KHÓ", GOLD_HI, W // 2, 54)
        for sx in (-1, 1):
            gold_line(screen, [(W // 2 + sx * 180, 100), (W // 2 + sx * 380, 100)], 2)
        n = len(self.diffs)
        cw, ch, gap, y0 = 340, 500, 26, 108
        x_start = W // 2 - (n * cw + (n - 1) * gap) // 2
        for i, key in enumerate(self.diffs):
            r = pygame.Rect(x_start + i * (cw + gap), y0, cw, ch)
            self.rects.append((r, ("diff", key)))
            info, selected = self.diffs[key], key == self.diff
            if selected:
                spr.blit_glow(screen, r.centerx, r.centery, 230, tuple(info["color"]), 46 + 16 * math.sin(t * 4))
            top_c, bot_c = CARD_COLORS.get(key, CARD_COLORS["easy"])
            card = gradient_round_rect(cw, ch, top_c, bot_c, 20)
            screen.blit(card, r.topleft)
            pygame.draw.rect(screen, GOLD_HI if selected else GOLD_DK, r, 4 if selected else 2, border_radius=20)
            self._icon(screen, key, r.centerx, r.y + 70, t)
            self._text(screen, self.f["big"], info["name"].upper(), tuple(info["color"]), r.centerx, r.y + 116)
            yy = r.y + 172
            for line in info["lines"]:
                words, cur, wrapped = T(line).split(), "", []
                for wd in words:
                    test = (cur + " " + wd).strip()
                    if self.f["small"].size(test)[0] <= cw - 52 or not cur:
                        cur = test
                    else:
                        wrapped.append(cur)
                        cur = wd
                wrapped.append(cur)
                spr.circle(screen, GOLD, r.x + 24, yy + 10, 3)
                for ln in wrapped:
                    self._text(screen, self.f["small"], ln, (232, 222, 226), r.x + 38, yy, "left", shadow=False)
                    yy += 22
                yy += 8
            best = self.records.get(key)
            self._text(screen, self.f["small"], f"Kỷ lục: {self._fmt(best)}" if best is not None else "Chưa có kỷ lục",
                       GOLD_HI if best is not None else (150, 136, 150), r.centerx, r.bottom - 84, shadow=False)
            if selected:
                tag = gradient_round_rect(150, 34, (252, 214, 100), (180, 126, 30), 12)
                screen.blit(tag, (r.centerx - 75, r.bottom - 52))
                pygame.draw.rect(screen, GOLD_DK, (r.centerx - 75, r.bottom - 52, 150, 34), 2, border_radius=12)
                self._text(screen, self.f["small"], "ĐANG CHỌN", (86, 34, 12), r.centerx, r.bottom - 46, shadow=False)
            else:
                self._text(screen, self.f["small"], "Bấm để chọn", (170, 156, 168), r.centerx, r.bottom - 46, shadow=False)

        back = pygame.Rect(W // 2 - 110, y0 + ch + 14, 220, 50)
        self.rects.append((back, ("back",)))
        screen.blit(self._button(back.width, back.height, False), back.topleft)
        pygame.draw.rect(screen, GOLD_DK, back, 2, border_radius=16)
        self._text(screen, self.f["mid"], "QUAY LẠI", (232, 214, 200), back.centerx, back.y + 8)
        self._text(screen, self.f["tiny"], "A/D hoặc mũi tên trái/phải: đổi  ·  ENTER/ESC: quay lại  ·  độ khó áp dụng khi bắt đầu ván mới",
                   (176, 160, 176), W // 2, 12, shadow=False)
