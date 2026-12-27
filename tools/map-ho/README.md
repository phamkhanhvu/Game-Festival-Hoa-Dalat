# Map 3: một vòng Hồ Xuân Hương (`?map=ho`)

Bộ dựng sinh ra hai tệp game dùng: `ho.glb` (mô hình) và `world_ho.js` (lưới đi lại, vị trí vật thể).

```
python3 decode.py            # a1.txt + a2.txt + a3.txt -> osm_ho.json (kiểm tra checksum)
python3 gen_ho.py <thư mục>  # -> <thư mục>/ho.glb, <thư mục>/world_ho.js  (khoảng 15 giây)
```
Cần: numpy, scipy, shapely 2, triangle, matplotlib, Pillow. Sau khi chép hai tệp ra gốc kho, đổi `BUILD_V` trong index.html
(8 ký tự đầu của sha1 nối các tệp market.glb, model.glb, world.js, world_cho.js, nv.bin, nv.js, ho.glb, world_ho.js).

## Dữ liệu
- `a1.txt`, `a2.txt`, `a3.txt`: dữ liệu OpenStreetMap khu hồ (đường, nhà, mặt nước, công viên, sân golf, hố cát, cầu tàu, điểm mốc) và lưới cao độ 50 m
  (Terrarium/SRTM), lấy ngày 29.11.2026, nén thành chuỗi base62. © OpenStreetMap contributors, giấy phép ODbL.
- Hệ toạ độ: gốc (11.94501 N, 108.44536 E), x về đông, z về nam, đơn vị mét. Vùng dựng: x −940…940, z −790…790. y = 0 là mặt hồ.
- `atlas.jpg`: bảng vân bề mặt 8×8 ô lấy từ market.glb; `gen_ho.py` vẽ đè ba ô chữ (THỦY TẠ, THANH THỦY, VƯỜN HOA THÀNH PHỐ ĐÀ LẠT).

## Cái gì là thật, cái gì là ước lượng
- Thật (theo OSM): hình hồ, hai đảo, mạng đường và tên đường, 113 nhà có đường bao, sân golf và hố cát, các ao, công viên, bãi đỗ, cầu tàu,
  vị trí Thủy Tạ, Vườn hoa thành phố; Quảng trường Lâm Viên là mô hình của map 1 đặt theo vị trí Dã Quỳ, Nụ Atisô trong OSM.
- Ước lượng: cao độ (lưới 50 m làm trơn, ven hồ ép về mặt nước), bề rộng đường theo cấp đường, vỉa hè, khoảng 800 nhà lấp dọc các phố
  không có đường bao trong OSM, mặt đứng nhà, dáng các công trình mốc, vị trí Thanh Thủy (đặt sát bờ gần toạ độ đã biết), cây, đèn, ghế.
- Cầu đi bộ ra đảo được nới rộng 6 m (thật hẹp hơn) để lưới tìm đường 2 m đi lọt.

## Quảng trường Lâm Viên: dùng lại mô hình của map 1 (`lvx.py`)
Quảng trường trên map hồ không dựng lại mà đặt nguyên `model.glb` của map 1 vào đúng chỗ:
- `lvx.setup` đọc `world.js` (map 1), xoay mô hình cho mép trước sân song song với đường Trần Quốc Toản thật, dời dọc đường cho tâm Hoa Dã Quỳ và Nụ Atisô
  trùng hai nhà tròn trong OSM (lệch còn 3,7 m và 5,5 m), rồi lùi vừa đủ để mép sân không lấn vỉa hè (khe 0,3–2,2 m được lát thêm).
- Trong `gen_ho.py`: nền dưới mô hình là vùng `lvbase` (hạ 30 cm cho khuất dưới đế mô hình); nền và dải mặt đường phía trước được ép về một cao độ;
  các vật của map 1 (cây, đèn, hoa, cờ, chậu, cổng hoa) đổi sang toạ độ map hồ; `world_ho.js` có thêm `lvx` (phép đặt + dữ liệu bậc thang, bụi, thông của map 1).
