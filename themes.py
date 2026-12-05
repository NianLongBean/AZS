"""
themes.py - Giao diện riêng cho từng khu vực: sàn, tường, hoa văn, đèn, sương mù...
Tất cả vẽ bằng code. Map tĩnh được vẽ một lần (build_map_surface), phần chuyển động
(ngọn lửa, đèn nhấp nháy, sương, đom đóm) vẽ mỗi frame.
"""
import math
import random

import pygame

from sprites import OUTLINE, _i, alpha_circle, blit_glow, circle, ellipse, line, poly, rrect

THEMES = {
    "forest": dict(
        name="Rừng sương mù", floor=((84, 124, 70), (78, 116, 64)), dot=(64, 98, 54),
        wall_top=(46, 98, 54), wall_front=(30, 68, 40), mortar=(18, 42, 26), hi=(86, 146, 90), bg=(8, 18, 12),
        floor_style="grass", wall_style="hedge", decals=("flower", "mushroom", "leaf", "rock", "leaf", "flower"),
        light=None, ambient=("fog", "fireflies"), fog=(215, 232, 220)),
    "crypt": dict(
        name="Hầm mộ cổ", floor=((140, 130, 118), (132, 122, 110)), dot=(110, 100, 90),
        wall_top=(106, 96, 88), wall_front=(78, 68, 62), mortar=(44, 38, 36), hi=(140, 128, 118), bg=(16, 14, 16),
        floor_style="tile", wall_style="brick", decals=("crack", "bone", "skull", "web", "crack"),
        light="torch", density=0.08, ambient=()),
    "lab": dict(
        name="Phòng thí nghiệm", floor=((158, 170, 184), (148, 160, 176)), dot=(118, 132, 152),
        wall_top=(84, 96, 118), wall_front=(54, 64, 86), mortar=(28, 34, 50), hi=(128, 146, 172), bg=(8, 12, 20),
        floor_style="metal", wall_style="panel", decals=("hazard", "acid", "wire", "crack", "blood", "acid"),
        light="lamp", density=0.11, ambient=(), lamp=(120, 240, 220)),
    "shop": dict(
        name="Cửa hàng", floor=((178, 130, 80), (168, 120, 72)), dot=(138, 94, 54),
        wall_top=(122, 84, 52), wall_front=(94, 62, 38), mortar=(52, 32, 20), hi=(160, 116, 72), bg=(20, 12, 8),
        floor_style="plank", wall_style="wood", decals=(), light="lantern", density=0.22, ambient=()),
    "hospital": dict(
        name="Bệnh viện bỏ hoang", floor=((208, 224, 220), (190, 208, 204)), dot=(150, 172, 170),
        wall_top=(150, 186, 182), wall_front=(112, 152, 150), mortar=(66, 98, 98), hi=(196, 226, 222), bg=(8, 16, 16),
        floor_style="checker", wall_style="panel2", decals=("blood", "blood", "cross", "print", "crack"),
        light="lamp", density=0.11, ambient=(), lamp=(235, 255, 245)),
    "grave": dict(
        name="Nghĩa địa", floor=((76, 88, 72), (70, 82, 66)), dot=(52, 62, 50),
        wall_top=(72, 74, 88), wall_front=(42, 44, 58), mortar=(22, 24, 32), hi=(108, 112, 130), bg=(8, 10, 16),
        floor_style="dirt", wall_style="fence", decals=("tomb", "bone", "grass", "tomb", "skull", "grass"),
        light="lantern", density=0.07, ambient=("fog",), fog=(190, 206, 230)),
    "mine": dict(
        name="Hầm mỏ bỏ hoang", floor=((108, 90, 70), (100, 84, 64)), dot=(74, 60, 46),
        wall_top=(92, 84, 80), wall_front=(60, 54, 54), mortar=(30, 26, 28), hi=(130, 120, 112), bg=(14, 10, 8),
        floor_style="dirt", wall_style="rock", decals=("rail", "crystal", "rock", "bone", "crack", "crystal"),
        light="lantern", density=0.09, ambient=()),
    "sewer": dict(
        name="Cống ngầm", floor=((92, 110, 98), (86, 104, 92)), dot=(60, 78, 68),
        wall_top=(72, 94, 84), wall_front=(46, 66, 58), mortar=(22, 34, 30), hi=(106, 134, 120), bg=(8, 14, 12),
        floor_style="tile", wall_style="brick", decals=("puddle", "slime", "pipe", "bone", "crack", "puddle"),
        light="lamp", density=0.09, ambient=("fog",), fog=(150, 204, 170), lamp=(200, 255, 150)),
    "factory": dict(
        name="Nhà máy bỏ hoang", floor=((132, 122, 114), (124, 114, 106)), dot=(92, 82, 76),
        wall_top=(106, 86, 72), wall_front=(76, 58, 48), mortar=(34, 26, 22), hi=(152, 126, 106), bg=(14, 10, 8),
        floor_style="metal", wall_style="panel", decals=("hazard", "gear", "oil", "wire", "crack", "gear"),
        light="lamp", density=0.11, ambient=("sparks",), lamp=(255, 190, 110)),
    "castle": dict(
        name="Lâu đài ma ám", floor=((120, 118, 140), (110, 108, 132)), dot=(80, 78, 104),
        wall_top=(92, 88, 120), wall_front=(62, 58, 90), mortar=(30, 28, 50), hi=(130, 126, 162), bg=(10, 8, 18),
        floor_style="checker", wall_style="brick", decals=("candle", "web", "skull", "crack", "bone", "candle"),
        light="torch", density=0.10, ambient=("motes",)),
    "night1": dict(
        name="Ác mộng I: Hành lang đỏ", floor=((104, 30, 44), (92, 26, 38)), dot=(64, 14, 26),
        wall_top=(72, 18, 36), wall_front=(48, 10, 24), mortar=(24, 4, 12), hi=(126, 38, 60), bg=(6, 2, 4),
        floor_style="flesh", wall_style="organic", decals=("eye", "blood", "vein", "eye", "vein"),
        light=None, ambient=()),
    "night2": dict(
        name="Ác mộng II: Vực thẳm", floor=((28, 34, 70), (22, 28, 62)), dot=(14, 18, 46),
        wall_top=(20, 24, 54), wall_front=(12, 14, 38), mortar=(6, 8, 22), hi=(44, 64, 118), bg=(2, 3, 8),
        floor_style="void", wall_style="rune", decals=("glowcrack", "eye", "glowcrack", "rune", "glowcrack"),
        light=None, ambient=()),
}


