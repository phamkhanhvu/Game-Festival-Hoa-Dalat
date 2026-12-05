# Map "Nông trại trong mơ" (`?map=farm`)

Map tự dựng (không theo địa điểm thật): một nông trại trên triền đồi nhìn xuống hồ, có đường mai anh đào, đồi hoa, nhà gỗ, kho đỏ, cối xay gió, ao vịt, chuồng bò và đồi thông bao quanh.

## Sinh lại
```
python3 gen_farm.py <thư mục ra>     # ra farm.glb, world_farm.js, atlas_farm.jpg, map_farm.png, pines.json
```
Cần numpy và Pillow (phông DejaVu). Chép `farm.glb` và `world_farm.js` ra gốc kho rồi đổi `BUILD_V` trong `index.html`
(8 ký tự đầu sha1 của: market.glb, model.glb, world.js, world_cho.js, character4.jpg, character.glb, ho.glb, world_ho.js, farm.glb, world_farm.js nối nhau).

## Bố cục (x về đông, z về nam, mét)
- Lưới đi lại 0,5 m: x 75…225, z −165…−5. Mặt đất nhìn thấy rộng hơn (x 15…285, z −255…−5) để có đồi thông làm nền; ngoài hàng rào không đi được.
- Sân nông trại phẳng ở cao độ 4,0; triền nam dốc xuống bờ hồ (mặt hồ của game ở z ≥ 5); đồi thông phía bắc cao dần.
- Hàng rào x 86…214, z −152…−14; cổng ở (150, −14). Vào game đứng ở (150, −25), cổng dịch chuyển ở (140,6; −21,5).
- 16 luống (rộng 1 m, dài 8 m) ở x lẻ 143…157, hai hàng z −92…−84 và −103…−95; lối đi giữa các luống ở x chẵn để lưới tìm đường (nút cách 2 m) đi lọt.
  Thứ tự luống trong `WORLD.farm.beds` là thứ tự mở theo cấp nông trại (4, 6, 8, 10, 12, 14, 16 luống).
- `WORLD.farm`: `beds`, `board` (bảng nông trại), `kho` (cửa kho), `well`, `green`, `scare`, `mill` (trục cánh quạt).

## Lưới trong farm.glb
`ground` (màu theo đỉnh), `Water` (ao), `farm_objects` (nhà, kho, hàng rào…), `windmill_blades` (tâm nút là trục quạt, game quay quanh trục z),
và các lưới bật tắt theo công trình đã xây: `pre_green`/`up_green`/`up_green_glass` (nhà kính), `pre_well`/`up_well` (giếng), `up_scare` (bù nhìn), `up_sprink` (tưới phun).
Chỗ dựng nhà kính và giếng luôn bị chặn trong lưới đi lại, kể cả khi chưa xây.

## Luật chơi
Nằm trong `index.html`, khối "Nông trại trong mơ": bảng `CROPS` (8 loại cây), `FARM_LV` (cấp nông trại), `FARM_UP` (công trình), `FQ` (chuỗi nhiệm vụ).
Trạng thái lưu trong `S.farm` nên dùng chung tiến trình với các map khác. Luống và cây do game dựng lúc chạy; cây cối trang trí, hoa, thông lấy từ `world_farm.js`.
