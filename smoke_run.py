"""
smoke_run.py - Chạy THẬT vòng lặp main() của game bằng pygame giả: menu -> chọn độ khó -> chơi -> dùng đèn, vật phẩm, tạm dừng,
đổi thuật toán, ép thắng màn cuối để chạy cả đường ghi kỷ lục + màn chúc mừng.
Dùng:  python tests/smoke_run.py [số lần bấm → ở trang độ khó: 0 Thường, 1 Siêu khó, 2 Ác mộng]
Không ghi file save thật (dùng file tạm).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import fake_pygame

pg = fake_pygame.install()
import savedata

tmp = os.path.join(tempfile.mkdtemp(), "save.json")
savedata.SaveData.__init__.__defaults__ = (tmp,)
import config
import renderer
import zombie_maze as zm

diff_steps = int(sys.argv[1]) if len(sys.argv) > 1 else 0
use_ai = "noai" not in sys.argv[2:]                    # "noai": không đổi thuật toán => lần chạy được tính kỷ lục
zm.LEVELS = zm.LEVELS[:1]                       # chỉ 1 màn => màn 1 là màn cuối, thắng là sang màn chúc mừng
renderer.LEVELS = zm.LEVELS
orig_update = zm.LevelState.update


def fast_win(self, dt, *a):
    orig_update(self, dt, *a)
    if self.time_played > 4.0 and self.state == zm.PLAYING:
        self.state = zm.WON                       # ép thắng
        self.events.append(("win", self.player.cell))


zm.LevelState.update = fast_win


def key(name):
    return fake_pygame.Event(pg.KEYDOWN, key=getattr(pg, name))


def click(x, y, down=True):
    return fake_pygame.Event(pg.MOUSEBUTTONDOWN if down else pg.MOUSEBUTTONUP, pos=(x, y), button=1)


frames = {}


def at(n, *evs):
    frames.setdefault(n, []).extend(evs)


at(2, key("K_DOWN"), key("K_DOWN"), key("K_RETURN"))        # menu chính: CÀI ĐẶT PHÍM TẮT
at(3, key("K_RETURN"))                                      # bắt đầu gán phím "Đi lên"
at(4, key("K_t"))                                           # gán T
at(5, key("K_ESCAPE"))                                      # quay lại menu chính
at(6, key("K_UP"), key("K_RETURN"))                         # trang ĐỘ KHÓ
for k in range(diff_steps):
    at(7 + k, key("K_RIGHT"))
at(11, key("K_RETURN"), key("K_UP"), key("K_RETURN"))       # về trang chính -> CHƠI
at(14, key("K_F11"))                                        # tắt toàn màn hình
at(16, key("K_F11"))                                        # bật lại
at(20, key("K_SPACE"))                                      # bỏ màn giới thiệu
at(40, key("K_q"))                                          # đèn xuyên thấu (chỉ có tác dụng ở màn tối)
at(50, key("K_n"), *([key("K_b")] if use_ai else []))      # hiện đường đi (+ đổi thuật toán nếu use_ai)
at(60, key("K_ESCAPE"))                                     # TẠM DỪNG bằng ESC
at(61, key("K_UP"), key("K_RETURN"))                        # dòng "Cài đặt phím tắt"
at(62, key("K_RETURN"))
at(63, key("K_x"))                                          # gán X cho một hành động
at(64, key("K_ESCAPE"))                                     # quay lại menu tạm dừng
at(65, key("K_DOWN"), key("K_LEFT"), key("K_UP"), key("K_UP"), key("K_UP"), key("K_UP"), key("K_RIGHT"), key("K_LEFT"))
at(66, click(1200, 216), click(1230, 216, down=False))      # kéo thanh âm lượng (toạ độ cửa sổ 1920x1080)
at(70, key("K_ESCAPE"))                                     # tiếp tục
at(72, key("K_ESCAPE"))                                     # tạm dừng lại
at(73, key("K_DOWN"), key("K_DOWN"))
at(74, key("K_RETURN"))                                     # nút VỀ MENU CHÍNH
at(77, key("K_ESCAPE"))                                     # menu: TIẾP TỤC ván đang chơi
at(80, key("K_1"), key("K_3"), key("K_4"), key("K_5"), key("K_6"), key("K_7"), key("K_v"), key("K_m"), key("K_m"))
at(90, key("K_q"))
if use_ai:
    at(100, key("K_b"))
at(110, key("K_g"))
at(130, key("K_r"))
at(150, key("K_SPACE"))
state = {"n": 0}


def scripted_get():
    n = state["n"]
    state["n"] += 1
    fake_pygame._Keys.pressed = {pg.K_d, pg.K_LSHIFT} if (n // 25) % 2 == 0 else {pg.K_s, pg.K_a}
    return frames.get(n, [])


pg.event.get = scripted_get
fake_pygame._Clock.frames_left = 1400
try:
    zm.main()
except fake_pygame.StopLoop:
    import json
    data = json.load(open(tmp, encoding="utf-8"))
    assert data["keys"]["up"][0] == pg.K_x, data["keys"]["up"]          # phím gán trong MENU TẠM DỪNG (X) đã được lưu
    assert data["settings"]["fullscreen"] == 1.0                        # F11 hai lần: về lại toàn màn hình
    if use_ai:
        assert not data["records"], "đã đổi thuật toán AI nhưng vẫn ghi kỷ lục"
    else:
        assert data["records"], "chưa ghi kỷ lục dù đã ép thắng màn cuối"
    print(f"OK: chạy 1400 khung hình ở độ khó #{diff_steps} không lỗi; phím đã lưu, F11 hoạt động, "
          f"kỷ lục: {list(data['records']) or 'không (đã đổi AI)'}")
