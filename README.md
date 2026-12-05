# AZS - Algorithm Zombie Survival

**AZS (Algorithm Zombie Survival)** là game hành động sinh tồn zombie trong mê cung, được viết bằng Python/Pygame. Người chơi tìm chìa khóa, thu thập vật phẩm và vàng, né/trốn zombie, rồi vượt qua 14 màn chơi.

## Tính năng

- Ba độ khó: Thường, Siêu khó và Ác mộng.
- Mê cung sinh ngẫu nhiên và có kiểm tra khả năng hoàn thành.
- Ba loại zombie: thường, thợ săn và lực sĩ.
- Zombie tìm đường bằng BFS, A* hoặc DFS.
- Hiển thị trực tiếp các ô thuật toán đã duyệt.
- Cửa hàng, vật phẩm, bẫy, đèn xuyên thấu và cứu sinh.
- Tự động lưu kỷ lục, âm lượng, toàn màn hình và phím tùy chỉnh.
- Bản Windows đóng gói trong thư mục `output/`.

## Yêu cầu

- Python 3
- Pygame

Cài Pygame:

```powershell
py -m pip install pygame
```

Không cần cài dependency khác ngoài Pygame để chạy phiên bản mã nguồn hiện tại.

## Chạy game

Di chuyển vào thư mục chứa mã nguồn:

```powershell
cd C:\Users\tua68\Downloads\files\AZS
py zombie_maze.py
```

Hoặc chạy bản đã đóng gói:

```text
C:\Users\tua68\Downloads\files\AZS\output\zombie_maze.exe
```

Nếu dùng bản `.rar`, giải nén toàn bộ thư mục trước khi chạy để giữ đủ tài nguyên đi kèm.

## Điều khiển

| Hành động | Phím mặc định |
|---|---|
| Di chuyển | `W A S D` hoặc các phím mũi tên |
| Chạy nước rút | `Shift` trái/phải |
| Khiên | `1` |
| Thuốc tăng tốc | `2` |
| Đặt bẫy | `3` |
| Áo choàng tàng hình | `4` |
| Khoan tường | `5` |
| Nước thánh | `6` |
| Giày lặng | `7` |
| Đèn xuyên thấu | `Q` |
| Nói chuyện/mua đồ | `E` |
| Bật/tắt làn hương máu | `V` |
| Bật/tắt tiếng | `M` |
| Chơi lại màn | `R` |
| Tạo mê cung mới | `G` |
| Đổi thuật toán zombie | `B` |
| Hiện đường đi AI | `N` |
| Tạm dừng | `Esc` |
| Toàn màn hình | `F11` |
| Xác nhận | `Enter` hoặc `Space` |

Mọi phím gameplay có thể thay đổi trong **Cài đặt phím tắt** ở menu chính hoặc menu tạm dừng.

## Cấu trúc màn chơi

| Màn | Khu vực | Nội dung chính |
|---:|---|---|
| 1-3 | Rừng, hầm mộ, phòng thí nghiệm | Làm quen, tìm chìa khóa, vật phẩm và vàng |
| 4 | Cửa hàng | Mua vật phẩm hỗ trợ |
| 5-7 | Bệnh viện, nghĩa địa, hầm mỏ | Mở khóa thử thách ở độ khó cao hơn |
| 8 | Cửa hàng | Điểm hồi sinh thứ hai |
| 9-11 | Cống ngầm, nhà máy, lâu đài | Zombie thợ săn và lực sĩ xuất hiện |
| 12 | Cửa hàng cuối | Mua vật phẩm hiếm |
| 13-14 | Màn Ác mộng | Bản đồ tối, cần hai chìa khóa ở phần cuối |

Người chơi có ba trái tim. Khi bị bắt, mất một trái tim và thử lại màn hiện tại. Khi hết tim, game hồi sinh đủ ba tim tại cửa hàng gần nhất phía trước; nếu chưa đi qua cửa hàng nào, game quay về màn 1.

## Độ khó

### Thường

- Đèn sáng ở hầu hết màn.
- Chỉ hai màn Ác mộng cuối ở chế độ tối.
- Giá cửa hàng ở mức mặc định.

### Siêu khó

- Tắt đèn từ màn 1.
- Zombie nhanh hơn, đặc biệt ở trạng thái cuồng bạo.
- Giá cửa hàng cao hơn và có nhiều rương hơn.
- Mọi cửa hàng đều bán Pin Plasma.

### Ác mộng

- Mỗi màn dùng bản đồ rộng và chế độ tối.
- Zombie nhanh và có nhiều rương hơn.
- Chỉ có phép chạy nước rút mới tăng tốc vượt trội.
- Mọi cửa hàng đều bán Pin Plasma.

## Vật phẩm

