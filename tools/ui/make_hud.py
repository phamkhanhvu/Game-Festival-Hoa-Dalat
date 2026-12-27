"""make_hud.py <thư mục assets của gói "Giao diện chơi dọc"> [tệp ra, mặc định ../../ui/hud.webp]
Ghép các nút có chữ sẵn trong ảnh của gói (Bản đồ, Kho, Nhiệm vụ, Cửa hàng; Chạy, Nhảy, Chụp; hộp quà, nút menu) thành một ảnh cho màn chơi dọc.
Giữ nguyên cỡ của gói (ảnh mẫu rộng 941 px). Bảng ô bên dưới (ATLAS) phải khớp với bảng --hx/--hy trong index.html (khối KIOT-UI-CSS, phần "màn chơi dọc").
Chấm đỏ vẽ sẵn trên hộp quà được xoá (lấy góc trên trái lật sang) vì game tự hiện chấm khi có quà. Chạy với python3 -I vì thư mục ảnh là dữ liệu ngoài."""
import sys, os
from PIL import Image
src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ui', 'hud.webp')
# tên: (x, y) trong ảnh ghép; cỡ lấy theo ảnh gốc
ATLAS = { 'map':(0, 0), 'bag':(222, 0), 'tasks':(444, 0), 'shop':(668, 0), 'run':(0, 180), 'jump':(134, 180), 'photo':(270, 180), 'gift':(404, 180), 'menu':(512, 180) }
W = Image.new('RGBA', (892, 314), (0, 0, 0, 0))
for n, (x, y) in ATLAS.items():
    im = Image.open(os.path.join(src, n + '.png')).convert('RGBA')
    if n == 'gift':      # xoá chấm đỏ ở góc trên phải: lật góc trên trái của vòng nút sang
        w, h = im.size; px = im.load()
        for yy in range(0, 40):
            for xx in range(62, w): px[xx, yy] = px[w - 1 - xx, yy]
    W.paste(im, (x, y)); print('%-6s x %3d y %3d w %3d h %3d' % (n, x, y, im.size[0], im.size[1]))
W.save(out, 'WEBP', quality=90, method=6); print(out, W.size, os.path.getsize(out), 'byte')
