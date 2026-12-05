"""
ZOMBIE MAZE (THỜI GIAN THỰC) - mở rương tìm chìa khoá, mở cửa, nhặt vàng, trốn zombie đang tự đuổi theo bạn.

 Màn 1-3   DỄ          rừng, hầm mộ, phòng thí nghiệm          Màn 4   CỬA HÀNG
 Màn 5-7   TRUNG BÌNH  bệnh viện, nghĩa địa, hầm mỏ            Màn 8   CỬA HÀNG
 Màn 9-11  KHÓ         cống ngầm, nhà máy, lâu đài             Màn 12  CỬA HÀNG (đủ 4 món lớn + Pin Plasma)
 Màn 13-14 ÁC MỘNG     tối, đèn pin, cần 2 chìa khoá, rương chỉ có rương trống và rương chìa khoá;
                       cứ mỗi 1 giây zombie phát ra một tín hiệu (sóng đỏ + tiếng bước chân)

MẠNG: 3 trái tim. Bị zombie bắt mất 1 tim và thử lại màn đó. Hết tim thì hồi sinh (đủ 3 tim) ở cửa hàng gần nhất
phía trước. Hết tim ở 3 màn đầu thì chơi lại từ màn 1.

VÀNG: là các HẠT VÀNG lơ lửng khắp sàn (mỗi ô đi được một hạt, trừ ô xuất phát / cửa thoát / rương), đi qua là nhặt.
Rương chỉ chứa vật phẩm hoặc chìa khoá.

Điều khiển (phím MẶC ĐỊNH; mọi phím gameplay đổi được trong CÀI ĐẶT PHÍM TẮT ở menu chính hoặc menu tạm dừng)
    WASD / mũi tên : di chuyển (giữ phím)        SHIFT : CHẠY NƯỚC RÚT (tốn thể lực: hết sau 3 giây, hồi lại chậm)
    1 khiên (5s xuyên qua zombie; zombie CHẠM khiên là choáng 1s) · 2 thuốc tăng tốc (14s, thể lực 5s) · 3 đặt bẫy
    4 áo choàng tàng hình (5s) · 5 khoan tường · 6 nước thánh (biến thành linh mục 5s) · 7 giày lặng (3s)
    trường sinh linh giá: tự kích hoạt khi bị bắt
    Q : ĐÈN XUYÊN THẤU (chỉ ở màn tối): để lại MỘT chùm sáng hình quạt 30° cố định, sáng trưng, xuyên tường tới rìa map;
        zombie nằm trong chùm sáng lúc bật đèn choáng 1s. Mỗi màn tối có 1 lần dùng; mua PIN PLASMA (500 vàng, shop trước
        màn tối, mua 1 lần dùng mãi) thì đèn tự sạc lại sau mỗi 7 giây.
    E : nói chuyện với thương nhân (màn cửa hàng)
    V : hiện/ẩn làn hương mùi máu     M : bật/tắt tiếng     R : chơi lại màn     G : đổi sang map khác cùng độ khó
    ESC : TẠM DỪNG (chỉnh âm lượng, đổi thuật toán, CÀI ĐẶT PHÍM TẮT, xem đủ danh sách phím, nút VỀ MENU CHÍNH)
    B : đổi thuật toán tìm đường của zombie (BFS -> A* -> DFS; đổi thì không tính kỷ lục)   N : hiện đường đi + số ô đã duyệt
    F11 : bật/tắt toàn màn hình (game vẽ 1280x720 rồi phóng đúng 1,5 lần lên 1920x1080)

THÔNG BÁO (nhặt chìa khoá, mất tim...) hiện thành một dải ở thanh dưới cùng, không che bản đồ.

Zombie đi chậm hơn bạn một chút. Nhưng nếu bạn đi (gây tiếng động) trong vòng ~3 ô quanh nó thì nó CUỒNG BẠO
(hoá đỏ, chạy nhanh gấp 1,2 lần), lúc đó bẫy vô tác dụng. Chạy ra khỏi vùng đó là nó hết cuồng bạo ngay.
Dùng GIÀY LẶNG để đi gần mà không bị nghe thấy. Có 3 loại zombie: thường, THỢ SĂN (xanh lam, nghe xa hơn),
LỰC SĨ (cam, chậm hơn nhưng không bị choáng).

Độ khó (chọn ở menu):
    THƯỜNG   đèn sáng, chỉ hai màn ác mộng cuối mới tối. Zombie ở màn 13-14 đi với tốc độ như các màn thường.
    SIÊU KHÓ tắt đèn từ màn 1, zombie nhanh gấp 1,5 lần, cuồng bạo nhanh gấp đôi, đồ cửa hàng đắt hơn 25%, nhiều rương hơn.
    ÁC MỘNG  mọi màn là map rộng + tắt đèn, nhiều rương hơn hẳn, zombie nhanh hơn bạn nhưng chạy nước rút (SHIFT) của bạn
             nhanh gấp đôi. Siêu khó và Ác mộng: mọi cửa hàng đều bán Pin Plasma.

NHẠC NỀN RIÊNG: bỏ file .ogg/.mp3/.wav vào thư mục `music/` cạnh game: menu · calm (màn sáng) · dark (màn tối) ·
victory (chúc mừng) hoặc bgm (dùng chung). Không có file thì dùng âm nền tự tổng hợp.
Kỷ lục + âm lượng + phím tắt + chế độ toàn màn hình lưu trong zombie_maze_save.json.

Chạy:  python zombie_maze.py
Cần:   pip install pygame, và các file cùng thư mục: config.py, logic.py, renderer.py, sound.py, savedata.py, pause.py,
       display.py, keybinds.py, keysettings.py, search.py, levelgen.py, themes.py, sprites.py, shop.py, menu.py, ending.py
Kiểm thử:  pytest   (hoặc  python tests/run_all.py ;  python tests/static_check.py  dò tên chưa định nghĩa)
"""

