"""
logic.py - Luật chơi thời gian thực của một màn: bản đồ (Grid), người chơi, zombie, đèn xuyên thấu, hạt vàng, rương,
cắt cảnh Trường Sinh Linh Giá và LevelState. Không vẽ gì cả (không dùng pygame) nên kiểm thử được bằng test.
"""
import math
import random
from collections import deque

from config import *
from levelgen import DIRECTIONS
from search import ALGORITHMS
from shop import SHOP_ITEMS

# ---------------------------------------------------------------- MAP
class Grid:
    """Ký hiệu: # tường · . sàn · P người chơi · Z zombie · E cửa · N/C/B đồ trang trí cửa hàng (không đi qua được)."""

    def __init__(self, level):
        self.rows, self.cols = len(level), len(level[0])
        self.cells, self.decor = [], {}
        self.player_start = self.zombie_start = self.exit_pos = self.npc_pos = None
        for y, line in enumerate(level):
            assert len(line) == self.cols, f"Dòng {y} có độ dài khác các dòng còn lại"
            row = []
            for x, ch in enumerate(line):
                if ch == "P":
                    self.player_start = (x, y)
                elif ch == "Z":
                    self.zombie_start = (x, y)
                elif ch == "E":
                    self.exit_pos = (x, y)
                elif ch in "NCB":
                    self.decor[(x, y)] = ch
                    if ch == "N":
                        self.npc_pos = (x, y)
                row.append("#" if ch == "#" else "D" if ch in "NCB" else ".")
            self.cells.append(row)
        assert self.player_start and self.exit_pos, "Map phải có P và E"

    def in_bounds(self, x, y):
        return 0 <= x < self.cols and 0 <= y < self.rows

    def is_wall(self, x, y):
        return not self.in_bounds(x, y) or self.cells[y][x] == "#"

    def is_walkable(self, x, y):
        return self.in_bounds(x, y) and self.cells[y][x] == "."

    def neighbors(self, x, y):
        """Các ô kề đi được, theo thứ tự DIRECTIONS (phải trùng với levelgen.py)."""
        return [(x + dx, y + dy) for dx, dy in DIRECTIONS if self.is_walkable(x + dx, y + dy)]


def distance_map(grid, start):
    """Khoảng cách đường đi (số ô) từ `start` tới mọi ô."""
    dist, queue = {start: 0}, deque([start])
    while queue:
        c = queue.popleft()
        for n in grid.neighbors(*c):
            if n not in dist:
                dist[n] = dist[c] + 1
                queue.append(n)
    return dist


def _line_clear(grid, x0, y0, x1, y1):
    n = max(abs(x1 - x0), abs(y1 - y0)) * 3
    for i in range(1, n):
        f = i / n
        cx, cy = int(math.floor(x0 + (x1 - x0) * f + 0.5)), int(math.floor(y0 + (y1 - y0) * f + 0.5))
        if (cx, cy) in ((x1, y1), (x0, y0)):
            continue
        if grid.is_wall(cx, cy):
            return False
    return True


def compute_visible(grid, pos, radius):
    """Các ô đèn pin chiếu tới (bị tường che khuất). Trả về {ô: khoảng cách}."""
    px, py = pos
    reach = int(math.ceil(radius))
    visible = {}
    for y in range(py - reach, py + reach + 1):
        for x in range(px - reach, px + reach + 1):
            if grid.in_bounds(x, y):
                d = math.hypot(x - px, y - py)
                if d <= radius and _line_clear(grid, px, py, x, y):
                    visible[(x, y)] = d
    return visible


# ---------------------------------------------------------------- NHÂN VẬT
def _cell_of(v):
    return int(math.floor(v + 0.5))


class Actor:
    """(vx, vy) là vị trí liên tục theo ô: ô (x, y) có tâm tại (x, y), phủ [x-0,5 ; x+0,5)."""

    def __init__(self, cell, facing):
        self.vx, self.vy = float(cell[0]), float(cell[1])
        self.fx, self.fy = facing
        self.moving = False

    @property
    def x(self):
        return _cell_of(self.vx)

    @property
    def y(self):
        return _cell_of(self.vy)

    @property
    def cell(self):
        return (self.x, self.y)

    @property
    def pos(self):                     # tương thích với shop.py (dùng player.pos làm toạ độ sự kiện)
        return (self.x, self.y)

    def face(self, dx, dy):
        if abs(dx) >= abs(dy):
            if dx:
                self.fx, self.fy = (1 if dx > 0 else -1), 0
        elif dy:
            self.fx, self.fy = 0, (1 if dy > 0 else -1)

    def dist_to(self, other):
        return math.hypot(self.vx - other.vx, self.vy - other.vy)