- Trong game: map hồ nạp thêm `model.glb`, cắt bỏ mặt đường của mô hình (đã có đường thật) và phần quá x = 300. Quảng trường chỉ để nhìn:
  bước từ vỉa hè vào sân khoảng 3 m thì game chuyển sang map Quảng trường; từ đó dùng cổng về hồ thì đứng lại ngay trước quảng trường.
  Sân khấu và gian thương hiệu vì thế chỉ có ở map Quảng trường.
- `lvx.cut` (27.12.2026): 8 cây khối và 1 tán khối của map 1 nằm vắt qua hai mặt cắt nên không dựng lại thành thông ở map hồ. Trước đây tam giác gốc của chúng
  vẫn còn trong mô hình và bị mặt cắt xén thành những mảng xanh lơ lửng ở góc tây của quảng trường. Nay `gen_ho.py` ghi hộp của chúng vào `lvx.cut`,
  `buildBushes` gỡ tam giác trong các hộp đó (cây khối thì gỡ luôn cái nêm xanh làm gốc bên dưới), không dựng gì thay thế.

## Nhà hàng Thủy Tạ (`ho_build.thuy_ta`)
Dựng theo ảnh chụp thật (7 ảnh, tháng 11/2026), kích thước ước lượng từ ảnh; vị trí theo OSM trên đảo vườn tròn.
- `TT` trong `ho_build.py`: sàn trên cọc cao 3 m (x −378,5…−349,5; z 541,5…558,5), phòng kính + hiên kính có mái (không vào được),
  sân lan can quanh, mái bằng có khối giật ba cấp và vòm thấp, cột tháp chữ A có thang, đầu hồi lượn sóng gắn chữ THUỶ.TẠ (ô atlas (3,3)),
  bậc thang 10 bậc từ phía bờ (lát hồng ở giữa), giỏ hoa treo, bồn cây cắt tỉa, sàn dưới sát mặt nước.
- Lưới đi lại: sân và bậc thang đi được (`TTR['deck']`, `TTR['stair']`), phòng/hiên và hai bồn cây chặn. Dùng `rastc` (ô tính theo tâm ô nguyên)
  thay cho `B.rast` vì `B.rast` lệch nửa ô. Bậc thang đặt ở x −363,5…−360,5 để có hàng nút tìm đường ở x = −362.
- Vật liệu `atlas_lit` (số 3) trong `ho_mesh.py`: các mặt màu rất sáng được tách sang lưới `lit_<ô>` có phát sáng nhẹ để nhà trắng không bị xám.
- Kèm theo: lan can trắng dọc kè bắc của đảo, ba dù xanh có bàn ghế, cầu phao vàng với thiên nga đạp nước ở phía tây sàn, điểm check-in trên sân phía tây.

## Các bước trong `gen_ho.py`
1. `ho_base.build_height`: mặt cao độ liên tục; `ho_base.regions`: chia mặt bằng thành các vùng có nhãn (nước, lòng đường, vỉa hè, lối đi, nhà, công viên, sân golf…).
2. `ho_mesh.ground`: tam giác hoá có ràng buộc theo ranh vùng; mọi vùng không phải lòng đường cao hơn mặt nhựa 10 cm (có mặt bó vỉa); mép nước có kè đá.
3. Nhà OSM + nhà lấp (`ho_build`), đèn, cây hoa, vạch đường, lan can, cầu Ông Đạo (`cau.py`, xem mục cuối), công trình mốc, thiên nga đạp nước, thông, bồn hoa; băng ghế đặt sau cùng (xem mục "Băng ghế ven hồ").
4. Lưới đi lại 1 m: cao độ nội suy từ đúng lưới tam giác mặt đất, lưu thưa 2 m (`h2`), ô chặn và ô có vật cao lưu dạng độ dài loạt (`blk`, `bld`).
   Kiểm tra loang từ điểm xuất phát với bậc tối đa 52 cm như trong game.
