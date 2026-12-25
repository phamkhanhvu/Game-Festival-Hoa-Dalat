# Công cụ dựng khu cầu thang chợ và cầu đi bộ vào chợ (map Chợ Đà Lạt)

Các tệp Python đã dùng để dựng lại chi tiết khu cầu thang chợ trong `market.glb` và cập nhật `world_cho.js`.
Không cần cho game chạy; giữ lại để lần sau sửa tiếp khu này hoặc làm khu khác theo cùng cách.

Thứ tự chạy (cần `numpy`, `scipy`, `pillow`; đường dẫn làm việc đặt ở đầu mỗi tệp):

1. `glbio.py`: giải mã `market.glb` (đỉnh lượng tử hoá) thành mảng số và tách atlas.
2. `atlas.py`: mở rộng atlas 1024×1024 thành 2048×2048, thêm các ô vân mới (cửa sổ, kính, biển hiệu, tán cây, đá kè, tường xám cũ, mảng lam, tấm bê tông, bồn hoa).
3. `stage1.py`: xoá công trình cũ trong vùng, tính lại địa hình (cao độ thiết kế + nội suy điều hoà), dời mặt đường theo địa hình.
4. `stage2.py`: dựng hình khối mới (`geom.py`, thông số trong `design.py`) và ghi `market.glb`.
5. `stage3.py`: tính lại lưới đi lại `h`, lưới `top`, loại nền `k`, cao độ tuyến xe, điểm check-in và bản đồ nhỏ trong `world_cho.js`.

`bridge.py` (gọi từ `stage1.py`, `stage2.py`, `stage3.py`) dựng cầu đi bộ từ Khu Hòa Bình sang tầng trên chợ: mặt cầu lát gạch, lan can trắng, cột đèn, cửa chợ có mái bạt sọc dưới chữ CHỢ ĐÀ LẠT, cầu thang trắng hai nhịp lên sân thượng và nhà sân thượng cửa vòm.

`plaza.py` dựng khu đầu cầu phía Khu Hòa Bình theo 7 ảnh góc nhìn quanh số 31 Khu Hòa Bình: nhà xám cũ ba tầng có hàng quán dưới mái hiên, ki-ốt bên phải lối lên cầu, đảo cây bách có hàng rào cắt tỉa, cột đèn, cột điện, sân nhựa trước cầu, băng lam và tường tấm bê tông của khối rạp Hòa Bình. Atlas mở rộng thành 2048×2048 (8×8 ô), các ô mới nằm ở cột 4 đến 7.

`curbs.py` làm lại lề đường toàn bản đồ (cần `shapely`): bỏ các dải lề chạy theo đường và đảo lát giữa đường, đổi mặt đất nằm giữa đường và nhà sang màu nhựa (cách đường tối đa 14 m, cách nhà tối đa 16 m), rồi viền một dải lề hẹp 0,6 m ôm chân từng công trình. Sân lát rộng, nền và hiên riêng của công trình giữ nguyên; khu cầu thang chợ (`design.ZONE_E`) không đụng tới. Tệp này cũng gỡ dãy bạt xanh dương quanh khối rạp Hòa Bình.

Lưới `h` chỉ có một tầng (mặt đất, kể cả đường dưới gầm cầu). Lối đi nằm phía trên mặt đất được ghi riêng trong `world_cho.js`:

- `decks`: các mảng lồi phẳng `{ p:[[x,z],…], a, b, c, s:[đầu,cuối] }`, cao độ `y = a + b·x + c·z`; `s` là các đoạn của chuỗi mốc đi qua mảng đó.
- `deckPath`: chuỗi mốc `[x,z,y]` cho chạm-để-đi (mốc 0 nằm dưới đất ở đầu cầu, mốc cuối trên sân thượng).
- `deckProps`: vật cản trên tầng trên `[x, z, bán kính, cao độ]` (chậu cây).

Trong `index.html`, người chơi đứng trên mặt gần cao độ đang đứng nhất (`deckAt`, `pStep`), camera chui dưới gầm khi người chơi ở dưới bản sàn (`desiredCam`). Map không có `decks` thì chạy như cũ.

