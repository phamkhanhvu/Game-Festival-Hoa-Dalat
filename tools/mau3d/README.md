# Các bộ mẫu 3D của chủ dự án (12.2026)

Thư mục này nén các gói mẫu 3D do chủ dự án cung cấp thành tệp nhẹ cho điện thoại. Mẫu gốc (GLB) đặt trong `src/` (không đưa lên kho vì nặng; lấy lại từ các gói zip gốc):

| Gói gốc | Đặt vào | Tệp dựng ra | Công cụ |
|---|---|---|---|
| DalatEvent_10_Cay_3D.zip | `src/cay/` | `cayhoa.glb` (nút c01–c10) | `build_cayhoa.mjs` |
| DalatEvent_10_Khom_Hoa_3D.zip | `src/hoa/` | `cayhoa.glb` (nút h01–h10) | `build_cayhoa.mjs` |
| DalatEvent_4_San_Khau_3D_GLB.zip | `src/sankhau/` | `sankhau1.glb` … `sankhau4.glb` | `build_sankhau.mjs` |
| DalatEvent_10_Nhan_Vat_Rig.zip | `src/nhanvat/` | `nhanvat.glb` (nút nv01–nv10) | `build_nhanvat.mjs` |

    cd tools/mau3d && npm i && node build_cayhoa.mjs && node build_sankhau.mjs && node build_nhanvat.mjs && cd ../.. && python3 tools/build_v.py

`glbkit.mjs`: đọc GLB, gộp đỉnh, tách khối rời, tìm trục chính của khối, tô bóng theo góc gãy, ghi GLB nén (toạ độ 16 bit, pháp tuyến 8 bit, màu đỉnh 8 bit, KHR_mesh_quantization).

## Cây và khóm hoa (`cayhoa.glb`)

Mẫu gốc mỗi cây/khóm là một lưới tô màu theo đỉnh, ghép từ vài trăm khối rời nhỏ, 2–15 nghìn tam giác. Game rải hàng trăm cây, hàng nghìn khóm hoa nên phải bớt:

- cây (c01–c07): giữ thân, cành lớn; tán lá giữ ngẫu nhiên một phần các cụm rồi phóng to (tối đa 1,45 lần) cho tán vẫn dày; mỗi cụm bớt mặt. Còn 0,6–2,6 nghìn tam giác (nhẹ hơn cây cũ trong `decor.json`).
- bụi (c08–c10) và khóm hoa (h01–h10): cánh hoa, lá (khối dẹt nhỏ) thay bằng hình thoi 2 tam giác đúng mặt phẳng của nó; bớt một phần lá, rồi mới bớt bông. Còn 1–2,2 nghìn tam giác.

Trong `index.html` (`CAYHOA`, `CAY_OF`, `HOA_OF`, `cayPlace`, `hoaPlace`):

- loại cây cũ trong dữ liệu bản đồ đổi sang mẫu mới: `pine_a` → Thông ba lá, `pine_b` → Thông cô đơn, `birch` → Tùng tháp, `sakura` → Mai anh đào (xen Mimosa, Hồng Đà Lạt), `jacaranda` → Phượng tím, `tree_b` → Mimosa và Hồng, `bush` → Dã quỳ và Cẩm tú cầu, `plant` → Atisô, `hydrangea` → Cẩm tú cầu, `flowers_*` → khóm hoa cùng màu. Liễu, cỏ, đèn, xe vẫn lấy từ `decor.json`.
- chấm hoa (`dot_*`): cứ 4 chấm thì 1 chấm thành khóm hoa mới cùng tông màu (quanh sân khấu là khóm Hoa Festival); các chấm còn lại giữ thảm hoa nhỏ 60 tam giác như cũ.
- khóm hoa và bụi mới chỉ vẽ khi người chơi ở gần (30 m và 45 m, gom cụm ô 26 m; `decorCull` chạy trên mọi bản đồ). Đồ họa Thấp thì không dùng khóm hoa mới.
- không tải được `cayhoa.glb` thì game dùng cây cũ.

## Sân khấu (`sankhau1.glb` … `sankhau4.glb`)

Bốn mẫu: 1 Cung điện hoa Victorian, 2 Bản giao hưởng rừng thông, 3 Pha lê ngàn hoa, 4 Dã quỳ bừng sáng. Mẫu gốc rộng 34 m, sâu 17 m, cao 12,6–14,1 m, mặt trước quay về +Z, 68–112 nghìn tam giác, 4–7 MB mỗi mẫu. `build_sankhau.mjs` nén mỗi mẫu còn khoảng 25 nghìn tam giác, 0,7 MB:

- mọi lưới đặc gộp thành một lưới `body` tô màu theo đỉnh; các lưới phát sáng (bóng đèn, viền sáng) gộp thành `glow`; kính là `glass`; ba màn LED là `LED0` (giữa), `LED1`, `LED2` (hai bên);
- bớt mặt theo từng khối rời: thanh thẳng mảnh thành lăng trụ ba cạnh; bóng đèn, nụ hoa, tán lá, tán thông (khối tròn) thành khối tám mặt hoặc cầu 5 múi; ống, vòm, hoa văn bớt còn khoảng một phần ba; sàn, bậc, khung chỉ bỏ mặt thừa. Mức mạnh tay tăng dần cho tới khi không quá 26 nghìn tam giác;
- ảnh LED gốc không nhúng theo: game tự vẽ màn hình. Nút `body` mang `extras`: khung từng màn hình kèm khoảng ngang dùng được ở 9 mức cao (màn hình có vòm, có tấm hình bình hành) và bản đồ độ cao mặt sàn ô 0,5 m.

