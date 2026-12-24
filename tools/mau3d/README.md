# Các bộ mẫu 3D của chủ dự án (12.2026)

Thư mục này nén các gói mẫu 3D do chủ dự án cung cấp thành tệp nhẹ cho điện thoại. Mẫu gốc (GLB) đặt trong `src/` (không đưa lên kho vì nặng; lấy lại từ các gói zip gốc):

| Gói gốc | Đặt vào | Tệp dựng ra | Công cụ |
|---|---|---|---|
| DalatEvent_10_Cay_3D.zip | `src/cay/` | `cayhoa.glb` (nút c01–c10) | `build_cayhoa.mjs` |
| DalatEvent_10_Khom_Hoa_3D.zip | `src/hoa/` | `cayhoa.glb` (nút h01–h10) | `build_cayhoa.mjs` |
| DalatEvent_4_San_Khau_3D_GLB.zip | `src/sankhau/` | xem mục Sân khấu | |
| DalatEvent_10_Nhan_Vat_Rig.zip | `src/nhanvat/` | xem mục Nhân vật | |

    cd tools/mau3d && npm i && node build_cayhoa.mjs && cd ../.. && python3 tools/build_v.py

`glbkit.mjs`: đọc GLB, gộp đỉnh, tách khối rời, tô bóng theo góc gãy, ghi GLB nén (toạ độ 16 bit, pháp tuyến 8 bit, màu đỉnh 8 bit, KHR_mesh_quantization).

## Cây và khóm hoa (`cayhoa.glb`)

Mẫu gốc mỗi cây/khóm là một lưới tô màu theo đỉnh, ghép từ vài trăm khối rời nhỏ, 2–15 nghìn tam giác. Game rải hàng trăm cây, hàng nghìn khóm hoa nên phải bớt:

- cây (c01–c07): giữ thân, cành lớn; tán lá giữ ngẫu nhiên một phần các cụm rồi phóng to (tối đa 1,45 lần) cho tán vẫn dày; mỗi cụm bớt mặt. Còn 0,6–2,6 nghìn tam giác (nhẹ hơn cây cũ trong `decor.json`).
- bụi (c08–c10) và khóm hoa (h01–h10): cánh hoa, lá (khối dẹt nhỏ) thay bằng hình thoi 2 tam giác đúng mặt phẳng của nó; bớt một phần lá, rồi mới bớt bông. Còn 1–2,2 nghìn tam giác.

Trong `index.html` (`CAYHOA`, `CAY_OF`, `HOA_OF`, `cayPlace`, `hoaPlace`):

- loại cây cũ trong dữ liệu bản đồ đổi sang mẫu mới: `pine_a` → Thông ba lá, `pine_b` → Thông cô đơn, `birch` → Tùng tháp, `sakura` → Mai anh đào (xen Mimosa, Hồng Đà Lạt), `jacaranda` → Phượng tím, `tree_b` → Mimosa và Hồng, `bush` → Dã quỳ và Cẩm tú cầu, `plant` → Atisô, `hydrangea` → Cẩm tú cầu, `flowers_*` → khóm hoa cùng màu. Liễu, cỏ, đèn, xe vẫn lấy từ `decor.json`.
- chấm hoa (`dot_*`): cứ 4 chấm thì 1 chấm thành khóm hoa mới cùng tông màu (quanh sân khấu là khóm Hoa Festival); các chấm còn lại giữ thảm hoa nhỏ 60 tam giác như cũ.
- khóm hoa và bụi mới chỉ vẽ khi người chơi ở gần (30 m và 45 m, gom cụm ô 26 m; `decorCull` chạy trên mọi bản đồ). Đồ họa Thấp thì không dùng khóm hoa mới.
- không tải được `cayhoa.glb` thì game dùng cây cũ.
