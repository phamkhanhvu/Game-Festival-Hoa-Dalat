# Bộ nhân vật DalatEvent (`nv.bin` + `nv.js`)

Mọi nhân vật trong game (người chơi, người đi đường, người bán, nghệ sĩ, người ngồi xe, người chơi khác) dùng chung một bộ lưới, một bộ xương 21 khớp và một bộ chuyển động.

## Nguồn và giấy phép
- Lưới thân, tóc và các đoạn chuyển động: **Quaternius, Ultimate Animated Character Pack**, giấy phép **CC0 1.0** (xem `LICENSE-Quaternius.txt`).
- Tệp GLB gốc lấy qua hai kho GitHub sao lại bộ này (trang quaternius.com không vào được từ máy dựng): `Yametech12/ghostname-3d-assets` (14 nhân vật, thư mục `models/`) và `embetoon/cnt-campus-assets` (thân và tóc tách rời, thư mục `model/characters/`). Nên đối chiếu với bản tải trực tiếp từ quaternius.com khi có dịp.
- Phần "Đà Lạt hoá" do `build_nv.py` tự dựng bằng mã: mũ len, mũ nồi, nón lá, mũ cói, mũ lưỡi trai, mũ bảo hiểm, khăn đội đầu thổ cẩm, giày (bộ gốc không có bàn chân), khăn len, ba lô, gùi hoa, kính, máy ảnh, tà áo dài, váy và thắt lưng thổ cẩm K'Ho, bo tay áo len, miệng cười.

## Dựng lại
```
NV_UAC=<thư mục models/ của ghostname-3d-assets> NV_CNT=<thư mục model/characters/ của cnt-campus-assets> python3 -I build_nv.py <thư mục ra>
```
Cần `numpy`, `scipy` và Blender dạng mô-đun Python (`bpy`, chỉ dùng để giảm số mặt của tóc). Kết quả là `nv.bin` (khoảng 1,2 MB), chép vào gốc kho. Sau khi đổi `nv.bin` hoặc `nv.js` phải tính lại `BUILD_V` trong `index.html` (8 ký tự đầu sha1 của: market.glb, model.glb, world.js, world_cho.js, nv.bin, nv.js, ho.glb, world_ho.js, farm.glb, world_farm.js nối nhau) và tăng số `?v=` của thẻ `<script src="nv.js">`.

- `src.py`, `glbr.py`: đọc GLB gốc về mảng numpy trong không gian gắn xương.
- `mk.py`: tiện ích dựng lưới (vòng, dải, hộp, cắt theo mặt phẳng, pháp tuyến theo góc, trọng số xương).
- `deci.py`: giảm số mặt tóc bằng Blender.
- `build_nv.py`: định nghĩa thân, tóc, mũ, phụ kiện, lấy mẫu chuyển động 24 hình/giây và ghi `nv.bin`.
- `xem.html` + `shot.py`: trang xem thử và script chụp ảnh (đặt `xem.html` cạnh `nv.js`, `nv.bin`).

## Định dạng `nv.bin`
`'NV01'`, độ dài JSON (uint32), JSON, rồi khối nhị phân. JSON gồm: `bones`, `parent`, `ibq`/`ibt` (ma trận gắn nghịch đảo dạng quaternion + tịnh tiến), `slots` (16 ô màu), `geos` (lưới: toạ độ uint16 theo hộp bao, pháp tuyến int8, 4 xương + 4 trọng số uint8, chỉ số uint16), `body`/`hair`/`hat`/`acc` (mỗi món trỏ tới lưới và mảng ô màu theo từng mặt), `clips` (quaternion int16 và tịnh tiến float32 cho từng khớp, từng hình).

Đơn vị là mét (bộ gốc nhân 0,5: đỉnh đầu cao 1,57 m; game phóng thêm 1,1). Nhân vật nhìn về +Z.

## Mã ngoại hình
Chuỗi tối đa 13 ký tự, lưu trong `S.look` và gửi cho người chơi khác qua trường `o` của `presence/{uid}`:
`N` + thân + tóc + mũ + phụ kiện (mặt nạ bit) + 8 ký tự màu (da, tóc, áo, viền/áo trong, quần, giày, mũ, khăn). Mỗi ký tự là một số cơ số 36; với tóc, mũ và màu thì `0` nghĩa là không có hoặc dùng màu mặc định của món đồ. Thứ tự các món là thứ tự trong `build_nv.py` (`BODIES`, `HAIRS`, `HATS`, `ACCS`), nên chỉ được thêm món mới vào cuối danh sách.

## Trong game (`nv.js`)
- `NV.load(buf)`, `NV.make(look, { shadow })` trả về `Char` có `group`, `tick(state, phase)`, `emote(clip)`, `setOver({ xương: [rx, ry, rz] })`, `setLook(look)`, `dispose()`.
- Mỗi nhân vật là một `SkinnedMesh` (một lệnh vẽ), màu nằm ở đỉnh. Các nhân vật cùng tổ hợp thân/tóc/mũ/phụ kiện dùng chung bảng đỉnh, chỉ khác bảng màu.
- Tư thế được tính thẳng vào bảng ma trận xương (`bindMode = 'detached'`), không có đối tượng `Bone` nào trong cảnh.
- Chân dùng xương bàn chân rời (bộ gốc dựng theo IK) nên khi chỉnh đùi, ống chân bằng `setOver` thì bàn chân được quay theo.