| Vật phẩm | Hiệu ứng |
|---|---|
| Khiên | Xuyên qua zombie trong 5 giây; zombie chạm khiên bị choáng |
| Thuốc tăng tốc | Tăng tốc, hồi thể lực nhanh hơn trong 14 giây |
| Bẫy | Choáng zombie thường trong 1,5 giây |
| Áo choàng | Tàng hình và tăng tốc trong 5 giây |
| Khoan tường | Lao xuyên một ô tường |
| Nước thánh | Biến thành linh mục trong 5 giây |
| Giày lặng | Di chuyển gần zombie mà không gây tiếng động trong 3 giây |
| Linh Giá Trường Sinh | Tự kích hoạt khi bị bắt, đẩy zombie ra xa |
| Pin Plasma | Cho phép đèn xuyên thấu sạc lại sau 7 giây |

Ở màn tối, `Q` để lại chùm sáng hình quạt xuyên tường. Không có Pin Plasma, đèn chỉ dùng một lần mỗi màn.

## Zombie và thuật toán

Khi người chơi di chuyển gần zombie trong vùng nghe khoảng ba ô, zombie chuyển sang trạng thái cuồng bạo. Vùng này lớn hơn đối với Zombie thợ săn.

Nhấn `B` để chuyển thuật toán:

1. **BFS**: tìm đường ngắn nhất và duyệt nhiều ô.
2. **A***: tìm đường ngắn nhất bằng heuristic Manhattan.
3. **DFS**: có thể đi vòng vo và không bảo đảm đường ngắn nhất.

Nhấn `N` để hiện các ô đã duyệt. Đổi thuật toán trong một ván sẽ vô hiệu ghi kỷ lục của ván đó.

## Lưu dữ liệu

File `zombie_maze_save.json` nằm cạnh các file Python trong thư mục `AZS/`. File lưu gồm:

- Top 5 kỷ lục cho từng độ khó.
- Âm lượng hiệu ứng và nhạc nền.
- Trạng thái toàn màn hình.
- Cài đặt phím tùy chỉnh.

Nếu file không tồn tại hoặc bị hỏng, game dùng giá trị mặc định. Nếu không ghi được file lưu, game vẫn tiếp tục chạy.

## Nhạc nền tùy chỉnh

Tạo thư mục `music/` cạnh `zombie_maze.py`:

```text
music/
├─ menu.ogg
├─ calm.ogg
├─ dark.ogg
├─ victory.ogg
└─ bgm.ogg
```

Tên file được ưu tiên như sau:

- `menu`: menu chính.
- `calm`: màn sáng.
- `dark`: màn tối.
- `victory`: màn thắng.
- `bgm`: nhạc dùng chung.

Pygame có thể hỗ trợ `.ogg`, `.mp3` hoặc `.wav` tùy codec và cấu hình máy. Không có file phù hợp, game dùng âm nền tổng hợp sẵn.

## Cấu trúc mã nguồn

| File | Vai trò |
|---|---|
| `zombie_maze.py` | Vòng lặp game và điều phối trạng thái |
| `config.py` | Hằng số, màn chơi, độ khó và cấu hình vật phẩm |
| `levelgen.py` | Sinh mê cung và bố trí cửa hàng |
| `logic.py` | Trạng thái level, va chạm, người chơi và zombie |
| `search.py` | BFS, A* và DFS |
| `renderer.py` | Vẽ mê cung, hiệu ứng và thông báo |
| `display.py` | Quản lý cửa sổ và toàn màn hình |
| `menu.py` | Menu chính và chọn độ khó |
| `pause.py` | Menu tạm dừng |
| `shop.py` | Giao diện cửa hàng |
| `keybinds.py` | Phím mặc định |
| `keysettings.py` | Giao diện cấu hình phím |
| `savedata.py` | Đọc/ghi dữ liệu |
| `sound.py` | Nhạc nền và hiệu ứng âm thanh |
| `sprites.py` / `themes.py` | Vẽ nhân vật, biểu tượng và giao diện |
| `ending.py` | Màn chúc mừng |

## Kiểm thử

Chạy các lệnh sau từ thư mục `AZS/`:

```powershell
# Chạy bằng pytest
py -m pytest

# Chạy runner tự chứa
py run_all.py

# Kiểm tra tên chưa định nghĩa bằng AST
py static_check.py

# Smoke test cho từng độ khó
py smoke_run.py 0
py smoke_run.py 1
py smoke_run.py 2

# Smoke test không đổi thuật toán; ván đủ điều kiện ghi kỷ lục
py smoke_run.py 1 noai
```

Bộ test dùng Pygame thật nếu có. Nếu Pygame không được cài hoặc đặt `ZM_FAKE_PYGAME`, cấu hình test sẽ dùng `fake_pygame.py`.

## Vấn đề thường gặp

### `No module named pygame`

Cài Pygame bằng đúng Python đang dùng:

```powershell
py -m pip install pygame
```

### Chạy sai thư mục

Mở terminal tại thư mục chứa `zombie_maze.py`:

```powershell
cd C:\Users\tua68\Downloads\files\AZS
py zombie_maze.py
```

### Chữ tiếng Việt hiển thị ô vuông

Đặt `VIETNAMESE_ACCENTS = False` trong `config.py` nếu máy không có font hỗ trợ dấu tiếng Việt phù hợp.

### Không lưu được dữ liệu

Kiểm tra quyền ghi của thư mục `AZS/`. Có thể xóa `zombie_maze_save.json` để khôi phục dữ liệu mặc định.
