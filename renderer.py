"""
renderer.py - Hiệu ứng hạt (Effects), Renderer (bản đồ, bóng tối, đèn xuyên thấu, hạt vàng, thanh trạng thái, thông báo)
và process_events (sự kiện logic -> hiệu ứng + âm thanh + thông báo).
"""
import math
import random

import pygame

import sprites as spr
import themes
from config import *
from keybinds import KeyBindings
from search import ALGORITHM_NOTES
from shop import GOLD, GOLD_DK, GOLD_HI, gold_line, gradient_round_rect, spiral_pts

# ---------------------------------------------------------------- HIỆU ỨNG
class Effects:
    """Hạt, chữ bay, vòng sóng, rương mở... (tọa độ: pixel trong world)."""

    def __init__(self):
        self.particles, self.texts, self.rings, self.ripples = [], [], [], []
        self.floaters, self.opened = [], {}

    def burst(self, x, y, color, n=14, speed=70, life=0.65, size=3.0):
        for _ in range(n):
            a, s = random.uniform(0, math.tau), random.uniform(0.3, 1.0) * speed
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s - 25, life, life, color, size])

    def text(self, x, y, s, color):
        self.texts.append([x, y, s, color, 1.1, 1.1])

    def ring(self, x, y, color, max_r, alpha=220, width=3, life=0.55):
        self.rings.append([x, y, color, max_r, 0.0, life, alpha, width])

    def ripple(self, x, y):
        self.ripples.append([x, y, 0.0, 2.2])

    def floater(self, x, y, kind, size):
        self.floaters.append([x, y, kind, size, 0.0, 1.1])

    def update(self, dt):
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 110 * dt
            p[4] -= dt
        for t in self.texts:
            t[1] -= 28 * dt
            t[4] -= dt
        for r in self.rings:
            r[4] += dt
        for r in self.ripples:
            r[2] += dt
        for f in self.floaters:
            f[4] += dt
        for cell in self.opened:
            self.opened[cell] += dt
        self.particles = [p for p in self.particles if p[4] > 0]
        self.texts = [t for t in self.texts if t[4] > 0]
        self.rings = [r for r in self.rings if r[4] < r[5]]
        self.ripples = [r for r in self.ripples if r[2] < r[3]]
        self.floaters = [f for f in self.floaters if f[4] < f[5]]

    def draw_opened(self, world, tile, ls):
        for (x, y), age in self.opened.items():
            if ls.dark and (x, y) not in ls.explored:
                continue
            spr.draw_chest_open(world, x, y, tile, min(1.0, age / 0.3), max(0.0, 1.0 - age / 1.3))

    def draw(self, world, font):
        for x, y, kind, size, age, life in self.floaters:
            k = age / life
            cy = y - 38 * k
            s = size * (1.0 - 0.6 * max(0.0, (k - 0.7) / 0.3))
            if kind == "coin":
                spr.draw_coin(world, x, cy, s * 0.32)
            else:
                spr.draw_item_icon(world, kind, x, cy, s)
        for x, y, vx, vy, life, mx, color, size in self.particles:
            spr.alpha_circle(world, (color[0], color[1], color[2], int(255 * life / mx)), x, y, size)
        for x, y, color, max_r, age, mx, alpha, width in self.rings:
            k = age / mx
            spr.alpha_circle(world, (color[0], color[1], color[2], int(alpha * (1 - k))), x, y,
                             max_r * (0.2 + 0.8 * k), width)
        for x, y, s, color, life, mx in self.texts:
            img = font.render(T(s), True, color)
            img.set_alpha(int(255 * min(1.0, life / (mx * 0.5))))
            world.blit(img, (int(x - img.get_width() / 2), int(y)))

    def draw_ripples(self, world, tile):
        """Một vòng sóng đỏ chậm và mờ (không nháy)."""
        for x, y, age, mx in self.ripples:
            k = age / mx
            fade = (1 - k) ** 1.4
            spr.alpha_circle(world, (225, 50, 50, int(120 * fade)), x, y, tile * (0.3 + 3.2 * k), 3)
            spr.alpha_circle(world, (255, 90, 90, int(150 * fade)), x, y, tile * 0.14)


# ---------------------------------------------------------------- HIỂN THỊ
FONT_NAMES = "segoeui,arial,tahoma,dejavusans,helvetica,freesans"
SLOT_X0, SLOT_W, SLOT_GAP = 224 + (WINDOW_W - 960) // 2, 48, 3         # cụm ô vật phẩm căn giữa dần khi màn hình rộng hơn


def make_font(size, bold=False):
    return pygame.font.SysFont(FONT_NAMES, size, bold=bold)