Hình dáng khu này dựng theo hai ảnh thực tế do chủ dự án cung cấp; biển hiệu trong game là chữ chung (KHÁCH SẠN, NGÂN HÀNG, ĐẶC SẢN ĐÀ LẠT), không dùng tên hay logo thương hiệu thật.

## Khu sau lưng chợ (thư mục `rear/`)

`rear/rear.py` dựng lại khu sau lưng Chợ Đà Lạt theo bốn ảnh chụp từ trên cao (11.2026). Chạy trên `market.glb` và `world_cho.js` hiện có, không cần các bước ở trên:

    python3 rear/rear.py <market.glb vào> <world_cho.js vào> <market.glb ra> <world_cho.js ra>

Cần `numpy`, `scipy`, `pillow`, `shapely`. Các tệp:

- `fr.py`: hệ trục riêng của chợ (s dọc tường sau về đông bắc, t vuông góc về phía Khu Hòa Bình).
- `plan.py`: mặt bằng các khối mới theo (s, t).
- `tiles.py`: 8 ô vân mới ở hàng 6 và 7 của atlas (tôn sóng, băng cửa kính, lam đứng, taluy, tôn cũ, mặt ki-ốt, bạt sọc, cửa cuốn).
- `common.py`: mặt đất thấp nhất theo lưới 0,5 m, hàm dựng tường chia đoạn theo ô vân.
- `rear.py` (phần 1 đến 3), `rearB.py` (phần 4 đến 7), `rear2.py` (ghi tệp, lưới đi lại, bản đồ nhỏ); `loop.npy` là tuyến xe vòng quanh chợ.

Những gì được dựng: cánh đông bắc của chợ cũ (hai băng cửa kính, mái đón, sạp có bạt, dải mái tôn xanh, tháp thang lam đứng, dãy nhà phụ thấp), khối B mái đỏ, mặt sau và sân thượng khối trước (bỏ nhà cửa vòm, thêm hai mái tôn xanh và bảng hiệu), sân trên có dãy ki-ốt và mái taluy bê tông ô vuông phía tây cầu, vườn cây và dãy nhà phố phía đông cầu, bồn nước trên nhà góc bùng binh.

Đoạn tường sau nằm giữa cửa cầu và thang lên mái (s từ -1,2 đến 17,2) giữ nguyên kiểu cũ vì dính với cầu thang và lối đi trên mái. Mái taluy bị chặn trong lưới đi lại; sân trên, nền lát quanh chợ và vườn cây đi lại được.

Các tấm phủ mới (cỏ vườn cây, nền lát quanh chợ, nền lát quanh dãy nhà phố, sân trên, mái taluy) thay hẳn mặt nền cũ bên dưới: mọi tam giác nền cũ trong vùng phủ bị cắt đúng theo mép vùng (phần 8 của `rearB.py`). Lý do: lưới nền gốc có nhiều lớp chồng nhau, lại thủng dưới các nhà cũ, nên nếu chỉ phủ lên trên thì nền cũ đâm xuyên qua cỏ và nền lát.

### Đất dốc: bậc thang có kè (`rear/rearC.py`)

Nguyên tắc của chủ dự án: không để đất dốc tràn ra đường hay ăn vào chân nhà; chênh cao giải quyết bằng bờ kè. `rearC.py` áp dụng cho sườn đồi phía đông cầu đi bộ và cho mọi bãi cỏ dốc khác của bản đồ (lấy từ lưới loại nền `k == 1`, từ 30 m2):

- chia khối đất thành các bậc phẳng cách nhau 1,8 m theo mặt đất đã làm mượt; mỗi bậc có kè đá đứng bao quanh và gờ kè cao 28 cm;
- sát đường và sát nhà là vỉa lát đi theo mặt đường (bãi nhỏ dưới 400 m2 thì không chừa vỉa);
- cầu thang khoét vào bậc trên, đặt ở đoạn kè có mặt dưới phẳng và đi được; bậc không có chỗ đặt cầu thang thành bồn cây;
- lưới đi lại: mặt bậc phẳng, cầu thang là dốc đều, kè cao hơn 0,52 m nên tự chặn.

Khung làm việc của `common.py` nay là cả bản đồ.

