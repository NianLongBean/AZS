"""
keysettings.py - Màn CÀI ĐẶT PHÍM TẮT (dùng chung cho menu chính và menu tạm dừng).

Điều khiển: W/S hoặc mũi tên lên/xuống chọn hành động · A/D hoặc trái/phải chọn phím chính / phím phụ ·
ENTER hoặc SPACE: bấm xong nhấn phím mới để gán (ESC: huỷ) · BACKSPACE/DELETE: gỡ phím · ESC: quay lại · chuột: bấm vào ô phím.
handle_key / handle_mouse trả về "back" khi người chơi muốn quay lại.
"""
import math

import pygame

import sprites as spr
from config import WINDOW_H, WINDOW_W
from keybinds import ACTION_IDS, ACTION_LABELS, SLOTS, key_label
from shop import GOLD, GOLD_DK, GOLD_HI, gold_line, gradient_round_rect
from sprites import T

PANEL = pygame.Rect((WINDOW_W - 1000) // 2, 24, 1000, 672)
COL_SPLIT = 11                                   # 11 hành động ở cột trái, phần còn lại ở cột phải
ROW_H, ROW_GAP, TOP = 40, 4, 88
BOX_W, BOX_H = 112, 30
ITEMS = [("action", a) for a in ACTION_IDS] + [("reset", None), ("back", None)]


class KeySettings:
    def __init__(self, fonts, bindings, save=None):
        self.f, self.bindings, self.save = fonts, bindings, save
        self.sel, self.slot = 0, 0
        self.capturing = None                    # (chỉ số hàng, ô) đang chờ nhấn phím
        self.msg, self.msg_color = "", (230, 226, 236)
        self.box_rects, self.row_rects = {}, {}

    def open(self):
        self.sel, self.slot, self.capturing, self.msg = 0, 0, None, ""

    # ---------------------------------------------------------------- LOGIC
    def _persist(self):
        if self.save is not None:
            self.save.set_keys(self.bindings.to_dict())

    def _say(self, ok, msg):
        self.msg, self.msg_color = msg, (150, 235, 170) if ok else (255, 140, 120)

    def _begin_capture(self, index, slot):
        self.sel, self.slot, self.capturing = index, slot, (index, slot)
        self._say(True, f"Nhấn phím mới cho '{ACTION_LABELS[ITEMS[index][1]]}'  (ESC: huỷ)")

    def _activate(self, index):
        kind, aid = ITEMS[index]
        if kind == "action":
            self._begin_capture(index, self.slot)
        elif kind == "reset":
            self.bindings.reset()
            self._persist()
            self._say(True, "Đã đặt lại phím mặc định.")
        else:
            return "back"
        return None

    def handle_key(self, key):
        if self.capturing:
            index, slot = self.capturing
            self.capturing = None
            if key == pygame.K_ESCAPE:
                self._say(True, "Đã huỷ.")
                return None
            ok, msg = self.bindings.rebind(ITEMS[index][1], slot, key)
            if ok:
                self._persist()
            self._say(ok, msg)
            return None
        n = len(ITEMS)
        if key == pygame.K_ESCAPE:
            return "back"
        if key in (pygame.K_UP, pygame.K_w):
            self.sel = (self.sel - 1) % n
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.sel = (self.sel + 1) % n
        elif key in (pygame.K_LEFT, pygame.K_a):
            self.slot = 0
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.slot = min(SLOTS - 1, 1)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            return self._activate(self.sel)
        elif key in (pygame.K_BACKSPACE, pygame.K_DELETE) and ITEMS[self.sel][0] == "action":
            ok, msg = self.bindings.clear(ITEMS[self.sel][1], self.slot)
            if ok:
                self._persist()
            self._say(ok, msg)
        return None

    def handle_mouse(self, pos, click):
        if self.capturing:
            return None
        for (index, slot), r in self.box_rects.items():
            if r.collidepoint(pos):
                self.sel, self.slot = index, slot
                if click:
                    self._begin_capture(index, slot)
                return None
        for index, r in self.row_rects.items():
            if r.collidepoint(pos):
                self.sel = index
                if click and ITEMS[index][0] != "action":
                    return self._activate(index)
                return None
        return None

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

    def draw(self, screen, t):
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 185))
        screen.blit(veil, (0, 0))
        screen.blit(gradient_round_rect(PANEL.width, PANEL.height, (66, 20, 44), (26, 10, 28), 26), PANEL.topleft)
        pygame.draw.rect(screen, GOLD_DK, PANEL, 5, border_radius=26)
        pygame.draw.rect(screen, GOLD, PANEL.inflate(-12, -12), 2, border_radius=22)
        cx = PANEL.centerx
        self._text(screen, self.f["big"], "CÀI ĐẶT PHÍM TẮT", GOLD_HI, cx, PANEL.y + 16, "center")
        for sx in (-1, 1):
            gold_line(screen, [(cx + sx * 190, PANEL.y + 64), (cx + sx * 420, PANEL.y + 64)], 2)
            spr.circle(screen, GOLD, cx + sx * 430, PANEL.y + 64, 4)

        self.box_rects, self.row_rects = {}, {}
        col_w = 450
        for i, (kind, aid) in enumerate(ITEMS[:len(ACTION_IDS)]):
            col, row = (0, i) if i < COL_SPLIT else (1, i - COL_SPLIT)
            r = pygame.Rect(PANEL.x + 30 + col * (col_w + 40), PANEL.y + TOP + row * (ROW_H + ROW_GAP), col_w, ROW_H)
            self.row_rects[i] = r
            selected = i == self.sel
            if selected:
                spr.blit_glow(screen, r.centerx, r.centery, 150, GOLD, 30 + 10 * math.sin(t * 5))
            screen.blit(gradient_round_rect(r.width, r.height, (60, 26, 56) if selected else (44, 18, 42),
                                            (34, 14, 36) if selected else (28, 12, 30), 12), r.topleft)
            pygame.draw.rect(screen, GOLD_HI if selected else GOLD_DK, r, 3 if selected else 1, border_radius=12)
            self._text(screen, self.f["small"], ACTION_LABELS[aid], (255, 240, 205), r.x + 14, r.y + 10)
            for slot in range(SLOTS):
                box = pygame.Rect(r.right - 10 - (SLOTS - slot) * (BOX_W + 8) + 8, r.centery - BOX_H // 2, BOX_W, BOX_H)
                self.box_rects[(i, slot)] = box
                active = selected and slot == self.slot
                waiting = self.capturing == (i, slot)
                pygame.draw.rect(screen, (96, 70, 24) if waiting else (24, 16, 32), box, border_radius=8)
                pygame.draw.rect(screen, GOLD_HI if active else GOLD_DK, box, 2 if active else 1, border_radius=8)
                if waiting:
                    label, color = ("Nhấn phím..." if int(t * 3) % 2 == 0 else ""), GOLD_HI
                else:
                    code = self.bindings.slots[aid][slot]
                    label, color = key_label(code), (255, 244, 214) if code is not None else (120, 108, 124)
                self._text(screen, self.f["small"], label, color, box.centerx, box.y + 5, "center", shadow=False)

        base = len(ACTION_IDS)
        for k, (label, kind) in enumerate((("ĐẶT LẠI MẶC ĐỊNH", "reset"), ("QUAY LẠI", "back"))):
            i = base + k
            r = pygame.Rect(cx - 320 + k * 340, PANEL.bottom - 112, 300, 46)
            self.row_rects[i] = r
            selected = i == self.sel
            if selected:
                spr.blit_glow(screen, r.centerx, r.centery, 130, GOLD, 40 + 14 * math.sin(t * 5))
            screen.blit(gradient_round_rect(r.width, r.height, (100, 34, 56) if selected else (52, 18, 40),
                                            (54, 16, 36) if selected else (28, 10, 28), 14), r.topleft)
            pygame.draw.rect(screen, GOLD_HI if selected else GOLD_DK, r, 3 if selected else 2, border_radius=14)
            self._text(screen, self.f["font"], label, (255, 244, 214) if selected else (206, 186, 190), r.centerx, r.y + 9, "center")

        self._text(screen, self.f["small"], self.msg, self.msg_color, cx, PANEL.bottom - 152, "center", shadow=False)
        self._text(screen, self.f["tiny"],
                   "W/S: chọn hành động  ·  A/D: phím chính / phụ  ·  ENTER: gán phím mới  ·  BACKSPACE: gỡ phím  ·  ESC: quay lại",
                   (176, 160, 176), cx, PANEL.bottom - 36, "center", shadow=False)
