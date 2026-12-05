"""
config.py - Toàn bộ hằng số và dữ liệu cấu hình của Zombie Maze: tốc độ, thể lực, vật phẩm, loại zombie,
nhóm độ khó (TIERS), danh sách màn (LEVELS), độ khó chọn ở menu (DIFFICULTIES) và level_cfg().
Muốn cân bằng game (tốc độ zombie, giá, số rương, giá vàng...) thì chỉnh ở file này. Không phụ thuộc pygame
(chỉ dùng sprites.T để bỏ dấu tiếng Việt khi cần).
"""
import math

import sprites as spr

# ---------------------------------------------------------------- CẤU HÌNH
# Canvas vẽ 1280x720; display.py phóng to đúng 1,5 lần lên 1920x1080 toàn màn hình (xem display.py).
WINDOW_W, WINDOW_H = 1280, 720
SMOOTH_SCALING = True          # True: phóng to mượt bằng smoothscale · False: dùng pygame.SCALED (GPU, nhanh nhất nhưng hơi "vỡ hạt")
TOP_H, BOTTOM_H = 86, 44
MAP_H = WINDOW_H - TOP_H - BOTTOM_H
MAX_TILE = 56
FPS = 60

VIETNAMESE_ACCENTS = True      # đặt False nếu chữ tiếng Việt bị hiện ô vuông
SOUND_ON = True
spr.ACCENTS = VIETNAMESE_ACCENTS
T = spr.T

MAX_HEARTS = 3                 # số trái tim (mạng)

# ---- chuyển động (tốc độ tính bằng Ô / GIÂY)
PLAYER_SPEED = 3.2             # người chơi đi bộ
SPRINT_MULT = 1.5              # chạy nước rút (giữ Shift): nhanh gấp 1,5 lần
PLAYER_RADIUS = 0.27           # bán kính va chạm với tường (ô)
CATCH_DIST = 0.62              # zombie chạm người chơi khi khoảng cách < giá trị này (ô)
ZOMBIE_SPEED = 3.0             # zombie chậm hơn người chơi một chút (~89%)
NIGHTMARE_SPEED_MULT = 1.5     # màn/chế độ ÁC MỘNG: zombie nhanh gấp 1,5 lần
BERSERK_MULT = 1.2             # cuồng bạo: nhanh gấp 1,5 lần
NIGHTMARE_BERSERK_MULT = 2.0   # ác mộng: cuồng bạo nhanh gấp đôi
BERSERK_RADIUS = 3.0           # zombie nghe thấy người chơi gây tiếng động trong bán kính này thì cuồng bạo
BERSERK_LINGER = 1.0           # người chơi vẫn trong 5 ô nhưng đứng yên (hết tiếng bước chân): giữ cuồng bạo thêm bấy nhiêu giây
                               # (còn nếu người chơi RA KHỎI 5 ô thì zombie hết cuồng bạo ngay lập tức)
ZOMBIE_WAKE_DELAY = 2.0        # đầu màn: zombie đứng yên bấy nhiêu giây cho bạn định hướng

# ---- thể lực
STAMINA_SECONDS = 3.0          # chạy nước rút liên tục hết thể lực sau 3 giây
EXHAUST_DELAY = 1.0            # cạn thể lực: nghỉ 1 giây rồi mới bắt đầu hồi
REGEN_EXHAUSTED = 4.0          # hồi đầy từ lúc cạn kiệt: 4 giây (trước đây 1,5 giây)
REGEN_NORMAL = 2.5             # chưa cạn kiệt thì hồi nhanh hơn: đầy trong 2,5 giây, không bị delay (trước đây 1 giây)
STAMINA_RESUME = 0.3           # sau khi cạn, phải hồi tới mức này mới chạy nước rút lại được