## festival.py — cây, chậu và bồn hoa mùa Festival
`python3 festival.py <world_cho.js vào> <world_cho.js ra> <market.glb> [ảnh_mặt_bằng.png]` ghi đè ba danh sách `trees`, `pots`, `flowers` của world_cho.js. Chạy SAU `kerbs.py` (cao độ lấy theo lưới `h` hiện có, mặt nhựa và chân công trình lấy từ market.glb qua `surface.py`). Sau đó đổi `BUILD_V` trong index.html.

Quy tắc đặt (anh Vũ, 28.11.2026: cây và bồn hoa trang trí nằm sát công trình, không tràn ra đường):
- cây không bao giờ đứng trên mặt nhựa: gốc trên nền lát rộng, cách tường 3 đến 3,8 m, cây cao 4,4 đến 5,2 m để tán không trùm ra đường;
- luống hoa (dải bông hoa) nằm ngay chân tường; chậu hoa cách tường khoảng 1 m; bồn hoa lớn là nửa hình tròn tựa vào tường, sâu 2,3 m, chỉ ở quanh sân khấu, mặt tiền chợ và dọc các tuyến đường;
- chậu và hoa chỉ được nằm trên mặt nhựa khi tựa chân tường và cách tim tuyến xe đủ xa (luống 4 m, chậu 5 m, bồn lớn 8,5 m);
- riêng bờ hồ có một hàng cây trên dải đất ven nước; các bậc cỏ vẫn rải hoa thành đám;
- tránh gian thương hiệu, sạp, ki-ốt, mốc check-in, sân khấu, cầu đi bộ; vật nào làm bít lối đi thì tự gỡ.

Bản trước (26.11) đặt thảm hoa tròn ở giữa sân rộng và chậu, cây theo mép "đường" suy ra từ tuyến xe, nên phần lớn nằm giữa mặt nhựa: 204 trên 399 chậu, 67 trên 106 cây. Tệp in ra số đo kiểm tra sau mỗi lần chạy (số vật trên mặt nhựa, khoảng cách xa tường nhất, số ô đi tới được).

## Sửa cầu, dọn nền, bó vỉa (28.11.2026)

Thứ tự chạy sau `rear/rear.py` (rồi chạy `festival.py` sau cùng):

    git show 29459f9:market.glb > /tmp/market_truoc_khu_sau_cho.glb      # bản trước khi dựng khu sau chợ
    git show 11d1603:market.glb > market.glb; git show e2a5daf:world_cho.js > world_cho.js   # đầu vào: bản trước khi bó vỉa (không chạy chồng lên kết quả đã bó vỉa)
    python3 bridgefix.py market.glb /tmp/market_truoc_khu_sau_cho.glb m1.glb
    python3 groundfix.py m1.glb m2.glb
    python3 kerbs.py m2.glb world_cho.js market.glb world_cho.js
    python3 festival.py world_cho.js world_cho.js market.glb      # cây, chậu, hoa (chậu, luống, bồn hoa không đặt trên mặt nhựa)

Sau đó đổi `BUILD_V` trong index.html.

- `bridgefix.py`: các bước dựng khu sau chợ đã xoá nhầm một đoạn mặt cầu đi bộ (thủng thấy cả mặt dưới), toàn bộ lan can, bồn cây, cột đèn phía taluy, và để một bờ kè nhô ngang mặt cầu. Tệp này lấy lại đúng các phần đó từ bản cũ và hạ bờ kè xuống dưới mặt cầu.
- `groundfix.py`: bỏ các mảng lát nhỏ nằm trơ trọi giữa sân nhựa (mép sàn của khối rạp Hòa Bình ló lên khỏi mặt nhựa 1 đến 3 cm) và đổi màu các đỉnh địa hình sáng lọt giữa vùng nhựa (nêm sáng trên sân, ví dụ ở đầu cầu).
- `kerbs.py`: lề và vỉa lát nằm sát mặt đường nhựa có mép cao hơn mặt đường 10 cm và có mặt đứng bó vỉa. Từ 29.11.2026 có cả hạ: mép lề cao hơn mặt đường 13,5 đến 35 cm được hạ về 10 cm (cao hơn nữa là thềm, bậc của công trình thì để nguyên), chỗ hạ giáp tường hoặc nền khác có mặt đứng che khe. Cao độ mặt đường tham chiếu lấy theo ô nhựa sát mép lề (không lấy dải đường chính cao hơn ở xa), chỉ không để lề thấp hơn dải đường chính ngay cạnh. Kết quả: khoảng 81% chiều dài mép lề cao 9,5 đến 14,5 cm, 12% cao 6 đến 9,5 cm, 6% cao trên 14,5 cm (rãnh nhựa hẹp sát dải đường chính). Vỉa lát quanh chợ vốn thấp hơn dải đường 13 đến 19 cm được kéo lên, rồi trở về cao độ cũ với độ dốc không quá 6%. Lưới đi lại `h` và cao độ các vật đặt trên nền (cây, chậu, hoa, gian, mốc check-in) đi theo.