5. Ghi `ho.glb` (mặt đất chia 4×4 ô, vật thể chia 4×4 ô, mặt nước, dải đất nối ra chân trời) và `world_ho.js`.

Công cụ phụ: `plan.py` (vẽ mặt bằng OSM), `zoom.py` (phóng to nhãn vùng sau khi chạy gen), `rend.py` (xem trước GLB bằng Blender/bpy).

## Bến thuyền, thuyền thiên nga và điểm thuê xe (16.12.2026)

Yêu cầu của anh Vũ: làm thuyền, bổ sung 5 bến thuyền quanh hồ, bố trí 5 điểm cho thuê xe đạp và xe máy.
Không dựng lại `ho.glb` (thiếu `osm_ho.json` trong kho): vị trí ghi vào `world_ho.js`, hình và cách chơi nằm trong `index.html` (khối "Thuyền trên hồ, bến thuyền và điểm thuê xe").

    python3 benthuyen.py <world_ho.js vào> <world_ho.js ra>      # khoảng 6 giây; sau đó chạy tools/build_v.py

- `benthuyen.py` chọn chỗ theo lưới đi lại: bến là ô bờ đi tới được, trước mặt là hồ trống 34 m × 11 m, cách công trình từ 10 m; điểm thuê xe là ô phẳng không nằm trên lòng đường,
  cách vật cản, cách quầy và điểm check-in từ 9 m, đi thẳng ra mép đường được, quay mặt ra đường. Ghi thêm `docks`, `rents`, `waterY` (0), `waterBlock` (bè thiên nga có sẵn cạnh Thủy Tạ).
- 5 bến: Thủy Tạ (mé tây nam đảo vườn, tránh dãy lan can trắng), Thanh Thủy, Quảng trường, Đồi Cù, Vườn hoa. 5 điểm thuê xe: Thủy Tạ (cạnh điểm xuất phát), Quảng trường, Thanh Thủy, Đồi Cù, Vườn hoa.
  Điểm ở cầu Ông Đạo bị loại vì chỗ trống duy nhất nằm sau lan can cầu.
- Bến: cầu gỗ ngang 3,5 m, dốc 3,5 m xuống bè nổi 5,6 m (mặt bè cao hơn mặt nước 0,42 m); lưới đi lại được khoét theo đúng hình cầu lúc nạp map (`DOCK` trong `index.html`).
- Thuyền thiên nga: 500 xu một lượt (9 m/s), chạy trong vùng mặt hồ cách bờ từ 2 ô, chỉ lên bờ được ở bến (trong 15 m quanh điểm thả thuyền). Xe đạp 300 xu (11 m/s), xe máy 800 xu (17 m/s; đi bộ 5,2, chạy 9,5):
  đi được ở mọi chỗ đi bộ được, trả ở đâu cũng được. Đang ở trên thuyền mà thoát game thì lần sau đứng ở bè của bến đã lên.
- Xe máy cho thuê là xe tay ga vàng có thùng sau (mẫu riêng của game, dựng trong `rdScooterGeo`), theo ảnh anh Vũ gửi tối 16.12; không còn dùng mẫu `moto` của gói vật trang trí.
- Chạm để tự đi (16.12, đợt hai): lưới tìm đường thưa 2 m không phủ được cây cầu hẹp nên ra vào cầu bến đi theo tim cầu (`dockRoute`), phần trên bờ vẫn dùng `NAV.path`;
  đang đi xe thì bám đích như đi bộ, tới gần thì chậm lại; đang ngồi thuyền thì chạm xuống mặt hồ, thuyền tìm đường trên lưới thưa 4 m của mặt hồ (`boatPath`), chạm vào bến thì về điểm thả thuyền của bến đó.
  Thử trong máy: đi bộ từ điểm xuất phát ra bè bến Thủy Tạ rồi quay về quầy thuê xe, xe đạp ra bè, xe máy từ Quảng trường về Thủy Tạ, thuyền từ Thủy Tạ tới Quảng trường rồi tới Vườn hoa: đều tới nơi.