# ---- vật phẩm (thời lượng tính bằng giây)
POTION_TIME = 14.0             # thuốc tăng tốc: hiệu lực (trước đây 15 giây, giảm 1 giây)
POTION_STAMINA_SECONDS = 5.0   # ...thể lực chạy nước rút kéo dài 5 giây
POTION_REGEN = 0.7             # ...hồi đầy trong 0,7 giây, không bị delay khi cạn
POTION_SPRINT_BONUS = 0.5      # ...và chạy nước rút nhanh hơn thường thêm 0,5 lần (x2 thay vì x1,5; chế độ ÁC MỘNG x2,5)
TRAP_STUN = 1.5                # bẫy: zombie đứng im 1,5 giây
SHIELD_TIME = 5.0              # khiên: đi xuyên qua zombie 5 giây (trước đây 3 giây, tăng 2 giây); zombie chạm khiên là choáng 1 giây
CLOAK_TIME = 5.0               # áo choàng: tàng hình + xuyên zombie + chạy nhanh 5 giây
CLOAK_SPEED_MULT = 1.3
HOLY_TIME = 5.0                # nước thánh: biến thành linh mục 5 giây; trong lúc đó zombie hoảng sợ chạy xa bạn
HOLY_AURA_RADIUS = 3.0         # bán kính vòng hào quang thánh vẽ quanh linh mục (chỉ là hiệu ứng thị giác)
HOLY_FLEE_MULT = 2.0           # chạy trốn với tốc độ gấp đôi tốc độ thường của zombie
HOLY_SPEED_MULT = 1.15         # linh mục được cường hoá nhẹ: chạy nhanh hơn 15%
TRANSFORM_TIME = 0.9           # thời gian hoạt ảnh biến hình
BOOTS_TIME = 3.0               # giày lặng: không gây tiếng động 3 giây
HORCRUX_STUN = 2.0             # linh giá nổ: zombie choáng 2 giây
DRILL_SPEED = 5.5              # khoan tường: tốc độ lao qua tường (ô/giây)
GRACE_AFTER = 0.8              # an toàn thêm sau khi hết khiên / tàng hình (để kịp bước ra khỏi zombie)

# ---- đèn xuyên thấu (phím Q): vật phẩm cầm theo, chỉ dùng được ở màn tối. Bật lên là để lại MỘT chùm sáng hình quạt 30 độ
# cố định (không đi theo người), chiếu xuyên mọi bức tường tới tận rìa map. Mỗi màn tối có 1 lần dùng.
FLASH_HALF_ANGLE = math.radians(15.0)   # nửa góc quạt: tổng 30 độ
FLASH_RECHARGE = 7.0           # có PIN PLASMA: sạc lại sau mỗi 7 giây rồi dùng tiếp (trước đây 5 giây; không có pin: mỗi màn chỉ 1 lần)
FLASH_STUN = 1.0               # zombie nằm trong chùm sáng lúc bật đèn / chạm vào khiên: choáng 1 giây (mỗi lần chạm khiên)
PLASMA_PRICE = 500             # Pin Plasma: giá cố định, chỉ mua 1 lần (nâng cấp vĩnh viễn)

# ---- rương: CHỈ chứa vật phẩm (hoặc chìa khoá; ở hai màn ác mộng cuối thì là rương TRỐNG và rương chìa khoá).
# Vàng không còn nằm trong rương mà là các HẠT VÀNG lơ lửng khắp sàn: mọi ô đi được đều có đúng 1 hạt
# (trừ ô xuất phát, ô cửa thoát và ô có rương). Mọi hạt trong cùng một chế độ có cùng giá trị.
# Với 4 vàng/hạt, nhặt khoảng 60% số ô của một màn thường thu được ~200-500 vàng, khớp với bảng giá cửa hàng (200-777).
GOLD_PELLET = 4                # vàng/hạt (nhân với gold_mult của độ khó, làm tròn: Thường 4 · Siêu khó 5 · Ác mộng 3)
CHEST_ITEMS = ("shield", "speed", "trap")
CHEST_DENSITY = 0.035          # số rương trên mỗi ô sàn (rương không còn vàng nên ít hơn trước): mê cung lớn thì nhiều rương hơn

# ---- cửa thoát: True = cửa khoá thì không bước vào được.
# False = vẫn bước được lên ô cửa nhưng chỉ thoát khi đủ chìa khoá.
LOCKED_DOOR_BLOCKS = True

# ---- sóng đỏ báo vị trí zombie ở màn tối: chỉ thỉnh thoảng mới phát (khoảng cách giữa hai lần, giây)
PULSE_MIN, PULSE_MAX = 8.0, 16.0

