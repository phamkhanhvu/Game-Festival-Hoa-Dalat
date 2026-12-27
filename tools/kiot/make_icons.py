"""make_icons.py <thư mục Icon của gói 20 món trang trí> [tệp ra, mặc định ../../ui/kiotdeco.webp]
Ghép 20 ảnh biểu tượng (PNG 512×512 nền trong, tên 01_… tới 20_…) thành một ảnh 5 cột × 4 hàng, mỗi ô 160 px, cho khay đồ của màn Trang trí kiot.
Ô thứ n (đếm từ 0, theo số thứ tự món) nằm ở cột n % 5, hàng n // 5. Chạy với python3 -I vì thư mục ảnh là dữ liệu ngoài."""
import sys, glob, os
from PIL import Image
src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ui', 'kiotdeco.webp')
fs = sorted(f for f in glob.glob(os.path.join(src, '*.png')) if os.path.basename(f)[:2].isdigit())
if len(fs) != 20: sys.exit('cần đủ 20 ảnh, đang có %d' % len(fs))
C = 160; W = Image.new('RGBA', (C * 5, C * 4), (0, 0, 0, 0))
for i, f in enumerate(fs):
    if int(os.path.basename(f)[:2]) != i + 1: sys.exit('thiếu số thứ tự: ' + f)
    W.paste(Image.open(f).convert('RGBA').resize((C, C), Image.LANCZOS), ((i % 5) * C, (i // 5) * C))
W.save(out, 'WEBP', quality=84, method=6); print(out, W.size, os.path.getsize(out), 'byte')