- Chưa làm: người chơi khác chưa thấy mình ngồi thuyền hay xe (chỉ thấy nhân vật di chuyển).

## Băng ghế ven hồ (bố trí lại 21.12.2026)
Lỗi cũ: ghế đặt trên dải vỉa hè đầu tiên gặp được khi đi từ đường vòng hồ (`RING`) ra phía nước. Ở khoảng nửa chu vi, `RING` chạy bên mép trong của đường,
nên dải gặp trước là vỉa hè phía trong: ghế nằm sát mép lòng đường, quay mặt ra đường xe chạy; chỗ khác ghế nằm ngay trên lối đi. Ghế cũng không chặn đi lại nên xe chạy xuyên qua.

Cách đặt mới (khối "băng ghế ven hồ" gần cuối `gen_ho.py`, chạy sau khi đã có đủ cây, đèn, bụi, quầy, điểm check-in):
- Từ mỗi trạm trên `RING` (48 m một trạm) kẻ tia ra hồ, cắt với đúng đường bao các vùng (`R`, không dùng lưới nhãn 1 m). Lấy lối lát cuối cùng trước mặt nước, nằm sau làn xe cuối cùng (`_lake_edge`).
- Ghế nằm trên dải cỏ ngay sau mép lối lát đó, lưng cách mép lát chừng 0,3 m, song song với mép lát, quay mặt ra hồ. Dải cỏ hẹp hơn 1,3 m thì không đặt (không còn ghế nào nằm trên lối lát).
- Trạm lệch 4 m so với hàng mai anh đào (cây trồng 8 m một gốc) để ghế xen giữa hai gốc; vướng thì thử lệch dần ±2…14 m.
- Tránh: cây 1,9 m, thông 2,2 m, đèn 1,6 m, bụi 1,1 m, công trình 2 m, điểm check-in 6 m, quầy 7 m, chỗ xuất hiện và cổng 8 m, bến thuyền và điểm thuê xe 10 m, ghế khác 24 m.
  Bến thuyền và điểm thuê xe do `benthuyen.py` chọn sau bước này, nên toạ độ hiện tại được ghi sẵn trong `_BT`; nếu `benthuyen.py` cho kết quả khác thì sửa `_BT` rồi sinh lại.
- Kết quả: 94 ghế (trước 74). Mỗi ghế cách lòng đường từ 4 m, mép trước ghế cách mặt nước 0,55…31 m, hướng nhìn lệch hướng ra mép nước gần nhất nhiều nhất 43°; hai ghế liền nhau cách 28…234 m
  (đoạn dài không ghế là nơi lối lát chạy sát kè, không có dải cỏ).
- `world_ho.js` có thêm `benches`: mỗi ghế `[x, z, trục x, trục z]`. Game thêm hai vòng chặn bán kính 0,45 m dọc thân ghế (`PROPS` trong `index.html`), nên không còn đi hay chạy xe xuyên qua ghế.
  Lưới đi lại (`blk`) không đổi, vì vậy `benthuyen.py` vẫn chọn đúng 5 bến và 5 điểm thuê xe như cũ (nay có 16 điểm thuê xe, xem mục cuối).

Sinh lại lần này còn kéo theo hai thay đổi nhỏ không liên quan tới ghế: hai cột đèn của Quảng trường trên map hồ theo vị trí mới trong `world.js` (đã dời khi dựng sân khấu Festival),
và ảnh atlas nén lại lệch vài điểm ảnh do phiên bản Pillow khác. Lưới mặt đất, mặt nước và mọi vật thể khác giống hệt bản trước.

Đã thử trong máy: đi từ lối đi vào ghế thì dừng cách tâm ghế 0,7 m; đi dọc lối đi sau lưng ghế không vướng; có đường từ chỗ xuất hiện tới ghế gần nhất; cây thông Noel, bến thuyền, điểm thuê xe giữ nguyên chỗ.

