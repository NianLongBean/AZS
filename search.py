"""
search.py - Cac thuat toan tim duong tren grid (khong phu thuoc pygame).

Moi ham nhan vao:
    grid  : doi tuong co phuong thuc neighbors(x, y) -> list[(x, y)]
    start : (x, y) o xuat phat (vi tri zombie)
    goal  : (x, y) o dich (vi tri nguoi choi)
    blocked : (tuy chon) tap cac o khong duoc di vao, tru o goal.
              Zombie dung de cam quay dau ve o vua di qua.

Va tra ve SearchResult:
    path    : danh sach cac o tu start toi goal (rong neu khong co duong di)
    visited : danh sach cac o da duyet THEO DUNG THU TU duyet
              (dung de ve visualization va dem so node phuc vu bao cao)
"""
import heapq
from collections import deque, namedtuple

SearchResult = namedtuple("SearchResult", ["path", "visited"])


def _build_path(parent, goal):
    """Lan nguoc theo bang parent tu goal ve start roi dao nguoc lai."""
    path = []
    node = goal
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


def bfs(grid, start, goal, blocked=frozenset()):
    """
    BFS - luon cho DUONG NGAN NHAT tren luoi khong trong so.

    Cai dat: BFS toa ra tu phia `goal` (nguoi choi) cho toi khi cham `start` (zombie).
    Tren do thi vo huong, duong di tim duoc bang hai chieu co do dai nhu nhau, nhung cach nay
    cho phep levelgen.py tinh san "buoc di tiep theo cua zombie" cho moi cap o (kiem tra do kho).
    `blocked` duoc chap nhan de dong bo chu ky voi dfs(), game khong dung cho BFS.
    """
    parent = {goal: None}          # node -> node ke tiep di ve phia goal
    visited_order = []
    queue = deque([goal])
    while queue:
        node = queue.popleft()
        visited_order.append(node)
        if node == start:
            break
        for nb in grid.neighbors(*node):
            if nb not in parent and (nb == start or nb not in blocked):
                parent[nb] = node
                queue.append(nb)

    if start not in parent:
        return SearchResult([], visited_order)
    path, node = [], start
    while node is not None:
        path.append(node)
        node = parent[node]
    return SearchResult(path, visited_order)


def dfs(grid, start, goal, blocked=frozenset()):
    """
    DFS dung stack (khong de quy, de khong bi tran stack tren map lon).

    - Thu tu duyet phu thuoc vao thu tu DIRECTIONS trong grid.neighbors().
      Ta dao nguoc (reversed) khi push de huong dau tien trong danh sach
      duoc duyet truoc, giong het DFS de quy.
    - DFS KHONG dam bao duong ngan nhat: duong tra ve thuong dai va vong vo.
    - Luu y: neu chay lai DFS tu dau sau moi luot, tren map CO VONG LAP hai o ke nhau
      co the chon hai huong nguoc nhau -> zombie di qua di lai mai mai.
      Tham so `blocked` dung de chan viec nay (xem Zombie.plan trong zombie_maze.py).
    """
    parent = {}                    # node -> node cha (cung dung lam tap "da tham")
    visited_order = []
    stack = [(start, None)]

    while stack:
        node, par = stack.pop()
        if node in parent:         # da tham roi (node co the bi push nhieu lan)
            continue
        parent[node] = par
        visited_order.append(node)

        if node == goal:
            return SearchResult(_build_path(parent, goal), visited_order)

        for nb in reversed(grid.neighbors(*node)):
            if nb not in parent and (nb == goal or nb not in blocked):
                stack.append((nb, node))

    return SearchResult([], visited_order)     # khong co duong di


def astar(grid, start, goal, blocked=frozenset()):
    """
    A* với heuristic khoảng cách Manhattan (luôn "chấp nhận được" trên lưới 4 hướng, không có trọng số),
    nên cho ĐƯỜNG NGẮN NHẤT giống BFS nhưng thường duyệt ít ô hơn nhờ ưu tiên các ô gần đích.
    `visited` là các ô được lấy ra khỏi hàng đợi ưu tiên, theo đúng thứ tự (để vẽ và đếm cho báo cáo).
    """
    def h(node):
        return abs(node[0] - goal[0]) + abs(node[1] - goal[1])

    parent = {start: None}
    g_cost = {start: 0}
    visited_order, closed = [], set()
    heap = [(h(start), h(start), start)]            # (f, h, ô): hoà f thì ưu tiên ô gần đích hơn
    while heap:
        _f, _h, node = heapq.heappop(heap)
        if node in closed:
            continue
        closed.add(node)
        visited_order.append(node)
        if node == goal:
            return SearchResult(_build_path(parent, goal), visited_order)
        for nb in grid.neighbors(*node):
            if nb != goal and nb in blocked:
                continue
            ng = g_cost[node] + 1
            if nb not in g_cost or ng < g_cost[nb]:
                g_cost[nb] = ng
                parent[nb] = node
                heapq.heappush(heap, (ng + h(nb), h(nb), nb))
    return SearchResult([], visited_order)


# Tên hiển thị -> hàm. Game cho đổi qua lại bằng phím B (hoặc trong menu tạm dừng).
ALGORITHMS = {"BFS": bfs, "A*": astar, "DFS": dfs}
ALGORITHM_NOTES = {
    "BFS": "đường ngắn nhất, duyệt nhiều ô",
    "A*": "đường ngắn nhất, duyệt ít ô hơn",
    "DFS": "đường dài và vòng vo (zombie ngốc hơn)",
}
