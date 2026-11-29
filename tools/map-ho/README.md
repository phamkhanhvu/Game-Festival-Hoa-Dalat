# Map 3: một vòng Hồ Xuân Hương (`?map=ho`)

Bộ dựng sinh ra hai tệp game dùng: `ho.glb` (mô hình) và `world_ho.js` (lưới đi lại, vị trí vật thể).

```
python3 decode.py            # a1.txt + a2.txt + a3.txt -> osm_ho.json (kiểm tra checksum)
python3 gen_ho.py <thư mục>  # -> <thư mục>/ho.glb, <thư mục>/world_ho.js  (khoảng 15 giây)
```
Cần: numpy, scipy, shapely 2, triangle, matplotlib, Pillow. Sau khi chép hai tệp ra gốc kho, đổi `BUILD_V` trong index.html
(8 ký tự đầu của sha1 nối các tệp market.glb, model.glb, world.js, world_cho.js, character4.jpg, character.glb, ho.glb, world_ho.js).

## Dữ liệu
- `a1.txt`, `a2.txt`, `a3.txt`: dữ liệu OpenStreetMap khu hồ (đường, nhà, mặt nước, công viên, sân golf, hố cát, cầu tàu, điểm mốc) và lưới cao độ 50 m
  (Terrarium/SRTM), lấy ngày 29.11.2026, nén thành chuỗi base62. © OpenStreetMap contributors, giấy phép ODbL.
- Hệ toạ độ: gốc (11.94501 N, 108.44536 E), x về đông, z về nam, đơn vị mét. Vùng dựng: x −940…940, z −790…790. y = 0 là mặt hồ.
- `atlas.jpg`: bảng vân bề mặt 8×8 ô lấy từ market.glb; `gen_ho.py` vẽ đè ba ô chữ (THỦY TẠ, THANH THỦY, VƯỜN HOA THÀNH PHỐ ĐÀ LẠT).

## Cái gì là thật, cái gì là ước lượng
- Thật (theo OSM): hình hồ, hai đảo, mạng đường và tên đường, 113 nhà có đường bao, sân golf và hố cát, các ao, công viên, bãi đỗ, cầu tàu,
  vị trí Thủy Tạ, Dã Quỳ, Nụ Atisô, Vườn hoa thành phố.
- Ước lượng: cao độ (lưới 50 m làm trơn, ven hồ ép về mặt nước), bề rộng đường theo cấp đường, vỉa hè, khoảng 800 nhà lấp dọc các phố
  không có đường bao trong OSM, mặt đứng nhà, dáng các công trình mốc, vị trí Thanh Thủy (đặt sát bờ gần toạ độ đã biết), cây, đèn, ghế.
- Cầu đi bộ ra đảo được nới rộng 6 m (thật hẹp hơn) để lưới tìm đường 2 m đi lọt.

## Các bước trong `gen_ho.py`
1. `ho_base.build_height`: mặt cao độ liên tục; `ho_base.regions`: chia mặt bằng thành các vùng có nhãn (nước, lòng đường, vỉa hè, lối đi, nhà, công viên, sân golf…).
2. `ho_mesh.ground`: tam giác hoá có ràng buộc theo ranh vùng; mọi vùng không phải lòng đường cao hơn mặt nhựa 10 cm (có mặt bó vỉa); mép nước có kè đá.
3. Nhà OSM + nhà lấp (`ho_build`), đèn, ghế, cây hoa, vạch đường, lan can, công trình mốc, thiên nga đạp nước, thông, bồn hoa.
4. Lưới đi lại 1 m: cao độ nội suy từ đúng lưới tam giác mặt đất, lưu thưa 2 m (`h2`), ô chặn và ô có vật cao lưu dạng độ dài loạt (`blk`, `bld`).
   Kiểm tra loang từ điểm xuất phát với bậc tối đa 52 cm như trong game.
5. Ghi `ho.glb` (mặt đất chia 4×4 ô, vật thể chia 4×4 ô, mặt nước, dải đất nối ra chân trời) và `world_ho.js`.

Công cụ phụ: `plan.py` (vẽ mặt bằng OSM), `zoom.py` (phóng to nhãn vùng sau khi chạy gen), `rend.py` (xem trước GLB bằng Blender/bpy).
