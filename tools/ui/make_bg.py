#!/usr/bin/env python3
"""Ảnh nền cho màn hình mở đầu và màn chọn nhân vật, làm từ ảnh mẫu giao diện của chủ dự án (27.12.2026).
Chạy: python3 -I make_bg.py <thư mục ảnh mẫu> <thư mục ra (ui/)>
Ảnh mẫu cần có: start_p.png, start_l.png (mở đầu, dọc và ngang), char_p.png, char_l.png (chọn nhân vật, dọc và ngang).
- Ảnh mở đầu giữ nguyên, chỉ nén lại: các nút vẽ sẵn (Đăng nhập, Đăng ký, Chơi thử) được nút thật của game che lên đúng chỗ.
- Ảnh chọn nhân vật: chỉ làm nhoè nút quay lại vẽ sẵn ở góc trên trái (nút thật nằm ở góc màn hình, không theo ảnh). Nhân vật, bục, mũi tên,
  hàng chân dung, nút Chọn vẽ sẵn được khung vòm, bục, mũi tên, bảng chọn và nút thật che lên đúng chỗ (xem toạ độ trong index.html, phần KIOT-UI)."""
import sys, cv2, numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
def save(bgr, name, q):
    Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).save(f'{out}/{name}.webp', 'WEBP', quality=q, method=6)
for name in ('start_p', 'start_l'):
    save(cv2.imread(f'{src}/{name}.png'), name, 80)
for name in ('char_p', 'char_l'):
    im = cv2.imread(f'{src}/{name}.png'); h, w = im.shape[:2]; f = im.astype(np.float32)
    bk = np.zeros((h, w), np.uint8); cv2.circle(bk, (78, 66), 62, 255, -1)
    s = 4; sm = cv2.resize(im, (w // s, h // s), interpolation=cv2.INTER_AREA); mm = cv2.dilate(cv2.resize(bk, (w // s, h // s), interpolation=cv2.INTER_NEAREST), np.ones((5, 5), np.uint8))
    fill = cv2.resize(cv2.GaussianBlur(cv2.inpaint(sm, mm, 5, cv2.INPAINT_TELEA), (0, 0), 6), (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    sb = np.clip(cv2.GaussianBlur(bk, (0, 0), 10).astype(np.float32) / 255.0 * 1.8, 0, 1)[..., None]
    save(np.clip(f * (1 - sb) + fill * sb, 0, 255).astype(np.uint8), name, 78)