class Renderer:
    def __init__(self, screen, bindings=None):
        self.screen = screen
        self.keys = bindings or KeyBindings()          # phím tắt hiện hành (để ghi đúng tên phím trên giao diện)
        self.present = None                            # hàm đưa canvas lên màn hình (Display.present); None = pygame.display.flip
        self.tiny, self.small, self.font = make_font(15), make_font(17), make_font(21)
        self.mid, self.big = make_font(30, True), make_font(62, True)
        self.tile = MAX_TILE
        self.bar_bg = self._build_bar()
        self.toasts, self.shake, self.flash, self.heart_break = [], 0.0, None, 0.0
        self._toast_bg = {}
        self.lit_mask, self._beams_drawn, self.beam_flare = None, 0, None       # các chùm đèn xuyên thấu (cố định)
        self.pellet_frames, self.search_tint, self.gold_flash = None, None, 0.0

    def fonts(self):
        return {"tiny": self.tiny, "small": self.small, "font": self.font, "mid": self.mid,
                "big": make_font(40, True), "title": make_font(92, True)}

    def _build_bar(self):
        """Thanh trang bị phía trên: nền chuyển màu + viền vàng kim."""
        bar = pygame.Surface((WINDOW_W, TOP_H))
        for y in range(TOP_H):
            k = y / TOP_H
            pygame.draw.line(bar, (int(44 - 20 * k), int(32 - 14 * k), int(52 - 24 * k)), (0, y), (WINDOW_W, y))
        pygame.draw.line(bar, GOLD_DK, (0, TOP_H - 2), (WINDOW_W, TOP_H - 2), 3)
        pygame.draw.line(bar, GOLD, (0, TOP_H - 4), (WINDOW_W, TOP_H - 4), 1)
        for x in (0, WINDOW_W):
            spr.poly(bar, GOLD, [(x - 14, TOP_H - 3), (x, TOP_H - 17), (x + 14, TOP_H - 3)])
        for x in range(60, WINDOW_W, 120):
            spr.poly(bar, GOLD_DK, [(x - 5, TOP_H - 3), (x, TOP_H - 9), (x + 5, TOP_H - 3), (x, TOP_H + 2)])
        return bar

    def prepare(self, ls):
        """Dựng các bề mặt tĩnh cho một màn (gọi khi bắt đầu/chơi lại màn)."""
        g = ls.grid
        self.tile = max(24, min(MAX_TILE, WINDOW_W // g.cols, MAP_H // g.rows))
        self.theme = themes.THEMES[ls.cfg["theme"]]
        self.map_surface, self.lights = themes.build_map_surface(g, self.tile, ls.cfg["theme"], ls.seed)
        self.world = pygame.Surface(self.map_surface.get_size())
        self.vignette = themes.build_vignette(self.world.get_size())
        self.lit_mask = pygame.Surface(self.world.get_size(), pygame.SRCALPHA)      # vùng đã được đèn xuyên thấu chiếu sáng
        self._beams_drawn, self.beam_flare = 0, None
        self.pellet_frames = spr.build_pellet_frames(self.tile)
        self.search_tint = pygame.Surface((self.tile, self.tile), pygame.SRCALPHA)
        self.search_tint.fill((90, 170, 255, 70))
        w, h = self.world.get_size()
        self.ox, self.oy = (WINDOW_W - w) // 2, TOP_H + (MAP_H - h) // 2

    # ---- tiện ích chữ
    def text(self, font, s, color, x, y, align="left", shadow=True):
        s = T(s)
        img = font.render(s, True, color)
        if align == "center":
            x -= img.get_width() // 2
        elif align == "right":
            x -= img.get_width()
        if shadow:
            self.screen.blit(font.render(s, True, (0, 0, 0)), (x + 2, y + 2))
        self.screen.blit(img, (x, y))

    def draw_loading(self, index):
        self.screen.fill((10, 8, 14))
        self.text(self.mid, f"Đang tạo mê cung cho màn {index + 1}...", (230, 230, 240),
                  WINDOW_W // 2, WINDOW_H // 2 - 16, "center")
        (self.present or pygame.display.flip)()
        pygame.event.pump()

    # ---- thông báo (toast), rung màn hình, loé đỏ
    def add_toast(self, title, sub, icon, color=GOLD_HI, life=2.8):
        self.toasts.append({"title": title, "sub": sub, "icon": icon, "color": color, "age": 0.0, "life": life})
        self.toasts = self.toasts[-3:]

    def update_ui(self, dt):
        for ts in self.toasts:
            ts["age"] += dt
        self.toasts = [ts for ts in self.toasts if ts["age"] < ts["life"]]
        self.shake = max(0.0, self.shake - dt * 2.4)
        self.heart_break = max(0.0, self.heart_break - dt)
        self.gold_flash = max(0.0, self.gold_flash - dt)
        if self.beam_flare:
            self.beam_flare[1] += dt
            if self.beam_flare[1] > 0.7:
                self.beam_flare = None
        if self.flash:
            self.flash[4] += dt
            if self.flash[4] >= self.flash[5]:
                self.flash = None

    def draw_toasts(self, t):
        """Thông báo KHÔNG che map: hiện thành một dải trượt lên ngay trên thanh dưới cùng (thay chỗ thanh trạng thái
        trong vài giây). Chỉ hiện thông báo mới nhất."""
        if not self.toasts:
            return
        ts = self.toasts[-1]
        age, life = ts["age"], ts["life"]
        k_in, k_out = min(1.0, age / 0.25), min(1.0, (life - age) / 0.4)
        alpha = max(0.0, min(k_in, k_out))
        h = BOTTOM_H
        if (WINDOW_W, h) not in self._toast_bg:
            self._toast_bg[(WINDOW_W, h)] = gradient_round_rect(WINDOW_W, h, (86, 30, 58), (40, 14, 34), 0)
        surf = pygame.Surface((WINDOW_W, h), pygame.SRCALPHA)
        surf.blit(self._toast_bg[(WINDOW_W, h)], (0, 0))
        pygame.draw.line(surf, GOLD_DK, (0, 0), (WINDOW_W, 0), 3)
        pygame.draw.line(surf, GOLD, (0, 2), (WINDOW_W, 2), 1)
        cy = h // 2 + 1
        spr.blit_glow(surf, 44, cy, 34, ts["color"], 140 + 40 * math.sin(t * 5))
        if ts["icon"] == "heart":
            spr.draw_heart(surf, 44, cy + 1, 28, "full", t)
        else:
            spr.draw_item_icon(surf, ts["icon"], 44, cy, 32)
        title = T(ts["title"])
        surf.blit(self.font.render(title, True, (0, 0, 0)), (78, 9))
        surf.blit(self.font.render(title, True, ts["color"]), (77, 8))
        tw = self.font.size(title)[0]
        surf.blit(self.small.render(T(ts["sub"]), True, (240, 230, 236)), (77 + tw + 22, 12))
        surf.set_alpha(int(255 * alpha))
        self.screen.blit(surf, (0, WINDOW_H - h + int(h * (1 - k_in) ** 3)))

    def draw_flash(self):
        if not self.flash:
            return
        r, g, b, a, age, life = self.flash
        veil = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
        veil.fill((r, g, b, int(a * (1 - age / life) ** 1.5)))
        self.screen.blit(veil, (0, 0))

    def draw_cutscene(self, ls, cs, t):
        """Cắt cảnh Trường Sinh Linh Giá: ánh sáng tụ lại, loé trắng, nổ tung."""
        p, tile = ls.player, self.tile
        px, py = self.ox + (p.vx + 0.5) * tile, self.oy + (p.vy + 0.5) * tile - 6
        age = cs.age
        veil = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
        if age < cs.BOOM_AT:
            k = age / cs.BOOM_AT
            veil.fill((10, 4, 24, int(160 * k)))
            for j in range(8):                                                    # các tia sáng quay
                a = age * 2.6 + j * math.tau / 8
                pts = [(px, py), (px + math.cos(a - 0.08) * 700, py + math.sin(a - 0.08) * 700),
                       (px + math.cos(a + 0.08) * 700, py + math.sin(a + 0.08) * 700)]
                pygame.draw.polygon(veil, (255, 240, 255, int(70 * k)), [(int(x), int(y)) for x, y in pts])
            spr.blit_glow(veil, px, py, 60 + 300 * k, (190, 140, 255), 90 + 130 * k)
            spr.blit_glow(veil, px, py, 40 + 170 * k, (255, 246, 220), 120 + 130 * k)
            for j in range(18):                                                   # tia sáng bị hút vào người chơi
                a = age * 3.0 + j * math.tau / 18
                rad = (1 - k) ** 1.4 * 300 + 16
                spr.alpha_circle(veil, (255, 232, 255, int(110 + 140 * k)), px + math.cos(a) * rad, py + math.sin(a) * rad, 3.4)
            ramp = cs.BOOM_AT - 0.14
            if age > ramp:                                                        # trắng dần ngay trước vụ nổ
                veil.fill((255, 252, 255, int(255 * (age - ramp) / 0.14)))
        else:
            a = age - cs.BOOM_AT
            if a < 0.6:
                veil.fill((255, 252, 255, int(255 * (1 - a / 0.6) ** 1.3)))
            for spd, col, wd in ((1150, (255, 255, 255), 12), (820, (205, 150, 255), 7), (520, (255, 220, 140), 4)):
                r, al = a * spd, int(230 * max(0.0, 1 - a / 0.95))
                if al > 0 and r > 2:
                    pygame.draw.circle(veil, (col[0], col[1], col[2], al), (int(px), int(py)), int(r), wd)
        self.screen.blit(veil, (0, 0))
        if age < cs.BOOM_AT + 0.35:
            title = T("TRƯỜNG SINH LINH GIÁ!")
            img = self.big.render(title, True, (255, 236, 170))
            img.set_alpha(int(255 * min(1.0, age / 0.25) * (1.0 if age < cs.BOOM_AT else max(0.0, 1 - (age - cs.BOOM_AT) / 0.35))))
            self.screen.blit(img, (WINDOW_W // 2 - img.get_width() // 2, TOP_H + 40))

    # ---- cảnh chơi
    def draw_scene(self, ls, fx, t, show_scent, show_search=False):
        w, tile, g, th = self.world, self.tile, ls.grid, self.theme
        p, z = ls.player, ls.zombie
        w.blit(self.map_surface, (0, 0))
        if self.lights and not ls.dark:
            themes.draw_lights(w, self.lights, tile, t, th)

        if not ls.dark or g.exit_pos in ls.explored:
            spr.draw_exit(w, g.exit_pos, tile, t, ls.exit_open)
        if g.npc_pos:
            spr.draw_npc(w, g.npc_pos, tile, t, ls.near_npc())
        for (x, y) in ls.rubble:
            if not ls.dark or (x, y) in ls.explored:
                spr.draw_rubble(w, x, y, tile)
        for (x, y) in ls.traps:
            if not ls.dark or (x, y) in ls.explored:
                spr.draw_trap(w, x, y, tile, t)
        if ls.pellets:                                        # hạt vàng lơ lửng trên sàn: đồng xoay, nhấp nhô nhẹ, có bóng
            frames, shadow = self.pellet_frames
            u, n = tile / 48.0, len(frames)
            for (x, y) in ls.pellets:
                if ls.dark and (x, y) not in ls.explored:
                    continue
                pcx0, pcy0 = (x + 0.5) * tile, (y + 0.5) * tile
                img = frames[int(t * 7 + x * 0.9 + y * 1.7) % n]
                bob = math.sin(t * 3 + x * 0.7 + y * 1.1) * 2.2 * u
                w.blit(shadow, (int(pcx0 - shadow.get_width() / 2), int(pcy0 + 8 * u)))
                w.blit(img, (int(pcx0 - img.get_width() / 2), int(pcy0 - img.get_height() / 2 - 3 * u + bob)))
        fx.draw_opened(w, tile, ls)
        for (x, y) in ls.items:                               # rương chưa mở (không lộ bên trong có gì)
            if not ls.dark or (x, y) in ls.explored:
                spr.draw_pickup(w, "chest", x, y, tile, t)

        pcx, pcy = (p.vx + 0.5) * tile, (p.vy + 0.5) * tile
        if p.priest_t > 0 and not ls.cutscene:                 # vòng hào quang thánh (phạm vi làm zombie hoảng sợ)
            spr.draw_holy_aura(w, pcx, pcy + 8, HOLY_AURA_RADIUS * tile, t, min(1.0, p.priest_t / 0.6, (HOLY_TIME - p.priest_t) / 0.3 + 0.2))
        if show_scent and not ls.dark and z and z.result and not ls.cutscene and z.result.path:
            pts = [(z.vx, z.vy)] + list(z.result.path[1:-1]) + [(p.vx, p.vy)]
            spr.draw_scent_trail(w, pts, tile, t)               # làn hương mùi máu dẫn từ zombie tới bạn

        actors = [("p", p.vy)]
        if ls.zombie_in_light():
            actors.append(("z", z.vy))
        threat = bool(z) and z.dist_to(p) <= 2.5
        for kind, _ in sorted(actors, key=lambda e: e[1]):
            if kind == "p":
                if p.cloak_t > 0:
                    spr.draw_player_cloaked(w, p, t, tile)
                elif p.ghost_t > 0:
                    spr.draw_player_ghost(w, p, t, tile)
                else:
                    spr.draw_player(w, p, t, tile)
                spr.draw_stamina_pip(w, pcx, pcy, tile, p.stamina, p.exhausted, t)
                if p.transform_t > 0:
                    spr.draw_transform_fx(w, pcx, pcy, tile, 1 - p.transform_t / TRANSFORM_TIME)
            else:
                spr.draw_zombie_full(w, z, t, tile, threat)

        fx.draw(w, self.small)
        if not ls.dark:
            themes.draw_ambient(w, tile, t, th)
            themes.draw_ambient_extra(w, tile, t, th)
        w.blit(self.vignette, (0, 0))

        if ls.dark:
            self._draw_darkness(ls, t)
            pulse = math.sin(t * 2.4)
            ex, ey = (g.exit_pos[0] + 0.5) * tile, (g.exit_pos[1] + 0.5) * tile
            if g.exit_pos not in ls.visible:              # ánh sáng cửa thoát le lói từ xa
                spr.blit_glow(w, ex, ey, tile * 1.5, (255, 215, 90) if ls.exit_open else (255, 80, 70), 80 + 25 * pulse)
            for (x, y) in ls.items:                       # rương chưa mở lấp lánh từ xa
                if (x, y) not in ls.visible:
                    spr.blit_glow(w, (x + 0.5) * tile, (y + 0.5) * tile, tile * 1.0, (255, 215, 90), 70 + 25 * pulse)
            fx.draw_ripples(w, tile)

        if show_search and z and z.result and not ls.cutscene:          # chế độ debug: các ô thuật toán đã duyệt + đường đi
            spr.draw_search_overlay(w, z.result, tile, self.search_tint)

        self.screen.fill(th["bg"])
        s = int(7 * self.shake)                           # rung màn hình khi bị bắt / linh giá nổ / khoan tường
        ox, oy = (self.ox + random.randint(-s, s), self.oy + random.randint(-s, s)) if s else (self.ox, self.oy)
        self.screen.blit(w, (ox, oy))

    def _draw_darkness(self, ls, t):
        g, p = ls.grid, ls.player
        lm = pygame.Surface((g.cols, g.rows), pygame.SRCALPHA)
        lm.fill((0, 0, 0, 250))
        for (x, y) in ls.explored:                           # vùng đã đi qua: nhớ mờ mờ
            lm.set_at((x, y), (0, 0, 0, 175))
        radius = ls.light_radius * (1 + 0.012 * math.sin(t * 2.2))        # đèn pin gần như không chập chờn
        for (x, y) in ls.visible:
            k = min(1.0, math.hypot(x - p.vx, y - p.vy) / (radius * 1.12))
            lm.set_at((x, y), (0, 0, 0, min(175, int(14 + 200 * k ** 2.2))))
        dark = pygame.transform.smoothscale(lm, self.world.get_size())
        while self._beams_drawn < len(ls.beams):             # chùm đèn xuyên thấu mới bật: vẽ vào mặt nạ sáng vĩnh viễn
            self._add_beam(ls.beams[self._beams_drawn])
            self._beams_drawn += 1
        if self._beams_drawn:                                # khoét bóng tối: vùng được chiếu sáng trưng như màn thường
            dark.blit(self.lit_mask, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
        self.world.blit(dark, (0, 0))
        if self.beam_flare:                                  # loé sáng ngắn lúc vừa bật đèn
            img, age = self.beam_flare
            img.set_alpha(int(170 * max(0.0, 1 - age / 0.7)))
            self.world.blit(img, (0, 0))

    def _add_beam(self, beam):
        """Chùm sáng hình quạt 30 độ từ vị trí bật đèn, kéo dài quá rìa map (xuyên cả tường), mép mờ nhẹ."""
        bx, by, ang = beam
        tile = self.tile
        w, h = self.world.get_size()
        tmp = pygame.Surface((w, h), pygame.SRCALPHA)
        ox, oy = (bx + 0.5) * tile, (by + 0.5) * tile
        length = math.hypot(w, h) + 60
        for wf, af in ((1.25, 0.12), (1.12, 0.35), (1.0, 0.65), (0.9, 0.9), (0.78, 1.0)):
            a = FLASH_HALF_ANGLE * wf
            pts = [(ox, oy), (ox + length * math.cos(ang - a), oy + length * math.sin(ang - a)),
                   (ox + length * math.cos(ang + a), oy + length * math.sin(ang + a))]
            pygame.draw.polygon(tmp, (255, 255, 255, int(255 * af)), [(int(x), int(y)) for x, y in pts])
        self.lit_mask.blit(tmp, (0, 0), special_flags=pygame.BLEND_RGBA_MAX)
        self.beam_flare = [tmp, 0.0]

    def draw_search_info(self, ls):
        """Hộp thông tin debug thuật toán tìm đường của zombie (bật bằng phím N)."""
        z = ls.zombie
        if z is None or not z.result:
            return
        res = z.result
        lines = [f"Thuật toán zombie: {ls.algo} ({ALGORITHM_NOTES[ls.algo]})",
                 f"Đã duyệt {len(res.visited)} ô  ·  đường đi {max(0, len(res.path) - 1)} bước"]
        width = max(self.small.size(T(ln))[0] for ln in lines) + 20
        box = pygame.Surface((width, 22 * len(lines) + 12), pygame.SRCALPHA)
        box.fill((10, 8, 16, 190))
        self.screen.blit(box, (8, TOP_H + 8))
        for i, ln in enumerate(lines):
            self.text(self.small, ln, (150, 210, 255) if i == 0 else (230, 230, 240), 18, TOP_H + 14 + i * 22, shadow=False)

    def draw_top(self, ls, level_count, t, hearts=MAX_HEARTS):
        scr, p = self.screen, ls.player
        scr.blit(self.bar_bg, (0, 0))

        self.text(self.mid, f"MÀN {ls.index + 1}/{level_count}", (255, 220, 120), 16, 8)
        self.text(self.small, self.theme["name"], (205, 205, 222), 16, 46)
        self.text(self.tiny, f"Thời gian: {fmt_time(ls.time_played)}", (156, 156, 176), 16, 66, shadow=False)
        dinfo = DIFFICULTIES[ls.diff]
        self.text(self.tiny, dinfo["name"], dinfo["color"], 150, 66, shadow=False)

        timers = {"shield": (p.ghost_t, SHIELD_TIME), "speed": (p.potion_t, POTION_TIME), "cloak": (p.cloak_t, CLOAK_TIME),
                  "drill": (1 if p.drill_armed else 0, 1), "holy": (p.priest_t, HOLY_TIME), "boots": (p.silent_t, BOOTS_TIME)}
        for i, kind in enumerate(ITEM_KINDS):
            x, y = SLOT_X0 + i * (SLOT_W + SLOT_GAP), 8
            count = ls.inventory[kind]
            left, full = timers.get(kind, (0, 1))
            active = left > 0
            color = spr.ITEM_COLORS[kind]
            spr.rrect(scr, (34, 28, 44), x, y, SLOT_W, 66, 10)
            pygame.draw.rect(scr, color if (count or active) else (74, 66, 86), pygame.Rect(x, y, SLOT_W, 66),
                             3 if active else 2, border_radius=10)
            if active:
                spr.blit_glow(scr, x + SLOT_W // 2, y + 33, 42, color, 70 + 30 * math.sin(t * 5))
            spr.draw_item_icon(scr, kind, x + SLOT_W // 2, y + 27, 28)
            if not count and not active:
                veil = pygame.Surface((SLOT_W, 66), pygame.SRCALPHA)
                veil.fill((22, 18, 28, 170))
                scr.blit(veil, (x, y))
            hk = "auto" if kind == "horcrux" else f"[{self.keys.label(kind)[:4]}]"       # linh giá tự kích hoạt, không có phím
            self.text(self.tiny, hk, (196, 190, 210), x + 3, y + 2, shadow=False)
            self.text(self.small, f"x{count}", (255, 255, 255) if count else (120, 112, 134), x + SLOT_W - 5, y + 40, "right")
            if active:
                pygame.draw.rect(scr, (20, 16, 26), (x + 6, y + 58, SLOT_W - 12, 4), border_radius=2)
                pygame.draw.rect(scr, color, (x + 6, y + 58, int((SLOT_W - 12) * min(1.0, left / full)), 4), border_radius=2)

        # ---- đèn xuyên thấu (Q): vật phẩm cầm theo, không nằm trong túi đồ
        x, y = SLOT_X0 + len(ITEM_KINDS) * (SLOT_W + SLOT_GAP), 8
        has_plasma = ls.inventory.get("plasma", 0) > 0
        fcolor = spr.ITEM_COLORS["plasma" if has_plasma else "flashlight"]
        ready = ls.dark and p.flash_ready
        spr.rrect(scr, (34, 28, 44), x, y, SLOT_W, 66, 10)
        pygame.draw.rect(scr, fcolor if ready else (74, 66, 86), pygame.Rect(x, y, SLOT_W, 66), 3 if ready else 2, border_radius=10)
        if ready:
            spr.blit_glow(scr, x + SLOT_W // 2, y + 33, 42, fcolor, 70 + 30 * math.sin(t * 5))
        spr.draw_item_icon(scr, "flashlight", x + SLOT_W // 2, y + 27, 28)
        if not ready:
            veil = pygame.Surface((SLOT_W, 66), pygame.SRCALPHA)
            veil.fill((22, 18, 28, 170))
            scr.blit(veil, (x, y))
        self.text(self.tiny, f"[{self.keys.label('flashlight')[:4]}]", (196, 190, 210), x + 3, y + 2, shadow=False)
        if has_plasma:
            spr.draw_item_icon(scr, "plasma", x + SLOT_W - 10, y + 12, 16)
        if not ls.dark:
            self.text(self.tiny, "tắt", (120, 112, 134), x + SLOT_W - 5, y + 42, "right", shadow=False)
        elif p.flash_ready:
            self.text(self.small, "x1", (255, 255, 255), x + SLOT_W - 5, y + 40, "right")
        elif p.flash_cd > 0:
            self.text(self.small, f"{p.flash_cd:.0f}s", fcolor, x + SLOT_W - 5, y + 40, "right")
            pygame.draw.rect(scr, (20, 16, 26), (x + 6, y + 58, SLOT_W - 12, 4), border_radius=2)
            pygame.draw.rect(scr, fcolor, (x + 6, y + 58, int((SLOT_W - 12) * (1 - p.flash_cd / FLASH_RECHARGE)), 4), border_radius=2)
        else:
            self.text(self.small, "x0", (120, 112, 134), x + SLOT_W - 5, y + 40, "right")

        rx = SLOT_X0 + (len(ITEM_KINDS) + 1) * (SLOT_W + SLOT_GAP) + 10    # vàng, tim, chìa khoá
        spr.draw_coin(scr, rx + 12, 24, 11)
        self.text(self.mid, f"{ls.gold}", (255, 255, 200) if self.gold_flash > 0 else (255, 232, 140), rx + 30, 9)
        for i in range(MAX_HEARTS):
            hx = rx + 126 + i * 32
            if i < hearts:
                spr.draw_heart(scr, hx, 24, 26, "full", t)
            elif i == hearts and self.heart_break > 0:
                spr.draw_heart(scr, hx, 24, 26, "breaking", t, 1 - self.heart_break)
            else:
                spr.draw_heart(scr, hx, 24, 26, "empty", t)
        if ls.keys_needed:
            for k in range(ls.keys_needed):
                kx, ky = rx + 16 + k * 40, 58
                spr.draw_item_icon(scr, "key", kx, ky, 34)
                if k >= p.keys:
                    veil = pygame.Surface((38, 26), pygame.SRCALPHA)
                    veil.fill((22, 18, 28, 190))
                    scr.blit(veil, (kx - 19, ky - 13))
                else:
                    spr.blit_glow(scr, kx, ky, 22, GOLD_HI, 90 + 40 * math.sin(t * 4))
            self.text(self.tiny, f"{min(p.keys, ls.keys_needed)}/{ls.keys_needed}", (230, 220, 180),
                      rx + 16 + ls.keys_needed * 40, 50, shadow=False)

    def draw_bottom(self, ls):
        by, z, p = WINDOW_H - BOTTOM_H, ls.zombie, ls.player
        pygame.draw.rect(self.screen, (22, 18, 28), (0, by, WINDOW_W, BOTTOM_H))
        pygame.draw.line(self.screen, GOLD_DK, (0, by), (WINDOW_W, by), 3)
        pygame.draw.line(self.screen, GOLD, (0, by + 2), (WINDOW_W, by + 2), 1)

        if ls.is_shop:
            ik = self.keys.label("interact")
            status, color = (f"Nhấn {ik} để mua đồ" if ls.near_npc() else f"Đến gần Lão Thương Nhân và nhấn {ik} để mua đồ"), (255, 226, 140)
        elif not ls.exit_open:
            status, color = f"Cửa khóa - mở rương tìm chìa khóa ({p.keys}/{ls.keys_needed}), còn {len(ls.items)} rương", (255, 200, 120)
        else:
            status, color = "Cửa đã mở - hãy chạy ra cửa thoát!", (255, 226, 140)
        if p.cloak_t > 0:
            status, color = f"Tàng hình {p.cloak_t:.1f}s: chạy nhanh, đi xuyên zombie, zombie đứng im ngó nghiêng", spr.ITEM_COLORS["cloak"]
        elif p.priest_t > 0:
            status, color = f"Linh mục {p.priest_t:.1f}s: zombie hoảng sợ chạy trốn khỏi bạn", spr.ITEM_COLORS["holy"]
        elif p.ghost_t > 0:
            status, color = f"Khiên {p.ghost_t:.1f}s: đi xuyên qua zombie được và làm nó choáng", spr.ITEM_COLORS["shield"]
        elif p.drill_armed:
            status, color = "Khoan sẵn sàng: đi áp sát một bức tường để lao xuyên qua", (225, 228, 238)
        elif z and z.berserk:
            status, color = "ZOMBIE CUỒNG BẠO! Nó nghe thấy bạn - đứng yên hoặc dùng giày lặng!", (255, 90, 80)
        elif z and z.stun_t > 0:
            status, color = f"Zombie đứng im {z.stun_t:.1f}s", (255, 225, 80)
        elif p.silent_t > 0:
            status, color = f"Giày lặng {p.silent_t:.1f}s: bước chân êm, zombie không nghe thấy", spr.ITEM_COLORS["boots"]
        elif p.potion_t > 0:
            status, color = f"Tăng tốc {p.potion_t:.0f}s: thể lực 5 giây, hồi nhanh, chạy nước rút mạnh hơn", spr.ITEM_COLORS["speed"]
        self.text(self.small, status, color, 14, by + 5)
        k = self.keys
        self.text(self.tiny, f"{k.move_label()}: đi · {k.label('sprint')}: chạy · {k.label('flashlight')}: đèn xuyên thấu · "
                             f"{k.label('interact')}: thương nhân · {k.label('pause')}: tạm dừng (xem phím, cài đặt phím, về menu)",
                  (156, 148, 174), 14, by + 26, shadow=False)

        bx, bw = WINDOW_W - 204, 190                             # thanh thể lực (sát mép phải)
        label = "THỂ LỰC" + (" (kiệt sức)" if p.exhausted else "")
        self.text(self.tiny, label, (255, 120, 110) if p.exhausted else (190, 230, 200), bx, by + 5, shadow=False)
        pygame.draw.rect(self.screen, (14, 12, 20), (bx, by + 22, bw, 12), border_radius=5)
        if p.exhausted:
            col = (255, 90, 80) if int(pygame.time.get_ticks() / 160) % 2 == 0 else (150, 60, 60)
        else:
            col = (110, 230, 130) if p.stamina > 0.55 else (240, 210, 80) if p.stamina > 0.25 else (255, 110, 70)
        if p.potion_t > 0 and not p.exhausted:
            col = (90, 240, 170)
        if p.stamina > 0.01:
            pygame.draw.rect(self.screen, col, (bx, by + 22, int(bw * p.stamina), 12), border_radius=5)
        pygame.draw.rect(self.screen, GOLD_DK, (bx, by + 22, bw, 12), 1, border_radius=5)

    # ---- bảng thông báo
    def draw_panel(self, title, color, lines, footer, t):
        veil = pygame.Surface((WINDOW_W, MAP_H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 178))
        self.screen.blit(veil, (0, TOP_H))
        y = TOP_H + MAP_H // 2 - 50 - len(lines) * 16
        self.text(self.big, title, color, WINDOW_W // 2, y, "center")
        y += 84
        for line in lines:
            self.text(self.font, line, (230, 230, 240), WINDOW_W // 2, y, "center")
            y += 30
        if footer:
            a = 0.65 + 0.35 * math.sin(t * 4)
            c = tuple(int(v * a) for v in (255, 235, 150))
            self.text(self.mid, footer, c, WINDOW_W // 2, y + 18, "center")


# ---------------------------------------------------------------- SỰ KIỆN -> HIỆU ỨNG + ÂM THANH + THÔNG BÁO
def process_events(ls, fx, sound, rd):
    tile = rd.tile
    p = ls.player
    for ev in ls.events:
        kind, pos = ev[0], ev[1]
        cx, cy = (pos[0] + 0.5) * tile, (pos[1] + 0.5) * tile
        gold = (255, 215, 90)
        near = math.hypot(pos[0] - p.vx, pos[1] - p.vy)
        if kind == "chest":
            content = ev[2]
            fx.opened[pos] = 0.0
            sound.play("chest", 0.8)
            if content[0] == "key":
                fx.burst(cx, cy, gold, 30, 120)
                fx.ring(cx, cy, gold, tile * 2.0)
                fx.floater(cx, cy - 8, "key", tile * 1.0)
                n, k = ls.keys_needed, ls.player.keys
                sub = "Đủ chìa khóa rồi! Cửa thoát đã mở, hãy chạy ra cửa!" if k >= n else f"Chìa khóa {k}/{n}  ·  còn {n - k} chìa nữa"
                rd.add_toast("NHẶT ĐƯỢC CHÌA KHÓA!", sub, "key", GOLD_HI)
                rd.flash = [255, 220, 120, 70, 0.0, 0.5]
                sound.play("key", 0.9)
            elif content[0] == "gold":
                fx.burst(cx, cy, (255, 210, 70), 22 if content[1] >= 110 else 14, 110, size=3.4)
                fx.floater(cx, cy - 8, "coin", tile * 0.9)
                fx.text(cx, cy - 34, f"+{content[1]} vàng", (255, 226, 120))
                sound.play("coin", 0.8)
            elif content[0] == "item":
                color = spr.ITEM_COLORS[content[1]]
                fx.burst(cx, cy, color, 20, 100)
                fx.floater(cx, cy - 8, content[1], tile * 0.9)
                fx.text(cx, cy - 34, f"+ {ITEM_NAMES[content[1]]}", color)
                sound.play("chime", 0.8)
            else:                                        # rương trống
                fx.burst(cx, cy, (150, 146, 156), 10, 40, life=0.8, size=2.6)
                fx.text(cx, cy - 30, "Rương trống rỗng...", (176, 172, 186))
                sound.play("empty", 0.9)
        elif kind == "unlock":
            fx.ring(cx, cy, gold, tile * 2.4)
            fx.text(cx, cy - 30, "Cửa đã mở!", gold)
            sound.play("unlock", 0.9)
        elif kind == "locked":
            fx.text(cx, cy - 30, "Cần đủ chìa khóa!", (255, 120, 100))
            sound.play("locked", 0.6)
        elif kind == "buy":
            sound.play("cash", 0.8)
        elif kind == "deny":
            sound.play("deny", 0.8)
        elif kind == "step":
            sound.play("pstep", 0.7)
        elif kind == "zstep":
            if near <= 6.5:
                vol, pan = 0.9 / (1 + 0.45 * near), max(-1.0, min(1.0, (pos[0] - p.vx) / 6))
                sound.play("zstep", vol, pan)
                if near <= 5 and random.random() < 0.05:
                    sound.play("groan", vol * 0.9, pan)
        elif kind == "rage":
            fx.ring(cx, cy, (255, 50, 40), tile * 2.4, alpha=200, width=4, life=0.6)
            fx.burst(cx, cy, (255, 90, 70), 18, 120)
            sound.play("rage", max(0.2, min(1.0, 2.2 / (1 + 0.5 * near))), max(-1.0, min(1.0, (pos[0] - p.vx) / 6)))
            rd.shake = max(rd.shake, 0.25)
        elif kind == "trap_ignored":
            fx.text(cx, cy - 30, "Bẫy vô tác dụng!", (255, 150, 130))
            sound.play("deny", 0.5)
        elif kind == "gasp":
            fx.text(cx, cy - 36, "Hết thể lực!", (255, 140, 120))
            sound.play("gasp", 0.8)
        elif kind == "shield_on":
            fx.ring(cx, cy, spr.ITEM_COLORS["shield"], tile * 1.3)
            fx.text(cx, cy - 30, f"Khiên {int(SHIELD_TIME)}s: xuyên qua zombie", spr.ITEM_COLORS["shield"])
            sound.play("shield", 0.7)
        elif kind == "speed_on":
            fx.burst(cx, cy, spr.ITEM_COLORS["speed"], 18, 90)
            fx.text(cx, cy - 26, "Thể lực 5 giây!", spr.ITEM_COLORS["speed"])
            sound.play("speed", 0.7)
        elif kind == "potion_end":
            fx.text(cx, cy - 26, "Hết tăng tốc", (170, 220, 190))
        elif kind == "cloak_on":
            fx.ring(cx, cy, spr.ITEM_COLORS["cloak"], tile * 1.8)
            fx.burst(cx, cy, spr.ITEM_COLORS["cloak"], 20, 80)
            fx.text(cx, cy - 30, f"Tàng hình {int(CLOAK_TIME)} giây", spr.ITEM_COLORS["cloak"])
            sound.play("cloak", 0.7)
        elif kind == "cloak_end":
            fx.text(cx, cy - 30, "Hết tàng hình", (190, 200, 235))
        elif kind == "flash_on":
            col = spr.ITEM_COLORS["flashlight"]
            fx.ring(cx, cy, col, tile * 2.6, alpha=230, width=4, life=0.7)
            fx.burst(cx, cy, col, 18, 100)
            fx.text(cx, cy - 30, "Đèn xuyên thấu!", col)
            rd.flash = [255, 246, 200, 60, 0.0, 0.35]
            rd.shake = max(rd.shake, 0.1)
            sound.play("flash", 0.9)
        elif kind == "flash_wait":
            if ev[3]:
                fx.text(cx, cy - 30, f"Đèn đang sạc, còn {ev[2]:.0f}s", spr.ITEM_COLORS["plasma"])
            else:
                fx.text(cx, cy - 30, "Hết sạc! Cần PIN PLASMA để dùng lại", (255, 150, 130))
            sound.play("deny", 0.5)
        elif kind == "flash_nodark":
            fx.text(cx, cy - 30, "Đèn chỉ dùng ở màn tối", (200, 200, 215))
        elif kind == "flash_ready":
            fx.text(cx, cy - 30, "Đèn đã sạc xong!", spr.ITEM_COLORS["plasma"])
            sound.play("chime", 0.5)
        elif kind == "stun_resist":
            fx.text(cx, cy - 30, "Lực sĩ không bị choáng!", (255, 176, 110))
            sound.play("deny", 0.6)
        elif kind == "gold":
            fx.burst(cx, cy, (255, 215, 80), 5, 55, life=0.35, size=2.2)
            rd.gold_flash = 0.25
            sound.play("pellet", 0.35)
        elif kind in ("flash_hit", "shield_stun"):
            fx.burst(cx, cy, (255, 236, 140), 20, 110)
            fx.ring(cx, cy, (255, 236, 140), tile * 1.6)
            fx.text(cx, cy - 30, f"Zombie choáng {FLASH_STUN:g}s!", (255, 236, 140))
            sound.play("snap", 0.8)
        elif kind == "boots_on":
            fx.burst(cx, cy, spr.ITEM_COLORS["boots"], 16, 70)
            fx.text(cx, cy - 26, f"Bước chân êm {int(BOOTS_TIME)}s", spr.ITEM_COLORS["boots"])
            sound.play("boots", 0.6)
        elif kind == "drill_ready":
            fx.burst(cx, cy, (225, 228, 238), 14, 70)
            fx.text(cx, cy - 28, "Khoan sẵn sàng!", (225, 228, 238))
            sound.play("drill_ready", 0.7)
        elif kind == "drill":
            fx.burst(cx, cy, (170, 160, 150), 26, 120, size=3.6)
            fx.burst(cx, cy, (255, 220, 120), 10, 140, size=2.4)
            fx.ring(cx, cy, (220, 215, 205), tile * 1.2)
            sound.play("drill", 0.9)
            rd.shake = max(rd.shake, 0.4)
        elif kind == "drill_dust":
            dx, dy = (pos[0] + 0.5) * tile, (pos[1] + 0.5) * tile
            fx.burst(dx, dy, (176, 166, 154), 4, 70, life=0.5, size=3.0)
            fx.burst(dx, dy, (255, 214, 120), 2, 110, life=0.3, size=2.0)
        elif kind == "drill_end":
            fx.burst(cx, cy, (170, 160, 150), 16, 100, size=3.2)
        elif kind == "holy":
            fx.ring(cx, cy, (235, 248, 255), 7 * tile, alpha=200, width=4, life=0.9)
            fx.burst(cx, cy, (255, 246, 200), 36, 160)
            fx.text(cx, cy - 36, "BIẾN HÌNH LINH MỤC!", (255, 244, 200))
            rd.flash = [255, 244, 200, 90, 0.0, 0.5]
            sound.play("transform", 0.9)
        elif kind == "holy_end":
            fx.ring(cx, cy, (255, 240, 180), tile * 1.6)
            fx.burst(cx, cy, (255, 240, 180), 14, 80)
            fx.text(cx, cy - 30, "Hết biến hình", (230, 224, 190))
            sound.play("holy", 0.5)
        elif kind == "horcrux":
            sound.play("charge", 0.9)
        elif kind == "trap_set":
            fx.burst(cx, cy, (190, 195, 205), 10, 50)
            fx.text(cx, cy - 22, "Đã đặt bẫy", (215, 215, 228))
            sound.play("trap_set", 0.7)
        elif kind == "trap_hit":
            fx.burst(cx, cy, (255, 225, 80), 22, 110)
            fx.ring(cx, cy, (255, 225, 80), tile * 1.6)
            fx.text(cx, cy - 30, f"Zombie đứng im {TRAP_STUN}s!", (255, 225, 80))
            sound.play("snap", 0.9)
        elif kind == "caught":
            fx.burst(cx, cy, (220, 40, 40), 30, 120)
            sound.play("caught", 1.0)
            rd.shake = 1.0
            rd.flash = [210, 20, 30, 120, 0.0, 0.7]
        elif kind == "win":
            fx.burst(cx, cy, gold, 30, 120)
            fx.ring(cx, cy, gold, tile * 2.2)
            if ls.index != len(LEVELS) - 1:
                sound.play("levelup", 0.9)
        elif kind == "pulse":                            # sóng đỏ thỉnh thoảng mới phát
            fx.ripple(cx, cy)
            sound.play("step", max(0.15, min(1.0, 1.8 / (1 + 0.5 * near))), max(-1.0, min(1.0, (pos[0] - p.vx) / 6)))
    ls.events.clear()
