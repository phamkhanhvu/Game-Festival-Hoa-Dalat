# DalatEvent — Từ xe đẩy thành thương hiệu

Game 3D chạy trên trình duyệt: kinh doanh quầy hàng trên Quảng trường Lâm Viên, Đà Lạt.

- `index.html`: toàn bộ luật chơi và giao diện
- `world.js`: lưới độ cao, vùng đi được và vị trí quầy, tem, cây, đèn (nướng từ mô hình quảng trường)
- `model.glb`: quảng trường
- `nv.bin` + `nv.js`: bộ nhân vật dùng chung cho người chơi, người đi đường, người bán, người chơi khác (xem mục Nhân vật)
- `decor.json`: cây, hoa, đèn đường, xe cộ; `music/`: các bài hát sân khấu
- `cayhoa.glb`: 10 cây và 10 khóm hoa Đà Lạt (mai anh đào, phượng tím, mimosa, thông, cẩm tú cầu, dã quỳ, lavender…) thay cho cây và một phần thảm hoa cũ trên cả bốn bản đồ; cách nén và quy tắc rải ở `tools/mau3d/README.md`
- `sankhau1.glb` … `sankhau4.glb`: 4 mẫu sân khấu ở Quảng trường Lâm Viên (Cung điện hoa Victorian, Bản giao hưởng rừng thông, Pha lê ngàn hoa, Dã quỳ bừng sáng). Mỗi ngày game dùng một mẫu, xoay vòng theo ngày, và chỉ tải mẫu của hôm đó; thêm `?sk=1…4` vào địa chỉ để xem từng mẫu, `?sk=0` để dùng sân khấu dựng bằng mã như trước. Màn LED do game vẽ (tên nhạc hội, bài đang diễn, tên mẫu sân khấu). Cách nén ở `tools/mau3d/README.md`
- `nhanvat.glb`: 10 nhân vật Đà Lạt có khung xương (chủ quán cà phê, cô gái bán hoa, nông dân trồng dâu, du khách, nghệ sĩ acoustic, cô bán bánh mì, anh giao hàng, nữ họa sĩ, hướng dẫn viên, MC Festival Hoa). Họ đi dạo quanh các điểm quen trên từng bản đồ (lại gần thì đứng lại quay ra chào), còn MC và nghệ sĩ acoustic đứng trên sân khấu; bộ nhân vật tuỳ biến `nv.bin` vẫn dùng cho người chơi, người đi đường, người bán. Cách nén và bảng vị trí ở `tools/mau3d/README.md`
- `kiot.glb`: 10 mẫu kiot dùng cho quầy bán hàng (bậc 1 đến 7 theo giá) và gian thương hiệu Bạc, Vàng, Kim Cương (mẫu 8, 9, 10) trên cả bốn bản đồ; cách dựng, bảng bậc và quy tắc bố trí "rẻ thì nhiều, đắt thì ít và ở chỗ VIP" ở `tools/kiot/README.md`
- `kiotdeco.glb`, `ui/kiotdeco.webp`: 20 món trang trí quầy (mẫu 3D và ảnh biểu tượng) do chủ dự án cung cấp; xem "20 món trang trí quầy" bên dưới.
- `lib/gsap.min.js`: GSAP 3.12.5, hiệu ứng giao diện (xu bay vào ví, lên cấp, mở quầy, pháo giấy)
- `lib/bloom.js`: bộ hậu kỳ three.js r128 (EffectComposer + UnrealBloomPass), chỉ tải khi trời tối và đồ họa Cao; thêm `?nobloom` vào địa chỉ để tắt

Âm thanh hiệu ứng và âm thanh môi trường (gió, sóng hồ, mưa, chim, dế) tổng hợp bằng Web Audio ngay trong `index.html`, không có file âm thanh riêng.

## Màn hình tải
Khi vào game, màn hình tải (`LOAD` trong `index.html`, khối `#kiot-load`) che kín trò chơi. Giao diện theo mẫu của chủ dự án: ảnh bìa ngang `cover.webp`, ảnh bìa dọc `portrait.webp` (tự đổi khi xoay máy) và thanh tiến độ vàng; dòng chữ ghi rõ đang tải phần nào (bản đồ, nhân vật, kiot, cây cối và xe cộ, dựng cảnh). Thanh tiến độ tính theo dung lượng từng phần. Tải đủ, vẽ thử xong một khung hình thì mới đóng và cho chơi; phần phụ tải lỗi thì chạy tiếp bằng hình thay thế, riêng bản đồ lỗi thì báo và có nút Tải lại; mạng đứng quá 20 giây thì hiện lời nhắc. Thêm phần tải mới: `LOAD.add(k, 'Đang tải …', MB)` rồi gọi `LOAD.part(k, tỉ lệ)` và `LOAD.done(k)`.

