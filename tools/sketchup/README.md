# Mô hình SketchUp chi tiết của map Chợ Đà Lạt

Dựng qua connector Trimble SketchUp (mã Python chạy trong sandbox của connector, không tải tệp lên được nên dữ liệu đi dưới dạng chuỗi).

- `prep1.py`: đọc `market.glb`, lấy màu tường, màu mái, mái dốc cho từng khối nhà; bảng màu nền từ ảnh mặt bằng.
- `prep2.py`: đóng gói thành `blob.txt` (base62, khoảng 28 KB): địa hình lưới 5 m, lớp nền 2 m, 448 khối nhà, tim tuyến xe, cây, ki-ốt/gian hàng, bản sàn cầu đi bộ.
- `gen_su.py`: mã chạy trong sandbox. `stage1` vẽ ảnh mặt đất 660×860 (0,5 m/điểm ảnh: nhựa, vỉa lát, cỏ, bó vỉa, vạch tim đường) và phủ lên địa hình; `stage2` dựng nhà (chân móng, tầng trệt cửa hàng, các tầng có cửa sổ, viền mái, mái bằng hoặc mái dốc); `stage3` dựng cây, ki-ốt, gian hàng, cầu, sân khấu; `su_build` đổ vào SketchUp.
- `test_local.py`: chạy đúng mã đó với API giả để kiểm tra (mặt phẳng, số mặt), ghi `scene.pkl`; `rblend.py`: render `scene.pkl` bằng Blender để xem trước.

Đường dẫn trong các tệp là đường dẫn máy làm việc; sửa lại khi chạy nơi khác. Mô hình là bản dựng lại theo dữ liệu game (khối nhà theo mặt bằng và chiều cao thật, mặt đứng vẽ theo mẫu), không phải lưới 3D gốc của game.
