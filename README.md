# IdeaPad Gaming 3 15IAH7 — 4×80mm Cooling Canopy & SSD Enclosure

Mô phỏng 3D CAD tương tác + file tham số OpenSCAD (`.scad`) + bộ file **`.STL` kín khối (watertight) sẵn sàng mang đi in 3D** cho laptop **Lenovo IdeaPad Gaming 3 15IAH7 (82S9)** chạy headless 24/7 ở tư thế **lật ngửa mặt đáy (D-face)** kèm box SSD rời **ACASIS EC1401**.

---

## Thành phần trong repo

| Tệp / Thư mục | Mô tả |
| --- | --- |
| [`3mf/`](./3mf/) | **4 file `.3MF` (`unit="millimeter"`) chuẩn cho Bambu Studio**: gồm 1 bản gộp [`ideapad_4fan_all_parts_bambu.3mf`](./3mf/ideapad_4fan_all_parts_bambu.3mf) (3 object tách sẵn, bấm **`A`** để tự chia bàn) và 3 file lẻ từng mảnh. |
| [`stl/`](./stl/) | **4 file `.STL` nhị phân đã kiểm tra `watertight` & va chạm** cho cấu hình tùy biến trong [`user_config.json`](./user_config.json), sẵn sàng nạp vào slicer (Cura / Bambu Studio / PrusaSlicer / OrcaSlicer). |
| [`user_config.json`](./user_config.json) | Cấu hình JSON mới nhất của bạn (`3× quạt 80×80 mm` gồm quạt giữa `cx = -1, cz = +4` đè khớp `X = 0`, hộp `330 × 199 mm`, cao `55 → 20 mm`, khe xả áp trước `57×20 mm` tại `+127 mm` & khe sau `54×14 mm` tại `+6 mm`, `ssdClearanceMm = 26.7 mm`). |
| [`ideapad_4fan_custom.scad`](./ideapad_4fan_custom.scad) | Mã nguồn OpenSCAD đồng bộ 1:1 với [`user_config.json`](./user_config.json) (tích hợp **2 khớp mộng đuôi én `Y = -59, +71` + khóa thành sau & khóa thành trước**). |
| [`scripts/generate_stl.py`](./scripts/generate_stl.py) | Script Python (`manifold3d` + `trimesh`) sinh cả bộ `.STL` và `.3MF` từ `user_config.json` kèm kiểm tra `watertight`, `unit="millimeter"`, bàn `220×220 mm`, không giao cắt SSD/quạt/lỗ khoét. |
| [`index.html`](./index.html) | Trình mô phỏng 3D tương tác trên web (hỗ trợ thêm/bớt `0–12` quạt cỡ `40/60/80 mm`, xếp **3 quạt hàng ngang** kể cả đè qua khớp nối giữa + quạt 4cm xả, kéo chỉnh 4 cạnh dài/rộng & chiều cao 4 thành hộp 2 trục, khoét khe thoát gió/dây trên 4 thành — GitHub Pages: `https://himnartthanh.github.io/ideapad-4fan-cooling-canopy/`). |
| [`default_config.json`](./default_config.json) | Cấu hình JSON mặc định ban đầu của trình mô phỏng (gồm kích thước/chiều cao 4 cạnh `box`, kích thước từng quạt `size`, & vị trí ghép `seamX`). |

---

## Bộ file `.3MF` cho Bambu Studio ([`3mf/`](./3mf/)) & `.STL` ([`stl/`](./stl/))

* **Cách dùng nhanh với Bambu Studio:**
  1. Tải [`3mf/ideapad_4fan_all_parts_bambu.3mf`](./3mf/ideapad_4fan_all_parts_bambu.3mf) (hoặc từng file `.3mf` lẻ trong [`3mf/`](./3mf/)) và kéo vào **Bambu Studio**. Nếu được hỏi *"Load as a single object with multiple parts?"*, chọn **No** để giữ rời từng mảnh.
  2. Bấm phím **`A`** (*Auto Arrange*) để chia tự động sang 2 khay in (`Plate 1`: nửa Trái + 4 chân kê vừa bàn `256×256` của Bambu A1/P1/X1; `Plate 2`: nửa Phải).
  3. Chọn đúng model máy in + sợi **Generic PETG** (`3–4 walls`, `20% Gyroid`) rồi vào **`File -> Save Project`** để lưu thành file `.3mf` có kèm profile máy in của bạn.

Tất cả các file đều đã kiểm tra `trimesh` (`watertight = true`, `unit="millimeter"`, đáy đặt phẳng ở `Z = 0`):

