# Map "Nông trại trong mơ" (`?map=farm`)

Map tự dựng (không theo địa điểm thật): một nông trại trên triền đồi nhìn xuống hồ, có đường mai anh đào, đồi hoa, nhà gỗ, kho đỏ, cối xay gió, ao vịt, chuồng bò và đồi thông bao quanh.

## Sinh lại
```
python3 gen_farm.py <thư mục ra>     # ra farm.glb, world_farm.js, atlas_farm.jpg, map_farm.png, pines.json
```
Cần numpy và Pillow (phông DejaVu). Chép `farm.glb` và `world_farm.js` ra gốc kho rồi đổi `BUILD_V` trong `index.html`
(8 ký tự đầu sha1 của: market.glb, model.glb, world.js, world_cho.js, nv.bin, nv.js, ho.glb, world_ho.js, farm.glb, world_farm.js nối nhau).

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

## Nắng chiều vàng, cây lá thu và vật trang trí (20.12.2026)

Anh Vũ muốn nông trại "trau chuốt và đẳng cấp hơn" theo kiểu ảnh game nông trại nắng chiều, lá thu. Mẫu dựng và bảng màu là của riêng game.

### Trong `gen_farm.py`
- Bảng màu mặt đất mới: cỏ ngả vàng theo mảng, sân và lối đi ấm màu, lá rụng quanh gốc cây lá thu (`THU`, `LEAF`). Lưới mặt đất và tệp GLB nay dựng sau phần cây cối vì màu đất cần vị trí cây.
- Cây lá thu (`k = 'thu'`, `c` = chỉ số màu tán: 0 đỏ, 1 cam, 2 hổ phách, 3 vàng, 4 nâu, 5 còn xanh): thay cây xanh rải trong trại, thêm một hàng men theo hàng rào; game tự dựng lúc chạy, không lấy từ `decor.json`.
  Ngoài rào, khoảng bốn phần mười số thông gần trại đổi thành cây lá thu (`WORLD.thu_far`: x, z, cao độ gốc, cao, màu nối tiếp nhau). Hàng mai anh đào ở lối vào và liễu ven ao giữ nguyên.
- Nhà gỗ mái xanh đá, kho đỏ mái xám; cửa sổ có bốn ô kính sáng đèn (lưới `win_glow`, vật liệu `WinGlow` trong `fmesh.py`). Hàng rào quanh trại và cánh cổng màu gỗ mộc.
- Vật trang trí mới: ruộng lúa mì (`WHEAT`), luống bí ngô (`PUMP`), chuồng gà rào cọc trắng (`COOP`), sáu cuộn rơm tròn, đống củi và gốc bổ củi cạnh nhà, thùng gỗ và bình sữa cạnh cửa kho,
  cầu tàu gỗ trước cổng, một thuyền chèo và bốn thuyền buồm trên hồ. Ruộng lúa mì, luống bí ngô, sân gà đều bị chặn trong lưới đi lại (không đi xuyên qua).

### Trong `index.html` (chỉ ở bản đồ nông trại, cờ `FARM`)
- Nông trại luôn là buổi chiều nắng vàng (`dayK` trả 1), trừ khi người chơi tự bật đêm bằng nút trên dải thông báo.
- Mặt trời thấp phía tây nam (`SUN_OFF`), nắng màu vàng cam, sương ấm bắt đầu từ 60 m, vòm trời chiều có quầng mặt trời, mặt hồ phản chiếu rõ hơn, vệt nắng lấp lánh trên hồ (`buildSunGlitter`).
- `buildThuTrees`: thân và tán dựng bằng InstancedMesh, màu từng cây qua instanceColor; cây trong trại có ba dáng và đổ bóng, cây ngoài rào dáng gọn không đổ bóng.
- Bụi nắng bay quanh người chơi và khói bếp trên ống khói (`buildFarmAir`).
- Giao diện: kính ngả nâu ấm cho chữ dễ đọc trên nền trời sáng (`body.farm`), viền tối nhẹ quanh màn hình.

### Đã thử trong máy
Tìm đường từ điểm vào tới bảng nông trại, kho, giếng, nhà kính, luống, cối xay, ao, đỉnh đồi và cạnh các khu mới: đều có. Ảnh chụp chiều vàng và ban đêm (tự bật), màn hình dọc có giao diện. Bản đồ Quảng trường không đổi.

## Ghế ngồi (bố trí lại 20.12.2026)
Trước đó có ba ghế đặt rời rạc: bàn picnic khuất sau nhà dưới tán cây, một băng ghế nằm chéo ngay cuối lối ra ao sát điểm check-in, một băng ghế trên đồi dưới tán cây.
Nay có 6 chỗ ngồi, khai báo trong danh sách `SEATS` của `gen_farm.py` (mỗi mục: loại, x, z, góc; băng ghế quay mặt về hướng (−sin góc, cos góc)):
- **Hiên nhà**: một băng ghế dưới cửa sổ phía bắc cửa chính, nhìn ra sân (đặt trên sàn hiên, nằm trong ô chặn của nhà).
- **Bờ đông ao vịt**: hai băng ghế cách mép nước 2 m, quay mặt về tâm ao (`pond_bank(góc)`), và bàn picnic trên bãi cỏ ngay phía sau, ở (127,6; −98,8). Điểm check-in Ao vịt và cuối lối mòn nằm phía nam cụm ghế, không bị chắn.
- **Đồi thông ngắm hồ**: hai băng ghế hai bên cuối lối mòn, sát hàng rào bắc, chụm nhẹ vào nhau, nhìn xuống trại và mặt hồ. Trên đất dốc mặt ghế vẫn nằm ngang, chân dài xuống tới đất.

Mẫu ghế: băng ghế gỗ có mặt ngồi ba nan, tựa lưng hai nan và tay vịn (`bench`); bàn picnic liền hai băng ghế, xoay được (`picnic`).

Giữ nguyên cây cối khi đổi chỗ ghế: phần rải cây (`free`) vẫn dùng vùng cấm của ba ghế cũ (`VEG_B`, `VEG_C`) thay cho ghế mới, nên dãy số ngẫu nhiên không đổi và cây, hoa, cỏ toàn trại nằm nguyên chỗ.
Sau khi rải xong mới dọn quanh ghế mới: bỏ cây có tán trùm lên ghế (khoảng cách dưới 0,43 × chiều cao cây + 0,6 m), bỏ thông trong rào cách ghế dưới 5 m, bỏ hoa cỏ mọc trong chỗ đặt ghế.
Lần này bỏ đúng một cây lá thu ở (154,35; −147,97) và một cây thông ở (147,5; −145,5), cả hai trên đỉnh đồi; lưới đi lại chỉ đổi ở các ô ghế cũ (nay đi được), ô ghế mới (chặn) và ô cây thông đã bỏ.

Đã thử trong máy: có đường từ điểm vào tới hai điểm check-in, tới trước từng ghế, giữa ghế và bàn, và qua các chỗ ghế cũ; đi thẳng vào băng ghế và bàn picnic thì bị chặn; đi lọt giữa hai ghế trên đồi; cây thông Noel vẫn ở (150; −68,5).