import random
import sys
import types

import pygame

import themes
from config import *
from display import Display
from ending import VictoryScene
from keybinds import USE_ITEM, KeyBindings
from keysettings import KeySettings
from levelgen import generate_level, shop_layout
from logic import LevelState
from menu import MainMenu
from pause import PauseMenu
from renderer import Effects, Renderer, process_events
from savedata import SaveData
from search import ALGORITHMS, ALGORITHM_NOTES
from shop import ShopUI
from sound import SoundFX


# ---------------------------------------------------------------- VÒNG LẶP GAME
NAV_KEYS = (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s, pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d)   # phím chọn trong menu (cố định)


def read_input(bindings):
    """Phím đang giữ (theo phím tắt đã cài) -> (dirx, diry, sprint)."""
    k = pygame.key.get_pressed()
    held = lambda action: bindings.held(action, k)
    return int(held("right")) - int(held("left")), int(held("down")) - int(held("up")), bool(held("sprint"))


def start_level(renderer, index, inventory, gold, diff, layout=None, seed=None):
    """Sinh map mới (nếu chưa có layout) rồi dựng màn chơi."""
    cfg = level_cfg(index, diff)
    if layout is None:
        if cfg["shop"]:
            layout, seed = shop_layout(), 0
        else:
            renderer.draw_loading(index)
            for attempt in range(6):                    # hiếm khi sinh map thất bại -> thử seed khác
                seed = random.randrange(1 << 30)
                try:
                    layout = generate_level(cfg, seed)
                    break
                except RuntimeError:
                    if attempt == 5:
                        raise
    ls = LevelState(index, layout, seed, inventory, gold, diff)
    renderer.prepare(ls)
    return ls, Effects()