| File | Công dụng | Kích thước (X × Y × Z) | Số khối | Thể tích (100% đặc) |
| --- | --- | --- | --- | --- |
| [`3mf/ideapad_4fan_all_parts_bambu.3mf`](./3mf/ideapad_4fan_all_parts_bambu.3mf) | Gộp 3 object tách rời (`canopy_left_print`, `canopy_right_print`, `keyboard_standoffs_x4`) chuẩn `mm` cho Bambu Studio | `3` object tách rời | `3` nhóm | `361.43 cm³` tổng |
| [`stl/01_canopy_left_print.stl`](./stl/01_canopy_left_print.stl) / [`.3mf`](./3mf/01_canopy_left_print.3mf) | Nửa Trái (kèm 2 mộng đuôi én + khóa thành sau & khóa thành trước + 2 tai ngàm vát 45°, đã úp mái xuống `Z = 0`) | `183.0 × 206.22 × 58.17 mm` | `1` khối liền | `175.46 cm³` (`222.8 g` PETG đặc) |
| [`stl/02_canopy_right_print.stl`](./stl/02_canopy_right_print.stl) / [`.3mf`](./3mf/02_canopy_right_print.3mf) | Nửa Phải (kèm 2 hốc mộng `0.25 mm` + rãnh khóa sau & khóa trước + 2 tai ngàm vát 45°, đã úp mái xuống `Z = 0`) | `172.75 × 206.22 × 58.17 mm` | `1` khối liền | `167.61 cm³` (`212.9 g` PETG đặc) |
| [`stl/03_keyboard_standoffs_x4.stl`](./stl/03_keyboard_standoffs_x4.stl) / [`.3mf`](./3mf/03_keyboard_standoffs_x4.3mf) | 4 chân kê góc bo tròn dưới mặt phím (`+8 mm`) | `60.0 × 60.0 × 8.0 mm` | `4` chân rời | `18.36 cm³` (`23.3 g` PETG đặc) |
| [`stl/00_assembled_preview.stl`](./stl/00_assembled_preview.stl) | Bản ghép thử 2 mảnh Trái + Phải (chỉ để xem trước, **không in trực tiếp**) | `346.0 × 199.0 × 59.06 mm` | `2` nửa ghép | `343.07 cm³` (`435.7 g` PETG đặc) |

---

## Hướng dẫn cắt in 3D (Slicer PETG cho bàn `220×220 mm`)

1. Nạp lần lượt [`stl/01_canopy_left_print.stl`](./stl/01_canopy_left_print.stl), [`stl/02_canopy_right_print.stl`](./stl/02_canopy_right_print.stl) và [`stl/03_keyboard_standoffs_x4.stl`](./stl/03_keyboard_standoffs_x4.stl) vào slicer — cả 2 nửa thân hộp **đã được úp phẳng mặt mái xuống `Z = 0`** và nằm gọn trong bàn `220×220 mm` (`183.0 × 206.22 mm` và `172.75 × 206.22 mm`).
2. **Thông số in khuyến nghị:** Nhựa **PETG** (chịu nhiệt tốt hơn PLA khi chạy 24/7), `3–4` vòng thành (walls/perimeters), `20%` Gyroid infill.
3. **Support:** Tai ngàm giữ 2 bên đã có vát **45°**, khe xả áp trước (`57×20 mm`, sát mép mái nên khi úp mái `Z = 0` thành cầu nối sát bàn) và rãnh sau (`54×14 mm`, mở ở mép trên khi úp) in rất sạch; có thể bật support nhẹ *"Touching buildplate"* cho cầu nối của hai khe nếu muốn mép phẳng tuyệt đối.
4. **Lắp ráp:** Trượt 2 mảnh vào nhau theo phương thẳng đứng `Z` (chỉ có 1 trục lắp duy nhất — khóa đồng thời qua **2 mộng mái + khóa thành sau + khóa thành trước**), dán ron mút **EVA `4 mm`** chạy quanh viền đáy tiếp xúc vỏ máy, gắn **3 quạt `80×80 mm`** bằng ốc M4 (`71.5 × 71.5 mm`). *(Vỏ hộp điều tốc PWM ngoài chưa kèm trong STL vì cần đo đúng kích thước mạch PWM thực tế của bạn).*

---

## Kiểm tra đo nhiệt thực tế (HWiNFO)

* Thang điểm trên [`index.html`](./index.html) chỉ là heuristic hình học & bố cục gió (không phải CFD). Khi test thực tế trên máy, hãy đo đối chứng **A/B** với [HWiNFO](https://www.hwinfo.com/about-software/) cùng nhiệt độ phòng, cùng chế độ hiệu năng và mức tải ổn định (lấy trung bình 5 phút cuối của CPU, GPU, SSD và công suất W).
