# IdeaPad Gaming 3 15IAH7 — 4×80mm Cooling Canopy & SSD Enclosure

Mô phỏng 3D CAD tương tác + file tham số OpenSCAD (`.scad`) + bộ file **`.STL` kín khối (watertight) sẵn sàng mang đi in 3D** cho laptop **Lenovo IdeaPad Gaming 3 15IAH7 (82S9)** chạy headless 24/7 ở tư thế **lật ngửa mặt đáy (D-face)** kèm box SSD rời **ACASIS EC1401**.

---

## Thành phần trong repo

| Tệp / Thư mục | Mô tả |
| --- | --- |
| [`stl/`](./stl/) | **4 file `.STL` nhị phân đã kiểm tra `watertight` & va chạm** cho cấu hình tùy biến trong [`user_config.json`](./user_config.json), sẵn sàng nạp vào slicer (Cura / Bambu Studio / PrusaSlicer / OrcaSlicer). |
| [`user_config.json`](./user_config.json) | Cấu hình JSON cuối cùng của bạn (`height = 82 mm`, `tilt = -10°`, quạt `±72, -53` & `±111, +46`, rãnh cáp sau `71×14 mm`, khe xả áp trước `24×14 mm`). |
| [`ideapad_4fan_custom.scad`](./ideapad_4fan_custom.scad) | Mã nguồn OpenSCAD đồng bộ 1:1 với [`user_config.json`](./user_config.json) (tích hợp **3 khớp mộng đuôi én + khóa thành sau + tai ngàm vát 45°**). |
| [`scripts/generate_stl.py`](./scripts/generate_stl.py) | Script Python (`manifold3d` + `trimesh`) sinh các file `.STL` từ `user_config.json` kèm kiểm tra `watertight`, `split == 1`, bàn `220×220 mm`, không giao cắt SSD/quạt/lỗ khoét. |
| [`index.html`](./index.html) | Trình mô phỏng 3D tương tác trên web (GitHub Pages: `https://himnartthanh.github.io/ideapad-4fan-cooling-canopy/`). |
| [`default_config.json`](./default_config.json) | Cấu hình JSON mặc định ban đầu của trình mô phỏng. |

---

## Bộ file `.STL` sẵn sàng in ([`stl/`](./stl/))

Tất cả các file đã được kiểm tra bằng `trimesh` (`watertight = true`, đáy đặt phẳng ở `Z = 0`):

| File | Công dụng | Kích thước (X × Y × Z) | Số khối | Thể tích (100% đặc) |
| --- | --- | --- | --- | --- |
| [`stl/01_canopy_left_print.stl`](./stl/01_canopy_left_print.stl) | Nửa Trái (kèm 3 mộng đuôi én + khóa sau + 2 tai ngàm vát 45°, đã úp mái xuống `Z = 0`) | `184.0 × 215.25 × 70.22 mm` | `1` khối liền | `192.31 cm³` (`244.2 g` PETG đặc) |
| [`stl/02_canopy_right_print.stl`](./stl/02_canopy_right_print.stl) | Nửa Phải (kèm 3 hốc mộng `0.25 mm` + rãnh khóa sau + 2 tai ngàm vát 45°, đã úp mái xuống `Z = 0`) | `173.75 × 215.25 × 70.22 mm` | `1` khối liền | `186.34 cm³` (`236.7 g` PETG đặc) |
| [`stl/03_keyboard_standoffs_x4.stl`](./stl/03_keyboard_standoffs_x4.stl) | 4 chân kê góc bo tròn dưới mặt phím (`+8 mm`) | `60.0 × 60.0 × 8.0 mm` | `4` chân rời | `18.36 cm³` (`23.3 g` PETG đặc) |
| [`stl/00_assembled_preview.stl`](./stl/00_assembled_preview.stl) | Bản ghép thử 2 mảnh Trái + Phải (chỉ để xem trước, **không in trực tiếp**) | `348.0 × 206.0 × 71.31 mm` | `2` nửa ghép | `378.65 cm³` |

---

## Hướng dẫn cắt in 3D (Slicer PETG cho bàn `220×220 mm`)

1. Nạp lần lượt [`stl/01_canopy_left_print.stl`](./stl/01_canopy_left_print.stl), [`stl/02_canopy_right_print.stl`](./stl/02_canopy_right_print.stl) và [`stl/03_keyboard_standoffs_x4.stl`](./stl/03_keyboard_standoffs_x4.stl) vào slicer — cả 2 nửa thân hộp **đã được úp phẳng mặt mái xuống `Z = 0`** và nằm gọn trong bàn `220×220 mm` (`184 × 215.25 mm` và `173.75 × 215.25 mm`).
2. **Thông số in khuyến nghị:** Nhựa **PETG** (chịu nhiệt tốt hơn PLA khi chạy 24/7), `3–4` vòng thành (walls/perimeters), `20%` Gyroid infill.
3. **Support:** Tai ngàm giữ 2 bên đã có vát **45°** và rãnh cáp sau `71×14 mm` mở lên phía trên nên **không cần support**. Riêng mép trên của khe xả áp trước (`24×14 mm`, chia đôi mỗi mảnh một đoạn `12 mm`) có gờ ngang ngắn — có thể bật support nhẹ *"Touching buildplate"* cho gờ này nếu muốn mép phẳng tuyệt đối.
4. **Lắp ráp:** Trượt 2 mảnh vào nhau theo phương thẳng đứng `Z` (chỉ có 1 trục lắp duy nhất), dán ron mút **EVA `4 mm`** chạy quanh viền đáy tiếp xúc vỏ máy, gắn 4 quạt `80×80 mm` bằng ốc M4 (`71.5 × 71.5 mm`). *(Vỏ hộp điều tốc PWM ngoài chưa kèm trong STL vì cần đo đúng kích thước mạch PWM thực tế của bạn).*

---

## Kiểm tra đo nhiệt thực tế (HWiNFO)

* Thang điểm trên [`index.html`](./index.html) chỉ là heuristic hình học & bố cục gió (không phải CFD). Khi test thực tế trên máy, hãy đo đối chứng **A/B** với [HWiNFO](https://www.hwinfo.com/about-software/) cùng nhiệt độ phòng, cùng chế độ hiệu năng và mức tải ổn định (lấy trung bình 5 phút cuối của CPU, GPU, SSD và công suất W).