## Thêm điểm thuê xe và nhớ xe đang thuê (21.12.2026)
Anh Vũ báo: đang thuê xe, thoát ra vào lại thì mất xe, đi bộ giữa các điểm thuê xe quá xa.
- **Nhớ xe đang thuê** (`index.html`): khi thuê xe đạp hoặc xe máy, game ghi `S.ride = { k }` vào tiến trình. Tải lại trang, hoặc sang map khác rồi quay lại, `rideTick` tự cho lên lại xe, không tính tiền lần nữa.
  Chỉ bấm "Trả xe" mới xoá `S.ride`. Lên sân khấu nhảy hay vào trò chơi nhỏ thì xe tạm cất (`rideStop(true)`), xong lại có xe. Map không có điểm thuê xe (Quảng trường, Nông trại) thì đi bộ, xe vẫn được nhớ.
  Thuyền thiên nga giữ như cũ: thoát game lúc đang ngồi thuyền thì lần sau đứng ở bè của bến đã lên.
- **16 điểm thuê xe quanh hồ** (trước 5): `benthuyen.py` thêm 11 điểm, chia đều các quãng trống trên đường vòng hồ để hai điểm liền nhau cách không quá chừng 340 m (trước đó quãng dài nhất hơn 2 km).
  Điểm mới: Cầu Ông Đạo, Bờ Nam, Công viên Yersin, Bờ Đông Nam, Bờ Đông, Bờ Đông Bắc, Cuối hồ, Đảo nhỏ, Bờ Bắc, Sân golf, Bờ Tây Bắc. Năm điểm cũ và năm bến thuyền giữ nguyên chỗ.
  Điểm mới chọn kỹ hơn điểm cũ: cả quầy lẫn chỗ để xe nằm trên cỏ ngay sau vỉa hè (đọc lưới nhãn `stage.npz`, `labs.json` do `gen_ho.py` ghi cạnh tệp; thiếu thì bỏ qua bước này và in cảnh báo),
  cây và đèn nằm ngoài chỗ đặt quầy, cách băng ghế từ 8 m, cách điểm thuê xe khác từ 120 m. Điểm Cầu Ông Đạo có thêm điều kiện không đặt trên đảo cỏ giữa vòng xoay.
- Thứ tự sinh lại: `gen_ho.py` (ghi `ho.glb`, `world_ho.js`, `stage.npz`) rồi `benthuyen.py world_ho.js world_ho.js`. Chạy đúng thứ tự này ra lại đúng `world_ho.js` trong kho.
  Toạ độ 5 bến và 16 điểm thuê xe được ghi lại trong `_BT` của `gen_ho.py` để băng ghế tránh; điểm mới cách ghế gần nhất từ 18 m nên 94 băng ghế không đổi chỗ.

Đã thử trong máy: thuê xe máy ở điểm Công viên Yersin bằng nút trên bảng (trừ 800 xu), tải lại trang vẫn ngồi xe đúng chỗ cũ và không bị trừ tiền lần nữa; sang map Chợ vẫn có xe; sang Quảng trường thì đi bộ,
quay lại Chợ có xe; bấm Trả xe rồi tải lại thì đi bộ. Có đường từ chỗ xuất hiện tới cả 16 điểm.

## Cầu Ông Đạo (dựng lại 25.12.2026, `cau.py`)

Trước đây đoạn Trần Quốc Toản giữa hai bùng binh chỉ là đường đắp: hai bên có tường thấp chạy dích dắc theo mép vỉa hè (dò theo lưới nhãn 1 m nên gãy khúc), người đi xuyên qua được,
sau tường phía hồ còn một dải cỏ có cây, ghế và điểm check-in rồi mới tới nước, nên không ra hình cây cầu. Nay:

- **Vị trí và kích thước**: cầu dài 40 m, tim cầu ở chỗ đoạn suối chui cống trong OSM cắt qua tim đường (lý trình 58,2 m trên đoạn dài 117 m, khoảng (-791, 583)).
  Bề ngang giữ nguyên mặt đường 12 m và hai vỉa hè 3,5 m. Vị trí lấy theo OSM; hình dáng cầu (lan can con tiện, vòm cống, bể) là dựng ước lượng, không đo từ cầu thật.