Bài học từ bản bó vỉa đầu tiên (đã gỡ): bản đó coi mọi tam giác màu xám nhạt là vỉa lát, nên các ô địa hình 2,5 m có màu pha giữa đất và nhựa, kể cả ô nằm chìm dưới mặt đường, bị nâng lên thành những tấm nổi giữa đường; ô nâng dở chừng trùng mặt với đường sinh sọc nhấp nháy. `kerbs.py` hiện tại vì thế:

- chỉ nhận tấm lát thật: gạch kem (ô 2,2 của atlas) hoặc lát xám đều màu ở cả ba đỉnh;
- cắt tấm lát đúng theo mép dải đường phủ lên nó (so hình học chính xác), không nâng phần nằm dưới đường;
- không coi sân nhựa của dãy ki-ốt là mặt đường (sân đó có bờ riêng, vỉa quanh sân thấp hơn sân là đúng thiết kế);
- vá mối nối chữ T và chia tấm theo cạnh (hai tam giác chung cạnh luôn chia giống nhau) để không hở khe; mọi cạnh biên bị nâng đều có mặt đứng che xuống vị trí cũ;
- in ra số đo kiểm tra: phân bố độ cao mép lề, diện tích mặt đường bị lề trồi lên che, lỗ hổng sau khi chia.

Cách kiểm tra đã dùng: so số ô đi tới được trước và sau (`rear` có `chk.py`), dựng ảnh mặt bằng lớp nền trước và sau, chụp dọc 8 tuyến đường trong game ở góc nhìn người chơi.

## chodem.py — đường chợ đêm: gỡ dãy sạp trang trí, đưa gian thương hiệu ra lề (11.12.2026)

    python3 chodem.py <market.glb vào> <world_cho.js vào> <market.glb ra> <world_cho.js ra> [west|both]
    python3 ../build_v.py        # chạy từ gốc kho, đổi BUILD_V

Yêu cầu của anh Vũ: bỏ dãy sạp (lều bạt bốn cột + quầy màu, dựng sẵn trong `market.glb`) ở lề phía công viên của đường Nguyễn Thị Minh Khai, đưa 12 gian thương hiệu từ giữa lòng đường vào đúng chỗ đó.

- Sạp được nhận ra theo khối liên thông: 4 cột (8 tam giác, 0,1 × 2,5 m), mái chóp (8 tam giác), quầy (10 tam giác), nằm cách tim đường 6,5 đến 12,5 m. Mặc định chỉ gỡ lề tây (35 sạp); thêm `both` để gỡ cả lề đông (40 sạp).
- Lưới đi lại (`h`, `top`) dưới chân sạp lấy lại theo mặt nền còn lại; vệt sạp trên bản đồ nhỏ được xoá.
- Cây dựng sẵn ở mép lề có tán trùm lên chỗ gian mới thì lùi vào trong công viên; cây nào đã mất thân (bị bậc kè nuốt từ trước) thì ghép lại thân.
- `WORLD.booths` nay có thêm `nx`, `nz` (hướng mặt tiền). 12 gian đứng một hàng cách tim đường 9,4 m, quay mặt ra đường, chừa ngã ba, ba cột đèn, hai cầu thang lên công viên và đoạn bậc thềm cao (danh sách `SLOTS`). `index.html` đọc `nx`, `nz` để xoay gian, tính chỗ đứng trước gian, vùng chặn (4 ô chữ nhật) và kê thêm bệ dưới sàn vì nền lề chỗ dốc chỗ thấp hơn mặt đường.
- Không chạy lại trên tệp đã xử lý (sạp không còn thì script không gỡ gì nhưng vẫn đặt lại gian).