def intro_lines(ls, keys):
    """Các dòng của bảng giới thiệu màn; tên phím lấy theo phím tắt người chơi đã cài."""
    fmt = dict(move=keys.move_label(), sprint=keys.label("sprint"), interact=keys.label("interact"))
    lines = [f"Khu vực: {themes.THEMES[ls.cfg['theme']]['name']}", *(ln.format(**fmt) for ln in ls.cfg["intro"])]
    if ls.diff == "nightmare" and not ls.is_shop:       # chế độ ÁC MỘNG
        lines += [f"CHẾ ĐỘ ÁC MỘNG: map rộng, tắt đèn, zombie chạy nhanh hơn bạn. {fmt['sprint']} giúp bạn chạy nhanh gấp đôi!",
                  "Nhiều rương vật phẩm hơn, rất nhiều hạt vàng. Thỉnh thoảng zombie phát ra SÓNG ĐỎ."]
    elif ls.dark and not LEVELS[ls.index]["dark"]:     # chế độ SIÊU KHÓ tắt đèn ở màn thường
        lines += ["CHẾ ĐỘ SIÊU KHÓ: đèn đã tắt, zombie nhanh gấp 1,5 lần, cuồng bạo nhanh gấp đôi!",
                  "Thỉnh thoảng zombie phát ra SÓNG ĐỎ cho bạn biết vị trí của nó."]
    if ls.zombie and ls.zkind["intro"]:
        lines.append(ls.zkind["intro"])
    fl = keys.label("flashlight")
    if ls.dark:
        lines.append(f"Phím {fl}: ĐÈN XUYÊN THẤU để lại một chùm sáng 30° cố định, xuyên tường tới rìa map.")
        lines.append("Zombie nằm trong chùm sáng lúc bạn bật đèn sẽ bị choáng 1 giây.")
        lines.append(f"Có PIN PLASMA: đèn tự sạc sau {FLASH_RECHARGE:g} giây, dùng được nhiều lần." if ls.inventory.get("plasma", 0) > 0
                     else "Chưa có PIN PLASMA: đèn chỉ dùng được 1 lần mỗi màn.")
    elif "plasma" in ls.cfg["stock"]:
        lines.append(f"Cửa hàng này bán PIN PLASMA (500 vàng, mua 1 lần dùng mãi) cho đèn xuyên thấu (phím {fl}).")
    return lines