- **Phía hồ**: mặt hồ ăn vào sát mép vỉa hè suốt chiều dài cầu (`plan()['inlet']`, loe thêm 7 m mỗi bên khi ra tới mặt hồ), bỏ đoạn lối dạo ven hồ nằm trong đó.
- **Phía hạ lưu**: bể tiêu năng 40 m × 13,5 m thấp hơn mặt hồ 1,2 m (`plan()['basin']`, `ho_mesh.WLEV`), vách kè đá, lan can trắng ba phía, cửa cống ở vách cuối.
  Lối lát song song bị bể cắt ngang, hai đầu có đoạn lát nối lối đó lên vỉa hè (`plan()['links']`).
- **Trên cầu**: lan can con tiện hai bên (8 nhịp mỗi bên, trụ lớn cách nhịp có đèn lồng), gờ mặt cầu, bốn trụ pin và ba vòm cống mỗi mặt đập, ba dòng tràn đổ xuống bể.
- **Cách ghép vào `gen_ho.py`**: mọi bước bố trí vật (đèn, cây, cỏ, ghế, điểm mốc) vẫn chạy trên các vùng cũ `R`, nên ngoài khu cầu không vật nào đổi chỗ. Riêng mặt đất ghi ra tệp
  dùng các vùng mới `R2` (`ho_base.regions(..., extra_water, cut_ped)`); ô lưới nay là nước (`CAUW`, 794 ô) bị chặn; cuối cùng bỏ 9 cây, 41 khóm cỏ/bụi và 1 băng ghế nằm trong vùng nước mới.
  Điểm check-in `h_ongdao` dời lên vỉa hè giữa cầu phía hồ (-787,1; 577,6).
- **Chặn đi lại**: `world_ho.js` có thêm `rails` (5 đoạn `[x0, z0, x1, z1]`: hai lan can cầu, ba cạnh lan can quanh bể); `index.html` rải vòng chặn bán kính 0,22 m mỗi 0,4 m dọc từng đoạn.
- **Thuyền**: game coi ô chặn có cao độ ≤ 1,42 m liền với bến là mặt hồ thuyền chạy được, mà ô nước lấy cao độ ô đi được gần nhất (nay là vỉa hè cầu 1,46 m thay cho bờ cỏ 1,38–1,41 m).
  Vì vậy ô nước trước cầu (`plan()['lakeside']`) được ghi không quá 1,38 m; thuyền vào được tới cách lan can chừng 3–5 m như với các bờ khác, không vào bể.
- **Băng ghế**: bước đặt quầy trong `gen_ho.py` nay dời quầy `h_xedap` khỏi chỗ đã thành nước; vị trí quầy trong game do `tools/kiot/dat_quay.py` quyết định, nên phần tránh ghế vẫn dùng điểm cũ
  (`_STK`) để 93 băng ghế còn lại không đổi chỗ.
- **Sinh lại**: `python3 decode.py`, `python3 gen_ho.py <thư mục ra>`, `python3 benthuyen.py world_ho.js world_ho.js`, rồi giữ nguyên mục `stalls` của tệp trong kho (ba quầy `h_cafe`, `h_xedap`, `h_hong`
  đã dời bằng `dat_quay.py`), cuối cùng `python3 tools/build_v.py`. Đã chạy lại đúng thứ tự này: 5 bến và 16 điểm thuê xe ra đúng như tệp trong kho.

Đã thử trong máy (Chromium, không phải điện thoại): đẩy người vào lan can ở 10 chỗ, người dừng cách tim lan can 0,6 m và không lọt ra nước; chạm để tự đi dọc vỉa hè qua hết cầu, băng sang vỉa hè bên kia,
tới điểm check-in và qua hai đoạn lát nối đều tới nơi; trong cửa nước và trong bể không đứng được; bản lưu cũ đứng ở chỗ nay là nước thì vào game ở điểm xuất phát; số ô thuyền chạy được 383.451.