## vach.py — vạch kẻ đường cho đường chợ đêm và vòng xoay (11.12.2026)

Yêu cầu của anh Vũ: làm vạch kẻ đường ở các đường. Các tuyến xe trong `market.glb` vốn đã có vạch tim đứt nét (3 m vạch, 3 m trống, rộng 0,18 m);
còn trống là đường chợ đêm Nguyễn Thị Minh Khai (nơi đặt 12 gian thương hiệu), vòng xoay trước chợ và một đoạn tuyến xe số 6 trước cầu đi bộ.

    python3 vach.py <market.glb vào> <world_cho.js> <market.glb ra>      # khoảng 2 giây; sau đó chạy tools/build_v.py

- Đường chợ đêm (s = 10…165,4 theo trục A→B của `chodem.py`): vạch tim đôi màu vàng, hai vạch chia làn đứt nét (3 m vạch, 6 m trống) ở ±3,6 m,
  hai vạch mép liền ở ±7,2 m (mép phía công viên ngắt ở miệng đường nhánh s = 27,5…44), bốn vạch qua đường 14 sọc ở s = 16, 68, 143, 168
  (68 và 143 trùng hai cầu thang lên công viên; 168 ngay trước sân xuất phát). Vạch dọc ngắt trước và sau vạch qua đường 1 m.
- Vòng xoay (tâm 31,52; 11,40): vạch liền quanh đảo ở bán kính 15,75 m, vạch đứt nét chia làn ở 21,5 m (18 vạch 3 m).
- Tuyến xe số 6: thêm 8 vạch tim nối tiếp nhịp có sẵn (tâm vạch 310,6 + 6k) tới trước cầu đi bộ.
- Mỗi tấm vạch dài không quá 1 m, nằm trên mặt nhựa 2,5 cm; cao độ từng đỉnh lấy đúng theo tam giác mặt đất bên dưới. Đoạn có đỉnh không nằm
  trên mặt nhựa thì bỏ (lần chạy 11.12: không bỏ đoạn nào). Thêm 2 204 tam giác; lưới đi lại và `world_cho.js` không đổi.
- Chạy lại được nhiều lần: vạch do tệp này sinh ra được nhận theo màu đỉnh (trắng 0,91; 0,91; 0,88 và vàng) rồi gỡ trước khi kẻ lại; kết quả giống hệt từng byte.
- Chưa kẻ: đoạn nối từ vòng xoay tới cổng hoa (sân cổng), sân trước chợ quanh sân khấu và dãy ki-ốt.

## nenduong.py — sửa nền đường chợ đêm (12.12.2026)

Anh Vũ báo "lỗi nền đường" sau khi có vạch: ở nửa bắc đường chợ đêm có những mảng nền nhô lên trên mặt đường (cao tới 1 m, hai chỗ lấn tới sát tim đường),
vạch kẻ đi qua bị gãy theo. Nguyên nhân có từ mô hình gốc: dải mặt đường (tấm phẳng rộng 16 m, s = −38…172) được đặt vào địa hình nhưng địa hình
và hai tấm hẻm phía công viên không được cắt theo mép dải đường. Sáu chỗ bị: đầu bắc dải đường, hai miệng hẻm (s ≈ −8…5 và 30…40),
ụ đất s ≈ 66…82, bệ cao s ≈ 91…108 và một đoạn ở s ≈ 135…165. Trước đây dãy sạp và gian hàng đứng giữa đường che bớt nên ít thấy.

    python3 nenduong.py <market.glb vào> <world_cho.js vào> <market.glb ra> <world_cho.js ra>     # khoảng 3 giây
    python3 vach.py <market.glb ra> <world_cho.js ra> <market.glb ra>                              # kẻ lại vạch trên nền đã sửa
    python3 ../build_v.py

- Nền (địa hình, sân, tấm hẻm: các cụm liền đỉnh rộng từ 100 m2, trên 90% nằm ngang) được cắt đúng theo bốn mép dải đường để nền gập ngay ở mép;
  phần nằm trong lòng đường bị ép xuống dưới mặt đường 3 đến 8 cm. Không bỏ phần đó đi: dải đường chỉ có mặt trên, bỏ nền bên dưới thì nhìn ngang qua mép thấy trời.
