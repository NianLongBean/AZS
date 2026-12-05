"""
levelgen.py - Sinh mê cung ngẫu nhiên và kiểm tra độ khó (không phụ thuộc pygame).

Quy trình cho mỗi màn:
  1. Tạo mê cung hoàn hảo bằng DFS "recursive backtracker" (mọi ô nối với nhau, không có vòng).
  2. Đục thêm một phần tường để tạo VÒNG LẶP. Zombie đi đường ngắn nhất nên chỉ khi có vòng
     lặp người chơi mới có chỗ chạy vòng để cắt đuôi. Ít vòng = khó hơn.
  3. Chọn vị trí người chơi, cửa thoát (nằm ở ngõ cụt), RƯƠNG CHỨA CHÌA KHOÁ và zombie.
  4. KIỂM TRA bằng cách duyệt toàn bộ nước đi của người chơi (có tính phản ứng của zombie):
        - phải mở đủ rương chìa khoá rồi mới vào được cửa thoát,
        - màn phải thắng được mà không cần vật phẩm,
        - ở màn khó, đi thẳng theo đường ngắn nhất (lấy chìa rồi ra cửa) phải THUA.
     Không đạt thì thử vị trí khác hoặc sinh mê cung khác.
  5. Rải thêm các rương thường (vàng hoặc vật phẩm). Số rương TỈ LỆ THEO ĐỘ LỚN mê cung.

Quy ước ô: index = y * w + x. Thứ tự hướng DIRECTIONS phải GIỐNG HỆT Grid.neighbors trong game
để zombie trong game và zombie trong bộ kiểm tra chọn cùng một bước đi.
Mỗi lượt zombie đi đúng 1 bước (cùng tốc độ người chơi).
"""
import itertools
import math
import random
from collections import deque

DIRECTIONS = [(0, -1), (0, 1), (-1, 0), (1, 0)]      # lên, xuống, trái, phải

MAX_MAZES = 10           # số mê cung tối đa thử cho một màn
PLACE_TRIES = 40         # số cách đặt P/Z/E/rương chìa thử trên mỗi mê cung
STATE_LIMIT = 300_000    # giới hạn số trạng thái khi kiểm tra


# ---------------------------------------------------------------- MÊ CUNG
def carve_maze(w, h, rng):
    """Mê cung hoàn hảo (w, h lẻ) bằng DFS có stack. Trả về floor[y][x] (True = đi được)."""
    floor = [[False] * w for _ in range(h)]
    floor[1][1] = True
    stack = [(1, 1)]
    while stack:
        x, y = stack[-1]
        options = [(dx, dy) for dx, dy in DIRECTIONS
                   if 1 <= x + 2 * dx < w - 1 and 1 <= y + 2 * dy < h - 1
                   and not floor[y + 2 * dy][x + 2 * dx]]
        if not options:
            stack.pop()
            continue
        dx, dy = rng.choice(options)
        floor[y + dy][x + dx] = True
        floor[y + 2 * dy][x + 2 * dx] = True
        stack.append((x + 2 * dx, y + 2 * dy))
    return floor


def add_loops(floor, w, h, fraction, rng):
    """Đục `fraction` số bức tường ngăn hai hành lang để tạo vòng lặp."""
    walls = []
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if floor[y][x]:
                continue
            if (x % 2 == 1 and y % 2 == 0 and floor[y - 1][x] and floor[y + 1][x]) or \
               (x % 2 == 0 and y % 2 == 1 and floor[y][x - 1] and floor[y][x + 1]):
                walls.append((x, y))
    rng.shuffle(walls)
    for x, y in walls[:int(len(walls) * fraction)]:
        floor[y][x] = True


# ---------------------------------------------------------------- ĐỒ THỊ
def build_graph(floor, w, h):
    """nbrs[i] = danh sách ô kề (theo DIRECTIONS) của ô i; None nếu i là tường."""
    nbrs = [None] * (w * h)
    for y in range(h):
        for x in range(w):
            if floor[y][x]:
                nbrs[y * w + x] = [(y + dy) * w + (x + dx) for dx, dy in DIRECTIONS
                                   if 0 <= x + dx < w and 0 <= y + dy < h and floor[y + dy][x + dx]]
    return nbrs


def bfs_tables(nbrs, target):
    """
    BFS từ `target`. Trả về (parent, dist):
      parent[v] = bước kế tiếp mà zombie ở v sẽ đi để tới target (giống search.bfs()).
      dist[v]   = số bước ngắn nhất từ v tới target.
    """
    n = len(nbrs)
    parent, dist = [-2] * n, [-1] * n
    parent[target], dist[target] = -1, 0
    queue = deque([target])
    while queue:
        u = queue.popleft()
        for v in nbrs[u]:
            if parent[v] == -2:
                parent[v] = u
                dist[v] = dist[u] + 1
                queue.append(v)
    return parent, dist


