# Bộ 10 mẫu kiot (`kiot.glb`)

Quầy bán hàng và gian thương hiệu trên cả bốn bản đồ dùng chung 10 mẫu kiot 3D do chủ dự án cung cấp (12.2026), xếp theo bậc giá.

| Bậc | Mẫu | Dùng cho |
|---|---|---|
| 1 | Xe đẩy gỗ | quầy rẻ nhất (xe đẩy khởi nghiệp, hàng rong) |
| 2 | Xe cà phê | quầy rẻ |
| 3 | Quầy bánh mì | quầy rẻ |
| 4 | Kiot hoa | quầy tầm trung |
| 5 | Kiot đặc sản | quầy tầm trung |
| 6 | Trạm trà Đà Lạt | quầy đắt |
| 7 | Nhà kính mini | quầy đắt nhất của mỗi bản đồ |
| 8 | Chalet gỗ thông | gian thương hiệu hạng Bạc |
| 9 | Boutique | gian thương hiệu hạng Vàng |
| 10 | Kiot biểu tượng | gian thương hiệu hạng Kim Cương |

Nguyên tắc bố trí của chủ dự án: **gian rẻ thì nhiều, càng đắt càng ít và càng ở vị trí VIP.** Mỗi bản đồ là một kim tự tháp:
Quảng trường 18 quầy (5, 4, 3, 2, 2, 1, 1 theo bậc 1 đến 7) cộng 8 gian thương hiệu (4 Bạc, 2 Vàng, 2 Kim Cương); Chợ và Hồ mỗi nơi 14 quầy (4, 3, 2, 2, 1, 1, 1).
Quầy rẻ nằm ở rìa (hai đầu sân, hẻm ăn vặt, cạnh các điểm thuê xe quanh hồ); quầy đắt nằm ở chỗ đẹp (sân trên của chợ, Khu Hòa Bình, phố đi bộ cạnh bùng binh, cổng Vườn hoa, cầu Ông Đạo, Thanh Thủy).

## Tệp

- `src/*.glb`: 10 mẫu gốc (mỗi mẫu khoảng 15 lưới, mỗi lưới một màu, không có ảnh chất liệu; mặt trước quay về +Z, gốc toạ độ ở mặt đất).
- `build_kiot.mjs`: gộp thành `kiot.glb` ở gốc kho (87.768 tam giác còn 49.575; 1,9 MB). Mỗi kiot là một nút `k01`…`k10`, phần đặc tô màu theo đỉnh nên chỉ vẽ một lần; bóng đèn và kính tách riêng; `extras.parts` ghi dải đỉnh của từng màu để game đổi màu mái/bạt theo quầy.

      cd tools/kiot && npm i && node build_kiot.mjs
      cd ../.. && python3 tools/build_v.py

- `measure.py`: đo mặt quầy, mép mái, bề rộng thân của từng mẫu (số liệu trong `KIOT_DEF` của `index.html`).
- `dat_quay.py`: dời quầy cũ trong tệp thế giới (`world_cho.js`, `world_ho.js`): sửa `x, z, y` và hướng mặt tiền `f`.

## Trong `index.html`

- `KIOT_DEF`: kích thước và điểm gắn của từng mẫu (tỉ lệ `s`, nửa bề rộng `hw`, mép trước/sau `zf`/`zb`, cao `h`, chỗ gắn bảng tên `sg`, mép mái `aw`, chỗ người bán `ven`, màu được đổi `tint`, bảng tên gian `bs`).
- `k:<bậc>` trong `STALLS_ALL` chọn mẫu cho quầy; `BOOTH_KIOT = { bac:8, vang:9, kc:10 }` chọn mẫu cho gian thương hiệu.
- Vị trí quầy: quầy cũ lấy từ `WORLD.stalls` (có thể kèm `f`: hướng mặt tiền theo góc phần tư, 0 = +Z, 1 = +X, 2 = −Z, 3 = −X); quầy thêm sau khai ngay trong `STALLS_ALL` bằng `at:[x, z, hướng]`.
- `kiotStall`, `buildBoothK`: dựng kiot. Quầy/gian chưa có chủ hiện màu nhạt; có chủ thì mái/bạt theo màu quầy hoặc màu thương hiệu, có bảng tên và người bán.
- Không tải được `kiot.glb` thì game vẫn chạy với quầy vẽ bằng khối như trước.

## Khi thêm hoặc dời quầy

Chỗ đặt phải: nền phẳng (lệch dưới 20 cm dưới thân), không đè vật cản, còn lối 6,6 m cho khách xếp hàng phía trước, cách quầy khác từ 8,5 m và không chắn lối khách của nhau, xa gian thương hiệu, cổng dịch chuyển, điểm xuất hiện, sân khấu, điểm check-in, điểm thuê xe, bến thuyền, băng ghế; không nằm trên lòng đường có xe chạy; có đường đi bộ từ điểm xuất hiện.
Riêng từng bản đồ:

- Quảng trường: không đặt trong khu trung tâm sân dưới (`cartHot`: dành cho sân khấu và gian thương hiệu), không đặt trên cỏ hay bồn cây.
- Chợ: ưu tiên nền lát (hẻm, phố đi bộ, sân chợ); mặt nhựa chỉ dùng ở mép đường không có xe chạy. Quầy Ném Lon (`minigame.js`) bám theo vị trí `c_nuong`.
- Hồ: thân quầy nằm trên bãi cỏ, mặt tiền quay ra lối đi lát; không đặt trong vùng bước vào Quảng trường Lâm Viên (`WORLD.lvx`), không đặt sau lan can cầu Ông Đạo.

## Đồ trang trí quầy (`kiotdeco.glb`, `ui/kiotdeco.webp`)

20 mẫu đồ trang trí của chủ dự án (12.2026) nằm ở `trangtri/` (GLB tô màu theo đỉnh, mỗi tam giác một màu; `Danh_muc.csv` ghi món nào gốc toạ độ ở đáy, món nào ở đỉnh để treo).

- `build_trangtri.mjs`: gộp thành `kiotdeco.glb` ở gốc kho. Mỗi món là một nút `d01`…`d20`; phần tự sáng của ba món đèn (theo màu, bảng `GLOW`) tách thành lưới thứ hai; bỏ bớt tam giác theo từng khối rời cùng màu, giữ pháp tuyến gốc.

      cd tools/kiot && npm i && node build_trangtri.mjs
      cd ../.. && python3 tools/build_v.py

- `make_icons.py <thư mục Icon của gói>`: ghép 20 ảnh biểu tượng thành `ui/kiotdeco.webp` (chạy với `python3 -I`; ảnh gốc 5 MB không để trong kho).
- `do_trangtri.py [kiot.glb] [mẫu] [trần đo]`: in bệ dưới chân và bản đồ độ cao mặt quầy của từng mẫu kiot, để chọn chỗ đặt đồ (bảng `DC_K` trong `index.html`).
- Trong `index.html`: khối giữa hai mốc `KIOT-DECO-BEGIN` và `KIOT-DECO-END` (`DC_ACC`, `DC_K`, `decoInit`, `decoBake`, `dcPlan`, `dcBuild`).
