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
