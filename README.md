# Algorithm Zombie Survival

Game hành động sinh tồn zombie trong mê cung, được viết bằng Python và Pygame.

Người chơi khám phá 14 màn, tìm chìa khóa, nhặt vàng và vật phẩm, né zombie, mở cửa và sống sót đến màn cuối.

## Nội dung

- [Tính năng](#tính-năng)
- [Cài đặt](#cài-đặt)
- [Chạy game](#chạy-game)
- [Điều khiển](#điều-khiển)
- [Cấu trúc màn chơi](#cấu-trúc-màn-chơi)
- [Độ khó](#độ-khó)
- [Zombie và thuật toán](#zombie-và-thuật-toán)
- [Vật phẩm](#vật-phẩm)
- [Lưu dữ liệu](#lưu-dữ-liệu)
- [Nhạc nền tùy chỉnh](#nhạc-nền-tùy-chỉnh)
- [Kiểm thử](#kiểm-thử)
- [Cấu trúc mã nguồn](#cấu-trúc-mã-nguồn)
- [Khắc phục sự cố](#khắc-phục-sự-cố)

## Tính năng

- 14 màn mê cung ngẫu nhiên.
- Ba độ khó: Thường, Siêu khó và Ác mộng.
- Ba loại zombie: thường, thợ săn và lực sĩ.
- Tìm đường bằng BFS, A* hoặc DFS.
- Hiển thị trực quan các ô đã được thuật toán duyệt.
- Cửa hàng, vật phẩm, kỷ lục, thể lực và chạy nước rút.
- Chế độ tối, đèn pin và đèn xuyên thấu.
- Cài đặt phím tùy chỉnh cho hai slot mỗi hành động.
- Tự động lưu kỷ lục, âm lượng, phím và chế độ toàn màn hình.
- Bản Windows đóng gói trong thư mục `output/`.

## Cài đặt

Yêu cầu:

- Python 3
- Pygame

Cài Pygame bằng terminal:

```powershell
py -m pip install pygame
```

Không yêu cầu môi trường ảo hay thư viện bổ sung để chạy dự án hiện tại.

## Chạy game

Mở terminal trong thư mục dự án:

```powershell
cd C:\Users\tua68\Downloads\files\AZS
py zombie_maze.py
```

Bản Windows đã đóng gói nằm tại:

```text
C:\Users\tua68\Downloads\files\AZS\output\zombie_maze.exe
```

Nếu phát hành đi kèm file `.rar`, giải nén toàn bộ thư mục trước khi chạy để giữ các tài nguyên và file cần thiết.

## Điều khiển

| Hành động | Phím mặc định |
|---|---|
| Di chuyển | `W A S D` hoặc mũi tên |
| Chạy nước rút | `Shift` trái hoặc phải |
| Khiên | `1` |
| Thuốc tăng tốc | `2` |
| Đặt bẫy | `3` |
| Áo choàng tàng hình | `4` |
| Khoan tường | `5` |
| Nước thánh | `6` |
| Giày lặng | `7` |
| Đèn xuyên thấu | `Q` |
| Nói chuyện / mua đồ | `E` |
| Bật hoặc tắt làn hương máu | `V` |
| Bật hoặc tắt tiếng | `M` |
| Chơi lại màn | `R` |
| Tạo mê cung mới | `G` |
| Đổi thuật toán zombie | `B` |
| Hiện đường đi AI | `N` |
| Tạm dừng | `Esc` |
| Toàn màn hình | `F11` |
| Xác nhận / tiếp tục | `Enter` hoặc `Space` |

Tất cả phím gameplay có thể thay đổi trong phần **Cài đặt phím tắt** ở menu chính hoặc menu tạm dừng.

Trong cửa hàng, dùng `A/D` hoặc mũi tên trái/phải để chọn, `Enter/Space` để mua và `Esc/E` để đóng cửa hàng.

## Cấu trúc màn chơi

| Màn | Khu vực | Nội dung |
|---:|---|---|
| 1-3 | Rừng, hầm mộ, phòng thí nghiệm | Tìm chìa khóa, vật phẩm và vàng |
| 4 | Cửa hàng | Mua vật phẩm hỗ trợ |
| 5-7 | Bệnh viện, nghĩa địa, hầm mỏ | Tăng độ thử thách |
| 8 | Cửa hàng | Điểm hồi sinh thứ hai |
| 9-11 | Cống ngầm, nhà máy, lâu đài | Xuất hiện nhiều zombie mạnh hơn |
| 12 | Cửa hàng cuối | Mua vật phẩm hiếm và Pin Plasma |
| 13-14 | Màn Ác mộng | Màn tối, cần hai chìa khóa |

Người chơi có ba trái tim. Khi bị bắt, mất một trái tim và thử lại màn hiện tại.

- Trước cửa hàng đầu tiên, hết tim sẽ chơi lại từ màn 1.
- Sau khi đi qua cửa hàng, hết tim sẽ hồi sinh tại cửa hàng gần nhất phía trước.

Tổng thời gian phá đảo được cộng dồn giữa các màn.

## Độ khó

### Thường

- Đèn sáng ở hầu hết màn.
- Chỉ hai màn cuối mang chế độ tối.
- Giá cửa hàng ở mức mặc định.

### Siêu khó

- Tắt đèn từ màn 1.
- Zombie nhanh hơn và có tốc độ cuồng bạo cao hơn.
- Cửa hàng đắt hơn và nhiều rương hơn.
- Mọi cửa hàng đều bán Pin Plasma.

### Ác mộng

- Mọi màn sử dụng mê cung rộng và chế độ tối.
- Số lượng rương và hạt vàng tăng.
- Zombie nhanh hơn ở trạng thái bình thường.
- Chỉ chạy nước rút mới tạo được lợi thế tốc độ rõ rệt.
- Mọi cửa hàng đều bán Pin Plasma.

## Zombie và thuật toán

Zombie chuyển sang trạng thái cuồng bạo khi người chơi di chuyển trong vùng nghe của chúng.

- Zombie thường: nghe trong khoảng ba ô.
- Zombie thợ săn: nghe xa hơn và chuyển cuồng bạo dễ hơn.
- Zombie lực sĩ: chậm hơn nhưng miễn nhiễm choáng.

Nhấn `B` để đổi thuật toán tìm đường:

1. **BFS** — đảm bảo đường đi ngắn nhất nhưng duyệt nhiều ô.
2. **A*** — sử dụng heuristic Manhattan để duyệt ít ô hơn trong nhiều tình huống.
3. **DFS** — có thể đi vòng vo và không đảm bảo đường ngắn nhất.

Nhấn `N` để hiện các ô đã được thuật toán duyệt. Chuyển thuật toán zombie trong một ván sẽ vô hiệu ghi kỷ lục cho ván đó.

## Vật phẩm

| Vật phẩm | Hiệu ứng |
|---|---|
| Khiên | Xuyên qua zombie trong 5 giây; zombie chạm khiên bị choáng |
| Thuốc tăng tốc | Tăng tốc và hồi thể lực nhanh hơn trong 14 giây |
| Bẫy | Choáng zombie thường trong 1,5 giây |
| Áo choàng | Tàng hình, chạy nhanh và xuyên zombie trong 5 giây |
| Khoan tường | Lao xuyên một ô tường |
| Nước thánh | Biến thành linh mục trong 5 giây |
| Giày lặng | Di chuyển gần zombie mà không gây tiếng động trong 3 giây |
| Linh Giá Trường Sinh | Tự kích hoạt khi bị bắt và đẩy zombie ra xa |
| Pin Plasma | Cho phép đèn xuyên thấu sạc lại sau 7 giây |

Ở màn tối, `Q` tạo một chùm sáng hình quạt 30 độ, cố định và xuyên tường. Không có Pin Plasma, đèn chỉ sử dụng được một lần mỗi màn.

## Lưu dữ liệu

File lưu nằm cạnh các file Python:

```text
C:\Users\tua68\Downloads\files\AZS\zombie_maze_save.json
```

File lưu chứa:

- Top 5 kỷ lục cho từng độ khó.
- Âm lượng hiệu ứng và nhạc nền.
- Trạng thái toàn màn hình.
- Cài đặt phím tùy chỉnh.

Nếu file không tồn tại hoặc bị hỏng, game sẽ dùng giá trị mặc định. Lỗi ghi dữ liệu không làm game dừng đột ngột.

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

| Tên | Khi sử dụng |
|---|---|
| `menu` | Menu chính |
| `calm` | Màn sáng |
| `dark` | Màn tối |
| `victory` | Màn chiến thắng |
| `bgm` | Nhạc dùng chung |

Pygame có thể hỗ trợ `.ogg`, `.mp3` hoặc `.wav` tùy codec và máy. Nếu không tìm thấy file nhạc, game dùng âm nền tổng hợp sẵn.

## Kiểm thử

Chạy các lệnh sau trong thư mục `AZS/`:

```powershell
# Bộ test pytest
py -m pytest

# Bộ test không cần pytest
py run_all.py

# Kiểm tra tên chưa định nghĩa bằng AST
py static_check.py

# Smoke test từng độ khó
py smoke_run.py 0
py smoke_run.py 1
py smoke_run.py 2

# Smoke test không đổi thuật toán
py smoke_run.py 1 noai
```

Bộ test dùng Pygame thật nếu Pygame đã được cài. Đặt biến môi trường `ZM_FAKE_PYGAME` hoặc dùng môi trường không có Pygame sẽ kích hoạt bộ Pygame giả.

## Cấu trúc mã nguồn

| File | Vai trò |
|---|---|
| `zombie_maze.py` | Vòng lặp chính và điều phối trạng thái |
| `config.py` | Hằng số, màn chơi và độ khó |
| `levelgen.py` | Sinh mê cung và bố trí cửa hàng |
| `logic.py` | Người chơi, zombie, va chạm và vật phẩm |
| `search.py` | BFS, A* và DFS |
| `renderer.py` | Vẽ mê cung, hiệu ứng và thông báo |
| `display.py` | Quản lý cửa sổ và toàn màn hình |
| `menu.py` | Menu chính |
| `pause.py` | Menu tạm dừng |
| `shop.py` | Giao diện cửa hàng |
| `keybinds.py` | Phím mặc định |
| `keysettings.py` | Giao diện cấu hình phím |
| `savedata.py` | Đọc và ghi dữ liệu |
| `sound.py` | Nhạc nền và hiệu ứng âm thanh |
| `sprites.py` | Vẽ nhân vật và zombie |
| `themes.py` | Chủ đề giao diện |
| `ending.py` | Màn chúc mừng |

## Khắc phục sự cố

### Thiếu Pygame

```powershell
py -m pip install pygame
```

### Chạy sai thư mục

```powershell
cd C:\Users\tua68\Downloads\files\AZS
py zombie_maze.py
```

### Chữ tiếng Việt hiển thị ô vuông

Đặt `VIETNAMESE_ACCENTS = False` trong `config.py` nếu máy không có font phù hợp.

### Không lưu được dữ liệu

Kiểm tra quyền ghi trong thư mục `AZS/`. Có thể xóa `zombie_maze_save.json` để khôi phục dữ liệu mặc định.