- Ngoài mép, đỉnh nền không cao hơn "mặt đường + K × khoảng cách tới mép": ở hai miệng hẻm K = 0,16 (mặt dốc 16% từ mép đường lên hẻm, màu nhựa,
  không với quá 10 m); chỗ khác K = 3, tức chỉ ghim các đỉnh nằm ngay mép xuống ngang mặt đường, bờ và bệ phía ngoài giữ nguyên.
- Dải đường về một màu nhựa (đoạn s < 49 vốn nhạt hơn phần còn lại).
- Lưới đi lại: 2 516 ô hạ xuống (1 363 ô trong lòng đường về đúng mặt đường, 1 153 ô ở miệng hẻm và sát mép). Kiểm tra như trong game
  (loang từ điểm xuất phát, bậc tối đa 52 cm): số ô đứng được trước và sau bằng nhau (352 198), không mất ô nào; cả 13 444 ô trong lòng đường đều đứng được.
- Không đụng: công trình, cây, đèn, tường kè công viên, 12 gian thương hiệu (cao độ gian giữ nguyên), nửa đông của đường.
- Chạy lại lần hai trên kết quả: không cắt, không hạ thêm gì.

## Điểm thuê xe đạp, xe máy (21.12.2026)
`thuexe.py` chọn 4 điểm thuê xe rồi ghi mục `rents` vào `world_cho.js` (không đụng tới `market.glb`): `python3 tools/map-cho/thuexe.py world_cho.js world_cho.js`.
Quầy, xe đậu, bảng thuê xe và cách chạy xe dùng chung mã với map hồ trong `index.html`; map Chợ chỉ cần có `WORLD.rents` là bật (`RIDE_ON`). Ô quầy được chặn lúc nạp lưới đi lại.
- Thuê xe Nguyễn Thị Minh Khai (76; 176): đặt tay vào khoảng trống giữa hai nhóm gian thương hiệu, cùng hàng với các gian, lưng dựa tường công viên. Cách chỗ xuất hiện chừng 70 m.
  Quanh chỗ xuất hiện không có chỗ nào ngoài lòng đường: mép tây là dãy gian tài trợ, mép đông là dãy sạp có mái, còn trong công viên thì quầy khuất sau gian hàng và dưới tán cây.
- Thuê xe Chợ đêm (77; 54), Thuê xe Chợ Đà Lạt (3; 24, chân cầu thang chợ), Thuê xe Khu Hòa Bình (−50; −34, trên ô đậu xe cạnh quảng trường): máy tự tìm quanh điểm mong muốn.
  Điều kiện: cả chỗ đặt quầy đi tới được, không nằm trên lòng đường (theo màu bản đồ nhỏ), nền chênh không quá 22 cm, cách làn xe chạy từ 2,5 m, không vướng cây, chậu, cờ trong dữ liệu,
  cách quầy hàng, gian hàng, ki-ốt, điểm check-in, sân khấu, khán giả, con tem, cổng, chỗ xuất hiện từ 8 m, cách điểm thuê xe khác từ 60 m.
- Lưu ý: cây trong công viên nằm sẵn trong `market.glb`, không có trong `world_cho.js`, nên máy không biết tán cây; chỗ nào đặt mới phải chụp xem lại trong game.
Đã thử trong máy: cả 4 quầy hiện đúng chỗ, có đường từ chỗ xuất hiện tới từng quầy, đi bộ thẳng vào quầy thì bị chặn, thuê xe đạp ở Khu Hòa Bình rồi lên sân khấu nhảy thì xe tạm cất và nhảy xong có lại.

## hoabinh.py — mặt đường Khu Hòa Bình (26.12.2026)

Anh Vũ báo "Đường trên Khu Hoà Bình lỗi nhiều lắm" (ảnh chụp trước dãy ki-ốt 28 đến 30 và ngã rẽ đông bắc của rạp).

    git show 967f177:market.glb > /tmp/m.glb; git show 967f177:world_cho.js > /tmp/w.js       # đầu vào: bản trước khi sửa
    python3 hoabinh.py /tmp/m.glb /tmp/w.js ../../market.glb ../../world_cho.js                 # khoảng 5 giây
    python3 ../build_v.py