def tour_length(dists, start, keys, exit_i):
    """Độ dài ngắn nhất: start -> (mọi rương chìa, thứ tự tuỳ ý) -> cửa thoát, khi KHÔNG có zombie."""
    best = None
    for order in itertools.permutations(keys):
        total, cur = 0, start
        for stop in (*order, exit_i):
            total += dists[cur][stop]
            cur = stop
        best = total if best is None else min(best, total)
    return best


# ---------------------------------------------------------------- KIỂM TRA ĐỘ KHÓ
def solve_min_turns(nbrs, parents, p0, z0, exit_i, key_cells, limit=STATE_LIMIT):
    """
    Duyệt mọi nước đi của người chơi (4 hướng hoặc đứng yên). Luật giống hệt game:
        đi/đứng -> chạm zombie: thua -> (cửa thoát: cần đủ chìa mới vào được; vào được = thắng)
        -> zombie đi 1 bước theo đường ngắn nhất -> chạm: thua.
    Trả về số lượt ÍT NHẤT để thoát, hoặc None nếu không thể thắng (không dùng vật phẩm).
    """
    key_bit = {c: 1 << i for i, c in enumerate(key_cells)}
    full = (1 << len(key_cells)) - 1
    start = (p0, z0, 0)
    seen = {start}
    frontier = [start]
    moves = {}
    depth = 0
    while frontier:
        depth += 1
        nxt = []
        for p, z, m in frontier:
            options = moves.get(p)
            if options is None:
                options = moves[p] = nbrs[p] + [p]
            for p2 in options:
                if p2 == z:
                    continue
                if p2 == exit_i:
                    if m != full:
                        continue                       # cửa khoá: không vào được
                    return depth
                z2 = parents[p2][z]
                if z2 == p2:
                    continue                           # zombie bắt được
                state = (p2, z2, m | key_bit.get(p2, 0))
                if state not in seen:
                    seen.add(state)
                    nxt.append(state)
        frontier = nxt
        if len(seen) > limit:
            return None
    return None


def naive_wins(parents, dists, p0, z0, exit_i, key_cells):
    """Người chơi đi thẳng theo đường ngắn nhất: rương chìa gần nhất trước rồi ra cửa. Có thắng không?"""
    order, cur, remaining = [], p0, list(key_cells)
    while remaining:
        k = min(remaining, key=lambda c: dists[c][cur])
        order.append(k)
        remaining.remove(k)
        cur = k
    order.append(exit_i)
    p, z, stage = p0, z0, 0
    for _ in range(2000):
        target = order[stage]
        p2 = parents[target][p]
        if p2 == z:
            return False
        if p2 == exit_i and stage == len(order) - 1:
            return True
        if p2 == target:
            stage += 1
        z2 = parents[p2][z]
        if z2 == p2:
            return False
        p, z = p2, z2
    return False


