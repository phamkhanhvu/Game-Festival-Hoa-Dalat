# Sân khấu Festival ở Quảng trường Lâm Viên (20.12.2026)

Anh Vũ gửi ảnh sân khấu lễ hội ngoài trời ở quảng trường và yêu cầu "Sân khấu Festival". Sân khấu chính của bản đồ Quảng trường được dựng lại theo kiểu đó; bản đồ Chợ vẫn dùng sân khấu cũ.

## Số liệu (world.js)

`python3 tools/map-quang-truong/sankhau.py world.js world.js` rồi `python3 tools/build_v.py`. Chạy lại nhiều lần cho cùng kết quả.

- `stage`: tâm (117, -60), sàn 26 x 9 m, `fest: 1`. Sân khấu giữ nguyên chỗ và hướng cũ: lưng quay về cầu thang lớn, mặt quay ra lối vào.
- `audience`: 14 khán giả, hai hàng trước bục tròn.
- Hai cột đèn và tem số 3 nằm trong chân sân khấu mới được dời ra: đèn ra (95,5; -55,5) và (138,5; -55,5), tem ra sau lưng gian Kim Cương 1.

## Hình dựng (index.html, hàm `festStage`)

Dựng lúc chạy, không sửa `model.glb`. Gốc toạ độ ở tâm sàn, +z hướng về khán giả.

- Giàn giáo: các tấm phẳng dán hoạ tiết thanh giằng nền trong suốt, hai lớp cách nhau 0,8 m, ô 2 m. Tháp giữa cao 18 m, thân 14 m, vai 10 m, hai tháp ngoài cùng 12 m (đỡ màn phụ). Rộng cả thảy 40 m, đúng bằng hai dãy bồn cây chân cầu thang.
- Phông vải tối giữa hai lớp giàn sau các màn LED, để màn hình và đèn nổi lên.
- Đèn vàng trên giàn: một lưới điểm (`THREE.Points`), về đêm sáng gắt hơn để có quầng.
- Màn vòm chính 12,4 x 9,3 m: vẽ lại mỗi khi đổi bài (`drawFestScreen`), nền là tranh hoàng hôn trên đồng hoa (`festScene`), viền neon vẽ theo mép vòm (`festFrame`). Hai màn phụ hai bên dùng chung ảnh này.
- Hai đồi LED bên phải và huy hiệu bông dã quỳ trên đỉnh tháp dùng chung một ảnh tĩnh. Bốn dải LED hoa bên trái, hoa trôi chậm.
- Bảng tên "SENSE ACOUSTIC CAFE · MUSIC FESTIVAL" trên giàn theo nhận diện Sense.
- Sàn cao 1,03 m, mặt sàn hoạ tiết lá vàng tự sáng về đêm. Bục tròn nhô ra (bán kính 3,8 m) có hai bậc tròn và bục ca sĩ; hai dãy bậc thẳng; viền đèn xanh ở mép sàn và mép bậc.
- Hoa: vành hoa quanh chân bục tròn, luống hoa dưới chân màn LED, hai tháp hoa ở hai đầu bậc.
- Tranh trên màn hình, huy hiệu và hình dựng là mẫu riêng của game, không chép logo hay tên chương trình trong ảnh.

## Vùng chặn

Năm ô chữ nhật (sàn và giàn giáo, hai dãy bậc, giàn hai bên) và ba vật cản tròn (bục tròn, hai tháp hoa). Giàn giáo chắn lối giữa của cầu thang lớn: từ sân lên cầu thang đi vòng hai đầu sân khấu (đường tự đi từ điểm xuất phát tới chân cầu thang dài 68,5 m).
Bản lưu cũ để người chơi đứng trong chân sân khấu mới thì khi vào game được đưa về điểm xuất phát.

## Ban đêm

Khung vẽ hiệu ứng quầng sáng trước đây có bộ đệm độ sâu 16 bit nên các mặt sát nhau (màn LED và lưng màn) bị sọc ngang khi nhìn xa. Đã thêm `stencilBuffer: true` để bộ đệm độ sâu là 24 bit, và lưng màn LED chỉ vẽ khi nhìn từ phía sau.

## Đã thử trong máy (Chromium, không có GPU)

- Ảnh ngày và đêm từ nhiều góc, màn hình dọc có HUD.
- Đi thẳng vào sân khấu từ ba hướng: bị chặn đúng mép. Tìm đường tới chân cầu thang, cổng trên, sau gian Kim Cương 1, cửa hầm phía tây: đều có.
- Không vật phẩm nào nằm trong chân sân khấu; tem số 3 ở chỗ mới.
- Lên sân khấu nhảy: đứng trên sàn bên trái bục tròn.
- Bản đồ Chợ: sân khấu cũ không đổi.
