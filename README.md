# IdeaPad Gaming 3 15IAH7 — 4×80mm Cooling Canopy & SSD Enclosure

Mô phỏng 3D CAD tương tác + file tham số OpenSCAD (`.scad`) thiết kế hộp gió kín vát nghiêng / khung cầu 4 quạt `80×80 mm` (`12V`) cho laptop **Lenovo IdeaPad Gaming 3 15IAH7 (82S9)** chạy headless 24/7 ở tư thế **lật ngửa mặt đáy (D-face)** kèm box SSD rời **ACASIS EC1401**.

---

## Thành phần trong repo

| Tệp | Mô tả |
| --- | --- |
| [`index.html`](./index.html) | Giao diện mô phỏng CAD 3D Canvas thuần (không cần backend/build step, mở trực tiếp hoặc bật GitHub Pages). Cho phép kéo 4 quạt, xoay/di chuyển box SSD, bật vách ngăn 2 khoang, lật chiều hút/thổi, tự đục lỗ luồn dây & khe xả áp trên 4 thành hộp, xuất JSON và xuất mã `.scad`. |
| [`ideapad_4fan_custom.scad`](./ideapad_4fan_custom.scad) | File tham số OpenSCAD đồng bộ 1:1 với cấu hình mặc định (hỗ trợ biến `part = "all" \| "left" \| "right" \| "divider" \| "standoffs"` để tách đôi vừa bàn in `220×220 mm`). |
| [`default_config.json`](./default_config.json) | Cấu hình JSON mặc định đồng bộ 1:1 với viewer (có thể dán vào mục **Áp dụng JSON** để khôi phục hoặc chỉnh sửa tiếp). |

---

## Thông số phần cứng tham chiếu

* **Laptop:** Lenovo IdeaPad Gaming 3 15IAH7 (`82S9`), kích thước thân `359.6 × 266.4 × 21.8 mm`, lật ngửa 24/7 trên 4 chân kê `8 mm` (thoáng khe hút/xả hai bên và phía sau gáy).
* **Box SSD:** ACASIS EC1401 (`97 × 60 × 17 mm`), đặt chính giữa vùng khe hút đáy mặc định (`X = 0, Z = -56 mm`), cáp USB-C luồn qua rãnh hở đáy `16 × 14 mm` ở thành sau (`X = -17 mm`).
* **4 Quạt ngoài:** `80×80 mm` (`12V`, lỗ khoét gió `Ø76 mm`, tâm ốc M4 `71.5 × 71.5 mm`, hỗ trợ chọn độ dày `15 mm` hoặc `25 mm`).
* **Vỏ hộp kín (`sealed`):** Phủ bì `332 × 206 mm`, chia đôi thành 2 mảnh `166 × 206 mm` vừa bàn in `220×220 mm`, vát nghiêng mặc định `-10°` (cao phía sau), viền ron EVA `4 mm` + 4 tai ngàm giữ và rãnh cáp/khe xả áp tùy biến trên 4 thành. Khuyến nghị in **PETG**.

---

## Hướng dẫn in 3D từ OpenSCAD

1. Cài đặt [OpenSCAD](https://openscad.org/).
2. Mở [`ideapad_4fan_custom.scad`](./ideapad_4fan_custom.scad) (hoặc tải file `.scad` mới sau khi chỉnh trên [`index.html`](./index.html)).
3. Đổi biến `part` ở đầu file lần lượt sang `"left"`, `"right"` (và `"divider"`, `"standoffs"` nếu dùng) → bấm **Render (`F6`)** → **Export as STL (`F7`)**.

---

## Lưu ý về điểm đánh giá & cách đo nhiệt thực tế (HWiNFO)

* **Bảng chấm điểm trong `index.html` là heuristic hình học & bố cục gió** (kiểm tra tâm quạt so với khe hút zin, phát hiện bẫy đoản mạch gió, va chạm vách ngăn, diện tích mở thực tế đã trừ phần chồng lấn giữa các khe khoét, và khoảng hở nhỏ nhất tại mép gần mái nhất của box SSD). Đây **không phải mô phỏng CFD** và không dự đoán con số giảm `°C` tuyệt đối.
* Để biết mức giảm nhiệt độ thực tế trên đúng máy của bạn, hãy chạy kiểm tra đối chứng **A/B** với [HWiNFO](https://www.hwinfo.com/about-software/):
  1. **Lượt A:** Đặt máy ở trạng thái nền (không gắn hộp quạt), cắm sạc, cố định chế độ hiệu năng và nhiệt độ phòng.
  2. **Lượt B:** Gắn bộ 4 quạt chạy ở mức tốc độ cố định, giữ nguyên điều kiện phòng, nguồn điện và chế độ hiệu năng.
  3. Chạy cùng một bài benchmark/tải ổn định trên cả hai lượt, ghi riêng trung bình **5 phút cuối** của nhiệt độ CPU, GPU, SSD và công suất tiêu thụ (W) từng chip, lặp lại 2–3 lần để kiểm chứng độ ổn định.
