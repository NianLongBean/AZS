# AZS - Algorithm Zombie Survival

**AZS (Algorithm Zombie Survival)** là một trò chơi sinh tồn zombie theo thời gian thực được viết bằng Python/Pygame. Người chơi tìm chìa khóa, nhặt vật phẩm, thu thập vàng, trốn zombie và vượt qua 14 màn trước khi hết ba trái tim.

Phiên bản này tập trung vào hai chủ đề:

- **Trò chơi hành động mê cung** với ba chế độ khó, ba loại zombie, cửa hàng, vật phẩm, kỷ lục và tự động lưu.
- **Minh họa thuật toán tìm đường**: zombie có thể dùng BFS, A* hoặc DFS; người chơi có thể theo dõi trực tiếp các ô mà thuật toán đã duyệt.

## Nội dung

- [Tính năng](#tính-năng)
- [Cách bắt đầu](#cách-bắt-đầu)
- [Cấu trúc màn chơi](#cấu-trúc-màn-chơi)
- [Điều khiển mặc định](#điều-khiển-mặc-định)
- [Vật phẩm](#vật-phẩm)
- [Zombie và thuật toán](#zombie-và-thuật-toán)
- [Độ khó](#độ-khó)
- [Lưu dữ liệu](#lưu-dữ-liệu)
- [Nhạc nền tùy chỉnh](#nhạc-nền-tùy-chỉnh)
- [Cấu trúc mã nguồn](#cấu-trúc-mã-nguồn)
- [Kiểm thử](#kiểm-thử)
- [Vấn đề thường gặp](#vấn-đề-thường-gặp)

## Tính năng

- 14 màn chơi: rừng, hầm mộ, phòng thí nghiệm, bệnh viện, nghĩa địa, hầm mỏ, cống ngầm, nhà máy, lâu đài và hai màn Ác mộng.
- Ba độ khó: **Thường**, **Siêu khó** và **Ác mộng**.
- Ba loại zombie:
  - Zombie thường.
  - Zombie thợ săn: nghe thấy tiếng bước chân xa hơn.
  - Zombie lực sĩ: chậm hơn nhưng miễn nhiễm choáng.
- Mê cung được sinh ngẫu nhiên, có kiểm tra khả năng hoàn thành.
- Cơ chế thể lực, chạy nước rút, cuồng bạo, mất tim và hồi sinh tại cửa hàng gần nhất.
- Hạt vàng phân bố khắp mê cung; rương chỉ chứa vật phẩm hoặc chìa khóa.
- Cửa hàng bán vật phẩm hiếm, Pin Plasma và Linh Giá Trường Sinh.
- Đèn pin cho màn tối và đèn xuyên thấu cố định, xuyên tường.
- Phím cài đặt tùy chỉnh, hai slot phím cho mỗi hành động, lưu vào file JSON.
- Toàn màn hình bằng `F11`, tỉ lệ canvas 1280×720 và hiển thị 1920×1080 chuẩn 16:9.
- Âm thanh hiệu ứng và nhạc nền tổng hợp; có thể thay bằng file âm thanh tự chọn.
- Bảng kỷ lục top 5 cho từng độ khó.

## Cách bắt đầu

### Chạy từ mã nguồn

Yêu cầu:

- Python 3
- Pygame

Cài đặt Pygame:

```powershell
py -m pip install pygame
```

Di chuyển vào thư mục chứa `zombie_maze.py` rồi chạy:

```powershell
cd duong-dan-den-thu-muc-chua-ma-nguon
py zombie_maze.py
```

Trong thư mục tải xuống của dự án hiện tại, thư mục mã nguồn là thư mục `files` nằm cạnh thư mục `AZS`:

```powershell
cd C:\Users\tua68\Downloads\files\files
py zombie_maze.py
```

Không cần tạo môi trường ảo hoặc cài thêm dependency khác. Dự án không dùng `pygame-ce` riêng biệt và không có file requirements hiện tại.

### Chạy bản Windows đã đóng gói

Mở:

```text
files\output\zombie_maze.exe
```

Nếu bản đóng gói đi kèm file `.rar`, giải nén toàn bộ thư mục trước khi chạy để tránh thiếu tài nguyên hoặc file lưu.

## Cấu trúc màn chơi

| Màn | Khu vực | Nội dung chính |
|---:|---|---|
| 1-3 | Rừng, hầm mộ, phòng thí nghiệm | Làm quen, tìm chìa khóa, vật phẩm và vàng |
| 4 | Cửa hàng | Mua Áo choàng, Khoan tường, Giày lặng hoặc Nước thánh |
| 5-7 | Bệnh viện, nghĩa địa, hầm mỏ | Mở khóa độ khó Trung bình |
| 8 | Cửa hàng | Điểm hồi sinh thứ hai |
| 9-11 | Cống ngầm, nhà máy, lâu đài | Zombie lực sĩ và thợ săn xuất hiện |
| 12 | Cửa hàng cuối | Mua Linh Giá Trường Sinh, vật phẩm hiếm và Pin Plasma |
| 13-14 | Màn Ác mộng | Tối, cần hai chìa khóa, mỗi giây có sóng phát hiện zombie |

Người chơi có ba trái tim. Khi bị bắt, mất một trái tim và thử lại màn hiện tại. Khi hết tim:

- Chưa qua cửa hàng nào: chơi lại từ màn 1.
- Đã qua cửa hàng: hồi sinh đủ ba tim tại cửa hàng gần nhất phía trước.

## Điều khiển mặc định

Mọi phím gameplay có thể thay đổi trong **Cài đặt phím tắt** ở menu chính hoặc menu tạm dừng.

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
| Tạo map khác | `G` |
| Đổi thuật toán zombie | `B` |
| Hiện đường đi AI | `N` |
| Tạm dừng | `Esc` |
| Toàn màn hình | `F11` |
| Xác nhận/sang màn/tiếp tục | `Enter` hoặc `Space` |

Trong cửa hàng, dùng `A/D` hoặc mũi tên trái/phải để chọn, `Enter/Space` để mua, `1-5` để mua nhanh, và `Esc/E` để đóng cửa hàng.

## Vật phẩm

| Vật phẩm | Hiệu ứng |
|---|---|
| Khiên | Xuyên qua zombie trong 5 giây; zombie chạm khiên bị choáng 1 giây |
| Thuốc tăng tốc | 14 giây tăng tốc, thể lực hồi nhanh và chạy lâu hơn |
| Bẫy | Choáng zombie thường trong 1,5 giây; không hiệu quả khi zombie cuồng bạo |
| Áo choàng | Tàng hình, xuyên zombie và chạy nhanh trong 5 giây |
| Khoan tường | Lao xuyên một ô tường |
| Nước thánh | Biến thành linh mục trong 5 giây; zombie hoảng sợ chạy xa |
| Giày lặng | Chạy đi gần zombie trong 3 giây mà không gây tiếng động |
| Linh Giá Trường Sinh | Tự kích hoạt khi bị bắt, nổ và đẩy zombie ra xa |
| Pin Plasma | Pin dùng mãi: đèn xuyên thấu tự sạc sau 7 giây |

Ở màn tối, `Q` để lại một chùm sáng hình quạt 30 độ cố định, xuyên tường tới mép mê cung. Không có Pin Plasma, đèn chỉ dùng một lần mỗi màn. Có Pin Plasma, đèn có thể dùng lại sau khi sạc.

## Zombie và thuật toán

Khi người chơi di chuyển gần zombie trong vùng nghe khoảng 3 ô, zombie chuyển sang trạng thái cuồng bạo: tốc độ tăng và rượt theo người chơi. Vùng này lớn hơn đối với Zombie thợ săn. Đi ra ngoài hoặc dùng Giày lặng có thể tránh kích hoạt trạng thái này.

Nhấn `B` để chuyển vòng lặp thuật toán:

1. **BFS**: đảm bảo đường đi ngắn nhất, duyệt nhiều ô.
2. **A***: đường đi ngắn nhất với heuristic Manhattan, thường duyệt ít ô hơn.
3. **DFS**: có thể đi đường dài và vòng vo, không đảm bảo ngắn nhất.

Nhấn `N` để vẽ các ô đã được thuật toán duyệt. Đổi thuật toán sẽ đánh dấu ván hiện tại là không hợp lệ để ghi kỷ lục.

## Độ khó

### Thường

- Đèn sáng ở hầu hết màn; chỉ hai màn Ác mộng cuối ở chế độ tối.
- Giá cửa hàng bình thường.
- Tốc độ zombie giữ theo cấu hình của từng màn.

### Siêu khó

- Tắt đèn từ màn 1.
- Zombie nhanh gấp 1,5 lần; cuồng bạo nhanh gấp đôi.
- Vàng/hạt có giá trị cao hơn 25%.
- Giá cửa hàng cao hơn 25% và nhiều rương hơn.
- Mọi cửa hàng đều bán Pin Plasma.

### Ác mộng

- Mọi màn dùng map rộng, đèn tối.
- Zombie nhanh hơn người chơi nhưng chạy nước rút có thể chạy gấp đôi.
- Nhiều rương và nhiều hạt vàng hơn.
- Mỗi hạt vàng có giá trị thấp hơn; vàng/hạt nhân với hệ số riêng của độ khó.
- Mọi cửa hàng đều bán Pin Plasma.

## Lưu dữ liệu

Dữ liệu tự động lưu cạnh các file Python trong:

```text
zombie_maze_save.json
```

File lưu chứa:

- Top 5 kỷ lục cho từng độ khó.
- Âm lượng hiệu ứng và nhạc nền.
- Trạng thái toàn màn hình.
- Cài đặt phím tùy chỉnh.

Nếu file không tồn tại hoặc bị hỏng, game sẽ dùng giá trị mặc định. Việc ghi lưu thất bại không làm chương trình dừng đột ngột.

## Nhạc nền tùy chỉnh

Tạo thư mục `music` cạnh `zombie_maze.py`:

```text
music/
├─ menu.ogg
├─ calm.ogg
├─ dark.ogg
├─ victory.ogg
└─ bgm.ogg
```

Các định dạng hỗ trợ phụ thuộc Pygame/mixer và codec của máy. Có thể dùng `.ogg`, `.mp3` hoặc `.wav`. Tên ưu tiên:

- `menu`: menu chính.
- `calm`: màn sáng.
- `dark`: màn tối.
- `victory`: màn thắng.
- `bgm`: nhạc dùng chung.

Nếu không có file nhạc, game sẽ dùng âm nền được tổng hợp trong chương trình.

## Cấu trúc mã nguồn

Các module chính:

| File | Vai trò |
|---|---|
| `zombie_maze.py` | Vòng lặp game, điều phối màn hình, trạng thái ván chơi |
| `config.py` | Hằng số, 14 màn, độ khó, tốc độ, giá trị vật phẩm |
| `levelgen.py` | Sinh mê cung và bố trí cửa hàng |
| `logic.py` | Grid, người chơi, zombie, va chạm, thể lực và vật phẩm |
| `search.py` | BFS, A* và DFS |
| `renderer.py` | Vẽ mê cung, hiệu ứng và thông báo |
| `display.py` | Quản lý canvas, cửa sổ, tỉ lệ và `F11` |
| `menu.py` | Menu chính và chọn độ khó |
| `pause.py` | Menu tạm dừng, âm lượng và thuật toán |
| `shop.py` | Giao diện cửa hàng |
| `keybinds.py` | Khóa phím mặc định và phím tùy chỉnh |
| `keysettings.py` | Giao diện cấu hình phím |
| `savedata.py` | Đọc/ghi kỷ lục, cài đặt và phím |
| `sound.py` | Nhạc nền, hiệu ứng và tổng hợp âm |
| `sprites.py` / `themes.py` | Vẽ nhân vật, biểu tượng và giao diện theo chủ đề |
| `ending.py` | Màn chúc mừng phá đảo |
| `test_game.py` | Bộ test hành vi |
| `run_all.py` | Chạy test không cần pytest |
| `static_check.py` | Kiểm tra tên chưa được định nghĩa bằng AST |
| `fake_pygame.py` | Pygame giả cho test tự động không cần cửa sổ |
| `smoke_run.py` | Chạy mô phỏng vòng lặp game qua nhiều frame |

## Kiểm thử

Bộ test hỗ trợ Pygame thật hoặc Pygame giả. Từ thư mục chứa mã nguồn:

```powershell
# Chạy bằng pytest nếu đã cài pytest
py -m pytest

# Chạy runner tự chứa, không cần pytest
py run_all.py

# Kiểm tra tên chưa định nghĩa
py static_check.py

# Chạy smoke test cho các độ khó
py smoke_run.py 0
py smoke_run.py 1
py smoke_run.py 2

# Smoke test không đổi thuật toán; ván sẽ đủ điều kiện ghi kỷ lục
py smoke_run.py 1 noai
```

Trong dự án hiện tại, các file test nằm trong thư mục `files`:

```powershell
cd C:\Users\tua68\Downloads\files\files
py run_all.py
py static_check.py
```

## Vấn đề thường gặp

### `No module named pygame`

Cài Pygame bằng đúng Python đang dùng để chạy game:

```powershell
py -m pip install pygame
```

### Chữ tiếng Việt hiển thị ô vuông

Đảm bảo Pygame hiện tại hỗ trợ font tiếng Việt và font hệ thống đang có kí tự Unicode cần thiết. Có thể đặt `VIETNAMESE_ACCENTS = False` trong `config.py` để chạy chế độ bỏ dấu.

### Không lưu được kỷ lục hoặc phím

Kiểm tra quyền ghi của thư mục chứa `zombie_maze_save.json`. Có thể xóa file JSON để khôi phục dữ liệu mặc định.

### F11 không chuyển toàn màn hình

`F11` được xử lý ở mọi trạng thái game. Nếu cửa sổ không đổi chế độ do driver hoặc Pygame cũ, dùng Pygame 2.6 trở lên hoặc tắt `SCALED` không tương thích bằng cấu hình `SMOOTH_SCALING` trong `config.py`.