## Nhân vật
Mọi nhân vật lấy từ một bộ low-poly thống nhất: lưới thân, tóc và chuyển động (đứng, đi, chạy, nhảy, cúi nhặt, reo mừng, bê đồ) của Quaternius, Ultimate Animated Character Pack, giấy phép CC0 1.0; trang phục Đà Lạt (áo len, áo khoác dạ, áo dài, thổ cẩm K'Ho, mũ len, mũ nồi, nón lá, khăn len, gùi hoa...) do `tools/nhan-vat/build_nv.py` dựng thêm. Người chơi đổi trang phục, tóc, mũ, phụ kiện và màu trong Cài Đặt → Nhân vật (miễn phí); ngoại hình lưu trong tiến trình (`S.look`) và người chơi khác nhìn thấy đúng ngoại hình đó. Chi tiết, nguồn tệp và cách dựng lại trong `tools/nhan-vat/README.md`.

## Bản đồ Hồ Xuân Hương (`?map=ho`)
Một vòng hồ dài khoảng 5 km theo địa hình thật: `ho.glb` + `world_ho.js`, sinh bằng `tools/map-ho/gen_ho.py`. Hình hồ, mạng đường, tên đường, đường bao nhà, sân golf, công viên lấy từ OpenStreetMap (© OpenStreetMap contributors, giấy phép ODbL); cao độ từ lưới SRTM 50 m; mặt đứng nhà, nhà lấp dọc phố và dáng các công trình mốc là dựng ước lượng. Chi tiết trong `tools/map-ho/README.md`.

Bốn map nối nhau bằng cổng dịch chuyển (bước vào cổng thì chọn nơi đến): `index.html` (Quảng trường Lâm Viên), `index.html?map=cho`, `index.html?map=ho`, `index.html?map=farm`.

## Nông trại trong mơ (`?map=farm`)
Map tự dựng: `farm.glb` + `world_farm.js`, sinh bằng `tools/map-farm/gen_farm.py`. Người chơi gieo hạt trên các luống, tưới nước, bón phân, bắt sâu, thu hoạch vào kho; nông sản bày lên Quầy Nông Sản bán cho khách, giao theo đơn hàng, bán sỉ, hoặc nhập miễn phí cho các quầy cùng loại ở ba map kia. Xu kiếm được dùng nâng cấp nông trại (thêm luống, mở giống mới) và xây giếng, bù nhìn, nhà kính, tưới phun. Cây lớn theo giờ thật kể cả khi thoát game. Nút Nông Trại trên menu mở bảng quản lý ở mọi map. Chi tiết trong `tools/map-farm/README.md`.

## Bản đồ Chợ Đà Lạt
Mạng đường và đường bao nhà khu Chợ Đà Lạt – Khu Hòa Bình lấy từ OpenStreetMap (© OpenStreetMap contributors, giấy phép ODbL). Cao độ, mặt đứng nhà và các dãy nhà phố lấp thêm là dựng ước lượng.

Khu cầu thang chợ (bậc thang sáu nhịp, cây bách tán, toà nhà trắng đầu cong có sân thượng, cửa hàng đặc sản, hàng liễu, dãy khách sạn và tháp viễn thông phía trên) dựng chi tiết theo ảnh thực tế do chủ dự án cung cấp. Công cụ dựng nằm ở `tools/map-cho/`.

Cầu đi bộ từ Khu Hòa Bình vào tầng trên chợ (mặt cầu lát gạch, lan can trắng, cột đèn, cửa chợ mái bạt sọc xanh trắng, cầu thang trắng hai nhịp lên sân thượng, nhà sân thượng cửa vòm) cũng dựng theo ảnh thực tế. Người chơi đi được trên cầu, lên thang ra sân thượng, và đi dưới gầm cầu; phần này dùng tầng đi bộ thứ hai (`decks` trong `world_cho.js`).

Khu đầu cầu phía Khu Hòa Bình (nhà xám cũ ba tầng, ki-ốt, đảo cây bách, sân nhựa trước cầu, bồn hoa và đèn cầu trắng dọc cầu, băng lam và tường tấm bê tông của khối rạp Hòa Bình) dựng theo ảnh chụp góc nhìn đường phố do chủ dự án cung cấp. Biển hiệu là chữ chung (TIỆM ẢNH, CÀ PHÊ, KI-ỐT SỐ 1, BÃI ĐẬU XE). Trên toàn bản đồ Chợ, lề chỉ là một viền hẹp ôm chân công trình; phần còn lại giữa đường và nhà là mặt đường nhựa (trừ khu cầu thang chợ đã lát riêng).

**Mặt đường Khu Hòa Bình (26.12.2026).** Dải mặt đường của mô hình gốc nằm cao hơn địa hình 22 cm; quanh Rạp Hòa Bình nền cũng màu nhựa nên dải đường lộ ra thành tấm nổi có vệt bóng, cộng thêm các tấm vá góc ngã rẽ bị lật mặt (mảng sọc) và các dải chồng nhau ở ngã rẽ. `tools/map-cho/hoabinh.py` nâng địa hình trong khu này lên trùm mép dải đường 1 cm, vuốt chỗ dải đè lên dải, lật lại tấm lật mặt, cắt phần mặt nhựa nằm dưới mặt khác và đưa nền quanh đường về một màu nhựa. Chi tiết và số đo: `tools/map-cho/README.md`. Phần còn lại của bản đồ chưa sửa.

## Minigame vật lý (`minigame.js`)
Vật lý dùng Rapier 0.14 (`lib/rapier.es.js`, giấy phép Apache-2.0 trong `lib/rapier-LICENSE.txt`), chỉ tải khi bắt đầu chơi. Mỗi trò có 3 lượt có thưởng mỗi ngày (`S.mg`), chơi thêm vẫn được nhưng không thưởng.
- **Ném Lon Chợ Đêm** (map Chợ): quầy đặt cạnh Xiên Nướng Chợ Đêm. Vuốt lên để ném; hướng vuốt chọn trái phải, độ dài vuốt chọn độ cao. 3 vòng, mỗi vòng 3 bóng; lon rơi khỏi bàn hoặc nằm lăn ra được 10 điểm, sạch bàn được thưởng thêm.
- **Đua Xe Đẩy Bờ Hồ** (map Hồ): cổng xuất phát trên đường ven hồ gần chỗ xuất hiện. 1 km, cổng mỗi 100 m; cọc, thùng gỗ, cuộn rơm văng theo vật lý và làm xe chậm lại; đụng xe máy, ô tô thì bật lại; mỗi bông dã quỳ nhặt được trừ 1 giây.

## Bố cục giao diện trên điện thoại (sắp lại 25.12.2026)
- **Cột trái** (`.lstack`): Nhiệm vụ, Truy tìm, Sự kiện hấp dẫn rồi tới bảng thông báo (`#ctx`: quầy, gian, sân khấu, bến thuyền, điểm thuê xe…) xếp nối nhau từ trên xuống, nên không bao giờ chồng lên nhau dù chữ dài mấy dòng. Màn hình dọc: bảng thông báo rộng 16,5rem nằm ngay dưới nút Sự kiện, dài quá chỗ trống phía trên cần điều khiển thì cuộn bên trong. Xoay ngang: cột trái không đủ cao nên bảng thông báo đứng giữa mép dưới.
- **Cột nút bên phải** thu nhỏ (biểu tượng 2,35rem, chữ 0,84rem). Nút **Tài khoản / Đăng nhập** (`#btnAcct`) nằm ngay trên Vé Số: chưa đăng nhập ghi "Đăng nhập", đã đăng nhập ghi "Tài khoản" kèm dấu tích xanh; bấm mở bảng Tài khoản (`acctHtml`, dùng chung với Cài đặt). Bản không có Firebase (khung xem thử) thì ẩn nút. Dải chữ chạy không còn nút "Đăng ký / Đăng nhập".
- **Lời nhắn nổi** (`.toasts`) ở màn hình dọc dời xuống ngay trên cần điều khiển (chỗ cũ của bảng thông báo) để không đè lên cột trái.
- **Máy quay** lùi ra 30%: khoảng cách 11,7 (dọc) và 9,75 (ngang), trước là 9 và 7,5. `CAM_BARS` là danh sách tấm chắn treo cao mà lưới cao độ không biết; hiện có biển cổng nông trại, nằm ngay sau lưng chỗ xuất hiện: tia nhìn cắt qua thì máy quay dừng trước tấm biển.
  Quầy và gian thương hiệu (ô chặn `RECTP` có ghi cao độ nóc `top`) nay cũng chắn máy quay (`camRects`): ô ở xa thì máy quay ngẩng vừa đủ vượt mép mái, ô ở gần thì máy quay dừng phía trước ô, đứng sát vách thì nhìn từ trên đầu xuống. Trước đó máy quay chui vào trong mái. Thử 1.800 chỗ đứng × hướng nhìn ngẫu nhiên ở Quảng trường và ở Chợ: số lần tia nhìn xuyên qua quầy từ 32 xuống 0, các trường hợp khác gần như không đổi.

## 20 món trang trí quầy (27.12.2026)

Chủ dự án gửi gói "Trang trí gian hàng — KIOT / DalatEvent": 20 mẫu 3D (GLB tô màu theo đỉnh) kèm 20 ảnh biểu tượng, chia 4 nhóm. Gói này thay cho 6 phụ kiện vẽ bằng khối trước đây của quầy bán hàng, và cũng là bộ đồ của gian thương hiệu, ki-ốt (xem "Gian thương hiệu" ở cuối mục).

| Nhóm | Món (giá) |
|---|---|
| Cây và hoa | Cẩm tú cầu (3.000 xu), Cúc trắng (3.000), Chậu dâu tây (3.500), Thông Giáng sinh (6.000), Oải hương (4.000) |
| Trước quầy | Gấu khăn xanh (15 kim cương), Bảng menu (4.000), Thảm hoa cúc (2.000), Ghế gỗ (5.000), Biển chỉ đường (4.500) |
| Treo mái | Đèn cổ (6.000), Đèn lồng (5.000), Dây cờ (3.500), Dây đèn (8.000), Giỏ hoa treo (5.500) |
| Trên quầy | Giỏ dâu (2.500), Khay sữa chua (3.000), Chuông bàn (2.000), Bình mai anh đào (7.000), Phố núi mini (12.000) |

- **Giữ đồ đã mua.** Sáu món cũ giữ nguyên mã và giá (`hoa`, `tham`, `menu`, `denlong`, `daylight`, `gau`) và nay vẽ bằng mẫu mới tương ứng (Cẩm tú cầu, Thảm hoa cúc, Bảng menu, Đèn lồng, Dây đèn, Gấu khăn xanh), nên bản lưu cũ không cần chuyển đổi: món đang bày vẫn bày, món đang cất vẫn cất. Giá 14 món mới do người làm đặt trong khoảng giá cũ; đổi ở `DC_ACC`.
- **Lợi ích không đổi.** Mỗi món đang bày +5% giá bán, tối đa +20% (`DC_BONUS_MAX = 4`) dù bày nhiều hơn; mua, cất đi, bày ra như trước (`dcAct`).
- **Mỗi món một chỗ** (`dcPlan`): bày bao nhiêu món cùng lúc cũng không chồng nhau. Cây và hoa đứng dọc hai bên bệ quầy; gấu và bảng menu ở hai góc trước, thảm giữa lối khách đứng, ghế và biển chỉ đường lùi ra hai phía; đồ treo bám mép dưới của mái đón (dây cờ, dây đèn nối đủ đoạn cho kín bề ngang mái; giỏ hoa lệch trái để không che người bán); đồ trên quầy đặt vào năm chỗ trống đã đo trên mặt quầy của từng mẫu (bảng `DC_K`: bệ dưới chân và năm chỗ trống của 10 mẫu kiot, đo bằng `tools/kiot/do_trangtri.py`; `dcDims` đổi ra bộ mốc theo đơn vị của game). Đồ treo và đồ trên quầy thu nhỏ cho vừa quầy; đồ đặt đất phóng theo cỡ kiot.
- **Vẽ nhẹ.** `tools/kiot/build_trangtri.mjs` gộp 20 tệp gốc (`tools/kiot/trangtri/`, 53.112 tam giác, 1,4 MB) thành `kiotdeco.glb` (24.440 tam giác, 0,4 MB; toạ độ 16 bit, giữ pháp tuyến gốc). Trong game, các món đang bày của một quầy được gộp thành một lưới (`decoBake`), cộng một lưới nhỏ cho phần tự sáng của Đèn cổ, Đèn lồng, Dây đèn (sáng rõ về đêm cùng với bóng đèn cột). Tệp tải ở nền sau màn hình tải; chưa tải xong thì quầy chưa hiện đồ trang trí, tải xong tự dựng lại. Mỗi lần dựng lại quầy, lưới đồ trang trí và tấm bảng tên cũ được giải phóng.
- **Ảnh biểu tượng** `ui/kiotdeco.webp` (5 cột × 4 hàng, ô 160 px) ghép từ 20 ảnh của gói bằng `tools/kiot/make_icons.py`; ô thứ n là món số n + 1 (`dcIco`).
- **Màn Trang trí kiot**: khay đồ có các nhóm (nhãn nhóm ghi số món đang bày), mỗi nhóm 5 món có ảnh vừa một hàng; món đang cất hiện mờ. Nút **Tên, màu** tách riêng dưới ô xu (mở bảng đổi tên biển, màu dù, màu biển). Ở màn dọc, bảng tên màn hình nằm dưới ô xu (ô xu hàng chục triệu xu từng đè lên bảng tên). Bảng "Trang Trí Quầy" cũ cũng liệt kê 20 món theo nhóm, có ảnh.
- **Gian thương hiệu và ki-ốt** (`BD_ITEMS`, 23 món, 5 nhóm): cùng 20 mẫu với quầy, giá của gian (`BD_COST`, 15.000 đến 60.000 xu; gấu 30 kim cương), cộng nhóm **Thương hiệu** gồm Standee, Chùm bóng bay, Màn hình LED (in tên và màu thương hiệu nên vẫn vẽ riêng). Bảy món cũ giữ mã và giá; bốn món có mẫu tương ứng nay vẽ bằng mẫu mới (Bồn hoa thành Cẩm tú cầu, Thảm đỏ thành Thảm hoa cúc, Dây đèn mái thành Dây đèn, Linh vật gấu thành Gấu khăn xanh). Vẫn +5% thu nhập mỗi món, tối đa +30%. Chỗ đặt dùng chung `dcPlan` với số đo của ba mẫu kiot 8, 9, 10 (`DC_K`): đồ treo bám dưới bảng tên thương hiệu để không che tên, dây đèn chạy trên mép bảng tên; standee đứng chếch phía trước bên trái, màn hình LED đứng bên trái sau hàng chậu cây (trước đây lọt vào trong thân kiot), bóng bay ở hai góc mái. Ki-ốt nhỏ trong dãy (`BD_KIOSK`) không có chỗ hai bên nên đồ đặt đất xếp thành ba hàng trước quầy, cỡ 0,7 lần.
- **Danh sách đang bày ghi lên máy chủ** (trường `dc` của bản ghi gian, luật hiện có giới hạn 80 ký tự, **không đổi luật**): bảy món cũ giữ mã chữ, món mới ghi bằng số mẫu (`bdCode`, `bdUncode`); bày đủ 23 món là 75 ký tự. Bản game cũ đọc danh sách mới bỏ qua các số, vẫn hiện bảy món cũ.
- Thử trong máy (bộ thử ngoài kho mã): 20 bước về đồ trang trí quầy trên bốn bản đồ (mua, cất, bày, bản lưu cũ, đủ 20 món trên cả 7 mẫu quầy không chồng nhau, dựng lại nhiều lần không rò bộ nhớ, xe đẩy của người chơi); 17 bước về đồ của gian qua Firebase giả với luật thật (bản ghi cũ của người khác, bản lưu cũ của mình, mua, cất, bày đủ 23 món, luật nhận danh sách); ảnh chụp cả 10 mẫu kiot và ki-ốt nhỏ, màn trang trí dọc 393×852 và ngang 852×393. Chưa thử trên iPhone thật.

## Gara phố núi: 8 ô tô cho thuê (30.12.2026)

Mẫu, tên, giá do chủ dự án cung cấp (gói KIOT_8_Xe). `tools/mau3d/build_xe.mjs` nén 8 mẫu 6 MB thành `xe.glb` 0,8 MB (tải sau khi vào game); ảnh `ui/xe/0..7.webp`. Mẫu gốc 6 MB (`tools/mau3d/src/xe/*.glb`) không đưa vào kho.

- Thuê ở điểm thuê xe của bản đồ Hồ (16) và Chợ (3; điểm Chợ đêm nằm trong hẻm nên không có ô tô). Danh sách, giá, tốc độ: `XE_CARS`; thời gian: `XE_MIN` = 15 phút, đếm theo giờ máy chủ kể cả khi rời game (`S.ride.end`). Trả sớm không hoàn xu, hết giờ xe tự về gara.
- Lái: `xeStep`, `xeMove` xét cả thân xe (`xeBad`), chạy ở mọi chỗ đủ rộng, không lên tầng trên; chạm để tự chạy dùng đường riêng (`xePath`). Bản đồ chưa đánh dấu riêng lòng đường.
- Người chơi khác thấy đúng mẫu xe qua trường `v` của `presence` (không đổi luật Firebase).

## Nhịp kiếm tiền (28.12.2026)

Mục tiêu của chủ dự án: chơi đều khoảng 2 tuần mới thuê được gian VIP (Kim Cương). Chạy lại mô phỏng: `python3 tools/kinh-te/mo_phong.py 60 1.65 20000 9000`.

- **Doanh thu trong ngày** (`ecoPay`, `S.eco`): mỗi ngày kiếm trọn giá tối đa `20.000 + 9.000 × cấp` xu tiền lời; quá mức chỉ lời 10%, thêm tối đa 15% mức ngày. Tiền vốn luôn được hoàn đủ. Không tính nhiệm vụ, thành tựu, quà ngày, câu đố, gian thương hiệu.
- **Gian** (`BOOTH_TIER`): Ki-ốt 150.000, Bạc 400.000, Vàng 1.000.000, Kim Cương 2.500.000 xu; thu nhập 100 / 280 / 700 / 1.700 xu mỗi phút, tối đa 60 phút mỗi ngày.
- **Kim cương** từ khách, hộp quà, đơn nông trại, pha chế: tối đa 15 mỗi ngày. Đổi 10 kim cương lấy 2.000 xu, 5 lượt mỗi ngày.
- Quầy lên cấp tăng giá 15% (trước 22%), khách thưa hơn khi có nhiều quầy; EXP cần để lên cấp `60 × cấp^1,65`.
- Nhiệm vụ tìm đồ mỗi ngày (`NQ_DAY`): Khó 20, Rất khó 10, Huyền thoại 5 lượt; tổng vẫn 100.

## Nhiệm vụ tìm đồ (28.12.2026)

150 nhiệm vụ của chủ dự án (`tools/nhiem-vu/150_Nhiem_vu.csv`). `gen_nq.py` kiểm tra bảng rồi sinh `nq_data.js` (hai mảng `NQ_L`, `NQ_Q` trong `index.html`). Mã game: khối `NQ` trước khối KIOT-UI.

- **NPC**: bạn áo cam cầm bóng bay (`WORLD.balloon`, có ở cả bốn bản đồ). Mỗi lần mời 5 việc, mỗi độ khó một; ưu tiên việc làm ít lần nhất. Mỗi lúc theo một việc, mỗi ngày trả tối đa `NQ_MAX` = 100 (theo ngày trên máy, giờ máy chủ nếu có).
- **Rải đồ** (`nqScatter`): ngẫu nhiên quanh NPC theo số khu trong bảng; khó hơn thì xa hơn (`NQ_FAR` 55–320 m). Chỉ đặt chỗ đi bộ tới được, tránh đường xe, quầy, cổng. Dễ: chấm đúng chỗ trên bản đồ nhỏ; từ Vừa trở lên chỉ khoanh vòng (`NQ_R` 13–30 m).
- **Thưởng**: xu, kim cương theo bảng, thêm 8–70 EXP; Rất khó cho huy hiệu, Huyền thoại cho kỷ vật, xem ở Bộ sưu tập (60 món, chỉ để sưu tầm).
- Lưu trong `S.nq` cùng tiến trình người chơi; không đổi luật Firebase.

## An và Mai: nhân vật chơi có dáng đi bộ riêng (27.12.2026)

Chủ dự án gửi gói "AN VÀ MAI • ĐỨNG NGHỈ VÀ ĐI BỘ" (2 nhân vật × 3 bộ đồ Cà phê, Đồi thông, Dạo phố; khung 17 xương; đoạn Idle, Start, Walk, Stop). Sáu bộ này đứng đầu màn Chọn nhân vật; người mới được chọn sẵn An · Cà phê; ngoại hình người chơi cũ giữ nguyên.

- `anmai.bin` dựng bằng `tools/mau3d/build_anmai.mjs` (mẫu gốc 50–65 nghìn tam giác, bản game 14–17 nghìn). Tệp GLB gốc (13 MB) không đưa vào kho; muốn dựng lại thì chép vào `tools/mau3d/src/anmai/`.
- `nv.js` (`NV.loadAM`, `NV.AM`): mỗi bộ là một "thân" nối vào cuối `NV.LIST.body`, nên mã ngoại hình cũ không đổi và người chơi khác thấy được qua mạng như thường.
- **Đổi đồ**: màn Chọn nhân vật có mục Tóc, Áo, Quần/váy, Giày, Phụ kiện; mỗi mục lấy món của một trong ba bộ (phụ kiện có thêm Không đeo). `anmai.bin` ghi khoảng đỉnh của từng món (`pieces`), `amGet` ghép lưới theo cách phối. Mã ngoại hình dùng lại ô màu tóc, áo, quần, giày, mũ (`AM_SLOT`): 0 = theo bộ, 1–3 = món của bộ thứ mấy, phụ kiện 4 = không đeo.
- **Ngồi xe** (`Char.seat`, `ridePose`): hông đặt đúng yên, tay chân tính theo tay lái, bàn đạp, sàn xe; bàn đạp xe đạp quay thật theo nhịp đạp.
- Idle và Walk là chuyển động gốc. Gói không có chạy, nhảy, bê đồ, reo mừng, cúi, nên các đoạn đó được chuyển từ bộ nhân vật chung sang khung 17 xương lúc nạp. Start, Stop không dùng: game trộn Idle và Walk như hướng dẫn trong gói.
- Váy, tạp dề, ống quần có bộ trọng số thứ hai (vạt bám theo chân, gối gập) dùng khi chạy, nhảy, ngồi xe. Váy dài của Mai · Cà phê giữ morph của gói khi đứng, đi; bước chạy ngắn lại một nửa.
- `animPerson`: An, Mai đi thường dùng Walk, bấm nút Chạy mới dùng Run, đẩy cần nhẹ thì bước chậm. Tốc độ di chuyển trong game không đổi. Nhân vật cũ như trước.

## Màn chơi dọc theo gói giao diện (27.12.2026)

Chủ dự án gửi gói "KIOT DalatEvent • Giao diện chơi dọc • 941 × 1672" (ảnh mẫu, 16 ảnh cắt rời, bảng toạ độ). Màn chơi **khi cầm dọc** (`@media (max-aspect-ratio: 1/1)`) dựng lại theo gói đó; **màn ngang giữ nguyên**. Chỉ đổi giao diện, không đổi cách chơi. Mã nằm trong khối `KIOT-UI-CSS` (phần "màn chơi dọc") và `KIOT-UI-JS` (`khud`, `kmRender`).

- **Tỉ lệ**: mọi cỡ và vị trí tính theo `--m` = 1 px của ảnh mẫu (`min(100vw, 62vh) / 941`), lấy đúng số trong bảng toạ độ của gói. Phần trên bám mép trên, phần dưới bám mép dưới (có cộng vùng an toàn của máy), nên máy dài hơn ảnh mẫu thì khoảng giữa rộng ra.
- **Dựng bằng mã**: thẻ người chơi (ảnh đại diện, sao cấp, tên, hai thanh), ô xu, ô kim cương, dòng nhiệm vụ, bản đồ nhỏ, cần điều khiển, nhãn nổi trên quầy; vì tên, số, bản đồ thay đổi liên tục còn ảnh trong gói có chữ số vẽ sẵn.
- **Dùng ảnh của gói**: bốn nút dưới đáy (Bản đồ, Kho, Nhiệm vụ, Cửa hàng), ba nút Chạy, Nhảy, Chụp, hộp quà, nút menu; ghép vào một tệp `ui/hud.webp` bằng `tools/ui/make_hud.py` (xoá chấm đỏ vẽ sẵn trên hộp quà, game tự hiện chấm khi có quà). Nút Đẩy xe không có trong gói nên vẫn vẽ bằng mã.
- **Bỏ khỏi màn chính (màn dọc)**: dải chữ chạy trên cùng, cột nút bên phải, ô Truy tìm, ô Sự kiện hấp dẫn. Tất cả vào **bảng Menu** (nút bốn ô dưới bản đồ nhỏ, bảng `kmenu`): Thành tựu, Xếp hạng, Tài khoản (hoặc Đăng nhập), Vé số, Phúc lợi, Nông trại, Quầy, Cài đặt, Sự kiện, Truy tìm; bên dưới là các dòng tin của dải chữ chạy (giờ, nút đổi ngày đêm, thời tiết, đấu giá, trạng thái lưu), bấm được như cũ. **Hộp quà** mở Phúc lợi. Chấm đỏ: hộp quà theo Phúc lợi; nút menu theo Thành tựu và Nông trại.
- **Dòng nhiệm vụ**: một dòng (tên nhiệm vụ + tiến độ, tối đa hai dòng chữ nhỏ), "Nhận thưởng nhiệm vụ" khi đủ, "Đã xong nhiệm vụ" khi hết chuỗi. Chạm cả dòng = bấm nút › cũ (xem gợi ý hoặc nhận thưởng).
- **Nhãn nổi** trên quầy, cổng dịch chuyển, người bán vé số (`.lbl.tag`): ô xanh lá viền vàng có mũi nhọn; đổi ở cả màn ngang.
- **Số**: ngăn hàng nghìn bằng dấu chấm (29.848.401) như ảnh mẫu, ở mọi chỗ trong game (`fmt`), kể cả vài câu chữ viết sẵn.
- Thử trong máy (bộ thử ngoài kho mã): màn dọc 393×852 trên bốn bản đồ, 25 bước mỗi bản đồ (nông trại 21): đúng vị trí theo bảng toạ độ, không phần nào đè nhau hay tràn màn hình, nút dùng ảnh của gói, nhiệm vụ ba trạng thái, hộp quà, từng mục của bảng Menu, đổi ngày đêm, ô số người online, chấm đỏ; màn ngang 852×393 6 bước (giữ như cũ); ảnh chụp ở 360×640, 393×659, 430×932, 768×1024. Chưa thử trên iPhone thật.

## Giao diện KIOT theo ảnh mẫu (27.12.2026)

Chủ dự án gửi 9 ảnh mẫu giao diện "KIOT DalatEvent" (mở đầu, chọn nhân vật, cửa hàng kiot, màn hình chính, trang trí kiot; bản dọc và ngang) và chọn làm ba phần: **mở đầu + chọn nhân vật**, **màn hình chính**, **trang trí kiot**; cách làm: **dựng bằng mã, ảnh làm nền**; **chỉ đổi giao diện**, giữ nguyên quầy, giá, nhân vật, đồ trang trí. Phần "Cửa hàng kiot" chưa làm. Mã nằm trong `index.html` giữa các mốc `KIOT-UI-CSS`, `KIOT-UI-HTML`, `KIOT-UI-STATE`, `KIOT-UI-JS`.

- **Bộ kiểu chung**: nút bầu xanh lá, kem, gỗ (`.kb`), nút tròn gỗ (`.kround`), bảng tên gỗ (`.kboard`), thẻ kem viền gỗ (`.kcard`); chữ Baloo 2 có viền. Hình lá, hoa, mũi tên, xu, sao và bốn hình của nút chính là SVG vẽ trong trang (`#k-…`).
- **Ảnh nền** `ui/start_p.webp`, `ui/start_l.webp`, `ui/char_p.webp`, `ui/char_l.webp` làm từ ảnh mẫu bằng `tools/ui/make_bg.py` (ảnh mở đầu chỉ nén lại; ảnh chọn nhân vật làm nhoè nút quay lại vẽ sẵn). Ảnh đứng trong một "sân" (`.kst`) cao bằng màn hình, giữ tỉ lệ ảnh, canh giữa: màn hình hẹp hơn thì cắt hai mép, rộng hơn thì hai bên là ảnh đó làm nhoè. Nút và bảng thật đặt theo phần trăm của sân, **che đúng lên** nút, nhân vật, bục, mũi tên, hàng chân dung vẽ sẵn trong ảnh; cỡ chữ tính theo `--u` (1% chiều cao sân, `--sh` do `kuiSize` đặt). Đổi ảnh nền thì phải đo lại các toạ độ phần trăm trong CSS.
- **Màn mở đầu** (`#kstart`, `KS`): hiện ngay dưới màn hình tải. Chưa đăng nhập: Đăng nhập, Đăng ký (bảng email, mật khẩu, tài khoản Google, quên mật khẩu; lỗi báo ngay trong bảng), Chơi thử. Đã đăng nhập: Vào chơi, Đổi tài khoản, Chọn nhân vật. Bản không có Firebase (khung xem thử): Vào chơi, Chọn nhân vật, Âm thanh. Luôn đủ ba nút vì ảnh nền có ba nút vẽ sẵn cần che. Chỉ hiện **một lần mỗi phiên trình duyệt** (`sessionStorage.kiotIn`), vì đổi bản đồ là tải lại trang; địa chỉ có `nc=` thì bỏ qua. Trong lúc màn mở đầu hoặc màn chọn nhân vật đang mở, vòng lặp game tạm dừng (`frame`). Đăng nhập xong mà tiến trình trên tài khoản mới hơn thì trang tải lại (như cũ) và vào thẳng game.
- **Màn chọn nhân vật** (`#kchar`, `KC`): cùng dữ liệu với bảng cũ (10 trang phục, tóc, mũ, phụ kiện, màu của `nv.js`), trình bày theo mẫu: nhân vật 3D thật đứng trên bục trong khung vòm, mũi tên đổi trang phục, bảng gỗ có thẻ Trang phục (ảnh chân dung từng bộ, vẽ bằng chính khung 3D đó), Tóc, Mũ, Phụ kiện, Màu, nút Ngẫu nhiên, nút Chọn. Thay đổi chỉ lưu khi bấm Chọn; quay lại thì bỏ. Người mới (`S.flags.look` chưa có) đi qua màn này trước khi vào game; trong game mở từ Cài đặt → Nhân vật → Đổi. Bảng `look` cũ còn trong mã nhưng không còn lối vào.
- **Màn hình chính**: bảng xanh lá đậm viền vàng, chữ kem, nút hành động gỗ tròn, ô xu xanh có nút cộng, ngôi sao cấp trên ảnh nhân vật (`#hStar`), bảng (modal) khung gỗ. Đổi chủ yếu qua biến màu (`--panel`, `--panel-solid`, `--edge`) nên bố cục chốt ngày 25.12 giữ nguyên; nông trại vẫn dùng kính nâu riêng. **Bốn nút chính** ở mép dưới (`.kdock`): Bản đồ (bảng mới `map`: đi nhanh tới ba bản đồ kia bằng `portalGo`), Kho (bảng Túi đồ cũ), Nhiệm vụ (bảng Sổ Tay cũ), Cửa hàng. Vì vậy nút Sổ Tay, Cửa Hàng ở cột phải và nút Túi tròn bị ẩn (chỉ ẩn bằng CSS); màn dọc dời cần điều khiển và nút hành động lên trên hàng nút này; màn ngang hẹp (dưới 800px) bốn nút chỉ còn hình.
- **Màn trang trí kiot** (`#kdeco`, `KD`): không dùng ảnh nền mà dùng cảnh 3D thật: máy quay rời nhân vật, xoay quanh quầy hoặc gian của người chơi (`kdCamera`, gọi từ `updateCamera`), kéo ngang hoặc bấm mũi tên để xoay; khay đồ dưới đáy (phụ kiện quầy `DC_ACC` hoặc đồ gian `BD_ITEMS`, giá như cũ), chạm một món để xem rồi mới Mua, Bày ra, Cất đi; đồ hiện ngay trên quầy thật. Phụ kiện của quầy cũng cất đi, bày ra lại được như đồ của gian (27.12, sau khi chủ dự án hỏi cách thu trang trí vào): `dc.acc` là món đang bày, `dc.keep` là món đã mua đang cất (không vẽ, không cộng +5% giá bán), hành động `dct`; bảng Trang Trí Quầy cũ cũng có nút Cất đi, Bày ra. Nút Nâng cấp (quầy), nút Tên, màu (mở bảng cũ), nút Lưu. Mở từ nút Trang trí ở bảng thông báo của quầy, gian và từ bảng Quầy Hàng Của Tôi, Thương Hiệu; không có quầy hay gian trên bản đồ đang chơi thì mở bảng cũ.
- Thử trong máy (bộ thử ngoài kho mã): luồng mở đầu, đăng nhập, chọn nhân vật, bốn nút chính qua Firebase giả 23 bước; màn trang trí 14 bước trên Quảng trường và Chợ; ảnh chụp cỡ iPhone dọc 393×852 và ngang 852×393, 667×375; các bộ thử thuê gian, đấu giá, kiot, nhân vật đi dạo, sân khấu chạy lại không lỗi. Chưa thử trên iPhone thật, chưa thử đăng nhập bằng tài khoản thật ở màn mở đầu.

## Thuê gian theo tháng và đấu giá (25.12.2026)

Gian thương hiệu (Bạc, Vàng, Kim Cương) và ki-ốt không còn mua đứt hay bị giành lại với giá gấp rưỡi. Luật mới:

- **Thuê 30 ngày** tính từ lúc thuê (`LEASE_MS`, trường `s` của bản ghi `booths/{sự kiện}/{gian}`, giờ máy chủ). Gian trống thuê với giá gốc của hạng gian. Trong kỳ thuê không ai lấy được gian.
- **Hết hạn thì đấu giá 24 giờ** (`AUCT_MS`). Ai đủ cấp đều trả giá được, kể cả người vừa hết hạn. Giá khởi điểm là giá gốc; mỗi lần trả phải cao hơn giá đang dẫn ít nhất 5%, làm tròn lên 10.000 xu (`minBid`). Trả giá phải có đủ số xu của giá đó và xu bị giữ ngay (`placeBid`); xem mục **Giữ xu và hoàn xu** bên dưới. Trong lúc đấu giá gian không có thu nhập.
- **Hết giờ**, người trả cao nhất thuê 30 ngày tiếp, kỳ mới tính từ lúc hết giờ đấu giá; người không thắng được hoàn số xu đang bị giữ, trừ 10% phí. Không ai trả giá thì gian trở lại trống, thuê được với giá gốc.
- **Một người thuê được nhiều gian và nhiều ki-ốt**, không giới hạn số gian; chỉ cần đủ cấp và đủ xu cho từng gian. Tên, màu thương hiệu và đồ trang trí dùng chung cho mọi gian của người đó; thu nhập cộng theo từng gian đang trong kỳ thuê trên bản đồ đang chơi.
- **Người đang giữ gian từ trước** (bản ghi không có `s`) coi như bắt đầu thuê lúc `LEASE_LEGACY` = 0 giờ 26.12.2026 giờ Việt Nam, tức được trọn 30 ngày, tới 0 giờ 25.01.2027.
- Khu gian chỉ dựng trong sự kiện: sự kiện kết thúc thì mọi gian tháo theo, kỳ thuê dở không được tính lại.
- Gian nhà tài trợ (`s…`) không thuộc cơ chế này.

**Ai chốt phiên.** Máy chủ chỉ là cơ sở dữ liệu Firebase, không có mã chạy riêng. Mỗi máy tự suy ra bản ghi "có hiệu lực" từ bản ghi trên máy chủ và giờ máy chủ (`boothEff`, `boothsApply`; giờ máy chủ lấy từ `.info/serverTimeOffset`), nên ai mở game cũng thấy đúng người thuê dù chưa ai ghi kết quả. Máy nào thấy phiên đã hết giờ thì ghi kết quả lên (`boothSettle`, giao dịch, 15 giây một lần). Luật Firebase chỉ nhận đúng kết quả đó nên ghi sớm, ghi sai người thắng hay sai giá đều bị từ chối.

**Luật Firebase** nằm ở `tools/firebase/database.rules.json`, sinh bởi `tools/firebase/build_rules.py` (chỉ nhánh `booths` khác bản cũ). Một lần ghi vào `booths/{sự kiện}/{gian}` phải thuộc đúng một trong các loại: thuê gian trống (hoặc gian đã quá hạn đấu giá mà không ai trả), người thuê sửa tên/màu/đồ trang trí, trả giá trong 24 giờ đấu giá (cao hơn giá dẫn ít nhất 5%), ghi kết quả phiên đã hết giờ, xoá gian hết hạn không ai trả giá; quản trị ghi được mọi thứ. Luật không kiểm được số xu thật vì xu nằm trên máy người chơi (như trước nay). Thử luật ngoài máy: `cd tools/firebase && npm i targaryen && node test_rules.js` (69 phép thử). Đổi luật thì dán nội dung tệp vào Firebase console (Realtime Database → Rules) của dự án `quay-hang-da-lat`; **đưa luật lên trước, game sau** (bản game cũ vẫn thuê gian trống được với luật mới, nhưng bản game mới cần luật mới để trả giá).

**Giữ xu và hoàn xu (27.12.2026).** Trước đó người bị vượt giá được hoàn đủ ngay (máy người vượt ghi `payouts/{uid}`). Nay:

- Trả giá phải có đủ xu; xu bị trừ ngay và **bị giữ tới hết phiên**, kể cả khi đã bị người khác vượt. Trả giá lại hoặc tự nâng giá trong cùng phiên chỉ trừ thêm phần chênh so với số đang bị giữ (`bidHeld`).
- Hết giờ mới biết ai thắng: người thắng không được hoàn (số đang giữ là tiền thuê); **người không thắng được hoàn số đang giữ trừ 10% phí** (`BID_FEE`, làm tròn tới xu). Ví dụ giữ 2.000.000 xu, không thắng: nhận lại 1.800.000 xu.
- Phiên bị huỷ trước giờ chốt (ban quản trị gỡ gian, sự kiện đổi) thì hoàn đủ, không mất phí. Phiên mở khi sự kiện sắp hết mà giờ chốt rơi sau ngày kết thúc sự kiện (`cut`) cũng hoàn đủ: phiên không hoàn tất.
- Khoản giữ nằm trong tiến trình của người chơi: `S.bidHold['sự kiện|gian'] = { amt, at, slot, id, ev, lead, told }`, lưu chung với số xu (máy và tài khoản) nên hai thứ luôn khớp nhau. `bidHoldsResolve` (gọi sau mỗi lần nhận dữ liệu gian và 3 giây một lần) so khoản giữ với bản ghi gian của cả sự kiện, kể cả gian ở bản đồ khác: bản ghi đã chốt (`s` = giờ hết phiên) thì người thuê là người thắng; chưa máy nào chốt thì người đang dẫn là người thắng; không còn tìm ra kết quả phiên (rất lâu mới mở lại game, sự kiện đã qua) thì coi như không thắng. Việc hoàn do chính máy người chơi làm khi họ mở game sau giờ chốt, **không còn máy nào ghi `payouts` cho người khác và không đổi luật Firebase**.
- Chống kết luận sai vì dữ liệu cũ: khi bản ghi chưa được chốt mà theo dữ liệu đang có thì mình thắng, máy chỉ tin điều đó khi đang nối máy chủ (`.info/connected`, `BO.conn`) được vài giây và đã qua giờ chốt vài giây; mất mạng thì khoản giữ để nguyên, nối lại mới xét. Kết luận "không thắng" không cần chờ.
- Bản đồ không có gian (hồ, nông trại) bình thường không nghe dữ liệu gian; nếu lúc mở bản đồ người chơi còn khoản giữ thì có nghe (`boothsStart`) để chốt và hoàn ngay tại đó. Khoản giữ phát sinh sau khi đã mở bản đồ đó thì chờ tới lần mở game sau.
- Khoản hoàn đủ kiểu cũ (`payouts`, `kind:'bid'`) do máy còn chạy bản game cũ ghi: nếu người nhận đang có khoản giữ cho gian đó thì bỏ qua, khoản giữ được hoàn lúc hết phiên theo cách mới.
- Như mọi thứ liên quan tới xu, đây là sổ sách phía máy người chơi (luật Firebase không kiểm được số xu).
- Thử trong máy (bộ thử ngoài kho mã): chế độ lưu trên máy 35 bước; qua Firebase giả với luật thật 27 bước (không ghi `payouts` cho ai; bị vượt không hoàn; trả giá lại chỉ trừ phần chênh; thua hoàn 90% đúng một lần; thắng không hoàn; mất mạng không kết luận thắng); khoản giữ ở gian của bản đồ khác; bản đồ nông trại ở cả hai chế độ. Chưa thử với tài khoản thật trên bản chạy thật: phiên đấu giá đầu tiên sớm nhất là 25.01.2027.

Bảng **Đấu Giá Gian Hàng** (`auctRender`, mở từ dải chữ chạy hoặc khi đứng trước gian đang đấu giá) cho xem phiên đang mở, các khoản xu đấu giá đang bị giữ (kèm số sẽ nhận lại nếu không thắng) và tình trạng thuê của mọi gian trên bản đồ; dải chữ chạy có ô "Đang giữ … xu đấu giá". Khung xem thử không có Firebase thì lưu gian trên máy (`BO.local`, `S.bown`).

## Giao diện Giáng sinh
Tự bật từ 1/12 đến hết 1/1 theo ngày trên máy người chơi; thử ngoài mùa bằng `?xmas=1`, tắt bằng `?xmas=0`. Toàn bộ nằm trong `index.html` (`XMAS`, `XMAS_TREE`, `buildXmas`, `updateXmas`, CSS `body.xmas`), không đổi tệp dữ liệu. Mỗi map có một cây thông (đèn nháy, sao, hộp quà, người tuyết, bảng chữ; nông trại không có người tuyết và tuyết rơi): Quảng trường và Nông trại đặt tại toạ độ chọn sẵn, Chợ và Hồ tự tìm chỗ phẳng đi được gần sân khấu hoặc điểm xuất hiện, tránh quầy, cổng, điểm check-in, bến thuyền, điểm thuê xe và đường xe chạy (`WORLD.routes`). Cây là vật cản tròn thêm vào `PROPS` trước khi dựng lưới tìm đường. Cột đèn có vòng nguyệt quế, màn LED sân khấu hiện "Mừng Giáng Sinh", giao diện có mũ Noel trên khung nhân vật, viền tuyết trên các bảng và dải tin đỏ xanh.

## Triển khai
Game chạy ở **https://kiot.dalatevent.com/** (tên miền con riêng, từ 24/12/2026). Push lên nhánh `main` là trang cập nhật sau vài giây (webhook `https://dalatevent.com/hooks/github`).

Địa chỉ cũ `dalatevent.com/game/...` chuyển hướng sang địa chỉ mới, giữ nguyên phần `?map=...`. Việc định tuyến nằm ở máy chủ (repo `hiephoi-hoa-festival`, `server.js`, mục `KIOT_HOST`).

**Tiến trình lưu trên máy khi dời địa chỉ.** `localStorage` đi theo từng địa chỉ web, nên người đã chơi ở địa chỉ cũ sẽ không thấy bản lưu trên máy ở địa chỉ mới. Lần đầu mở ở `kiot.dalatevent.com`, game mở trang cầu nối `dalatevent.com/game/chuyen.html` (máy chủ trả, chỉ đọc, chỉ trả lời đúng địa chỉ mới) trong một khung ẩn, xin bản lưu cũ rồi chép sang và tải lại (`MOVE` trong `index.html`). Chỉ chép khi máy chưa có tiến trình ở địa chỉ mới, hoặc bản cũ tiến xa hơn và người chơi không vừa bấm chơi lại từ đầu. Hỏi được một lần thì đặt cờ `dl_moved` và thôi. Đăng nhập Google không đi theo được: người chơi đăng nhập lại một lần ở địa chỉ mới (tên miền mới phải có trong Firebase → Authentication → Settings → Authorized domains).

## Chất liệu, trời, nắng chiều, cánh hoa (khối `CANH` trong index.html, nguồn ở `tools/canh`)
- Một ảnh nhiễu 256 px tự sinh lúc nạp, lấy mẫu theo toạ độ thế giới; shader tự nhận tường, đường nhựa, cỏ theo hướng mặt và màu. Có ố vàng, vệt mưa, chân tường ẩm, vết nứt, miếng vá, gồ ghề li ti, tối ở nơi tường gặp đất.
- `goldK()`: nắng chiều khoảng 15h tới 19h theo giờ máy. `sunFollow()`: mặt trời nhảy theo điểm ảnh bóng nên viền bóng không bò.
- Cánh hoa: một lưới `bay`, tháng 1 tới tháng 3 (thử mùa khác: thêm `?hoa`).
- Đồ họa Thấp tắt lớp chất liệu và cánh hoa; máy chậm kéo dài thì tự tắt trong lượt chơi. So sánh với bản cũ: thêm `?nocanh`.