class Player(Actor):
    def __init__(self, cell):
        super().__init__(cell, (0, 1))
        self.keys = 0
        self.stamina, self.exhausted, self.regen_delay, self.sprinting = 1.0, False, 0.0, False
        self.regen_slow = False            # đã từng cạn kiệt: hồi chậm (REGEN_EXHAUSTED) cho tới khi đầy
        self.potion_t = self.ghost_t = self.cloak_t = self.priest_t = self.silent_t = self.invuln_t = 0.0
        self.transform_t, self.priest_look = 0.0, False
        self.drill_armed, self.dash = False, None
        self.torch = False                 # cầm đèn pin (màn tối)
        self.flash_ready = True            # đèn xuyên thấu (Q) còn sạc: mỗi màn bắt đầu với 1 lần dùng
        self.flash_cd = 0.0                # có Pin Plasma: đếm ngược (giây) tới lúc sạc xong
        self.step_acc = 0.0

    @property
    def shield(self):
        return self.ghost_t > 0


class Zombie(Actor):
    def __init__(self, cell):
        super().__init__(cell, (1, 0))
        self.stun_t = self.wake_t = self.berserk_t = self.look_t = self.rage = self.stun_immune = 0.0
        self.berserk = self.confused = self.fleeing = False
        self.result, self.plan_key, self.plan_age = None, None, 0.0
        self.last_cell, self.prev_cell, self.step_acc = cell, cell, 0.0
        self.kind, self.tint = "normal", None          # loại zombie (ZOMBIE_KINDS) và màu nhuộm


# ---------------------------------------------------------------- CẮT CẢNH LINH GIÁ
class Cutscene:
    """
    Cắt cảnh Trường Sinh Linh Giá: ánh sáng tụ lại ở người chơi (gameplay đứng yên),
    loé trắng rồi NỔ, zombie bị hất bay tới ô xa người chơi nhất.
    """
    DURATION, BOOM_AT, FLIGHT = 1.8, 0.78, 0.75

    def __init__(self, origin, zombie_from, zombie_to):
        self.origin, self.zfrom, self.zto = origin, zombie_from, zombie_to
        self.age, self.boomed = 0.0, False

    def update(self, dt):
        """Trả về danh sách mốc vừa xảy ra (hiện chỉ có "boom")."""
        self.age += dt
        if not self.boomed and self.age >= self.BOOM_AT:
            self.boomed = True
            return ["boom"]
        return []

    @property
    def done(self):
        return self.age >= self.DURATION

    def zombie_display(self):
        """Vị trí hiển thị (ô, số thực) của zombie: đứng yên rồi bay vòng cung tới nơi xa."""
        if self.age < self.BOOM_AT:
            return float(self.zfrom[0]), float(self.zfrom[1]), False
        k = min(1.0, (self.age - self.BOOM_AT) / self.FLIGHT)
        e = 1 - (1 - k) ** 3
        x = self.zfrom[0] + (self.zto[0] - self.zfrom[0]) * e
        y = self.zfrom[1] + (self.zto[1] - self.zfrom[1]) * e - 1.6 * math.sin(math.pi * k)
        return x, y, k < 1.0