INTRO, PLAYING, WON, LOST = "intro", "playing", "won", "lost"
ITEM_KINDS = ("shield", "speed", "trap", "cloak", "drill", "holy", "boots", "horcrux")
INVENTORY_KEYS = ITEM_KINDS + ("plasma",)          # "plasma" (Pin Plasma) là nâng cấp vĩnh viễn nên cũng nằm trong túi đồ
ITEM_NAMES = {"shield": "Khiên", "speed": "Tăng tốc", "trap": "Bẫy", "cloak": "Áo choàng", "drill": "Khoan tường",
              "holy": "Nước thánh", "boots": "Giày lặng", "horcrux": "Linh giá", "flashlight": "Đèn xuyên thấu",
              "plasma": "Pin Plasma", "key": "Chìa khóa"}

# Các loại zombie (mỗi màn một loại, đặt bằng _lv(..., zombie=...)):
#   speed: nhân tốc độ · hear: nhân bán kính nghe thấy (cuồng bạo) · stun_immune: không bị choáng · tint: màu nhuộm
ZOMBIE_KINDS = {
    "normal": dict(name="Zombie thường", speed=1.0, hear=1.0, stun_immune=False, tint=None, intro=None),
    "hunter": dict(name="Zombie thợ săn", speed=1.0, hear=1.7, stun_immune=False, tint=(150, 176, 255),
                   intro="ZOMBIE THỢ SĂN (xanh lam): nghe thấy bạn từ xa hơn, khoảng 5 ô thay vì 3 ô."),
    "brute": dict(name="Zombie lực sĩ", speed=0.85, hear=1.0, stun_immune=True, tint=(255, 192, 112),
                  intro="ZOMBIE LỰC SĨ (cam): chậm hơn 15% nhưng KHÔNG bao giờ bị choáng (bẫy, đèn, khiên đều vô dụng)."),
}

# ---------------------------------------------------------------- DANH SÁCH MÀN
# Mỗi nhóm độ khó dùng chung một cấu hình mê cung => các màn cùng nhóm có độ phức tạp tương đương.
TIERS = {
    "easy": dict(cols=17, rows=11, braid=.26, zombie=(1.0, 1.6), naive_fail=False, detour=(0, 8), keys=1),
    "medium": dict(cols=21, rows=13, braid=.18, zombie=(0.7, 1.1), naive_fail=True, detour=(3, 12), keys=1),
    "hard": dict(cols=25, rows=15, braid=.12, zombie=(0.5, 0.9), naive_fail=True, detour=(7, 15), keys=1),
    "nightmare": dict(cols=27, rows=17, braid=.09, zombie=(0.5, 0.9), naive_fail=True, detour=(10, 18), keys=2,
                      dark=True, empty_chests=True, pulse=(1.0, 1.0)),          # màn 13-14: mỗi 1 giây zombie phát 1 tín hiệu
}


def _lv(theme, tier=None, light=3.6, shop=False, stock=(), intro=(), zombie="normal"):
    """
    theme : khoá giao diện trong themes.py (quyết định tên màn, màu sắc, hoa văn)
    tier  : nhóm độ khó (TIERS): kích thước, tỉ lệ vòng lặp, khoảng cách zombie, số chìa khoá...
    zombie: loại zombie của màn (khoá trong ZOMBIE_KINDS)
    light : bán kính đèn pin (ô) ở màn tối          stock : các món cửa hàng bán (màn shop)
    """
    cfg = dict(cols=0, rows=0, braid=0.0, zombie=(1.0, 1.0), naive_fail=False, detour=(0, 99), keys=0, dark=False,
               empty_chests=False, pulse=(PULSE_MIN, PULSE_MAX))
    if tier:
        cfg.update(TIERS[tier])
    cfg.update(theme=theme, tier=tier, light=light, shop=shop, stock=tuple(stock), intro=intro, zombie_kind=zombie,
               chest_density=0.0 if shop else CHEST_DENSITY,
               z_min_euclid=BERSERK_RADIUS * ZOMBIE_KINDS[zombie]["hear"] + 4.0)
    return cfg