Nguyên nhân (đo trên mô hình, không đoán):

- Dải mặt đường của mô hình gốc nằm cao hơn địa hình 22 cm **trên toàn bản đồ** (trung vị 21 đến 23 cm ở hầu hết các dải lớn). Trước đây dải lề chạy theo đường che mép đó;
  từ khi `curbs.py` bỏ dải lề và đổi mặt đất giữa đường và nhà sang màu nhựa, dải đường thành một tấm nổi trên nền nhựa thấp hơn, đổ bóng thành vệt tối dọc mép.
  Nửa nam Khu Hòa Bình (sân trước sân khấu) có tấm phủ riêng nên không thấy, nửa bắc lộ hết: 82% chiều dài mép dải trong vùng cao hơn nền sát ngoài trên 12 cm.
- 10 tấm vá ở góc ngã rẽ (158 m2, toàn bản đồ) bị lật mặt, pháp tuyến hướng xuống: bóng đổ tự che thành mảng sọc. Đây là các "tam giác sọc" ở bốn góc đường quanh rạp.
- Ở ngã rẽ các dải chồng nhau, lệch 2 mm tới vài cm; tấm phủ sân phía nam chỉ cao hơn dải đường bên dưới 1 cm.
- Vạch tim của dải này chạy sang dải khác ở ngã rẽ; màu nền trước dãy ki-ốt pha giữa nhựa và đất theo từng ô 2,5 m.

Cách sửa nằm ở đầu tệp (các bước F, C, B, A, D, E). Điểm chính:

- Địa hình trong vùng (x −125…−12, z −150…−12, mờ dần 10 m ở viền) được **nâng lên trùm mép dải đường 1 cm**, rồi hạ dần 2,5% ra ngoài cho tới khi gặp nền cũ.
  Thử để nền nằm dưới mép dải 3 cm thì vẫn thấy một đường tối mảnh dọc mép; thêm mặt đứng che mép thì mặt đó nằm trong bóng của chính dải đường, thành đường đen.
  Cho nền trùm lên mép thì mép không còn lộ, hai mặt cùng màu cùng pháp tuyến nên chỗ giao nhau không thấy gì.
- Chỗ một dải đè lên dải khác (mép nhô tới 15 cm) nền vuốt dốc 8% từ mép dải trên xuống mặt dải dưới.
- Không nâng qua mặt lát, bậc, sàn (thấp hơn ít nhất 4 cm); ngoài dải nhựa nâng nhiều nhất 26 cm, nền thấp hơn nữa thì thôi.

Kết quả lần chạy 26.12.2026: 3 213 tam giác địa hình được nâng (chia thành 12 852), nâng nhiều nhất 0,40 m (dưới lòng dải), 7 448 m2; 229 tam giác mặt nhựa bị cắt, bỏ 1 259 m2
mặt nằm dưới; gỡ 11 tam giác vạch tim trong ngã rẽ; 9 430 đỉnh góc địa hình đổi về màu nhựa; tệp từ 249 408 lên 259 739 tam giác (10,17 → 10,40 MB).
Mép dải cao hơn nền sát ngoài: trung vị từ 21,7 cm còn −1 cm (nền cao hơn mép); còn 15% điểm đo nền thấp hơn mép trên 1,5 cm, hầu hết là chỗ có mặt lát chặn.
Lưới đi lại: 9 367 ô nâng lên (nhiều nhất 30 cm), không ô nào hạ; số ô đứng được trước và sau bằng nhau (352 198). Trong `world_cho.js` chỉ có 2 chậu và 2 khóm hoa đi theo nền;
ki-ốt, quầy, sân khấu, cây, tuyến xe không đổi (mặt nền mới cao hơn cao độ tuyến xe nhiều nhất 2 cm).

Chưa làm: phần còn lại của bản đồ vẫn có dải đường nổi 22 cm (khoảng 4 km mép giáp nền nhựa, 2,4 km giáp nền đất). Muốn sửa cả bản đồ thì mở rộng `ZONE`, rồi chụp lại dọc các tuyến
(khu cầu thang chợ, gầm cầu đi bộ, vòng xoay, đường chợ đêm đã qua `nenduong.py` là những chỗ cần xem kỹ).