# ---------------------------------------------------------------- LOGIC MỘT MÀN CHƠI (THỜI GIAN THỰC)
class LevelState:
    def __init__(self, index, layout, seed, inventory, gold, diff="easy"):
        self.index, self.layout, self.seed = index, layout, seed
        self.diff, self.cfg = diff, level_cfg(index, diff)
        d = DIFFICULTIES[diff]
        self.price_mult, self.zombie_mult = d["price_mult"], d["zombie_mult"]
        self.sprint_mult, self.potion_sprint_mult = d["sprint_mult"], d["sprint_mult"] + POTION_SPRINT_BONUS
        self.fast_zombie = d["dark_all"]                # chỉ Siêu khó / Ác mộng mới có zombie nhanh gấp 1,5 (không phải màn 13-14 ở chế độ Thường)
        self.pellet_value = max(1, int(GOLD_PELLET * d["gold_mult"] + 0.5))
        self.zkind = ZOMBIE_KINDS[self.cfg["zombie_kind"]]
        self.algo = "BFS"                               # thuật toán tìm đường của zombie (phím B đổi): BFS | A* | DFS
        self.grid = Grid(layout["rows"])

        # nội dung rương được tung sẵn theo seed => chơi lại cùng map thì rương vẫn như cũ
        rng = random.Random(seed * 7919 + index)
        self.items = {}
        for x, y, kind in layout["items"]:
            if kind == "key_chest":
                content = ("key",)
            elif self.cfg["empty_chests"]:
                content = ("empty",)                       # màn ác mộng: rương thường là rương trống
            else:
                content = self._roll_chest(rng)
            self.items[(x, y)] = content
        self.keys_needed = sum(1 for c in self.items.values() if c[0] == "key")

        self.traps = set()
        self.rubble = set()                                # các ô tường đã bị khoan xuyên
        self.start_inventory, self.start_gold = dict(inventory), gold
        self.inventory, self.gold = dict(inventory), gold
        self.player = Player(self.grid.player_start)
        self.zombie = Zombie(self.grid.zombie_start) if self.grid.zombie_start else None
        if self.zombie:
            self.zombie.kind, self.zombie.tint = self.cfg["zombie_kind"], self.zkind["tint"]
        self.pellets = set()                            # các hạt vàng còn nằm trên sàn
        if not self.cfg["shop"]:
            skip = {self.grid.player_start, self.grid.exit_pos, *self.items}
            self.pellets = {(x, y) for y in range(self.grid.rows) for x in range(self.grid.cols)
                            if self.grid.is_walkable(x, y) and (x, y) not in skip}
        self.pellets_total = len(self.pellets)
        self.dark = self.cfg["dark"]
        self.light_radius = self.cfg["light"]
        self.player.torch = self.dark
        self.state = INTRO
        self.events = []
        self.explored, self.visible, self.light_cell = set(), {}, None
        self._torch_vis = None
        self.beams, self.lit_cells = [], {}             # các chùm đèn xuyên thấu đã bật (cố định) và các ô được chiếu sáng
        self.cutscene = None
        self.life_lost = False
        self.time_played = 0.0
        self.locked_cd = 0.0
        self.pulse_cd = random.uniform(*self.cfg["pulse"])
        self._dm_key, self._dm = None, {}
        self.update_light()

    def _roll_chest(self, rng):
        """Rương thường chỉ chứa vật phẩm (vàng là hạt trên sàn)."""
        return ("item", rng.choice(CHEST_ITEMS))

    def price_of(self, kind):
        if kind == "plasma":
            return PLASMA_PRICE                         # giá cố định ở mọi độ khó
        return int(SHOP_ITEMS[kind][2] * self.price_mult)

    @property
    def is_shop(self):
        return self.cfg["shop"]

    @property
    def exit_open(self):
        return self.player.keys >= self.keys_needed

    @property
    def zombie_base_speed(self):
        return ZOMBIE_SPEED * (NIGHTMARE_SPEED_MULT if self.fast_zombie else 1.0) * self.zombie_mult * self.zkind["speed"]

    @property
    def berserk_mult(self):
        return NIGHTMARE_BERSERK_MULT if self.fast_zombie else BERSERK_MULT

    @property
    def berserk_radius(self):
        return BERSERK_RADIUS * self.zkind["hear"]

    def set_algorithm(self, name):
        """Đổi thuật toán tìm đường của zombie (BFS / A* / DFS) ngay giữa màn."""
        self.algo = name
        if self.zombie:
            self.zombie.plan_key = None

    def near_npc(self):
        n = self.grid.npc_pos
        return bool(n) and max(abs(self.player.x - n[0]), abs(self.player.y - n[1])) <= 2

    def update_light(self):
        """Ô nhìn thấy = vùng đèn pin (bị tường che) + các chùm đèn xuyên thấu đã bật (cố định, xuyên cả tường)."""
        p = self.player
        if not self.dark:
            self.light_cell = p.cell
            return
        if self._torch_vis is None or p.cell != self.light_cell:
            self.light_cell = p.cell
            self._torch_vis = compute_visible(self.grid, p.cell, self.light_radius)
        vis = self._torch_vis
        if self.lit_cells:
            vis = dict(vis)
            for c, d in self.lit_cells.items():
                vis.setdefault(c, d)
        self.visible = vis
        self.explored.update(vis)

    def beam_cells(self, ox, oy, ang):
        """Mọi ô nằm trong quạt 30 độ từ (ox, oy) theo hướng `ang`, tới tận rìa map (không bị tường chặn)."""
        g = self.grid
        ca, sa = math.cos(ang), math.sin(ang)
        cells = {}
        for y in range(g.rows):
            for x in range(g.cols):
                dx, dy = x - ox, y - oy
                d = math.hypot(dx, dy)
                if d > 0.6 and (dx * ca + dy * sa) / d < math.cos(min(math.pi / 2, FLASH_HALF_ANGLE + math.atan2(0.55, d))):
                    continue                          # ngoài quạt (dư nửa ô để các ô chạm mép quạt cũng sáng)
                cells[(x, y)] = d
        return cells

    @staticmethod
    def in_beam(x, y, ox, oy, ang, tol=0.0):
        """Điểm (x, y) (toạ độ ô, số thực) có nằm trong quạt 30 độ xuất phát từ (ox, oy) hướng `ang` không (tol = bán kính vật thể)."""
        dx, dy = x - ox, y - oy
        d = math.hypot(dx, dy)
        if d < 0.5:
            return True
        diff = abs((math.atan2(dy, dx) - ang + math.pi) % math.tau - math.pi)
        return diff <= FLASH_HALF_ANGLE + math.atan2(tol, d)

    def _stun_zombie(self, event):
        """Làm zombie choáng FLASH_STUN giây (đèn lúc bật / mỗi lần zombie chạm khiên). Không có thời gian miễn choáng:
        cứ chạm khiên là choáng lại 1 giây. Sự kiện (hiệu ứng + chữ) chỉ phát khi zombie vừa bắt đầu choáng, tránh lặp mỗi khung hình."""
        z = self.zombie
        if z is None:
            return
        if self.zkind["stun_immune"]:                   # zombie lực sĩ: không bao giờ choáng
            if z.stun_immune <= 0:
                z.stun_immune = 1.0                     # chỉ để không báo "không choáng" liên tục
                self.events.append(("stun_resist", (z.vx, z.vy)))
            return
        fresh = z.stun_t <= 0.05
        z.stun_t = max(z.stun_t, FLASH_STUN)
        z.plan_key = None
        if fresh:
            self.events.append((event, (z.vx, z.vy)))

    def zombie_in_light(self):
        return self.zombie is not None and ((not self.dark) or self.zombie.cell in self.visible)

    def start_play(self):
        """Hết màn giới thiệu: bắt đầu chạy đồng hồ. Zombie còn đứng yên một lúc để người chơi định hướng."""
        self.state = PLAYING
        if self.zombie:
            self.zombie.wake_t = ZOMBIE_WAKE_DELAY

    # ---- dùng vật phẩm (trả về True nếu dùng được)
    def use_shield(self):
        if self.state == PLAYING and self.inventory["shield"] > 0 and self.player.ghost_t <= 0:
            self.inventory["shield"] -= 1
            self.player.ghost_t = SHIELD_TIME
            self.events.append(("shield_on", self.player.cell))
            return True
        return False

    def use_speed(self):
        p = self.player
        if self.state == PLAYING and self.inventory["speed"] > 0 and p.potion_t <= 0:
            self.inventory["speed"] -= 1
            p.potion_t = POTION_TIME
            p.stamina, p.exhausted, p.regen_delay = 1.0, False, 0.0
            self.events.append(("speed_on", p.cell))
            return True
        return False

    def place_trap(self):
        p = self.player
        if (self.state != PLAYING or self.inventory["trap"] <= 0 or self.zombie is None
                or p.cell in self.traps or p.cell == self.grid.exit_pos):
            return False
        self.inventory["trap"] -= 1
        self.traps.add(p.cell)
        self.events.append(("trap_set", p.cell))
        return True

    def use_cloak(self):
        p = self.player
        if self.state == PLAYING and self.zombie and self.inventory["cloak"] > 0 and p.cloak_t <= 0:
            self.inventory["cloak"] -= 1
            p.cloak_t = CLOAK_TIME
            self.events.append(("cloak_on", p.cell))
            return True
        return False

    def use_drill(self):
        p = self.player
        if self.state == PLAYING and self.inventory["drill"] > 0 and not p.drill_armed and not p.dash:
            self.inventory["drill"] -= 1
            p.drill_armed = True
            self.events.append(("drill_ready", p.cell))
            return True
        return False

    def use_holy(self):
        """Nước thánh: biến thành linh mục 5 giây. Zombie trong bán kính 5 ô hoảng sợ chạy xa với tốc độ gấp đôi."""
        p = self.player
        if self.state == PLAYING and self.inventory["holy"] > 0 and p.priest_t <= 0:
            self.inventory["holy"] -= 1
            p.priest_t, p.transform_t = HOLY_TIME, TRANSFORM_TIME
            self.events.append(("holy", p.cell))
            return True
        return False

    def use_flashlight(self):
        """Đèn xuyên thấu (Q): chỉ ở màn tối. Bật là để lại MỘT chùm sáng 30 độ cố định, chiếu xuyên tường tới rìa map;
        zombie đang nằm trong chùm sáng lúc bật sẽ choáng 1 giây. Có Pin Plasma: sau FLASH_RECHARGE giây sạc xong, dùng tiếp được."""
        p = self.player
        if self.state != PLAYING or p.dash:
            return False
        if not self.dark:
            self.events.append(("flash_nodark", p.cell))
            return False
        if not p.flash_ready:
            self.events.append(("flash_wait", p.cell, p.flash_cd, self.inventory.get("plasma", 0) > 0))
            return False
        ang = math.atan2(p.fy, p.fx)
        ox, oy = p.vx, p.vy
        p.flash_ready = False
        p.flash_cd = FLASH_RECHARGE if self.inventory.get("plasma", 0) > 0 else 0.0
        self.beams.append((ox, oy, ang))
        self.lit_cells.update(self.beam_cells(ox, oy, ang))
        self.update_light()
        self.events.append(("flash_on", p.cell))
        z = self.zombie
        if z and self.in_beam(z.vx, z.vy, ox, oy, ang, 0.35):
            self._stun_zombie("flash_hit")
        return True

    def use_boots(self):
        p = self.player
        if self.state == PLAYING and self.inventory["boots"] > 0 and p.silent_t <= 0:
            self.inventory["boots"] -= 1
            p.silent_t = BOOTS_TIME
            self.events.append(("boots_on", p.cell))
            return True
        return False

    # ---- cập nhật mỗi khung hình
    def update(self, dt, dirx, diry, sprint):
        """dirx, diry: hướng phím đang giữ (-1/0/1); sprint: đang giữ Shift."""
        if self.state != PLAYING or self.cutscene:
            return
        dt = min(dt, 0.05)
        self.time_played += dt
        self._tick_timers(dt)
        self._update_player(dt, dirx, diry, sprint)
        self._update_zombie(dt)
        self._check_contact()
        self._update_pulse(dt)

    def _tick_timers(self, dt):
        p, ev = self.player, self.events
        if p.flash_cd > 0:                                              # Pin Plasma: đang sạc lại đèn xuyên thấu
            p.flash_cd -= dt
            if p.flash_cd <= 0:
                p.flash_cd, p.flash_ready = 0.0, True
                ev.append(("flash_ready", p.cell))
        if p.potion_t > 0:
            p.potion_t -= dt
            if p.potion_t <= 0:
                p.potion_t = 0.0
                ev.append(("potion_end", p.cell))
        for name, end_ev in (("ghost_t", "shield_end"), ("cloak_t", "cloak_end")):
            v = getattr(p, name)
            if v > 0:
                v -= dt
                if v <= 0:
                    v = 0.0
                    p.invuln_t = max(p.invuln_t, GRACE_AFTER)           # hết hiệu lực: còn một chút an toàn để bước ra
                    ev.append((end_ev, p.cell))
                setattr(p, name, v)
        if p.silent_t > 0:
            p.silent_t = max(0.0, p.silent_t - dt)
        if p.invuln_t > 0:
            p.invuln_t = max(0.0, p.invuln_t - dt)
        if p.priest_t > 0:
            p.priest_t -= dt
            if p.priest_t <= 0:
                p.priest_t, p.priest_look = 0.0, False
                ev.append(("holy_end", p.cell))
        if p.transform_t > 0:                                           # hoạt ảnh biến hình: xoay người, đổi áo ở giữa
            p.transform_t = max(0.0, p.transform_t - dt)
            k = 1 - p.transform_t / TRANSFORM_TIME
            p.fx, p.fy = ((0, 1), (1, 0), (0, -1), (-1, 0))[int(k * 14) % 4] if p.transform_t > 0 else (0, 1)
            p.priest_look = p.priest_t > 0 and k >= 0.5
        elif p.priest_t > 0:
            p.priest_look = True
        if self.locked_cd > 0:
            self.locked_cd -= dt

    # ---- người chơi
    def _solid(self, cx, cy):
        g = self.grid
        if not g.is_walkable(cx, cy):
            return True
        return LOCKED_DOOR_BLOCKS and (cx, cy) == g.exit_pos and not self.exit_open

    def _hits(self, x, y):
        r = PLAYER_RADIUS
        for ex in (x - r, x + r):
            for ey in (y - r, y + r):
                if self._solid(_cell_of(ex), _cell_of(ey)):
                    return True
        return False

    def _step_axis(self, axis, delta):
        """Đi dọc một trục tối đa `delta`; sát tường thì đi được bao nhiêu hay bấy nhiêu. Trả về quãng đã đi."""
        p = self.player
        if delta == 0:
            return 0.0
        for f in (1.0, 0.5, 0.25, 0.1):
            d = delta * f
            nx, ny = (p.vx + d, p.vy) if axis == "x" else (p.vx, p.vy + d)
            if not self._hits(nx, ny):
                p.vx, p.vy = nx, ny
                return d
        return 0.0

    def _assist(self, axis, amount):
        """Hỗ trợ rẽ góc: bị tường chặn thì trượt dần vào chính giữa làn đi để dễ rẽ vào hành lang bên cạnh."""
        p = self.player
        cur = p.vy if axis == "y" else p.vx
        delta = _cell_of(cur) - cur
        if abs(delta) > 0.004:
            self._step_axis(axis, max(-amount, min(amount, delta)))

    def _update_player(self, dt, dirx, diry, sprint):
        p, g = self.player, self.grid
        if p.dash:
            self._update_dash(dt)
            return
        want = bool(dirx or diry)

        # --- thể lực
        potion = p.potion_t > 0
        can_sprint = sprint and want and not p.exhausted and p.stamina > 0
        p.sprinting = bool(can_sprint)
        if can_sprint:
            p.stamina -= dt / (POTION_STAMINA_SECONDS if potion else STAMINA_SECONDS)
            p.regen_slow = False
            if p.stamina <= 0:
                p.stamina, p.exhausted, p.regen_slow = 0.0, True, True
                p.regen_delay = 0.0 if potion else EXHAUST_DELAY       # có thuốc thì không bị delay khi cạn
                self.events.append(("gasp", p.cell))
        elif p.regen_delay > 0:
            p.regen_delay -= dt
        else:
            full = POTION_REGEN if potion else (REGEN_EXHAUSTED if p.regen_slow else REGEN_NORMAL)
            p.stamina = min(1.0, p.stamina + dt / full)
            if p.exhausted and p.stamina >= STAMINA_RESUME:
                p.exhausted = False
            if p.stamina >= 1.0:
                p.regen_slow = False

        # --- tốc độ và di chuyển
        speed = PLAYER_SPEED
        if p.cloak_t > 0:
            speed *= CLOAK_SPEED_MULT
        if p.priest_t > 0:
            speed *= HOLY_SPEED_MULT
        if can_sprint:
            speed *= self.potion_sprint_mult if potion else self.sprint_mult
        moved = 0.0
        if want:
            n = 0.7071 if (dirx and diry) else 1.0
            sx, sy = dirx * speed * dt * n, diry * speed * dt * n
            mx, my = self._step_axis("x", sx), self._step_axis("y", sy)
            moved = math.hypot(mx, my)
            blocked_x = bool(sx) and abs(mx) < abs(sx) - 1e-9
            blocked_y = bool(sy) and abs(my) < abs(sy) - 1e-9
            if blocked_x and not diry:
                self._assist("y", speed * dt)
            if blocked_y and not dirx:
                self._assist("x", speed * dt)
            p.face(dirx, diry)
            if p.drill_armed and ((blocked_x and not diry) or (blocked_y and not dirx)):
                self._try_start_drill((1 if dirx > 0 else -1, 0) if blocked_x else (0, 1 if diry > 0 else -1))
            ex, ey = g.exit_pos
            if (not self.exit_open and LOCKED_DOOR_BLOCKS and self.locked_cd <= 0 and (blocked_x or blocked_y)
                    and math.hypot(p.vx - ex, p.vy - ey) < 1.0):
                self.locked_cd = 1.6
                self.events.append(("locked", g.exit_pos))
        p.moving = moved > 1e-4
        if p.moving:
            p.step_acc += moved
            if p.step_acc >= (0.95 if can_sprint else 0.7):
                p.step_acc = 0.0
                if p.silent_t <= 0:
                    self.events.append(("step", p.cell))
        if p.cell != self.light_cell:
            self.update_light()
        self._pickup()
        self._pickup_gold()
        ex, ey = g.exit_pos
        if p.cell == g.exit_pos and self.exit_open and math.hypot(p.vx - ex, p.vy - ey) < 0.55:
            self.state = WON
            self.events.append(("win", p.cell))

    def _try_start_drill(self, d):
        """Khoan siêu hạng: lao xuyên qua đúng 1 ô tường sang hành lang bên kia (chuyển động mượt, có đá vụn)."""
        p, g = self.player, self.grid
        dx, dy = d
        cx, cy = p.cell
        wall, beyond = (cx + dx, cy + dy), (cx + 2 * dx, cy + 2 * dy)
        if not g.is_wall(*wall) or not g.is_walkable(*beyond):
            return False
        if beyond == g.exit_pos and not self.exit_open:
            return False
        if (abs(p.vy - cy) if dx else abs(p.vx - cx)) > 0.45:
            return False
        p.drill_armed = False
        frm, to = (p.vx, p.vy), (float(beyond[0]), float(beyond[1]))
        dur = max(0.55, math.hypot(to[0] - frm[0], to[1] - frm[1]) / DRILL_SPEED)
        p.dash = {"from": frm, "to": to, "t": 0.0, "dur": dur, "dust": 0.0, "wall": wall}
        p.face(dx, dy)
        self.events.append(("drill", wall))
        return True

    def _update_dash(self, dt):
        p = self.player
        d = p.dash
        d["t"] += dt
        k = min(1.0, d["t"] / d["dur"])
        e = k * k * (3 - 2 * k)                                 # chuyển động mượt: chậm - nhanh - chậm
        p.vx = d["from"][0] + (d["to"][0] - d["from"][0]) * e
        p.vy = d["from"][1] + (d["to"][1] - d["from"][1]) * e
        p.moving, p.sprinting = True, False
        d["dust"] += dt
        if d["dust"] >= 0.05:
            d["dust"] = 0.0
            self.events.append(("drill_dust", (p.vx, p.vy)))
        if k >= 1.0:
            self.rubble.add(d["wall"])
            p.dash = None
            p.invuln_t = max(p.invuln_t, 0.3)
            self.events.append(("drill_end", p.cell))
            self.update_light()
            self._pickup()
            self._pickup_gold()

    def _pickup_gold(self):
        """Đi qua hạt vàng nằm trên sàn = nhặt (mọi hạt cùng giá trị)."""
        p = self.player
        c = p.cell
        if c in self.pellets and math.hypot(p.vx - c[0], p.vy - c[1]) <= 0.6:
            self.pellets.discard(c)
            self.gold += self.pellet_value
            self.events.append(("gold", c, self.pellet_value))

    def _pickup(self):
        """Bước vào ô có rương = mở rương."""
        p = self.player
        content = self.items.get(p.cell)
        if content is None or math.hypot(p.vx - p.x, p.vy - p.y) > 0.6:
            return
        del self.items[p.cell]
        if content[0] == "key":
            p.keys += 1
        elif content[0] == "gold":
            self.gold += content[1]
        elif content[0] == "item":
            self.inventory[content[1]] += 1
        self.events.append(("chest", p.cell, content))
        if content[0] == "key" and p.keys >= self.keys_needed:
            self.events.append(("unlock", self.grid.exit_pos))

    # ---- zombie
    def _player_target_cell(self):
        """Ô đi được gần người chơi nhất (khi đang khoan trong tường thì lấy ô đích)."""
        p, g = self.player, self.grid
        if p.dash:
            return (_cell_of(p.dash["to"][0]), _cell_of(p.dash["to"][1]))
        c = p.cell
        if g.is_walkable(*c):
            return c
        for n in (g.neighbors(*c) or [self.zombie.cell]):
            return n
        return self.zombie.cell

    def _dist_from_player(self):
        tc = self._player_target_cell()
        if self._dm_key != tc:
            self._dm_key, self._dm = tc, distance_map(self.grid, tc)
        return self._dm

    def _zombie_path(self, z, tcell, dt):
        key = (z.cell, tcell, self.algo)
        z.plan_age += dt
        if key != z.plan_key or z.plan_age > 0.4:
            fn = ALGORITHMS[self.algo]
            if self.algo == "DFS":                    # DFS: cấm quay đầu về ô vừa đi qua để không dao động qua lại
                blocked = frozenset({z.prev_cell}) if z.prev_cell != z.cell else frozenset()
                res = fn(self.grid, z.cell, tcell, blocked)
                if not res.path:                      # ngõ cụt: cho phép quay đầu
                    res = fn(self.grid, z.cell, tcell)
            else:
                res = fn(self.grid, z.cell, tcell)
            z.result = res
            z.plan_key, z.plan_age = key, 0.0
        return z.result.path if z.result else []

    @staticmethod
    def _move_toward(z, wx, wy, budget):
        dx, dy = wx - z.vx, wy - z.vy
        d = math.hypot(dx, dy)
        if d < 1e-9:
            return 0.0, True
        step = min(d, budget)
        z.vx += dx / d * step
        z.vy += dy / d * step
        z.face(dx, dy)
        return step, step >= d - 1e-9

    def _chase(self, z, budget, path, goal):
        moved = 0.0
        for _ in range(4):
            if budget <= 1e-6:
                break
            if len(path) >= 3:
                wx, wy = path[1]
            else:
                wx, wy = goal
            step, reached = self._move_toward(z, wx, wy, budget)
            budget -= step
            moved += step
            if reached and len(path) >= 3:
                path = path[1:]
            else:
                break
        return moved

    def _flee(self, z, budget):
        dm = self._dist_from_player()
        moved = 0.0
        for _ in range(3):
            if budget <= 1e-6:
                break
            c = z.cell
            here, best = dm.get(c, 0), None
            for n in self.grid.neighbors(*c):
                if dm.get(n, -1) > here and (best is None or dm[n] > dm[best]):
                    best = n
            wx, wy = best if best else c
            step, _ = self._move_toward(z, wx, wy, budget)
            if step <= 1e-9:
                break
            budget -= step
            moved += step
        return moved

    def _update_zombie(self, dt):
        z, p = self.zombie, self.player
        if z is None:
            return
        z.moving = False
        d = z.dist_to(p)
        cloaked = p.cloak_t > 0
        if z.wake_t > 0:
            z.wake_t -= dt
        if z.stun_t > 0:
            z.stun_t -= dt
        if z.stun_immune > 0:
            z.stun_immune -= dt

        # --- hoảng sợ (nước thánh): suốt 5 giây người chơi là linh mục, zombie chạy xa bạn với tốc độ gấp đôi
        z.fleeing = p.priest_t > 0
        # --- cuồng bạo: nghe thấy người chơi gây tiếng động trong bán kính 5 ô
        noisy = p.moving and p.silent_t <= 0 and not cloaked
        calm = cloaked or z.fleeing or z.stun_t > 0 or z.wake_t > 0 or p.dash is not None
        was = z.berserk
        if calm:
            z.berserk_t = 0.0
        elif d > self.berserk_radius:
            z.berserk_t = 0.0                                   # ra khỏi vùng nghe 5 ô: zombie thoát cuồng bạo ngay
        elif noisy:                                             # trong 5 ô và đang gây tiếng bước chân: nghe thấy -> cuồng bạo
            z.berserk_t = BERSERK_LINGER
        else:
            z.berserk_t = max(0.0, z.berserk_t - dt)
        z.berserk = z.berserk_t > 0
        z.rage += ((1.0 if z.berserk else 0.0) - z.rage) * min(1.0, dt * 4.5)
        if z.berserk and not was:
            self.events.append(("rage", (z.vx, z.vy)))
            if self.dark and z.cell not in self.visible:
                self.events.append(("pulse", (z.vx, z.vy)))
        elif was and not z.berserk:
            self.events.append(("rage_end", (z.vx, z.vy)))
        z.confused = cloaked

        # --- di chuyển
        moved = 0.0
        base = self.zombie_base_speed
        if z.wake_t > 0 or z.stun_t > 0:
            pass
        elif cloaked:                                           # đứng im tại chỗ, ngó nghiêng hai bên
            z.look_t += dt
            z.fx, z.fy = (1 if int(z.look_t / 0.7) % 2 == 0 else -1), 0
        elif z.fleeing:
            moved = self._flee(z, base * HOLY_FLEE_MULT * dt)
        else:
            tcell = self._player_target_cell()
            path = self._zombie_path(z, tcell, dt)
            speed = base * (self.berserk_mult if z.berserk else 1.0)
            moved = self._chase(z, speed * dt, path, (p.vx, p.vy))
        z.moving = moved > 1e-4
        if z.moving:
            z.step_acc += moved
            if z.step_acc >= (1.0 if z.berserk else 0.8):
                z.step_acc = 0.0
                self.events.append(("zstep", (z.vx, z.vy)))

        # --- bẫy: chỉ có tác dụng khi zombie KHÔNG cuồng bạo
        c = z.cell
        if c != z.last_cell:
            z.prev_cell, z.last_cell = z.last_cell, c
            if c in self.traps:
                if z.berserk:
                    self.events.append(("trap_ignored", c))
                elif self.zkind["stun_immune"]:                 # lực sĩ: dẫm trúng bẫy cũng không choáng (bẫy vẫn bị phá)
                    self.traps.discard(c)
                    self.events.append(("trap_ignored", c))
                else:
                    self.traps.discard(c)
                    z.stun_t = TRAP_STUN
                    self.events.append(("trap_hit", c))

    def _horcrux_push(self):
        """Trường sinh linh giá: cắt cảnh ánh sáng loé, nổ, hất zombie tới ô XA người chơi nhất."""
        p, z = self.player, self.zombie
        dist = distance_map(self.grid, p.cell)
        dest = max(dist, key=lambda c: (dist[c], math.hypot(c[0] - p.vx, c[1] - p.vy)))
        self.cutscene = Cutscene(p.cell, (z.vx, z.vy), dest)
        z.stun_t, z.berserk_t, z.rage, z.fleeing = (0.0 if self.zkind["stun_immune"] else HORCRUX_STUN), 0.0, 0.0, False
        z.plan_key = None
        p.invuln_t = 1.2
        self.events.append(("horcrux", p.cell, dest))

    def finish_cutscene(self):
        """Gọi khi cắt cảnh xong: đặt zombie đúng vị trí mới."""
        cs, z = self.cutscene, self.zombie
        if cs and z:
            z.vx, z.vy = float(cs.zto[0]), float(cs.zto[1])
            z.last_cell, z.moving = cs.zto, False
        self.cutscene = None

    def _check_contact(self):
        """Trả về True nếu người chơi bị bắt (mất 1 tim)."""
        p, z = self.player, self.zombie
        if z is None or self.state != PLAYING or z.dist_to(p) > CATCH_DIST:
            return False
        if p.ghost_t > 0:                                       # khiên: zombie chạm vào là choáng 1 giây (mỗi lần chạm)
            self._stun_zombie("shield_stun")
            return False
        if p.cloak_t > 0 or p.invuln_t > 0 or p.dash:
            return False
        if self.inventory["horcrux"] > 0:
            self.inventory["horcrux"] -= 1
            self._horcrux_push()
            return False
        self.state = LOST
        self.events.append(("caught", p.cell))
        return True

    def _update_pulse(self, dt):
        """Sóng đỏ báo vị trí zombie ở màn tối: thỉnh thoảng mới phát, và chỉ khi zombie đang ngoài vùng sáng."""
        z = self.zombie
        if not self.dark or z is None:
            return
        self.pulse_cd -= dt
        if self.pulse_cd <= 0:
            self.pulse_cd = random.uniform(*self.cfg["pulse"])
            if z.cell not in self.visible:
                self.events.append(("pulse", (z.vx, z.vy)))
