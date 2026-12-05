"""
pause.py - Menu TẠM DỪNG (phím P): chỉnh âm lượng, đổi thuật toán zombie, bật hiển thị đường đi, xem danh sách phím.

PauseMenu không biết gì về LevelState: nó đọc/ghi trên một đối tượng `ctx` có các thuộc tính
    sound (SoundFX)   algo (str: "BFS" | "A*" | "DFS")   show_search (bool)   ranked (bool)   save (SaveData)
và trả về: "resume" | "menu" | "algo" (người chơi vừa đổi thuật toán) | None.
Điều khiển: W/S hoặc mũi tên lên/xuống chọn dòng · A/D hoặc trái/phải chỉnh · ENTER chọn · ESC tiếp tục · chuột kéo thanh trượt.
Có dòng "Cài đặt phím tắt" (mở KeySettings) và "VỀ MENU" (về menu chính, ván vẫn giữ để TIẾP TỤC).
"""
import math

import pygame

import sprites as spr
from config import WINDOW_H as H, WINDOW_W as W
from keybinds import KeyBindings
from search import ALGORITHMS, ALGORITHM_NOTES
from shop import GOLD, GOLD_DK, GOLD_HI, gold_line, gradient_round_rect
from sprites import T

PANEL = pygame.Rect((W - 760) // 2, 30, 760, 660)
ROWS = ("sfx", "music", "ai", "debug", "keys", "resume", "menu")
LABELS = {"sfx": "Hiệu ứng âm thanh", "music": "Nhạc nền", "ai": "Thuật toán zombie", "debug": "Hiện đường đi của thuật toán",
          "keys": "Cài đặt phím tắt", "resume": "TIẾP TỤC", "menu": "VỀ MENU CHÍNH"}
ROW_H, ROW_GAP, ROWS_TOP = 52, 8, 88
STEP = 0.1


class PauseMenu:
    def __init__(self, fonts, bindings=None, keys_ui=None):
        self.f = fonts
        self.keys = bindings or KeyBindings()
        self.keys_ui = keys_ui                     # KeySettings dùng chung với menu chính
        self.page = "main"                         # "main" | "keys"
        self.sel = ROWS.index("resume")
        self.row_rects, self.bar_rects = {}, {}
        self.dragging = None

    def open(self):
        self.sel, self.dragging, self.page = ROWS.index("resume"), None, "main"

    def controls_lines(self):
        """Danh sách phím theo cài đặt hiện tại."""
        k = self.keys
        items = "/".join(k.label(a) for a in ("shield", "speed", "trap", "cloak", "drill", "holy", "boots"))
        return (
            f"{k.move_label()}: đi  ·  {k.label('sprint')}: chạy nước rút  ·  {k.label('flashlight')}: đèn xuyên thấu  ·  {k.label('interact')}: thương nhân",
            f"Vật phẩm: {items}  (khiên · thuốc tăng tốc · bẫy · áo choàng · khoan tường · nước thánh · giày lặng)",
            f"{k.label('scent')}: làn hương máu  ·  {k.label('mute')}: tắt/bật tiếng  ·  {k.label('ai')}: đổi thuật toán  ·  {k.label('debug')}: hiện đường đi AI",
            f"{k.label('restart')}: chơi lại màn  ·  {k.label('newmap')}: map khác  ·  {k.label('pause')}: tạm dừng  ·  F11: toàn màn hình",
        )

    # ---------------------------------------------------------------- THAY ĐỔI GIÁ TRỊ
    @staticmethod
    def _volume(row, ctx):
        return ctx.sound.sfx_vol if row == "sfx" else ctx.sound.music_vol

    def _set_volume(self, row, value, ctx, persist=True):
        value = round(max(0.0, min(1.0, value)), 2)
        if row == "sfx":
            ctx.sound.set_sfx(value)
        else:
            ctx.sound.set_music(value)
        if persist:
            ctx.save.set_volume(row, value)

    def _adjust(self, row, step, ctx):
        """step = -1 hoặc +1. Trả về "algo" nếu vừa đổi thuật toán."""
        if row in ("sfx", "music"):
            self._set_volume(row, self._volume(row, ctx) + step * STEP, ctx)
        elif row == "ai":
            names = list(ALGORITHMS)
            ctx.algo = names[(names.index(ctx.algo) + step) % len(names)]
            return "algo"
        elif row == "debug":
            ctx.show_search = not ctx.show_search
        return None

    # ---------------------------------------------------------------- ĐIỀU KHIỂN
    def _open_keys(self):
        self.page = "keys"
        self.keys_ui.open()

    def handle_key(self, key, ctx):
        if self.page == "keys":
            if self.keys_ui.handle_key(key) == "back":
                self.page = "main"
            return None
        row = ROWS[self.sel]
        if key == pygame.K_ESCAPE or key in self.keys.codes("pause"):
            return "resume"
        if key in (pygame.K_UP, pygame.K_w):
            self.sel = (self.sel - 1) % len(ROWS)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.sel = (self.sel + 1) % len(ROWS)
        elif key in (pygame.K_LEFT, pygame.K_a):
            return self._adjust(row, -1, ctx)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            return self._adjust(row, 1, ctx)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if row in ("resume", "menu"):
                return row
            if row == "keys" and self.keys_ui is not None:
                self._open_keys()
                return None
            if row in ("ai", "debug"):
                return self._adjust(row, 1, ctx)
        return None

    def _slider_value(self, row, x):
        bar = self.bar_rects[row]
        return (x - bar.x) / max(1, bar.width)

    def mouse_down(self, pos, ctx):
        if self.page == "keys":
            if self.keys_ui.handle_mouse(pos, True) == "back":
                self.page = "main"
            return None
        for row in ("sfx", "music"):
            bar = self.bar_rects.get(row)
            if bar and bar.inflate(16, 24).collidepoint(pos):
                self.sel, self.dragging = ROWS.index(row), row
                self._set_volume(row, self._slider_value(row, pos[0]), ctx, persist=False)
                return None
        for i, row in enumerate(ROWS):
            r = self.row_rects.get(row)
            if r and r.collidepoint(pos):
                self.sel = i
                if row in ("resume", "menu"):
                    return row
                if row == "keys" and self.keys_ui is not None:
                    self._open_keys()
                    return None
                if row in ("ai", "debug"):
                    return self._adjust(row, 1, ctx)
        return None

    def mouse_move(self, pos, ctx):
        if self.page == "keys":
            self.keys_ui.handle_mouse(pos, False)
            return
        if self.dragging:
            self._set_volume(self.dragging, self._slider_value(self.dragging, pos[0]), ctx, persist=False)

    def mouse_up(self, ctx):
        if self.dragging:
            self._set_volume(self.dragging, self._volume(self.dragging, ctx), ctx, persist=True)
            self.dragging = None

    # ---------------------------------------------------------------- VẼ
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

    def draw(self, screen, ctx, t):
        if self.page == "keys":
            self.keys_ui.draw(screen, t)
            return
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 170))
        screen.blit(veil, (0, 0))
        body = gradient_round_rect(PANEL.width, PANEL.height, (66, 20, 44), (26, 10, 28), 26)
        screen.blit(body, PANEL.topleft)
        pygame.draw.rect(screen, GOLD_DK, PANEL, 5, border_radius=26)
        pygame.draw.rect(screen, GOLD, PANEL.inflate(-12, -12), 2, border_radius=22)
        cx = PANEL.centerx
        self._text(screen, self.f["big"], "TẠM DỪNG", GOLD_HI, cx, PANEL.y + 18, "center")
        for sx in (-1, 1):
            gold_line(screen, [(cx + sx * 130, PANEL.y + 56), (cx + sx * 270, PANEL.y + 56)], 2)
            spr.circle(screen, GOLD, cx + sx * 278, PANEL.y + 56, 4)

        self.row_rects, self.bar_rects = {}, {}
        for i, row in enumerate(ROWS):
            r = pygame.Rect(PANEL.x + 28, PANEL.y + ROWS_TOP + i * (ROW_H + ROW_GAP), PANEL.width - 56, ROW_H)
            self.row_rects[row] = r
            selected = i == self.sel
            if selected:
                spr.blit_glow(screen, r.centerx, r.centery, 160, GOLD, 40 + 14 * math.sin(t * 5))
            card = gradient_round_rect(r.width, r.height, (60, 26, 56) if selected else (44, 18, 42),
                                       (34, 14, 36) if selected else (28, 12, 30), 14)
            screen.blit(card, r.topleft)
            pygame.draw.rect(screen, GOLD_HI if selected else GOLD_DK, r, 3 if selected else 2, border_radius=14)

            if row in ("resume", "menu"):
                self._text(screen, self.f["mid"], LABELS[row], (255, 244, 214) if selected else (212, 196, 200), r.centerx, r.y + 9, "center")
                continue
            self._text(screen, self.f["font"], LABELS[row], (255, 240, 205), r.x + 18, r.y + 6 if row == "ai" else r.y + 13)
            if row in ("sfx", "music"):
                bar = pygame.Rect(r.right - 270, r.centery - 6, 200, 12)
                self.bar_rects[row] = bar
                v = self._volume(row, ctx)
                pygame.draw.rect(screen, (14, 12, 20), bar, border_radius=6)
                if v > 0.005:
                    pygame.draw.rect(screen, (110, 230, 130) if row == "sfx" else (120, 190, 255),
                                     (bar.x, bar.y, max(6, int(bar.width * v)), bar.height), border_radius=6)
                pygame.draw.rect(screen, GOLD_DK, bar, 1, border_radius=6)
                spr.circle(screen, GOLD_HI, bar.x + bar.width * v, bar.centery, 9)
                spr.circle(screen, GOLD_DK, bar.x + bar.width * v, bar.centery, 5)
                self._text(screen, self.f["small"], f"{int(round(v * 100))}%", (230, 226, 236), r.right - 18, r.y + 15, "right", shadow=False)
            elif row == "ai":
                self._text(screen, self.f["tiny"], ALGORITHM_NOTES[ctx.algo], (170, 210, 255), r.x + 18, r.y + 31, shadow=False)
                self._text(screen, self.f["mid"], f"◄ {ctx.algo} ►", (150, 210, 255), r.right - 18, r.y + 9, "right")
            elif row == "debug":
                on = ctx.show_search
                self._text(screen, self.f["font"], "BẬT" if on else "TẮT", (130, 230, 160) if on else (170, 156, 168), r.right - 18, r.y + 13, "right")

        y = PANEL.y + ROWS_TOP + len(ROWS) * (ROW_H + ROW_GAP) + 2
        if not ctx.ranked:
            self._text(screen, self.f["small"], "Bạn đã đổi thuật toán: lần chạy này KHÔNG tính kỷ lục.", (255, 140, 120), cx, y, "center", shadow=False)
        else:
            self._text(screen, self.f["small"], "Đổi thuật toán zombie sẽ làm lần chạy này không tính kỷ lục.", (190, 170, 190), cx, y, "center", shadow=False)
        for k, ln in enumerate(self.controls_lines()):
            self._text(screen, self.f["tiny"], ln, (214, 196, 214), cx, y + 30 + k * 20, "center", shadow=False)
        self._text(screen, self.f["tiny"], "W/S: chọn dòng  ·  A/D: chỉnh  ·  ENTER: xác nhận  ·  ESC: tiếp tục  ·  chuột: kéo thanh trượt",
                   (176, 160, 176), cx, PANEL.bottom - 30, "center", shadow=False)