Trong `index.html` (`SK`, `skStage`, `drawSkScreen`, `skSide`, `skDeck`):

- chỉ Quảng trường Lâm Viên dùng mẫu này. Mỗi ngày một mẫu, xoay vòng theo ngày trên máy người chơi, và chỉ tải tệp của hôm đó. `?sk=1…4` chọn mẫu, `?sk=0` dùng lại sân khấu dựng bằng mã (`festStage`);
- đặt thu còn 0,85 lần (28,9 × 14,5 m) cho vừa khoảng giữa hai gian Kim Cương, lưng ở đúng chỗ lưng sân khấu cũ. Cả bệ là một ô chặn; khán giả, vùng cổ vũ, nhạc, đèn quét giữ như cũ;
- màn giữa hiện tên nhạc hội, nơi tổ chức, bài đang diễn và bài kế tiếp; hai màn phụ hiện tên mẫu sân khấu. Chữ tự né phần vòm và cạnh xiên của màn hình;
- bốn nghệ sĩ đứng trên sàn diễn theo bản đồ độ cao; chỗ nhảy của người chơi cũng lấy theo đó;
- không tải được tệp thì game dựng sân khấu cũ.

Sân khấu ở Chợ Đà Lạt giữ kiểu cũ: chỗ đó chỉ rộng 12 m, mẫu 34 m thu nhỏ xuống sẽ thành mô hình đồ chơi cạnh người thật.

## Nhân vật có khung xương (`nhanvat.glb`)

Mười nhân vật: nv01 Chủ quán cà phê, nv02 Cô gái bán hoa, nv03 Nông dân trồng dâu, nv04 Du khách, nv05 Nghệ sĩ acoustic, nv06 Cô bán bánh mì, nv07 Anh giao hàng, nv08 Nữ họa sĩ, nv09 Hướng dẫn viên, nv10 MC Festival Hoa. Mẫu gốc mỗi nhân vật 9–33 nghìn tam giác, khung 20 xương, 4 lưới (Arms, Head, Outfit, Props), hai đoạn chuyển động Idle và Walk. `build_nhanvat.mjs` gộp cả mười vào một tệp 1,3 MB, mỗi nhân vật khoảng 3 nghìn tam giác:

- mỗi nhân vật là một nút gốc `nvNN` gồm cây xương `nvNN_<xương>` và một lưới gắn xương `nvNN_mesh`; bớt mặt theo từng phần với số tam giác đặt trước (đầu 2000, tay 360, áo quần 600–900, đạo cụ 440). Bó hoa, giỏ quá nhiều khối nhỏ thì bỏ bớt cách quãng;
- đỉnh giữ xương và trọng số gốc; toạ độ để nguyên số thực (lưới gắn xương không dùng phép co giãn của nút);
- chuyển động chỉ giữ các kênh thật sự đổi; tên đoạn `nvNN_Idle`, `nvNN_Walk`.

Trong `index.html` (`RIG`, `RIG_NPC`, `rigMake`, `rigSpot`, `rigSpawn`, `rigRoam`, `rigStage`, `rigUpdate`):

- `rigMake(id)` tạo một bản sao có cây xương riêng, dùng chung lưới và chất liệu; hai đoạn Idle và Walk trộn theo trọng số (đứng thì Idle, đi thì Walk); người chơi ở xa hơn 130 m thì nhân vật không vẽ và đứng yên;
- chỗ gốc của từng nhân vật theo bảng `RIG_NPC`: Quảng trường có Hướng dẫn viên, Du khách, Cô gái bán hoa; Chợ có Cô bán bánh mì, Anh giao hàng, Chủ quán cà phê, Cô gái bán hoa, Du khách; Hồ Xuân Hương có Hướng dẫn viên, Nữ họa sĩ, Du khách, Chủ quán cà phê, Anh giao hàng; Nông trại có Nông dân trồng dâu, Cô gái bán hoa. Mỗi chỗ ghi theo một điểm quen (điểm xuất phát, điểm check-in, bến xe, bến thuyền), `rigSpot` tìm chỗ trống gần đó: nền phẳng, không vướng vật cản, không nằm trên đường xe chạy, không chắn quầy;
- đi dạo (`rigRoam`): từ chỗ gốc, nhân vật chọn một đường ngẫu nhiên dài chừng 8–26 m trên lưới đi lại (`NAV.wander`), không cắt qua đường xe chạy, tới nơi thì nghỉ vài giây rồi đi tiếp; đi xa chỗ gốc quá 28 m thì quay về. Đường về ngắn nhất mà cắt qua đường xe thì không đi (sửa 25.12.2026: trước đó đường về không được kiểm tra, một lần thử trong ba trên map hồ có nhân vật băng qua đường xe khoảng 10 giây), thay vào đó chọn đường dạo đưa về gần chỗ gốc hơn. Không tìm được đường hợp lệ thì đứng thêm một lúc rồi thử lại;
- có nhãn tên khi ở gần; người chơi lại gần 3,5 m thì nhân vật đứng lại, quay mặt ra và nói một câu, 5 giây sau đi tiếp;
- trên sân khấu: Quảng trường có MC Festival Hoa đứng giữa và Nghệ sĩ acoustic bên trái, Chợ có Nghệ sĩ acoustic đứng giữa; hai, ba người còn lại vẫn là nhân vật tuỳ biến;
- MC và nghệ sĩ trên sân khấu đứng tại chỗ;
- không tải được tệp thì các nhân vật này không xuất hiện, game vẫn chạy.
