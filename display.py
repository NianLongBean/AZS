"""
display.py - Cửa sổ game: vẽ lên "canvas" 1280x720 rồi hiển thị toàn màn hình (1920x1080 = đúng 1,5 lần, không méo, không viền).

Hai chế độ (đặt SMOOTH_SCALING trong config.py):
  SMOOTH_SCALING = True  (mặc định) : phóng to bằng smoothscale (mượt, chữ nét hơn) rồi đưa lên cửa sổ; màn hình khác 16:9 thì có viền đen.
  SMOOTH_SCALING = False            : để pygame.SCALED + GPU phóng to (nhanh nhất, nhưng có thể hơi "vỡ hạt" ở tỉ lệ 1,5).
Nếu pygame quá cũ không có SCALED thì tự dùng chế độ smoothscale. F11 bật/tắt toàn màn hình.
Luôn vẽ lên Display.screen (canvas) rồi gọi Display.present(); toạ độ chuột lấy qua Display.to_canvas(event.pos).
"""
import pygame

from config import SMOOTH_SCALING, WINDOW_H, WINDOW_W


class Display:
    def __init__(self, fullscreen=True, smooth=SMOOTH_SCALING):
        self.size = (WINDOW_W, WINDOW_H)
        self.fullscreen, self.smooth = fullscreen, smooth
        self.screen = None                               # canvas cố định (tạo sau khi mở cửa sổ): mọi nơi khác giữ tham chiếu tới nó
        self.window, self.mode = None, "manual"
        self.scale, self.offset, self.target, self._dest = 1.0, (0, 0), self.size, None
        self.open()

    # ---------------------------------------------------------------- MỞ CỬA SỔ
    def open(self):
        flags = pygame.FULLSCREEN if self.fullscreen else 0
        if not self.smooth and hasattr(pygame, "SCALED"):
            try:
                self.window = pygame.display.set_mode(self.size, pygame.SCALED | flags)
                self.mode = "scaled"
                self._make_canvas()
                return
            except pygame.error:
                pass                                       # không có SCALED trên máy này: dùng smoothscale
        self.mode = "manual"
        self.window = pygame.display.set_mode((0, 0) if self.fullscreen else self.size, flags)
        self._make_canvas()
        self._fit()

    def _make_canvas(self):
        if self.screen is None:                            # cùng định dạng điểm ảnh với cửa sổ (smoothscale cần vậy)
            self.screen = pygame.Surface(self.size)

    def _fit(self):
        """Tính kích thước + vị trí hình sau khi phóng to (giữ tỉ lệ, căn giữa)."""
        ww, wh = self.window.get_size()
        self.scale = min(ww / self.size[0], wh / self.size[1])
        tw, th = int(round(self.size[0] * self.scale)), int(round(self.size[1] * self.scale))
        self.target, self.offset = (tw, th), ((ww - tw) // 2, (wh - th) // 2)
        self._dest = None
        if self.target != self.size:
            try:
                self._dest = self.window.subsurface(pygame.Rect(self.offset[0], self.offset[1], tw, th))
            except (ValueError, pygame.error):
                self._dest = None
        self.window.fill((0, 0, 0))

    # ---------------------------------------------------------------- MỖI KHUNG HÌNH
    def present(self):
        """Đưa canvas lên màn hình."""
        if self.mode == "scaled":
            self.window.blit(self.screen, (0, 0))
        elif self.target == self.size:
            self.window.blit(self.screen, self.offset)
        elif self._dest is not None:
            pygame.transform.smoothscale(self.screen, self.target, self._dest)
        else:
            self.window.blit(pygame.transform.smoothscale(self.screen, self.target), self.offset)
        pygame.display.flip()

    def to_canvas(self, pos):
        """Toạ độ chuột trên cửa sổ -> toạ độ trên canvas 1280x720."""
        if self.mode == "scaled":
            return pos
        return ((pos[0] - self.offset[0]) / self.scale, (pos[1] - self.offset[1]) / self.scale)

    def toggle_fullscreen(self):
        """F11. Trả về True nếu đang toàn màn hình sau khi đổi."""
        self.fullscreen = not self.fullscreen
        self.open()
        return self.fullscreen
