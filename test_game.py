"""
test_game.py - Kiểm thử Zombie Maze (pytest, hoặc  python tests/run_all.py  nếu chưa cài pytest).
Không cần màn hình: nếu máy không có pygame thì conftest dùng bản giả tests/fake_pygame.py.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import pygame

import config
import savedata
import sound
from config import *
from levelgen import generate_level, shop_layout
from logic import Grid, LevelState
from search import ALGORITHMS, astar, bfs, dfs

HERE = os.path.dirname(os.path.abspath(__file__))

# Phòng thử nghiệm: tường dọc ở x=9 chia đôi, zombie ở phía bên kia tường.
ROOM = [
    "#####################",
    "#P.......#..........#",
    "#........#..........#",
    "#........#..........#",
    "#........#.........Z#",
    "#........#..........#",
    "#........#.........E#",
    "#####################",
]
EMPTY_INV = {k: 0 for k in INVENTORY_KEYS}


def make(index=12, diff="easy", rows=ROOM, items=(), inv=None, gold=0):
    inventory = dict(EMPTY_INV)
    inventory.update(inv or {})
    ls = LevelState(index, {"rows": list(rows), "items": list(items), "info": {}}, 1, inventory, gold, diff)
    ls.start_play()
    if ls.zombie:
        ls.zombie.wake_t = 10 ** 6                    # zombie đứng yên để test hiệu ứng riêng lẻ
    ls.events.clear()
    return ls


def run(ls, seconds, dt=0.05, move=(0, 0)):
    for _ in range(int(seconds / dt)):
        ls.update(dt, move[0], move[1], False)


def names(ls):
    return [e[0] for e in ls.events]


# ======================================================================= TỐC ĐỘ ZOMBIE THEO ĐỘ KHÓ / LOẠI
def test_night_levels_normal_mode_use_normal_speed():
    assert make(12, "easy").zombie_base_speed == ZOMBIE_SPEED          # màn 13 (thợ săn, tốc độ thường)
    assert abs(make(13, "easy").zombie_base_speed - ZOMBIE_SPEED * 0.85) < 1e-9      # màn 14 lực sĩ chậm hơn 15%
    assert make(12, "easy").berserk_mult == BERSERK_MULT                # cuồng bạo cũng như màn thường
    assert make(4, "easy").zombie_base_speed == ZOMBIE_SPEED


def test_hard_and_nightmare_speeds():
    hard, night = make(4, "hard"), make(4, "nightmare")
    assert hard.zombie_base_speed == ZOMBIE_SPEED * NIGHTMARE_SPEED_MULT
    assert hard.berserk_mult == NIGHTMARE_BERSERK_MULT
    assert abs(night.zombie_base_speed - ZOMBIE_SPEED * NIGHTMARE_SPEED_MULT * 1.2) < 1e-9
    assert night.zombie_base_speed > PLAYER_SPEED * night.sprint_mult * 0.8    # nhanh hơn chạy bộ
    assert night.zombie_base_speed > PLAYER_SPEED
    assert night.zombie_base_speed < PLAYER_SPEED * night.sprint_mult          # nhưng chậm hơn chạy nước rút (x2)


def test_nightmare_sprint_is_double():
    ls = make(4, "nightmare")
    assert ls.sprint_mult == 2.0
    assert ls.potion_sprint_mult == 2.5
    assert make(4, "easy").sprint_mult == SPRINT_MULT


def test_zombie_kinds_assignment_and_hearing():
    assert make(5, "easy").zkind is ZOMBIE_KINDS["hunter"] and make(9, "easy").zombie.tint == ZOMBIE_KINDS["brute"]["tint"]
    assert LEVELS[5]["zombie_kind"] == "hunter" and LEVELS[9]["zombie_kind"] == "brute"
    assert LEVELS[10]["zombie_kind"] == "hunter" and LEVELS[12]["zombie_kind"] == "hunter" and LEVELS[13]["zombie_kind"] == "brute"
    assert abs(make(12).berserk_radius - BERSERK_RADIUS * 1.7) < 1e-9
    assert make(4).berserk_radius == BERSERK_RADIUS
    assert LEVELS[12]["z_min_euclid"] > LEVELS[4]["z_min_euclid"]


# ======================================================================= TÍN HIỆU MỖI 1 GIÂY Ở MÀN 13, 14
def test_pulse_config_and_rate():
    assert LEVELS[12]["pulse"] == (1.0, 1.0) and LEVELS[13]["pulse"] == (1.0, 1.0)
    assert LEVELS[4]["pulse"] == (PULSE_MIN, PULSE_MAX)
    ls = make(12)
    ls.zombie.vx, ls.zombie.vy = 19.0, 4.0
    count = 0
    for _ in range(200):                                                   # 10 giây
        ls.update(0.05, 0, 0, False)
        count += names(ls).count("pulse")
        ls.events.clear()
    assert 9 <= count <= 11, count


# ======================================================================= CỬA HÀNG
def test_shop_stock_rules():
    for diff in DIFFICULTIES:
        for i in (3, 7):
            assert "holy" in level_cfg(i, diff)["stock"]                  # nước thánh bán cả ở shop thường
            assert "horcrux" not in level_cfg(i, diff)["stock"]
        assert "horcrux" in level_cfg(11, diff)["stock"] and "holy" in level_cfg(11, diff)["stock"]
    assert "plasma" in level_cfg(11, "easy")["stock"]                     # shop 12 trước màn tối
    assert "plasma" not in level_cfg(3, "easy")["stock"] and "plasma" not in level_cfg(7, "easy")["stock"]
    for diff in ("hard", "nightmare"):
        assert all("plasma" in level_cfg(i, diff)["stock"] for i in (3, 7, 11))
    assert all("flashlight" not in c["stock"] for c in LEVELS)            # đèn không bán nữa


def test_plasma_price_and_single_purchase():
    import shop
    for diff in DIFFICULTIES:
        assert make(3, diff, rows=shop_layout()["rows"]).price_of("plasma") == PLASMA_PRICE == 500
    ls = make(11, "easy", rows=shop_layout()["rows"], gold=2000)
    ui = shop.ShopUI({})
    ui.say = lambda *a, **k: None
    i = ls.cfg["stock"].index("plasma")
    assert ui.try_buy(ls, i) is True and ls.inventory["plasma"] == 1 and ls.gold == 1500
    assert ui.try_buy(ls, i) is False and ls.inventory["plasma"] == 1 and ls.gold == 1500


# ======================================================================= ĐỘ KHÓ
def test_difficulty_definitions():
    assert DIFFICULTIES["hard"]["name"] == "Siêu khó" and DIFFICULTIES["nightmare"]["name"] == "Ác mộng"
    assert list(DIFFICULTIES) == ["easy", "hard", "nightmare"]
    for i, c in enumerate(LEVELS):
        cfg = level_cfg(i, "nightmare")
        if c["shop"]:
            assert not cfg["dark"]
        else:
            assert cfg["dark"] and (cfg["cols"], cfg["rows"]) == BIG_MAP          # mọi màn: map rộng + tắt đèn
    assert level_cfg(0, "nightmare")["chest_density"] > level_cfg(0, "hard")["chest_density"] > level_cfg(0, "easy")["chest_density"]
    assert not level_cfg(0, "easy")["dark"] and level_cfg(0, "hard")["dark"]


# ======================================================================= RƯƠNG + HẠT VÀNG
def test_chests_never_contain_gold():
    for diff in DIFFICULTIES:
        for idx in (0, 4, 8, 12):
            cfg = level_cfg(idx, diff)
            ls = LevelState(idx, generate_level(cfg, 77 + idx), 77 + idx, dict(EMPTY_INV), 0, diff)
            kinds = {c[0] for c in ls.items.values()}
            assert kinds <= {"key", "item", "empty"}, kinds
            assert "key" in kinds
            if idx == 12:
                assert "item" not in kinds                                   # màn 13: chỉ rương trống + chìa


def test_pellets_cover_walkable_cells_and_values():
    ls = make(4, items=[(5, 3, "key_chest")])
    floor = sum(1 for y in range(ls.grid.rows) for x in range(ls.grid.cols) if ls.grid.is_walkable(x, y))
    assert ls.pellets_total == floor - 3                                      # trừ ô P, ô cửa E và ô rương
    assert (5, 3) not in ls.pellets and ls.grid.player_start not in ls.pellets and ls.grid.exit_pos not in ls.pellets
    assert make(4, "easy").pellet_value == 4 and make(4, "hard").pellet_value == 5 and make(4, "nightmare").pellet_value == 3
    assert not make(3, rows=shop_layout()["rows"]).pellets                    # cửa hàng không có hạt vàng


def test_pellet_pickup_gives_fixed_value():
    ls = make(4, gold=10)
    c = (3, 3)
    ls.player.vx, ls.player.vy = 3.0, 3.0
    ls._pickup_gold()
    assert ls.gold == 14 and c not in ls.pellets and "gold" in names(ls)
    ls.events.clear()
    ls._pickup_gold()                                                         # hạt đã nhặt rồi: không cộng thêm
    assert ls.gold == 14 and "gold" not in names(ls)


def test_economy_is_reasonable():
    """Nhặt hết hạt trong một màn thường: không dư thừa so với giá cửa hàng (200-777)."""
    for idx, diff in ((0, "easy"), (4, "easy"), (8, "easy")):
        cfg = level_cfg(idx, diff)
        cells = [generate_level(cfg, s)["info"]["floor_cells"] for s in range(3)]
        total = max(cells) * 4
        assert 300 <= total <= 900, (idx, total)


# ======================================================================= ĐÈN XUYÊN THẤU + PIN PLASMA
def test_flashlight_only_in_dark_levels():
    ls = make(4, "easy")                                                      # màn sáng
    assert ls.use_flashlight() is False and "flash_nodark" in names(ls) and not ls.beams


def test_flashlight_beam_pierces_walls_to_far_edge_and_is_fixed():
    ls = make(12)
    p = ls.player
    p.fx, p.fy = 1, 0
    assert ls.use_flashlight() is True
    lit = ls.lit_cells
    assert (19, 1) in lit and (20, 1) in lit                                  # tới tận tường đối diện (rìa map)
    assert (9, 1) in lit and (12, 2) in lit                                   # xuyên qua bức tường ở giữa
    assert (19, 4) in lit                                                     # trong góc 30°
    assert (19, 7) not in lit and (5, 6) not in lit                           # ngoài quạt
    before = dict(lit)
    p.vx, p.vy = 15.0, 5.0                                                    # đi chỗ khác: chùm sáng KHÔNG đi theo
    ls.update(0.05, 0, 0, False)
    assert ls.lit_cells == before
    assert all(c in ls.visible for c in before)                               # vùng đó vẫn nhìn thấy được


def test_flashlight_stuns_zombie_in_beam_only_at_activation():
    ls = make(12)
    ls.player.fx, ls.player.fy = 1, 0
    ls.use_flashlight()
    assert ls.zombie.stun_t == FLASH_STUN and "flash_hit" in names(ls)        # zombie ở (19,4) nằm trong quạt, sau tường

    ls2 = make(12)
    ls2.player.fx, ls2.player.fy = 1, 0
    ls2.zombie.vx, ls2.zombie.vy = 19.0, 7.0                                  # ngoài quạt
    ls2.use_flashlight()
    assert ls2.zombie.stun_t == 0 and "flash_hit" not in names(ls2)

    ls3 = make(12)
    ls3.player.fx, ls3.player.fy = 1, 0
    ls3.zombie.vx, ls3.zombie.vy = 19.0, 7.0
    ls3.use_flashlight()
    ls3.zombie.vx, ls3.zombie.vy = 19.0, 1.0                                  # sau đó đi vào vùng sáng: không bị choáng nữa
    run(ls3, 1.0)
    assert ls3.zombie.stun_t <= 0


def test_flashlight_single_use_without_plasma():
    ls = make(12)
    assert ls.use_flashlight() and ls.player.flash_ready is False
    run(ls, 30)
    assert ls.player.flash_ready is False                                     # không có pin: không sạc lại
    ls.events.clear()
    assert ls.use_flashlight() is False and "flash_wait" in names(ls) and len(ls.beams) == 1


def test_plasma_recharges_every_7_seconds():
    ls = make(12, inv={"plasma": 1})
    ls.player.fx, ls.player.fy = 1, 0
    assert ls.use_flashlight() and ls.player.flash_cd == FLASH_RECHARGE == 7.0
    run(ls, 6.5)
    assert ls.player.flash_ready is False
    ls.events.clear()
    run(ls, 0.7)
    assert ls.player.flash_ready is True and "flash_ready" in names(ls)
    ls.player.fx, ls.player.fy = 0, 1
    assert ls.use_flashlight() and len(ls.beams) == 2                         # dùng tiếp được, chùm cũ vẫn còn
    assert (1, 6) in ls.lit_cells and (19, 1) in ls.lit_cells


def test_flashlight_ends_with_level_or_death():
    ls = make(12)
    ls.use_flashlight()
    fresh = make(12)                                                          # màn mới / chơi lại sau khi chết: không còn chùm sáng cũ
    assert not fresh.beams and not fresh.lit_cells and fresh.player.flash_ready


# ======================================================================= CHOÁNG: KHIÊN + LỰC SĨ
def test_shield_touch_stuns_zombie_every_time():
    ls = make(4)
    p, z = ls.player, ls.zombie
    p.ghost_t = SHIELD_TIME
    z.vx, z.vy = p.vx + 0.2, p.vy
    assert ls._check_contact() is False and ls.state == PLAYING
    assert z.stun_t == FLASH_STUN == 1.0 and names(ls).count("shield_stun") == 1
    ls._check_contact()                                                       # còn đang chạm: vẫn choáng, không báo lặp mỗi khung hình
    assert z.stun_t == FLASH_STUN and names(ls).count("shield_stun") == 1
    z.stun_t = 0.3                                                            # đang choáng dở mà còn chạm khiên: làm mới về 1 giây
    ls._check_contact()
    assert z.stun_t == FLASH_STUN
    z.stun_t = 0                                                              # hết choáng rồi chạm lại: CHOÁNG LẠI 1 giây (không có miễn choáng)
    ls._check_contact()
    assert z.stun_t == FLASH_STUN and names(ls).count("shield_stun") == 2
    z.vx, z.vy = p.vx + 3.0, p.vy                                             # ở xa thì không choáng
    z.stun_t = 0
    ls._check_contact()
    assert z.stun_t == 0


def test_item_durations_changed():
    assert SHIELD_TIME == 5.0 and POTION_TIME == 14.0 and FLASH_RECHARGE == 7.0
    ls = make(4, inv={"shield": 1, "speed": 1})
    ls.use_shield()
    ls.use_speed()
    assert ls.player.ghost_t == 5.0 and ls.player.potion_t == 14.0
    run(ls, 4.9)
    assert ls.player.ghost_t > 0                                              # khiên còn sau 4,9 giây (trước đây chỉ 3 giây)
    run(ls, 0.3)
    assert ls.player.ghost_t == 0


def test_brute_is_immune_to_stun():
    ls = make(13)
    z = ls.zombie
    assert z.kind == "brute" and z.tint is not None
    ls.player.fx, ls.player.fy = 1, 0
    ls.use_flashlight()
    assert z.stun_t == 0 and "stun_resist" in names(ls)
    ls.traps.add(z.cell)
    z.last_cell = (0, 0)
    ls.zombie.wake_t = 0
    ls.events.clear()
    ls.update(0.05, 0, 0, False)
    assert z.stun_t == 0 and "trap_ignored" in names(ls)


# ======================================================================= THUẬT TOÁN TÌM ĐƯỜNG
def test_astar_matches_bfs_length_and_dfs_reaches_goal():
    g = Grid(ROOM)
    g.cells[3][9] = "."                                                       # đục cửa trong tường
    cells = [(x, y) for y in range(g.rows) for x in range(g.cols) if g.is_walkable(x, y)]
    import random
    rng = random.Random(3)
    for _ in range(25):
        a, b = rng.choice(cells), rng.choice(cells)
        rb, ra, rd = bfs(g, a, b), astar(g, a, b), dfs(g, a, b)
        assert len(rb.path) == len(ra.path) and rb.path[0] == a and rb.path[-1] == b, (a, b)
        assert ra.path[0] == a and ra.path[-1] == b
        assert rd.path and rd.path[0] == a and rd.path[-1] == b
        for u, v in zip(rd.path, rd.path[1:]):
            assert abs(u[0] - v[0]) + abs(u[1] - v[1]) == 1                   # đường DFS liên tục từng ô
        assert len(rd.path) >= len(rb.path)
        assert len(ra.visited) <= len(rb.visited) + len(cells)


def test_zombie_chases_with_every_algorithm():
    rows = ["#############", "#P..........#", "#.#########.#", "#...........#", "#########..Z#", "#E..........#", "#############"]
    for algo in ALGORITHMS:
        ls = make(4, rows=rows)
        ls.set_algorithm(algo)
        ls.zombie.wake_t = 0
        ls.player.vx, ls.player.vy = 1.0, 1.0
        d0 = ls.zombie.dist_to(ls.player)
        run(ls, 6.0)
        assert ls.zombie.result is not None and ls.zombie.result.path, algo
        if algo != "DFS":
            assert ls.state == LOST or ls.zombie.dist_to(ls.player) < d0, algo   # BFS/A* áp sát người chơi đứng yên


# ======================================================================= SINH MÀN
def test_levelgen_is_winnable_in_every_difficulty():
    for diff in DIFFICULTIES:
        for idx in (0, 4, 8):
            lay = generate_level(level_cfg(idx, diff), 5 + idx)
            assert lay["info"]["min_turns"] is not None and lay["info"]["keys"] >= 1
            flat = "".join(lay["rows"])
            assert flat.count("P") == 1 and flat.count("Z") == 1 and flat.count("E") == 1
    big = generate_level(level_cfg(0, "nightmare"), 9)
    assert (len(big["rows"][0]), len(big["rows"])) == BIG_MAP


# ======================================================================= LƯU KỶ LỤC
def test_savedata_ranking_persistence_and_corruption():
    path = os.path.join(tempfile.mkdtemp(), "s.json")
    s = savedata.SaveData(path)
    assert s.best_time("easy") is None
    assert s.add_run("easy", 900, 500, today="2026-01-01") == 1
    assert s.add_run("easy", 1000, 400, today="2026-01-02") == 2
    assert s.add_run("easy", 800, 600, today="2026-01-03") == 1
    for t in (700, 710, 720, 730):
        s.add_run("easy", t, 1)
    assert s.add_run("easy", 5000, 1) is None                                 # ngoài top 5
    assert len(s.records["easy"]) == savedata.TOP_N and s.best_time("easy") == 700
    s.set_volume("music", 0.3)
    s2 = savedata.SaveData(path)                                              # đọc lại từ file
    assert s2.best_time("easy") == 700 and abs(s2.settings["music"] - 0.3) < 1e-9
    open(path, "w").write("{hỏng")
    s3 = savedata.SaveData(path)
    assert s3.best_time("easy") is None and s3.settings == savedata.DEFAULT_SETTINGS


# ======================================================================= ÂM THANH
def test_music_lookup_and_volume():
    folder = tempfile.mkdtemp()
    open(os.path.join(folder, "dark.ogg"), "w").close()
    open(os.path.join(folder, "bgm.mp3"), "w").close()
    assert sound.SoundFX.find_music("dark", folder).endswith("dark.ogg")
    assert sound.SoundFX.find_music("menu", folder).endswith("bgm.mp3")       # fallback bgm chung
    assert sound.SoundFX.find_music("menu", tempfile.mkdtemp()) is None
    fx = sound.SoundFX()
    fx.set_sfx(7)
    fx.set_music(-1)
    assert fx.sfx_vol == 1.0 and fx.music_vol == 0.0


def test_sound_recipes_are_finite():
    for name, (dur, fn, vol) in sound.RECIPES.items():
        for tt in (0.0, dur * 0.5, dur * 0.999):
            assert math.isfinite(fn(tt)), name
    assert "pellet" in sound.RECIPES and "flash" in sound.RECIPES


# ======================================================================= GIAO DIỆN (chạy trên pygame giả hoặc thật)
def _screen():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    return pygame.display.set_mode((WINDOW_W, WINDOW_H))


def test_ui_draws_without_errors():
    import types
    from ending import VictoryScene
    from menu import MainMenu
    from pause import PauseMenu
    from renderer import Effects, Renderer, process_events
    from shop import ShopUI

    screen = _screen()
    assert screen.get_size() == (WINDOW_W, WINDOW_H) == (1280, 720)
    rd = Renderer(screen)
    fonts = rd.fonts()
    for diff in DIFFICULTIES:
        cfg = level_cfg(4, diff)
        ls = LevelState(4, generate_level(cfg, 11), 11, dict(EMPTY_INV, plasma=1), 123, diff)
        rd.prepare(ls)
        fx = Effects()
        ls.start_play()
        ls.zombie.wake_t = 0
        for i in range(120):
            ls.update(0.016, 1 if i % 40 < 20 else 0, 1 if i % 40 >= 20 else 0, i % 7 == 0)
            if i == 30:
                ls.use_flashlight()
            if i == 80:
                ls.player.flash_cd = 0.01
            process_events(ls, fx, sound.SoundFX(), rd)
            fx.update(0.016)
            rd.update_ui(0.016)
            rd.draw_scene(ls, fx, i * 0.016, True, show_search=(i > 60))
            rd.draw_top(ls, len(LEVELS), i * 0.016)
            rd.draw_bottom(ls)
            rd.draw_search_info(ls)
            rd.draw_toasts(i * 0.016)
            rd.draw_flash()
    # cửa hàng với 5 món
    ls = LevelState(3, shop_layout(), 0, dict(EMPTY_INV), 900, "hard")
    assert len(ls.cfg["stock"]) == 5
    rd.prepare(ls)
    ui = ShopUI(fonts)
    ui.draw(screen, ls, 1.0, 0.016)
    ui.handle_key(pygame.K_5, ls)
    ui.draw(screen, ls, 1.1, 0.016)
    # menu 3 độ khó, tạm dừng, chúc mừng
    menu = MainMenu(fonts, DIFFICULTIES)
    menu.set_records({"easy": 755.0, "hard": None, "nightmare": 1900.0})
    menu.page = "difficulty"
    menu.draw(screen, 1.0, 0.016)
    menu.page = "main"
    menu.draw(screen, 1.0, 0.016)
    ctx = types.SimpleNamespace(sound=sound.SoundFX(), algo="BFS", show_search=False, ranked=True,
                                save=savedata.SaveData(os.path.join(tempfile.mkdtemp(), "p.json")))
    pm = PauseMenu(fonts)
    pm.draw(screen, ctx, 1.0)
    assert pm.handle_key(pygame.K_UP, ctx) is None and pm.handle_key(pygame.K_ESCAPE, ctx) == "resume"
    assert pm.handle_key(pygame.K_p, ctx) is None                             # P không còn là phím tạm dừng
    pm.sel = 2
    assert pm.handle_key(pygame.K_RIGHT, ctx) == "algo" and ctx.algo == "A*"
    pm.sel = 0
    pm.handle_key(pygame.K_LEFT, ctx)
    assert abs(ctx.sound.sfx_vol - 0.9) < 1e-9
    pm.draw(screen, ctx, 1.0)
    pm.mouse_down((pm.bar_rects["music"].x + 40, pm.bar_rects["music"].y + 5), ctx)
    pm.mouse_move((pm.bar_rects["music"].x + 100, pm.bar_rects["music"].y + 5), ctx)
    pm.mouse_up(ctx)
    assert abs(ctx.sound.music_vol - 0.5) < 1e-9
    vs = VictoryScene(fonts)
    vs.start(0.0)
    for stats in ({"diff": "THƯỜNG", "diff_color": (1, 2, 3), "gold": 1, "time": "9:59", "levels": 14, "best": "9:59", "rank": 1, "ranked": True},
                  {"diff": "THƯỜNG", "diff_color": (1, 2, 3), "gold": 1, "time": "9:59", "levels": 14, "best": "8:00", "rank": 3, "ranked": True},
                  {"diff": "THƯỜNG", "diff_color": (1, 2, 3), "gold": 1, "time": "9:59", "levels": 14, "best": None, "rank": None, "ranked": False}):
        vs.draw(screen, 1.0, 0.016, stats)


# ======================================================================= PHÍM TẮT TUỲ CHỈNH
def _binds():
    from keybinds import KeyBindings
    return KeyBindings()


def test_default_bindings_and_pause_is_escape():
    b = _binds()
    assert b.action_for(pygame.K_ESCAPE) == "pause" and b.action_for(pygame.K_p) is None
    assert b.codes("up") == (pygame.K_w, pygame.K_UP) and b.codes("flashlight") == (pygame.K_q,)
    assert b.action_for(pygame.K_KP3) == "trap" and b.action_for(pygame.K_3) == "trap"
    assert b.label("flashlight") == "Q" and b.label("pause") == "Esc" and b.move_label() == "WASD / ↑←↓→"


def test_rebind_swap_reserved_and_clear():
    from keybinds import ACTION_IDS
    b = _binds()
    ok, _ = b.rebind("flashlight", 0, pygame.K_t)                              # phím trống: gán thẳng
    assert ok and b.codes("flashlight") == (pygame.K_t,) and b.action_for(pygame.K_q) is None
    ok, msg = b.rebind("shield", 0, pygame.K_t)                                # phím đang dùng: đổi chỗ
    assert ok and b.codes("shield")[0] == pygame.K_t and b.codes("flashlight") == (pygame.K_1,) and "đổi chỗ" in msg
    for k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_F11, pygame.K_ESCAPE):   # phím dành riêng
        assert b.rebind("mute", 0, k)[0] is False
    ok, msg = b.rebind("mute", 1, pygame.K_r)                                  # R là phím duy nhất của "restart": không được lấy
    assert not ok and b.action_for(pygame.K_r) == "restart"
    assert b.clear("up", 1)[0] and b.codes("up") == (pygame.K_w,)
    assert not b.clear("up", 0)[0]                                             # không được gỡ phím cuối cùng
    all_codes = [c for a in ACTION_IDS for c in b.codes(a)]
    assert len(all_codes) == len(set(all_codes))                               # không bao giờ có một phím cho hai hành động
    b.reset()
    assert b.to_dict() == _binds().to_dict()


def test_bindings_held_and_roundtrip_through_savedata():
    from keybinds import KeyBindings
    b = _binds()
    b.rebind("up", 0, pygame.K_i)

    class Pressed:
        def __init__(self, *down):
            self.down = set(down)

        def __getitem__(self, k):
            return k in self.down

    assert b.held("up", Pressed(pygame.K_i)) and not b.held("up", Pressed(pygame.K_w)) and b.held("up", Pressed(pygame.K_UP))
    assert b.held("sprint", Pressed(pygame.K_RSHIFT))
    path = os.path.join(tempfile.mkdtemp(), "k.json")
    s = savedata.SaveData(path)
    s.set_keys(b.to_dict())
    again = KeyBindings(savedata.SaveData(path).keys)
    assert again.to_dict() == b.to_dict() and again.codes("up")[0] == pygame.K_i
    bad = KeyBindings({"up": [pygame.K_t, None], "down": [pygame.K_t, None]})   # trùng phím: bỏ qua, dùng mặc định
    assert bad.to_dict() == _binds().to_dict()
    assert KeyBindings({"up": "xx"}).to_dict() == _binds().to_dict() and KeyBindings({"zzz": [1, 2]}).to_dict() == _binds().to_dict()


def test_key_settings_screen_flow():
    from keybinds import KeyBindings
    from keysettings import KeySettings
    screen = _screen()
    from renderer import Renderer
    fonts = Renderer(screen).fonts()
    b = KeyBindings()
    save = savedata.SaveData(os.path.join(tempfile.mkdtemp(), "ks.json"))
    ui = KeySettings(fonts, b, save)
    ui.open()
    ui.draw(screen, 0.0)
    assert ui.handle_key(pygame.K_RETURN) is None and ui.capturing == (0, 0)   # bắt đầu gán "Đi lên" (phím chính)
    ui.handle_key(pygame.K_ESCAPE)                                              # ESC khi đang gán = huỷ, không thoát màn
    assert ui.capturing is None and b.codes("up")[0] == pygame.K_w
    ui.handle_key(pygame.K_RETURN)
    ui.handle_key(pygame.K_t)
    assert b.codes("up")[0] == pygame.K_t and save.keys["up"][0] == pygame.K_t   # gán xong là lưu ngay
    ui.handle_key(pygame.K_RIGHT)
    assert ui.slot == 1
    ui.handle_key(pygame.K_BACKSPACE)                                          # gỡ phím phụ của "Đi lên"
    assert b.codes("up") == (pygame.K_t,)
    ui.draw(screen, 0.1)
    ui.sel = len(ACTION_IDS_FOR_TEST()) + 0                                    # nút ĐẶT LẠI
    ui.handle_key(pygame.K_RETURN)
    assert b.codes("up")[0] == pygame.K_w
    ui.sel = len(ACTION_IDS_FOR_TEST()) + 1                                    # nút QUAY LẠI
    assert ui.handle_key(pygame.K_RETURN) == "back"
    ui.draw(screen, 0.2)
    ui.sel = 0
    assert ui.handle_key(pygame.K_ESCAPE) == "back"
    rect = ui.box_rects[(2, 1)]
    ui.handle_mouse((rect.x + 5, rect.y + 5), True)                            # bấm chuột vào ô phím = bắt đầu gán
    assert ui.capturing == (2, 1)


def ACTION_IDS_FOR_TEST():
    from keybinds import ACTION_IDS
    return ACTION_IDS


def test_menu_has_key_settings_and_pause_opens_it():
    from keybinds import KeyBindings
    from keysettings import KeySettings
    from menu import MainMenu
    from pause import PauseMenu
    from renderer import Renderer
    screen = _screen()
    fonts = Renderer(screen).fonts()
    b = KeyBindings()
    ui = KeySettings(fonts, b)
    menu = MainMenu(fonts, DIFFICULTIES, ui)
    labels = [label for _a, label in menu.items()]
    assert "CÀI ĐẶT PHÍM TẮT" in labels
    menu.sel = labels.index("CÀI ĐẶT PHÍM TẮT")
    assert menu.handle_key(pygame.K_RETURN) is None and menu.page == "keys"
    menu.draw(screen, 1.0, 0.016)
    menu.handle_key(pygame.K_ESCAPE)
    assert menu.page == "main"
    import types
    ctx = types.SimpleNamespace(sound=sound.SoundFX(), algo="BFS", show_search=False, ranked=True,
                                save=savedata.SaveData(os.path.join(tempfile.mkdtemp(), "q.json")))
    pm = PauseMenu(fonts, b, ui)
    pm.open()
    pm.sel = [r for r in __import__("pause").ROWS].index("keys")
    pm.handle_key(pygame.K_RETURN, ctx)
    assert pm.page == "keys"
    pm.draw(screen, ctx, 1.0)
    pm.handle_key(pygame.K_ESCAPE, ctx)                                         # ESC từ màn phím -> về menu tạm dừng (chưa tiếp tục)
    assert pm.page == "main"
    pm.sel = __import__("pause").ROWS.index("menu")
    assert pm.handle_key(pygame.K_RETURN, ctx) == "menu"                        # nút VỀ MENU CHÍNH
    b.rebind("pause", 0, pygame.K_p)                                           # nếu đổi phím tạm dừng sang P thì P tiếp tục, ESC vẫn tiếp tục
    assert pm.handle_key(pygame.K_p, ctx) == "resume" and pm.handle_key(pygame.K_ESCAPE, ctx) == "resume"


def test_shop_close_key_follows_interact_binding():
    import shop
    from keybinds import KeyBindings
    b = KeyBindings()
    b.rebind("interact", 0, pygame.K_t)
    ui = shop.ShopUI({}, b)
    ls = make(3, rows=shop_layout()["rows"])
    assert ui.handle_key(pygame.K_t, ls) == "close" and ui.handle_key(pygame.K_ESCAPE, ls) == "close"
    assert ui.handle_key(pygame.K_e, ls) is None


def test_intro_lines_use_current_key_names():
    import zombie_maze
    from keybinds import KeyBindings
    b = KeyBindings()
    ls = make(0)
    ls = LevelState(0, generate_level(level_cfg(0, "easy"), 3), 3, dict(EMPTY_INV), 0, "easy")
    text = "\n".join(zombie_maze.intro_lines(ls, b))
    assert "{" not in text and "WASD" in text and "Shift trái" in text
    b.rebind("sprint", 0, pygame.K_c)
    assert "C để chạy" in "\n".join(zombie_maze.intro_lines(ls, b)) or "Giữ C" in "\n".join(zombie_maze.intro_lines(ls, b))
    dark = LevelState(12, generate_level(level_cfg(12, "easy"), 3), 3, dict(EMPTY_INV), 0, "easy")
    assert any("7 giây" not in ln and "PIN PLASMA" in ln for ln in zombie_maze.intro_lines(dark, b))
    owned = LevelState(12, generate_level(level_cfg(12, "easy"), 3), 3, dict(EMPTY_INV, plasma=1), 0, "easy")
    assert any("7 giây" in ln for ln in zombie_maze.intro_lines(owned, b))
    shop_ls = make(11, rows=shop_layout()["rows"])
    assert any("PIN PLASMA" in ln and "phím Q" in ln for ln in zombie_maze.intro_lines(shop_ls, b))


# ======================================================================= THÔNG BÁO KHÔNG CHE MAP
def test_toasts_never_cover_the_map():
    """Mọi thứ thông báo vẽ lên màn hình phải nằm trong dải thanh dưới cùng (dưới bản đồ)."""
    from renderer import Renderer

    class Recorder:
        def __init__(self, surf):
            self.surf, self.blits = surf, []

        def blit(self, src, dest, *a, **k):
            self.blits.append((dest, src.get_size()))

        def __getattr__(self, name):
            return getattr(self.surf, name)

    screen = _screen()
    rd = Renderer(screen)
    rd.screen = rec = Recorder(screen)
    rd.add_toast("NHẶT ĐƯỢC CHÌA KHÓA!", "Chìa khóa 1/2  ·  còn 1 chìa nữa", "key")
    rd.add_toast("MẤT MỘT TRÁI TIM", "Bạn còn 2/3 trái tim.", "heart")
    for step in range(30):
        rd.update_ui(0.1)
        rec.blits.clear()
        rd.draw_toasts(step * 0.1)
        for (x, y), (w, h) in rec.blits:
            assert y >= WINDOW_H - BOTTOM_H and x >= 0 and x + w <= WINDOW_W, (step, x, y, w, h)
    assert rd.toasts == []


# ======================================================================= MÀN HÌNH 1920x1080
def test_canvas_is_1280x720_and_scales_to_1080p():
    assert (WINDOW_W, WINDOW_H) == (1280, 720) and 1920 / WINDOW_W == 1080 / WINDOW_H == 1.5
    assert WINDOW_W * 9 == WINDOW_H * 16                                       # 16:9


def test_display_modes_and_mouse_mapping():
    import display as dsp
    orig = pygame.display.set_mode
    try:
        d = dsp.Display(fullscreen=True, smooth=True)                          # màn hình 1920x1080: phóng 1,5 lần, không viền
        assert d.mode == "manual" and d.scale == 1.5 and d.target == (1920, 1080) and d.offset == (0, 0)
        assert d.to_canvas((960, 540)) == (640.0, 360.0) and d.to_canvas((1920, 1080)) == (1280.0, 720.0)
        d.present()
        pygame.display.set_mode = lambda size, *a, **k: pygame.Surface((1920, 1200))       # màn hình 16:10: viền đen trên/dưới
        d2 = dsp.Display(fullscreen=True, smooth=True)
        assert d2.scale == 1.5 and d2.target == (1920, 1080) and d2.offset == (0, 60)
        assert d2.to_canvas((0, 60)) == (0.0, 0.0) and d2.to_canvas((960, 600)) == (640.0, 360.0)
        d2.present()
        pygame.display.set_mode = lambda size, *a, **k: pygame.Surface((2560, 1440))
        assert dsp.Display(fullscreen=True, smooth=True).scale == 2.0
        pygame.display.set_mode = orig
        windowed = dsp.Display(fullscreen=False, smooth=True)                  # cửa sổ: đúng 1280x720, không phóng
        assert windowed.scale == 1.0 and windowed.target == (1280, 720)
        windowed.present()
        gpu = dsp.Display(fullscreen=True, smooth=False)                       # pygame.SCALED: pygame tự đổi toạ độ chuột
        assert gpu.mode == "scaled" and gpu.to_canvas((10, 20)) == (10, 20)
        gpu.present()
        assert d.toggle_fullscreen() is False and d.fullscreen is False and d.scale == 1.0
        assert d.toggle_fullscreen() is True
    finally:
        pygame.display.set_mode = orig


def test_fullscreen_setting_is_saved():
    s = savedata.SaveData(os.path.join(tempfile.mkdtemp(), "fs.json"))
    assert s.fullscreen is True                                                # mặc định: toàn màn hình
    s.set_fullscreen(False)
    assert savedata.SaveData(s.path).fullscreen is False


def test_screens_fit_the_new_canvas():
    """Các bảng giao diện căn giữa theo canvas 1280 (không còn lệch theo 960)."""
    import keysettings
    import pause
    import shop
    for rect in (pause.PANEL, shop.PANEL, keysettings.PANEL):
        assert rect.centerx == WINDOW_W // 2 and rect.x >= 0 and rect.right <= WINDOW_W and rect.bottom <= WINDOW_H
    import ending
    assert ending.W == WINDOW_W and ending.H == WINDOW_H


# ======================================================================= CHẠY CẢ VÒNG LẶP main() (pygame giả, trong tiến trình riêng)
def _smoke(steps, *extra):
    out = subprocess.run([sys.executable, os.path.join(HERE, "smoke_run.py"), str(steps), *extra], capture_output=True, text=True, timeout=300)
    assert out.returncode == 0 and "OK:" in out.stdout, out.stdout + out.stderr


def test_main_loop_easy():
    _smoke(0)


def test_main_loop_hard():
    _smoke(1)


def test_main_loop_nightmare():
    _smoke(2)


def test_main_loop_records_a_win_when_ai_unchanged():
    _smoke(1, "noai")