def main():
    pygame.mixer.pre_init(22050, -16, 2, 512)
    pygame.init()
    pygame.display.set_caption("Zombie Maze")
    save = SaveData()                                           # kỷ lục + âm lượng + phím tắt + toàn màn hình (zombie_maze_save.json)
    display = Display(fullscreen=save.fullscreen)               # canvas 1280x720 -> toàn màn hình 1920x1080 (F11 đổi)
    screen = display.screen
    bindings = KeyBindings(save.keys)                           # phím tắt (tuỳ chỉnh được)
    clock = pygame.time.Clock()
    renderer = Renderer(screen, bindings)
    renderer.present = display.present
    sound = SoundFX()
    sound.warm(("amb_calm", "tick", "select", "pstep", "zstep", "chest", "chime", "coin"))
    fonts = renderer.fonts()
    keys_ui = KeySettings(fonts, bindings, save)                # màn cài đặt phím, dùng chung cho menu chính + menu tạm dừng
    shop = ShopUI(fonts, bindings)
    menu = MainMenu(fonts, DIFFICULTIES, keys_ui)
    victory = VictoryScene(fonts)
    sound.set_sfx(save.settings["sfx"])
    sound.set_music(save.settings["music"])
    pause_menu = PauseMenu(fonts, bindings, keys_ui)
    pctx = types.SimpleNamespace(sound=sound, algo="BFS", show_search=False, ranked=True, save=save)
    menu.set_records({d: save.best_time(d) for d in DIFFICULTIES})
    victory_info = {}

    mode, show_scent, shop_open, paused = "menu", True, False, False
    empty = {k: 0 for k in INVENTORY_KEYS}
    level_index, last = 0, len(LEVELS) - 1
    hearts, checkpoints = MAX_HEARTS, {}
    total_time, win_t, fade, dust_t = 0.0, None, 0.0, 0.0
    ls = fx = None

    def begin(index, inventory, gold, diff, layout=None, seed=None):
        nonlocal ls, fx, fade
        ls, fx = start_level(renderer, index, inventory, gold, diff, layout, seed)
        ls.set_algorithm(pctx.algo)                             # giữ thuật toán zombie đang chọn qua các màn
        fade = 1.0
        if index == last:
            sound.warm(("victory", "boom", "charge"))
        if ls.dark:
            sound.warm(("amb_dark",))

    def new_game(diff):
        """Bắt đầu một ván hoàn toàn mới: màn 1, đủ tim, không vàng, không vật phẩm."""
        nonlocal level_index, hearts, checkpoints, total_time, shop_open, win_t, paused
        level_index, hearts, checkpoints, total_time, shop_open, win_t, paused = 0, MAX_HEARTS, {}, 0.0, False, None, False
        pctx.algo, pctx.ranked = "BFS", True                    # ván mới: zombie dùng BFS, được tính kỷ lục
        begin(0, empty, 0, diff)

    def apply_algo():
        """Người chơi vừa đổi thuật toán của zombie (phím B hoặc menu tạm dừng)."""
        ls.set_algorithm(pctx.algo)
        if pctx.algo != "BFS":
            pctx.ranked = False                                 # chơi với AI khác BFS thì không tính kỷ lục
        renderer.add_toast("ZOMBIE ĐỔI THUẬT TOÁN", f"Đang dùng {pctx.algo}: {ALGORITHM_NOTES[pctx.algo]}", "trap", (150, 210, 255))

    def respawn():
        """Hết tim: hồi sinh ở cửa hàng gần nhất phía trước, hoặc chơi lại từ màn 1 nếu chưa qua cửa hàng nào."""
        nonlocal level_index, hearts, shop_open
        target, diff = respawn_target(level_index), ls.diff
        if target is None:
            new_game(diff)
            renderer.add_toast("CHƠI LẠI TỪ MÀN 1", "Bạn đã hết tim ở những màn đầu.", "heart", (255, 120, 130))
        else:
            inv, gold = checkpoints[target]
            level_index, hearts, shop_open = target, MAX_HEARTS, False
            begin(target, inv, gold, diff)
            renderer.add_toast("HỒI SINH!", f"Bạn quay lại cửa hàng màn {target + 1} với đủ {MAX_HEARTS} trái tim.", "heart", (255, 120, 130))
            sound.play("respawn", 0.9)

    while True:
        dt = clock.tick(FPS) / 1000.0
        t = pygame.time.get_ticks() / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:      # bật/tắt toàn màn hình ở mọi nơi
                save.set_fullscreen(display.toggle_fullscreen())
                continue
            mpos = display.to_canvas(event.pos) if hasattr(event, "pos") else None       # toạ độ chuột trên canvas 1280x720

            if mode == "menu":                                         # ---- menu khởi đầu
                action = None
                if event.type == pygame.KEYDOWN:
                    if event.key in NAV_KEYS:
                        sound.play("tick", 0.8)
                    action = menu.handle_key(event.key)
                elif event.type == pygame.MOUSEMOTION:
                    menu.handle_mouse(mpos, False)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    action = menu.handle_mouse(mpos, True)
                if action:
                    sound.play("select", 0.8)
                if action == "quit":
                    pygame.quit()
                    sys.exit()
                elif action == "play":
                    new_game(menu.diff)
                    menu.has_game, mode = True, "game"
                elif action == "continue" and ls is not None:
                    mode = "game"
                continue

            if mode == "victory":                                      # ---- màn chúc mừng phá đảo
                action = None
                if event.type == pygame.KEYDOWN:
                    action = victory.handle_key(event.key)
                elif event.type == pygame.MOUSEMOTION:
                    victory.handle_mouse(mpos, False)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    action = victory.handle_mouse(mpos, True)
                if action == "again":
                    sound.play("select", 0.8)
                    new_game(ls.diff)
                    mode = "game"
                elif action == "menu":                                 # phá đảo xong: xoá ván cũ, menu sẽ là CHƠI MỚI
                    sound.play("select", 0.8)
                    ls = fx = None
                    menu.has_game, menu.page, menu.sel, mode = False, "main", 0, "menu"
                continue

            if paused:                                                 # ---- menu tạm dừng
                action = None
                if event.type == pygame.KEYDOWN:
                    action = pause_menu.handle_key(event.key, pctx)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    action = pause_menu.mouse_down(mpos, pctx)
                elif event.type == pygame.MOUSEMOTION:
                    pause_menu.mouse_move(mpos, pctx)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    pause_menu.mouse_up(pctx)
                if action == "resume":
                    paused = False
                elif action == "menu":
                    paused = False
                    menu.page, menu.sel, mode = "main", 0, "menu"
                elif action == "algo":
                    apply_algo()
                continue

            if shop_open:                                              # ---- cửa hàng đang mở
                if event.type == pygame.KEYDOWN:
                    before = shop.sel
                    if shop.handle_key(event.key, ls) == "close":
                        shop_open = False
                    elif shop.sel != before:
                        sound.play("tick", 0.7)
                elif event.type == pygame.MOUSEMOTION:
                    before = shop.sel
                    shop.handle_mouse(mpos, False, ls)
                    if shop.sel != before:
                        sound.play("tick", 0.5)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if shop.handle_mouse(mpos, True, ls) == "close":
                        shop_open = False
                continue

            if event.type != pygame.KEYDOWN:
                continue
            if ls.cutscene:                                            # đang cắt cảnh linh giá: đứng yên xem
                continue
            key = event.key
            out_of_hearts = ls.state == LOST and hearts <= 0

            action = bindings.action_for(key)                          # hành động của phím vừa bấm (theo phím tắt đã cài)
            if action == "pause":                                      # ESC (mặc định): tạm dừng, trong đó có nút VỀ MENU
                paused = True
                pause_menu.open()
            elif action == "mute":
                sound.toggle()
            elif action == "ai":                                       # đổi thuật toán tìm đường của zombie: BFS -> A* -> DFS
                names = list(ALGORITHMS)
                pctx.algo = names[(names.index(pctx.algo) + 1) % len(names)]
                apply_algo()
            elif action == "debug":                                    # hiện / ẩn các ô thuật toán đã duyệt
                pctx.show_search = not pctx.show_search
            elif action == "scent":
                show_scent = not show_scent
            elif out_of_hearts:                                        # hết tim: phím chơi lại / SPACE / ENTER để hồi sinh
                if action == "restart" or key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
                    respawn()
            elif action == "restart":
                begin(level_index, ls.start_inventory, ls.start_gold, ls.diff, ls.layout, ls.seed)
            elif action == "newmap":
                begin(level_index, ls.start_inventory, ls.start_gold, ls.diff)
            elif ls.state == INTRO:
                ls.start_play()
            elif ls.state == WON:
                if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER) and level_index < last:
                    carry = {k: min(v, 99) for k, v in ls.inventory.items()}
                    total_time += ls.time_played
                    level_index += 1
                    begin(level_index, carry, ls.gold, ls.diff)
                    if ls.is_shop:                                      # cửa hàng = điểm hồi sinh (cập nhật mỗi lần tới)
                        checkpoints[level_index] = (dict(carry), ls.gold)
            elif ls.state == PLAYING:
                if action in USE_ITEM:                                  # khiên, thuốc, bẫy, áo choàng, khoan, nước thánh, giày, đèn
                    getattr(ls, USE_ITEM[action])()
                elif action == "interact" and ls.is_shop and ls.near_npc():
                    shop_open = True

        if paused:
            dt = 0.0                                                   # đóng băng thế giới khi tạm dừng
        # ---------------- vẽ / cập nhật theo từng chế độ
        sound.scene("menu" if mode == "menu" else "victory" if mode == "victory" else ("dark" if ls.dark else "calm"))
        if mode == "menu":
            menu.draw(screen, t, dt)
            display.present()
            continue
        if mode == "victory":
            victory.draw(screen, t, dt, victory_info)
            display.present()
            continue

        # ---- THỜI GIAN THỰC: đọc phím đang giữ và cập nhật thế giới mỗi khung hình
        if ls.state == PLAYING and not shop_open and not ls.cutscene and not paused:
            dirx, diry, sprint = read_input(bindings)
            ls.update(dt, dirx, diry, sprint)
        process_events(ls, fx, sound, renderer)

        if ls.state == LOST and not ls.life_lost:      # bị bắt: mất 1 tim
            ls.life_lost = True
            hearts = max(0, hearts - 1)
            renderer.heart_break = 1.0
            if hearts > 0:
                renderer.add_toast("MẤT MỘT TRÁI TIM", f"Bạn còn {hearts}/{MAX_HEARTS} trái tim. Hãy cẩn thận hơn!", "heart", (255, 110, 120))
                sound.play("heart", 0.9)
            else:
                renderer.add_toast("HẾT TIM!", "Trái tim cuối cùng đã vỡ...", "heart", (255, 90, 100))
                sound.play("gameover", 0.9)

        if ls.cutscene:                                 # cắt cảnh linh giá: điều khiển hình ảnh của zombie
            for trig in ls.cutscene.update(dt):
                if trig == "boom":
                    sound.play("boom", 1.0)
                    tile = renderer.tile
                    ox, oy = (ls.cutscene.origin[0] + 0.5) * tile, (ls.cutscene.origin[1] + 0.5) * tile
                    fx.burst(ox, oy, (230, 190, 255), 40, 220, life=0.9, size=3.6)
                    fx.burst(ox, oy, (255, 246, 220), 24, 160, life=0.7, size=3.0)
                    renderer.shake = 1.0
            if ls.zombie:
                zx, zy, flying = ls.cutscene.zombie_display()
                ls.zombie.vx, ls.zombie.vy, ls.zombie.moving = zx, zy, flying
            if ls.cutscene.done:
                ls.finish_cutscene()
        fx.update(dt)
        renderer.update_ui(dt)

        dust_t += dt                                   # bụi dưới chân khi chạy
        if ls.player.moving and dust_t > (0.06 if ls.player.sprinting else 0.11):
            dust_t = 0.0
            u = renderer.tile / 48.0
            fx.burst((ls.player.vx + 0.5) * renderer.tile, (ls.player.vy + 0.5) * renderer.tile + 15 * u,
                     (206, 196, 176), 2, 22, 0.4, 2.2)

        if ls.state == WON and level_index == last:    # thắng màn cuối: chờ một chút rồi sang màn chúc mừng
            win_t = t if win_t is None else win_t
            if t - win_t > 1.3:
                total_time += ls.time_played
                rank = save.add_run(ls.diff, total_time, ls.gold) if pctx.ranked else None
                best = save.best_time(ls.diff)
                victory_info = {"diff": DIFFICULTIES[ls.diff]["name"].upper(), "diff_color": DIFFICULTIES[ls.diff]["color"],
                                "gold": ls.gold, "time": fmt_time(total_time), "levels": len(LEVELS),
                                "best": fmt_time(best) if best is not None else None, "rank": rank, "ranked": pctx.ranked}
                menu.set_records({d: save.best_time(d) for d in DIFFICULTIES})
                victory.start(t)
                sound.play("victory", 1.0)
                menu.has_game = False                  # phá đảo: ván này kết thúc, menu sẽ là CHƠI MỚI
                mode, win_t = "victory", None
        else:
            win_t = None

        renderer.draw_scene(ls, fx, t, show_scent, pctx.show_search)
        renderer.draw_top(ls, len(LEVELS), t, hearts)
        renderer.draw_bottom(ls)
        if pctx.show_search:
            renderer.draw_search_info(ls)

        if ls.state == INTRO:
            renderer.draw_panel(f"MÀN {ls.index + 1}", (255, 220, 120), intro_lines(ls, bindings),
                                "Nhấn phím bất kỳ để bắt đầu", t)
        elif ls.state == WON and level_index != last:
            renderer.draw_panel("QUA MÀN!", (255, 215, 80),
                                [f"Bạn thoát được sau {fmt_time(ls.time_played)}.",
                                 "Màn tiếp theo sẽ có mê cung khác."], "Nhấn SPACE hoặc ENTER để sang màn tiếp theo", t)
        elif ls.state == LOST and hearts > 0:
            renderer.draw_panel("BỊ ZOMBIE BẮT!", (235, 70, 70),
                                [f"Bạn mất 1 trái tim. Còn {hearts}/{MAX_HEARTS} tim.",
                                 "R: thử lại đúng map này  ·  G: sang một map khác cùng độ khó"], "", t)
        elif ls.state == LOST:
            tgt = respawn_target(level_index)
            lines = ["Trái tim cuối cùng của bạn đã vỡ.",
                     f"Bạn sẽ hồi sinh ở cửa hàng màn {tgt + 1} với đủ {MAX_HEARTS} tim." if tgt is not None
                     else "Bạn gục ngã ở những màn đầu: trò chơi sẽ bắt đầu lại từ màn 1."]
            renderer.draw_panel("HẾT TIM!", (235, 70, 70), lines, "Nhấn SPACE hoặc ENTER để tiếp tục", t)
        renderer.draw_toasts(t)
        if ls.cutscene:
            renderer.draw_cutscene(ls, ls.cutscene, t)
        if shop_open:
            shop.draw(screen, ls, t, dt)
        renderer.draw_flash()
        if paused:
            pause_menu.draw(screen, pctx, t)

        if fade > 0:                                   # chuyển cảnh: mờ dần từ màu đen
            fade = max(0.0, fade - dt / 0.7)
            veil = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
            veil.fill((0, 0, 0, int(255 * fade)))
            screen.blit(veil, (0, 0))

        display.present()


if __name__ == "__main__":
    main()