LEVELS = [
    _lv("forest", "easy", intro=(
        "Di chuyển bằng {move}. Giữ {sprint} để chạy nước rút: nhanh hơn nhưng thể lực chỉ đủ khoảng 3 giây.",
        "Tìm CHÌA KHÓA để mở cửa thoát. Chìa luôn nằm trong một RƯƠNG (các rương khác chứa vật phẩm).",
        "VÀNG là các HẠT VÀNG nằm khắp sàn: đi qua là nhặt, mỗi hạt 4 vàng.",
        "Zombie tự đuổi theo bạn, chậm hơn bạn một chút. Nhưng nếu bạn đi lại gần (trong 5 ô) nó sẽ nghe thấy và CUỒNG BẠO!",
        "Bạn có 3 TRÁI TIM: bị bắt mất 1 tim. Hết tim sẽ hồi sinh ở cửa hàng gần nhất (hết tim ở màn 1-3 thì chơi lại từ đầu).")),
    _lv("crypt", "easy", intro=(
        "Vật phẩm trong rương (phím dùng ghi trên thanh trạng thái): KHIÊN (5 giây xuyên qua zombie) · THUỐC TĂNG TỐC",
        "(thể lực 5 giây, hồi nhanh) · BẪY (zombie đứng im 1,5 giây, vô tác dụng khi nó đang cuồng bạo).",
        "Zombie CHẠM vào khiên là bị CHOÁNG 1 giây. Vàng dùng mua đồ hiếm ở cửa hàng (màn 4).")),
    _lv("lab", "easy", intro=(
        "Từ màn này, chạy thẳng một mạch lấy chìa rồi ra cửa có thể khiến bạn bị bắt.", "Hãy dụ zombie đi vòng quanh các khối tường.")),
    _lv("shop", shop=True, stock=("cloak", "drill", "boots", "holy"), intro=(
        "Lão Thương Nhân bán vật phẩm hiếm không có trong rương: áo choàng, khoan tường, giày lặng, nước thánh.",
        "Đến gần ông ấy và nhấn {interact} để mua. Ở đây không có zombie.",
        "Đây cũng là nơi bạn HỒI SINH nếu hết tim ở các màn 5-7.")),
    _lv("hospital", "medium"),
    _lv("grave", "medium", zombie="hunter"),
    _lv("mine", "medium"),
    _lv("shop", shop=True, stock=("cloak", "drill", "boots", "holy"), intro=(
        "Cửa hàng thứ hai (nơi hồi sinh của các màn 9-11). Trường Sinh Linh Giá chưa có ở đây:",
        "món đó chỉ bán ở cửa hàng cuối cùng (màn 12), hãy tiết kiệm vàng!")),
    _lv("sewer", "hard"),
    _lv("factory", "hard", zombie="brute"),
    _lv("castle", "hard", zombie="hunter"),
    _lv("shop", shop=True, stock=("cloak", "drill", "holy", "horcrux"), intro=(
        "Cửa hàng cuối cùng trước hai màn ác mộng (cũng là nơi hồi sinh), có đủ 4 món lớn.",
        "TRƯỜNG SINH LINH GIÁ chỉ bán ở đây. Hãy mua thật kỹ! Hai màn sau là màn tối nên có bán cả PIN PLASMA.")),
    _lv("night1", "nightmare", light=3.6, zombie="hunter", intro=(
        "ÁC MỘNG: đèn đã tắt, bạn chỉ soi sáng được vài ô quanh mình.",
        "Rương ở đây chỉ có RƯƠNG TRỐNG và RƯƠNG CHỨA CHÌA KHÓA (vàng vẫn nằm trên sàn). Cửa cần HAI chìa.",
        "Cứ mỗi 1 GIÂY zombie lại phát ra một SÓNG ĐỎ và tiếng bước chân cho bạn biết vị trí của nó.")),
    _lv("night2", "nightmare", light=3.3, zombie="brute", intro=(
        "Màn cuối: đèn pin yếu hơn. Cửa vẫn cần HAI chìa khóa, rương vẫn chỉ có rương trống và rương chìa.",
        "Mỗi giây zombie lại phát một tín hiệu: hãy lắng nghe tiếng bước chân và quan sát sóng đỏ để đoán đường đi của nó.")),
]