# ---------------------------------------------------------------- SINH MÀN
def generate_level(cfg, seed):
    """
    cfg gồm: cols, rows (lẻ), braid, zombie=(lo, hi), naive_fail, detour=(min, max), keys,
             chest_density (số rương trên mỗi ô sàn, vd 0.06), z_min_euclid (khoảng cách đường chim bay tối thiểu
             giữa zombie và người chơi lúc xuất phát, mặc định 0).
    Trả về dict: rows (list[str] ký hiệu # . P Z E), items [(x, y, loại)] với loại là
    "key_chest" (rương CHẮC CHẮN chứa chìa khoá) hoặc "chest" (rương thường), info (thống kê cho báo cáo).
    """
    rng = random.Random(seed)
    w, h = cfg["cols"], cfg["rows"]
    nkeys = cfg.get("keys", 1)
    min_path = int((w + h) * cfg.get("min_path", 0.8))
    fallback = None
    tries = 0

    for maze_no in range(1, MAX_MAZES + 1):
        floor = carve_maze(w, h, rng)
        add_loops(floor, w, h, cfg["braid"], rng)
        nbrs = build_graph(floor, w, h)
        cells = [i for i in range(w * h) if nbrs[i] is not None]
        parents, dists = [None] * (w * h), [None] * (w * h)
        for c in cells:
            parents[c], dists[c] = bfs_tables(nbrs, c)
        left = [c for c in cells if c % w <= w * 0.3]
        right = [c for c in cells if c % w >= w * 0.7]
        right_dead = [c for c in right if len(nbrs[c]) == 1] or right    # cửa thoát đặt ở ngõ cụt

        for _ in range(PLACE_TRIES):
            tries += 1
            p0, ex = rng.choice(left), rng.choice(right_dead)
            if p0 == ex:
                continue
            dp = dists[p0]
            band = [c for c in cells if c not in (p0, ex) and 0.3 * dp[ex] <= dp[c] <= 0.95 * dp[ex]]
            dead_band = [c for c in band if len(nbrs[c]) == 1]
            keys = []
            for _k in range(nkeys):
                pool = [c for c in (dead_band or band) if all(dists[c][o] >= 5 for o in keys)]
                if not pool:
                    break
                keys.append(rng.choice(pool))
            if len(keys) < nkeys:
                continue
            D = tour_length(dists, p0, keys, ex)
            if D < min_path:
                continue
            lo, hi = cfg["zombie"][0] * D, cfg["zombie"][1] * D
            # zombie phải xuất phát đủ xa người chơi theo ĐƯỜNG CHIM BAY: nếu không nó nghe thấy qua tường ngay từ giây đầu
            zmin = cfg.get("z_min_euclid", 0.0)
            zc = [c for c in cells if lo <= dp[c] <= hi and c != ex and c != p0 and c not in keys
                  and math.hypot(c % w - p0 % w, c // w - p0 // w) >= zmin]
            if not zc:
                continue
            z0 = rng.choice(zc)
            turns = solve_min_turns(nbrs, parents, p0, z0, ex, keys)
            if turns is None:
                continue
            detour = turns - D
            naive = naive_wins(parents, dists, p0, z0, ex, keys)
            ok = cfg["detour"][0] <= detour <= cfg["detour"][1] and not (cfg["naive_fail"] and naive)
            result = (floor, nbrs, cells, p0, z0, ex, keys, D, turns, naive, dists)
            if ok:
                return _finish(cfg, rng, w, h, result, maze_no, tries)
            if fallback is None or abs(detour - cfg["detour"][0]) < abs(fallback[0] - cfg["detour"][0]):
                fallback = (detour, result)

    if fallback is None:
        raise RuntimeError("Không sinh được màn hợp lệ, hãy nới lỏng cấu hình độ khó")
    return _finish(cfg, rng, w, h, fallback[1], MAX_MAZES, tries, relaxed=True)


def _finish(cfg, rng, w, h, result, maze_no, tries, relaxed=False):
    floor, nbrs, cells, p0, z0, ex, keys, D, turns, naive, dists = result

    # --- rương: số rương tỉ lệ theo số ô sàn; luôn có đủ rương chứa chìa khoá
    total = max(len(keys) + 2, round(len(cells) * cfg.get("chest_density", 0.06)))
    taken = {p0, z0, ex, *keys}
    items = [(k % w, k // w, "key_chest") for k in keys]
    used = [(k % w, k // w) for k in keys]
    spots = [c for c in cells if c not in taken and dists[p0][c] >= 3 and dists[z0][c] >= 3]
    rng.shuffle(spots)
    for spacing in (3, 2):                       # lần 1 rải thưa, lần 2 nới lỏng để đủ số rương
        for c in spots:
            if len(items) >= total:
                break
            x, y = c % w, c // w
            if (x, y) not in used and all(abs(x - ux) + abs(y - uy) >= spacing for ux, uy in used):
                items.append((x, y, "chest"))
                used.append((x, y))

    rows = []
    for y in range(h):
        line = []
        for x in range(w):
            i = y * w + x
            line.append("P" if i == p0 else "Z" if i == z0 else "E" if i == ex
                        else "." if floor[y][x] else "#")
        rows.append("".join(line))

    info = {"shortest": D, "min_turns": turns, "detour": turns - D, "naive_wins": naive,
            "mazes_tried": maze_no, "placements_tried": tries, "relaxed": relaxed,
            "floor_cells": len(cells), "keys": len(keys), "chests": len(items)}
    return {"rows": rows, "items": items, "info": info}


# ---------------------------------------------------------------- CỬA HÀNG (không có zombie)
SHOP_ROWS = [
    "###############",
    "#B...........B#",
    "#......N......#",
    "#.....CCC.....#",
    "#P...........E#",
    "#.............#",
    "#.............#",
    "#B...........B#",
    "###############",
]


def shop_layout():
    """Phòng cửa hàng cố định: P xuất phát, E cửa ra, N người bán, C quầy, B thùng hàng."""
    return {"rows": list(SHOP_ROWS), "items": [], "info": {"shop": True}}