# ---------------------------------------------------------------- HOA VĂN TRÊN SÀN
def _decal(surf, kind, px, py, tile, rng, th):
    u = tile / 48.0
    cx = px + rng.randint(_i(10 * u), _i(38 * u))
    cy = py + rng.randint(_i(12 * u), _i(40 * u))
    if kind == "crack":
        pts = [(cx, cy)]
        for _ in range(3):
            pts.append((pts[-1][0] + rng.randint(-8, 8) * u, pts[-1][1] + rng.randint(2, 8) * u))
        pygame.draw.lines(surf, th["mortar"], False, [(_i(a), _i(b)) for a, b in pts], 1)
    elif kind == "bone":
        bone = (232, 228, 208)
        line(surf, bone, (cx - 6 * u, cy - 2 * u), (cx + 6 * u, cy + 2 * u), 2.4 * u)
        line(surf, bone, (cx - 6 * u, cy + 3 * u), (cx + 5 * u, cy - 3 * u), 2.4 * u)
        for ox, oy in ((-6, -2), (6, 2), (-6, 3), (5, -3)):
            circle(surf, bone, cx + ox * u, cy + oy * u, 1.7 * u)
    elif kind == "skull":
        circle(surf, (226, 222, 204), cx, cy - 1 * u, 5 * u)
        rrect(surf, (226, 222, 204), cx - 3 * u, cy + 2 * u, 6 * u, 4 * u, 1 * u)
        circle(surf, (30, 24, 28), cx - 2 * u, cy - 1.5 * u, 1.5 * u)
        circle(surf, (30, 24, 28), cx + 2 * u, cy - 1.5 * u, 1.5 * u)
    elif kind == "web":
        ox, oy = px + (2 if rng.random() < 0.5 else tile - 2), py + 2
        sgn = 1 if ox < px + tile / 2 else -1
        for a in (0.1, 0.55, 1.0, 1.45):
            line(surf, (214, 214, 220), (ox, oy), (ox + sgn * math.cos(a) * 16 * u, oy + math.sin(a) * 16 * u), 1)
        for r in (6, 11):
            pts = [(ox + sgn * math.cos(a) * r * u, oy + math.sin(a) * r * u) for a in (0.1, 0.55, 1.0, 1.45)]
            pygame.draw.lines(surf, (200, 200, 208), False, [(_i(a), _i(b)) for a, b in pts], 1)
    elif kind == "rail":
        for k in range(3):
            rrect(surf, (112, 78, 46), px + (6 + k * 15) * u, py + tile * 0.26, 7 * u, tile * 0.48, 1 * u)
        for fy in (0.36, 0.64):
            line(surf, (92, 96, 104), (px, py + tile * fy + 1), (px + tile, py + tile * fy + 1), 3 * u)
            line(surf, (170, 174, 182), (px, py + tile * fy), (px + tile, py + tile * fy), 1.6 * u)
    elif kind == "crystal":
        col = rng.choice([(90, 220, 255), (255, 170, 60), (190, 110, 255)])
        for ox, h in ((-5, 9), (0, 14), (5, 8)):
            poly(surf, OUTLINE, [(cx + ox * u, cy + 5.6 * u), (cx + ox * u - 3.4 * u, cy - h * 0.4 * u),
                                 (cx + ox * u, cy - (h + 1.4) * u), (cx + ox * u + 3.4 * u, cy - h * 0.4 * u)])
            poly(surf, col, [(cx + ox * u, cy + 4.6 * u), (cx + ox * u - 2.5 * u, cy - h * 0.4 * u),
                             (cx + ox * u, cy - h * u), (cx + ox * u + 2.5 * u, cy - h * 0.4 * u)])
            line(surf, (255, 255, 255), (cx + ox * u - 0.8 * u, cy - h * 0.5 * u), (cx + ox * u - 0.8 * u, cy - h * 0.85 * u), 1.1 * u)
    elif kind == "puddle":
        ellipse(surf, (40, 78, 84), cx - 9 * u, cy - 5 * u, 18 * u, 10 * u)
        ellipse(surf, (74, 138, 146), cx - 7 * u, cy - 3.6 * u, 12 * u, 6 * u)
        pygame.draw.ellipse(surf, (150, 210, 214), pygame.Rect(_i(cx - 4 * u), _i(cy - 2 * u), max(1, _i(7 * u)), max(1, _i(3 * u))), 1)
    elif kind == "slime":
        for ox, oy, r in ((0, 0, 5), (-5, 2, 3), (5, 3, 2.5)):
            circle(surf, (100, 190, 70), cx + ox * u, cy + oy * u, r * u)
        circle(surf, (170, 240, 120), cx - 1.6 * u, cy - 1.6 * u, 1.6 * u)
    elif kind == "pipe":
        y0 = py + tile * 0.6
        line(surf, (50, 56, 60), (px, y0 + 2), (px + tile, y0 + 2), 6 * u)
        line(surf, (110, 120, 126), (px, y0), (px + tile, y0), 5 * u)
        line(surf, (176, 186, 190), (px, y0 - 1.4 * u), (px + tile, y0 - 1.4 * u), 1.4 * u)
        for bx in (4, tile - 5):
            circle(surf, (70, 76, 80), px + bx, y0, 2.6 * u)
    elif kind == "gear":
        for k in range(8):
            a = k * math.pi / 4
            line(surf, (96, 96, 104), (cx + math.cos(a) * 5 * u, cy + math.sin(a) * 5 * u),
                 (cx + math.cos(a) * 9 * u, cy + math.sin(a) * 9 * u), 4 * u)
        circle(surf, (110, 110, 118), cx, cy, 7 * u)
        circle(surf, (146, 146, 156), cx - 1.4 * u, cy - 1.4 * u, 3 * u)
        circle(surf, th["floor"][0], cx, cy, 2.6 * u)
    elif kind == "oil":
        ellipse(surf, (22, 20, 26), cx - 9 * u, cy - 5 * u, 18 * u, 10 * u)
        ellipse(surf, (74, 70, 96), cx - 6 * u, cy - 3 * u, 8 * u, 3 * u)
    elif kind == "candle":
        rrect(surf, (244, 238, 220), cx - 2.4 * u, cy - 2 * u, 4.8 * u, 9 * u, 1.4 * u)
        rrect(surf, (214, 206, 184), cx + 0.4 * u, cy - 2 * u, 2 * u, 9 * u, 1 * u)
        ellipse(surf, (250, 150, 40), cx - 1.8 * u, cy - 7 * u, 3.6 * u, 6 * u)
        ellipse(surf, (255, 226, 110), cx - 0.9 * u, cy - 5.6 * u, 1.8 * u, 3.4 * u)
        ellipse(surf, (230, 220, 196), cx - 5 * u, cy + 6 * u, 10 * u, 3 * u)
    elif kind == "blood":
        for ox, oy, r in ((0, 0, 5), (5, 3, 3), (-5, 2, 2.5)):
            circle(surf, (112, 22, 28), cx + ox * u, cy + oy * u, r * u)
        circle(surf, (86, 14, 22), cx, cy, 2.5 * u)
    elif kind == "flower":
        line(surf, (50, 100, 50), (cx, cy), (cx, cy + 6 * u), 1.4 * u)
        petal = rng.choice([(250, 250, 250), (255, 222, 80), (255, 150, 190), (190, 150, 255)])
        for k in range(5):
            a = k * 1.2566
            circle(surf, petal, cx + math.cos(a) * 3 * u, cy + math.sin(a) * 3 * u, 2.1 * u)
        circle(surf, (250, 200, 40), cx, cy, 1.6 * u)
    elif kind == "mushroom":
        rrect(surf, (236, 226, 204), cx - 1.8 * u, cy, 3.6 * u, 6 * u, 1 * u)
        ellipse(surf, (200, 50, 50), cx - 5 * u, cy - 4 * u, 10 * u, 7 * u)
        circle(surf, (255, 240, 240), cx - 2 * u, cy - 1.5 * u, 1.1 * u)
        circle(surf, (255, 240, 240), cx + 2 * u, cy - 2.5 * u, 1.1 * u)
    elif kind == "leaf":
        for ox, oy, col in ((0, 0, (150, 100, 40)), (5, 2, (190, 130, 50)), (-4, 3, (120, 90, 36))):
            ellipse(surf, col, cx + ox * u - 3 * u, cy + oy * u - 1.6 * u, 6 * u, 3.2 * u)
    elif kind == "rock":
        ellipse(surf, (120, 124, 120), cx - 6 * u, cy - 3 * u, 12 * u, 8 * u)
        ellipse(surf, (156, 160, 154), cx - 4 * u, cy - 2.5 * u, 6 * u, 3.5 * u)
    elif kind == "hazard":
        y0 = py + tile - _i(9 * u)
        pygame.draw.rect(surf, (36, 36, 40), (px, y0, tile, _i(7 * u)))
        for i in range(-1, tile // max(1, _i(8 * u)) + 1):
            x0 = px + i * _i(8 * u)
            poly(surf, (240, 200, 40), [(x0, y0 + 7 * u), (x0 + 4 * u, y0 + 7 * u), (x0 + 8 * u, y0), (x0 + 4 * u, y0)])
        pygame.draw.rect(surf, th["dot"], (px, y0, tile, _i(7 * u)), 1)
    elif kind == "acid":
        ellipse(surf, (70, 160, 70), cx - 8 * u, cy - 4 * u, 16 * u, 9 * u)
        ellipse(surf, (150, 240, 110), cx - 5 * u, cy - 2 * u, 9 * u, 4 * u)
    elif kind == "wire":
        pts = [(cx - 9 * u, cy), (cx - 3 * u, cy + 4 * u), (cx + 3 * u, cy - 3 * u), (cx + 9 * u, cy + 2 * u)]
        pygame.draw.lines(surf, (28, 28, 34), False, [(_i(a), _i(b)) for a, b in pts], max(1, _i(2 * u)))
        circle(surf, (255, 220, 90), pts[-1][0], pts[-1][1], 1.4 * u)
    elif kind == "cross":
        rrect(surf, (120, 190, 160), cx - 2 * u, cy - 6 * u, 4 * u, 12 * u)
        rrect(surf, (120, 190, 160), cx - 6 * u, cy - 2 * u, 12 * u, 4 * u)
    elif kind == "print":
        circle(surf, (130, 24, 30), cx, cy + 2 * u, 3.6 * u)
        for k in range(4):
            ellipse(surf, (130, 24, 30), cx - 4.5 * u + k * 2.8 * u, cy - 5 * u - (1 if k in (1, 2) else 0) * u, 2 * u, 5 * u)
    elif kind == "tomb":
        rrect(surf, (30, 34, 30), cx - 6 * u, cy - 6 * u, 14 * u, 15 * u, 5 * u)
        rrect(surf, (128, 132, 140), cx - 6 * u, cy - 8 * u, 12 * u, 14 * u, 5 * u)
        rrect(surf, (88, 92, 100), cx - 1 * u, cy - 6 * u, 2 * u, 8 * u)
        rrect(surf, (88, 92, 100), cx - 3.5 * u, cy - 4 * u, 7 * u, 2 * u)
    elif kind == "grass":
        for k in range(5):
            line(surf, (96, 104, 70), (cx + k * 1.6 * u - 3 * u, cy + 4 * u), (cx + k * 2.2 * u - 5 * u, cy - 3 * u), 1.2 * u)
    elif kind == "eye":
        ellipse(surf, (20, 4, 8), cx - 8 * u, cy - 5 * u, 16 * u, 10 * u)
        ellipse(surf, (240, 230, 220), cx - 7 * u, cy - 4 * u, 14 * u, 8 * u)
        circle(surf, (200, 30, 40) if th["floor_style"] == "flesh" else (60, 150, 255), cx, cy, 3.4 * u)
        circle(surf, (10, 0, 4), cx, cy, 1.6 * u)
    elif kind == "vein":
        pts = [(cx - 10 * u, cy - 2 * u), (cx - 4 * u, cy + 3 * u), (cx + 2 * u, cy - 3 * u), (cx + 10 * u, cy + 2 * u)]
        pygame.draw.lines(surf, (60, 8, 20), False, [(_i(a), _i(b)) for a, b in pts], max(1, _i(2 * u)))
    elif kind == "glowcrack":
        pts = [(cx - 9 * u, cy - 4 * u), (cx - 2 * u, cy + 1 * u), (cx + 3 * u, cy - 2 * u), (cx + 10 * u, cy + 5 * u)]
        ip = [(_i(a), _i(b)) for a, b in pts]
        pygame.draw.lines(surf, (30, 70, 130), False, ip, max(2, _i(3 * u)))
        pygame.draw.lines(surf, (110, 220, 255), False, ip, 1)
    elif kind == "rune":
        circle(surf, (40, 90, 160), cx, cy, 5 * u)
        circle(surf, th["floor"][0], cx, cy, 3.6 * u)
        line(surf, (110, 220, 255), (cx - 3 * u, cy + 2 * u), (cx, cy - 3 * u), 1.3 * u)
        line(surf, (110, 220, 255), (cx, cy - 3 * u), (cx + 3 * u, cy + 2 * u), 1.3 * u)


# ---------------------------------------------------------------- SÀN
def _draw_floor(surf, grid, x, y, tile, th, rng, sh):
    u = tile / 48.0
    px, py = x * tile, y * tile
    style = th["floor_style"]
    pygame.draw.rect(surf, th["floor"][(x + y) % 2], (px, py, tile, tile))

    if style == "grass":
        for _ in range(9):
            bx, by = px + rng.randint(2, tile - 3), py + rng.randint(6, tile - 2)
            col = rng.choice([(110, 156, 84), (62, 100, 54), (96, 138, 72)])
            line(surf, col, (bx, by), (bx + rng.randint(-2, 2), by - rng.randint(3, 7) * u), 1)
    elif style == "tile":
        pygame.draw.rect(surf, th["dot"], (px, py, tile, tile), 1)
    elif style == "metal":
        pygame.draw.rect(surf, th["dot"], (px, py, tile, tile), 1)
        pygame.draw.rect(surf, th["hi"], (px + 3, py + 3, tile - 6, tile - 6), 1)
        for ox, oy in ((5, 5), (tile - 6, 5), (5, tile - 6), (tile - 6, tile - 6)):
            circle(surf, th["dot"], px + ox, py + oy, 1.4 * u)
    elif style == "plank":
        for k in range(1, 3):
            pygame.draw.line(surf, th["dot"], (px, py + k * tile // 3), (px + tile - 1, py + k * tile // 3), 1)
        off = rng.randint(8, tile - 8)
        pygame.draw.line(surf, th["dot"], (px + off, py), (px + off, py + tile // 3), 1)
        pygame.draw.line(surf, th["dot"], (px + (off + tile // 2) % tile, py + tile // 3), (px + (off + tile // 2) % tile, py + 2 * tile // 3), 1)
    elif style == "checker":
        pygame.draw.rect(surf, th["dot"], (px, py, tile, tile), 1)
        pygame.draw.rect(surf, th["floor"][(x + y + 1) % 2], (px + tile // 4, py + tile // 4, tile // 2, tile // 2))
    elif style == "dirt":
        for _ in range(6):
            circle(surf, rng.choice([th["dot"], (92, 82, 66)]), px + rng.randint(3, tile - 4), py + rng.randint(3, tile - 4), rng.randint(1, 3) * u)
    elif style == "flesh":
        for _ in range(2):
            ax, ay = px + rng.randint(2, tile - 3), py + rng.randint(2, tile - 3)
            pygame.draw.lines(surf, th["dot"], False, [(ax, ay), (ax + rng.randint(-10, 10) * u, ay + rng.randint(-10, 10) * u),
                                                        (ax + rng.randint(-14, 14) * u, ay + rng.randint(-14, 14) * u)], 1)
    elif style == "void":
        pygame.draw.rect(surf, th["dot"], (px, py, tile, tile), 1)
        for _ in range(3):
            surf.set_at((px + rng.randint(2, tile - 3), py + rng.randint(2, tile - 3)), th["hi"])

    for _ in range(3):
        surf.set_at((px + rng.randint(2, tile - 3), py + rng.randint(2, tile - 3)), th["dot"])
    if th["decals"] and rng.random() < 0.17:
        _decal(surf, rng.choice(th["decals"]), px, py, tile, rng, th)
    if grid.is_wall(x, y - 1):                          # bóng đổ từ tường phía trên
        surf.blit(sh["band"], (px, py))
    if grid.is_wall(x - 1, y):                          # bóng đổ hai bên: sàn có chiều sâu hơn
        surf.blit(sh["left"], (px, py))
    if grid.is_wall(x + 1, y):
        surf.blit(sh["right"], (px + tile - sh["right"].get_width(), py))


# ---------------------------------------------------------------- TƯỜNG
def _wall_top(surf, style, px, py, tile, top_h, th, rng):
    u = tile / 48.0
    pygame.draw.rect(surf, th["wall_top"], (px, py, tile, top_h))
    if style == "hedge":                                 # tán lá
        for _ in range(9):
            r = rng.randint(3, 6) * u
            circle(surf, rng.choice([th["hi"], (30, 74, 40), (62, 124, 70), th["wall_top"]]),
                   px + rng.randint(_i(r), max(_i(r) + 1, tile - _i(r))), py + rng.randint(_i(r), max(_i(r) + 1, top_h - _i(r))), r)
    elif style in ("panel", "panel2"):
        pygame.draw.rect(surf, th["mortar"], (px + 2, py + 2, tile - 4, max(2, top_h - 4)), 1)
        for ox, oy in ((4, 4), (tile - 5, 4)):
            circle(surf, th["hi"], px + ox, py + oy, 1.4 * u)
    elif style == "rock":                                # đá tảng gồ ghề
        for _ in range(7):
            r = rng.randint(4, 8) * u
            circle(surf, rng.choice([th["hi"], th["wall_front"], (74, 68, 66), th["wall_top"]]),
                   px + rng.randint(_i(r), max(_i(r) + 1, tile - _i(r))), py + rng.randint(_i(r), max(_i(r) + 1, top_h - _i(r))), r)
    elif style == "organic":
        for _ in range(2):
            ax, ay = px + rng.randint(2, tile - 3), py + rng.randint(2, max(3, top_h - 3))
            pygame.draw.lines(surf, (30, 4, 14), False, [(ax, ay), (ax + rng.randint(-10, 10) * u, ay + rng.randint(-8, 8) * u),
                                                          (ax + rng.randint(-14, 14) * u, ay + rng.randint(-10, 10) * u)], 2)
    elif style == "rune":
        for _ in range(3):
            surf.set_at((px + rng.randint(2, tile - 3), py + rng.randint(2, max(3, top_h - 3))), th["hi"])
    else:
        for _ in range(6):
            surf.set_at((px + rng.randint(2, tile - 3), py + rng.randint(2, max(3, top_h - 3))),
                        th["hi"] if rng.random() < 0.5 else th["mortar"])


def _wall_front(surf, style, px, fy, tile, fh, th, rng):
    u = tile / 48.0
    pygame.draw.rect(surf, th["wall_front"], (px, fy, tile, fh))
    pygame.draw.line(surf, th["mortar"], (px, fy), (px + tile - 1, fy), 2)
    bh = max(2, fh // 2)
    if style == "hedge":
        for _ in range(8):
            circle(surf, rng.choice([(24, 58, 34), (44, 92, 52), (36, 78, 44)]),
                   px + rng.randint(2, tile - 3), fy + rng.randint(3, max(4, fh - 2)), rng.randint(3, 5) * u)
        pygame.draw.rect(surf, th["mortar"], (px, fy + fh - 3, tile, 3))
    elif style == "brick":
        pygame.draw.line(surf, th["hi"], (px, fy + 2), (px + tile - 1, fy + 2), 1)
        pygame.draw.line(surf, th["mortar"], (px, fy + bh), (px + tile - 1, fy + bh), 1)
        pygame.draw.line(surf, th["mortar"], (px + tile // 2, fy + 2), (px + tile // 2, fy + bh), 1)
        for jx in (px + tile // 4, px + 3 * tile // 4):
            pygame.draw.line(surf, th["mortar"], (jx, fy + bh), (jx, fy + fh), 1)
        pygame.draw.line(surf, th["mortar"], (px, fy + fh - 1), (px + tile - 1, fy + fh - 1), 1)
    elif style in ("panel", "panel2"):
        pygame.draw.line(surf, th["hi"], (px, fy + 2), (px + tile - 1, fy + 2), 1)
        pygame.draw.rect(surf, th["hi"] if style == "panel" else (96, 190, 150), (px + 2, fy + bh - 1, tile - 4, max(2, _i(3 * u))))
        for k in range(3):
            led = rng.choice([(80, 240, 120), (240, 70, 60), (90, 200, 255)]) if style == "panel" else (230, 250, 240)
            circle(surf, led, px + 8 * u + k * 8 * u, fy + fh - 5 * u, 1.5 * u)
    elif style == "wood":
        for k in range(1, 3):
            pygame.draw.line(surf, th["mortar"], (px, fy + k * fh // 3), (px + tile - 1, fy + k * fh // 3), 1)
        if rng.random() < 0.7:                           # kệ hàng: chai lọ và sách
            for k in range(4):
                col = rng.choice([(200, 60, 60), (70, 150, 220), (90, 200, 120), (230, 190, 70), (170, 90, 200)])
                rrect(surf, col, px + 5 * u + k * 10 * u, fy + 3, 6 * u, max(3, _i(fh * 0.4)), 1.5 * u)
    elif style == "fence":
        pygame.draw.rect(surf, (18, 20, 28), (px, fy + 2, tile, fh - 2))
        for k in range(0, tile, max(4, _i(7 * u))):
            pygame.draw.line(surf, (96, 100, 118), (px + k + 2, fy + 3), (px + k + 2, fy + fh - 1), max(1, _i(2 * u)))
            poly(surf, (126, 130, 150), [(px + k, fy + 4), (px + k + 4 * u, fy + 4), (px + k + 2 * u, fy - 2 * u)])
        pygame.draw.line(surf, (96, 100, 118), (px, fy + fh // 2), (px + tile - 1, fy + fh // 2), max(1, _i(2 * u)))
    elif style == "rock":
        for _ in range(2):
            ax = px + rng.randint(3, tile - 4)
            pygame.draw.line(surf, th["mortar"], (ax, fy + 2), (ax + rng.randint(-5, 5), fy + fh), 1)
        if rng.random() < 0.3:                           # mạch quặng phát sáng
            col = rng.choice([(90, 220, 255), (255, 170, 60)])
            cx, cy = px + rng.randint(8, tile - 8), fy + fh * 0.55
            poly(surf, col, [(cx, cy - 4 * u), (cx + 2.4 * u, cy), (cx, cy + 4 * u), (cx - 2.4 * u, cy)])
    elif style == "organic":
        for _ in range(3):
            vx = px + rng.randint(3, tile - 4)
            pygame.draw.line(surf, (28, 4, 12), (vx, fy + 2), (vx + rng.randint(-4, 4), fy + fh), 2)
        if rng.random() < 0.18:
            ellipse(surf, (230, 220, 210), px + tile / 2 - 6 * u, fy + fh / 2 - 3 * u, 12 * u, 7 * u)
            circle(surf, (200, 30, 40), px + tile / 2, fy + fh / 2, 2.6 * u)
            circle(surf, (10, 0, 4), px + tile / 2, fy + fh / 2, 1.2 * u)
    elif style == "rune":
        if rng.random() < 0.55:
            cx, cy = px + tile / 2, fy + fh / 2
            circle(surf, (40, 100, 170), cx, cy, 4.5 * u)
            circle(surf, th["wall_front"], cx, cy, 3 * u)
            line(surf, (110, 220, 255), (cx - 3 * u, cy + 2 * u), (cx, cy - 3 * u), 1.2 * u)
            line(surf, (110, 220, 255), (cx, cy - 3 * u), (cx + 3 * u, cy + 2 * u), 1.2 * u)
    pygame.draw.line(surf, th["mortar"], (px, fy + fh - 1), (px + tile - 1, fy + fh - 1), 1)


def _draw_wall(surf, grid, x, y, tile, th, rng, lights, sh):
    u = tile / 48.0
    px, py = x * tile, y * tile
    style = th["wall_style"]
    front = not grid.is_wall(x, y + 1)                   # có sàn bên dưới -> thấy mặt trước tường
    fh = _i(tile * 0.34) if front else 0
    top_h = tile - fh
    _wall_top(surf, style, px, py, tile, top_h, th, rng)
    if not grid.is_wall(x, y - 1):
        pygame.draw.line(surf, th["hi"], (px, py), (px + tile - 1, py), 2)
    if not grid.is_wall(x - 1, y):
        pygame.draw.line(surf, th["hi"], (px, py), (px, py + top_h), 1)
    if not grid.is_wall(x + 1, y):
        pygame.draw.line(surf, th["mortar"], (px + tile - 1, py), (px + tile - 1, py + top_h), 2)
    if not front:
        return
    fy = py + top_h
    _wall_front(surf, style, px, fy, tile, fh, th, rng)
    surf.blit(sh["front"], (px, fy))                     # mặt trước tối dần xuống chân tường

    kind = th.get("light")
    if kind and rng.random() < th.get("density", 0.08):
        cx, cy = px + tile / 2, fy + fh * 0.45
        if kind == "torch":
            rrect(surf, OUTLINE, cx - 3 * u, cy - 1 * u, 6 * u, 11 * u, 2 * u)
            rrect(surf, (110, 76, 44), cx - 2 * u, cy, 4 * u, 9 * u, 1.5 * u)
        elif kind == "lantern":
            line(surf, OUTLINE, (cx, cy - 4 * u), (cx, cy), 1.5 * u)
            rrect(surf, OUTLINE, cx - 4 * u, cy, 8 * u, 10 * u, 2 * u)
            rrect(surf, (255, 196, 90), cx - 3 * u, cy + 1 * u, 6 * u, 8 * u, 1.5 * u)
        else:                                            # lamp: bóng đèn huỳnh quang
            rrect(surf, OUTLINE, cx - 9 * u, cy - 2 * u, 18 * u, 7 * u, 2 * u)
            rrect(surf, th.get("lamp", (230, 255, 245)), cx - 8 * u, cy - 1 * u, 16 * u, 5 * u, 2 * u)
        lights.append((cx, cy, kind))


# ---------------------------------------------------------------- ĐỒ TRANG TRÍ CỬA HÀNG
def _draw_decor(surf, grid, tile, th):
    u = tile / 48.0
    rug = pygame.Rect(4 * tile + tile // 4, 4 * tile + tile // 5, 7 * tile - tile // 2, 3 * tile - tile // 3)
    pygame.draw.rect(surf, (120, 24, 34), rug, border_radius=_i(6 * u))
    pygame.draw.rect(surf, (226, 184, 80), rug, max(1, _i(3 * u)), border_radius=_i(6 * u))
    inner = rug.inflate(-_i(14 * u), -_i(14 * u))
    pygame.draw.rect(surf, (170, 50, 56), inner, 1, border_radius=_i(4 * u))
    for k in range(7):
        circle(surf, (226, 184, 80), rug.x + rug.width * (k + 0.5) / 7, rug.centery, 3 * u)

    for (x, y), kind in grid.decor.items():
        px, py = x * tile, y * tile
        if kind == "C":                                  # quầy hàng
            rrect(surf, OUTLINE, px - 1, py + 4 * u, tile + 2, tile - 5 * u, 4 * u)
            rrect(surf, (96, 62, 34), px, py + 22 * u, tile, 22 * u, 3 * u)
            rrect(surf, (176, 124, 70), px, py + 6 * u, tile, 20 * u, 3 * u)
            pygame.draw.line(surf, (226, 184, 80), (px, py + 22 * u), (px + tile - 1, py + 22 * u), max(1, _i(2 * u)))
            if x % 2 == 0:
                for k in range(3):
                    circle(surf, (250, 210, 70), px + 14 * u + k * 6 * u, py + 12 * u, 2.4 * u)
            else:
                rrect(surf, (70, 150, 220), px + 16 * u, py + 3 * u, 6 * u, 10 * u, 2 * u)
                rrect(surf, (200, 60, 60), px + 26 * u, py + 5 * u, 6 * u, 8 * u, 2 * u)
        elif kind == "B":                                # thùng gỗ
            rrect(surf, OUTLINE, px + 5 * u, py + 6 * u, tile - 10 * u, tile - 10 * u, 3 * u)
            rrect(surf, (150, 102, 56), px + 6 * u, py + 7 * u, tile - 12 * u, tile - 12 * u, 3 * u)
            for k in (1, 2):
                pygame.draw.line(surf, (92, 60, 32), (px + 6 * u, py + 7 * u + k * (tile - 12 * u) / 3),
                                 (px + tile - 6 * u, py + 7 * u + k * (tile - 12 * u) / 3), 1)
            line(surf, (92, 60, 32), (px + 8 * u, py + 9 * u), (px + tile - 8 * u, py + tile - 7 * u), 2 * u)
            line(surf, (92, 60, 32), (px + tile - 8 * u, py + 9 * u), (px + 8 * u, py + tile - 7 * u), 2 * u)


# ---------------------------------------------------------------- DỰNG MAP
def build_map_surface(grid, tile, theme_id, seed):
    """Vẽ phần tĩnh (sàn, tường, hoa văn, đồ trang trí) một lần. Trả về (surface, danh sách đèn)."""
    th = THEMES[theme_id]
    rng = random.Random(seed)
    surf = pygame.Surface((grid.cols * tile, grid.rows * tile))
    surf.fill(th["mortar"])

    band_h = max(3, _i(tile * 0.26))
    band = pygame.Surface((tile, band_h), pygame.SRCALPHA)
    for i in range(band_h):
        pygame.draw.line(band, (0, 0, 0, _i(110 * (1 - i / band_h))), (0, i), (tile, i))
    side_w = max(2, _i(tile * 0.16))
    left, right = pygame.Surface((side_w, tile), pygame.SRCALPHA), pygame.Surface((side_w, tile), pygame.SRCALPHA)
    for i in range(side_w):
        a = _i(80 * (1 - i / side_w))
        pygame.draw.line(left, (0, 0, 0, a), (i, 0), (i, tile))
        pygame.draw.line(right, (0, 0, 0, a), (side_w - 1 - i, 0), (side_w - 1 - i, tile))
    fh = _i(tile * 0.34)
    front = pygame.Surface((tile, fh), pygame.SRCALPHA)
    for i in range(fh):
        pygame.draw.line(front, (0, 0, 0, _i(10 + 80 * i / fh)), (0, i), (tile, i))
    sh = {"band": band, "left": left, "right": right, "front": front}

    lights = []
    for y in range(grid.rows):
        for x in range(grid.cols):
            if grid.is_wall(x, y):
                _draw_wall(surf, grid, x, y, tile, th, rng, lights, sh)
            else:
                _draw_floor(surf, grid, x, y, tile, th, rng, sh)
    if grid.decor:
        _draw_decor(surf, grid, tile, th)
    return surf, lights


# ---------------------------------------------------------------- HIỆU ỨNG ĐỘNG
def draw_lights(surf, lights, tile, t, th):
    u = tile / 48.0
    for i, (cx, cy, kind) in enumerate(lights):
        if kind == "torch":
            f = 0.5 * math.sin(t * 9 + i * 1.7) + 0.5 * math.sin(t * 14 + i * 0.6)
            blit_glow(surf, cx, cy - 6 * u, 40 * u * (1 + 0.06 * f), (255, 170, 60), 85 + 30 * f)
            h, w = 11 * u + 2.5 * u * f, 5.5 * u
            ellipse(surf, (240, 110, 30), cx - w, cy - 2 * u - h * 0.55, 2 * w, h * 0.75)
            poly(surf, (240, 110, 30), [(cx - w * 0.9, cy - 3 * u), (cx + f * 1.2 * u, cy - 2 * u - h * 1.05), (cx + w * 0.9, cy - 3 * u)])
            ellipse(surf, (255, 205, 80), cx - w * 0.55, cy - 2 * u - h * 0.45, w * 1.1, h * 0.55)
            circle(surf, (255, 242, 180), cx, cy - 3.5 * u, 1.8 * u)
        elif kind == "lantern":
            f = 0.5 * math.sin(t * 5 + i * 2.3)
            blit_glow(surf, cx, cy + 5 * u, 38 * u, (255, 190, 100), 80 + 14 * f)
        else:                                            # lamp: thỉnh thoảng nhấp nháy tắt
            off = ((int(t * 4) * 7919 + i * 104729) % 53) == 0      # hiếm khi chớp tắt
            if not off:
                blit_glow(surf, cx, cy + 3 * u, 42 * u, th.get("lamp", (230, 255, 245)), 70)


def draw_ambient(surf, tile, t, th):
    """Sương mù trôi và đom đóm (chỉ một số khu vực)."""
    w, h = surf.get_size()
    if "fog" in th.get("ambient", ()):
        for i in range(5):
            x = w * (((i * 0.23 + t * (0.010 + 0.004 * (i % 2))) % 1.3) - 0.15)
            y = h * (0.14 + 0.19 * i) + math.sin(t * 0.4 + i) * tile * 0.5
            blit_glow(surf, x, y, tile * 5.5, th["fog"], 46)
    if "fireflies" in th.get("ambient", ()):
        for i in range(14):
            x = w * (0.5 + 0.46 * math.sin(t * 0.13 * (i % 5 + 1) + i))
            y = h * (0.5 + 0.46 * math.sin(t * 0.11 * (i % 4 + 2) + i * 2))
            pulse = 0.5 + 0.5 * math.sin(t * 2.2 + i * 1.9)
            blit_glow(surf, x, y, tile * 0.7, (240, 255, 140), 150 * pulse)
            circle(surf, (255, 255, 200), x, y, max(1.0, tile / 24.0))


def draw_ambient_extra(surf, tile, t, th):
    """Tia lửa bay lên (nhà máy) và hạt bụi lơ lửng (lâu đài)."""
    w, h = surf.get_size()
    amb = th.get("ambient", ())
    if "sparks" in amb:
        for i in range(16):
            ph = (t * (0.07 + 0.03 * (i % 3)) + i * 0.137) % 1.0
            x = w * (0.08 + 0.84 * ((i * 0.381) % 1.0)) + math.sin(t * 1.4 + i) * tile * 0.3
            y = h * (1.0 - ph)
            blit_glow(surf, x, y, tile * 0.32, (255, 170, 70), 170 * (1 - ph))
            circle(surf, (255, 226, 150), x, y, max(1.0, tile / 30.0))
    if "motes" in amb:
        for i in range(22):
            x = w * (((i * 0.173) + t * 0.004 * (i % 4 + 1)) % 1.0)
            y = h * (0.5 + 0.45 * math.sin(t * 0.2 * (i % 3 + 1) + i))
            alpha_circle(surf, (230, 226, 255, 70), x, y, max(1.0, tile / 28.0))


def build_vignette(size):
    """Viền tối ở rìa màn hình để tạo không khí."""
    w, h = size
    small = pygame.Surface((32, 20), pygame.SRCALPHA)
    for yy in range(20):
        for xx in range(32):
            dx, dy = (xx + 0.5) / 32 * 2 - 1, (yy + 0.5) / 20 * 2 - 1
            d = math.sqrt(0.8 * dx * dx + 0.8 * dy * dy)
            a = _i(max(0.0, min(1.0, (d - 0.5) / 0.6)) ** 1.6 * 140)
            small.set_at((xx, yy), (0, 0, 0, a))
    return pygame.transform.smoothscale(small, (max(1, w), max(1, h)))