# ---- Độ khó (chọn ở menu).
#   SIÊU KHÓ ("hard"): tắt đèn từ màn 1, zombie nhanh hơn, đồ đắt hơn 25%, nhiều rương hơn.
#   ÁC MỘNG ("nightmare"): mọi màn là map rộng + tắt đèn, nhiều rương/vàng/vật phẩm hơn, zombie nhanh hơn bạn
#                          (x1,2) nhưng chạy nước rút của bạn nhanh gấp đôi.
# (khoá "nightmare" ở đây là CHẾ ĐỘ chơi; không nhầm với tier "nightmare" = hai màn 13-14 trong TIERS.)
HARD_LIGHT = 4.2               # bán kính đèn pin ở các màn thường khi chơi chế độ tắt đèn
BIG_MAP = (27, 17)             # kích thước map "rộng" (cột, hàng) ở chế độ ÁC MỘNG
DIFFICULTIES = {
    "easy": dict(name="Thường", price_mult=1.0, chest_mult=1.0, gold_mult=1.0, zombie_mult=1.0,
                 sprint_mult=SPRINT_MULT, dark_all=False, big_map=False, color=(150, 230, 150), lines=(
        "Đèn sáng ở các màn thường, chỉ hai màn ác mộng cuối mới tối.",
        "Zombie chậm hơn bạn một chút; giá cửa hàng giữ nguyên.",
        "Mỗi hạt vàng trên sàn: 4 vàng.")),
    "hard": dict(name="Siêu khó", price_mult=1.25, chest_mult=1.35, gold_mult=1.25, zombie_mult=1.0,
                 sprint_mult=SPRINT_MULT, dark_all=True, big_map=False, color=(255, 110, 100), lines=(
        "TẮT ĐÈN từ màn 1: chỉ còn đèn pin soi vài ô quanh bạn.",
        "Zombie nhanh gấp 1,5 lần, cuồng bạo nhanh gấp đôi.",
        "Đồ cửa hàng đắt hơn 25%, hạt vàng cũng có giá hơn 25% (5 vàng).",
        "Mọi cửa hàng đều bán PIN PLASMA cho đèn xuyên thấu.")),
    "nightmare": dict(name="Ác mộng", price_mult=1.25, chest_mult=1.8, gold_mult=0.75, zombie_mult=1.2,
                      sprint_mult=2.0, dark_all=True, big_map=True, color=(204, 110, 255), lines=(
        "Mọi màn đều là MAP RỘNG và TẮT ĐÈN.",
        "Nhiều rương vật phẩm hơn hẳn, và rất nhiều hạt vàng (3 vàng/hạt).",
        "Zombie chạy NHANH HƠN bạn, nhưng SHIFT giúp bạn chạy nhanh gấp đôi.",
        "Mọi cửa hàng đều bán PIN PLASMA cho đèn xuyên thấu.")),
}


def level_cfg(index, diff="easy"):
    """Cấu hình thật của màn `index` ở độ khó `diff` (số rương, tắt đèn, map rộng, hàng trong cửa hàng...)."""
    cfg = dict(LEVELS[index])
    d = DIFFICULTIES[diff]
    cfg["chest_density"] = cfg["chest_density"] * d["chest_mult"]
    if not cfg["shop"]:
        if d["dark_all"] and not cfg["dark"]:
            cfg["dark"], cfg["light"] = True, HARD_LIGHT
        if d["big_map"]:
            cfg["cols"], cfg["rows"] = BIG_MAP
    else:                                               # cửa hàng bán Pin Plasma nếu phía sau có màn tối
        next_dark = index + 1 < len(LEVELS) and LEVELS[index + 1]["dark"]
        if d["dark_all"] or next_dark:
            cfg["stock"] = tuple(cfg["stock"]) + ("plasma",)
    return cfg


def respawn_target(index):
    """Chỉ số màn cửa hàng gần nhất phía trước màn `index` (None nếu chưa qua cửa hàng nào: chơi lại từ màn 1)."""
    shops = [i for i, c in enumerate(LEVELS) if c["shop"] and i < index]
    return max(shops) if shops else None


def fmt_time(seconds):
    s = int(seconds)
    return f"{s // 60}:{s % 60:02d}"
