# Sinh map "Nông trại trong mơ": farm.glb + world_farm.js
# Dùng: python3 gen_farm.py <thư mục ra>
# Hệ toạ độ như các map khác: x về đông, z về nam, y lên trên, đơn vị mét. Mặt hồ của game nằm ở z >= 5 nên nông trại nằm trên triền đồi nhìn xuống hồ.
import sys, os, io, json, math, base64
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmesh as M
from fmesh import lin, Buf

OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'; os.makedirs(OUT, exist_ok=True)
def log(*a): print(*a, flush=True)
rng = np.random.default_rng(20261206)

# ---------- khung bản đồ ----------
X0, X1, Z0, Z1, CS = 75.0, 225.0, -165.0, -5.0, 0.5          # lưới đi lại (ô 0,5 m)
NX, NZ = int(round((X1 - X0) / CS)) + 1, int(round((Z1 - Z0) / CS)) + 1
VX0, VX1, VZ0, VZ1 = 15.0, 285.0, -255.0, -5.0               # mặt đất nhìn thấy (đồi thông bao quanh, ngoài hàng rào không đi được)
PL = 4.0                                                     # cao độ sân nông trại
BASE = 0.62                                                  # mép ngoài: sát mặt cỏ chung của game (0,6)
FX0, FX1, FZ0, FZ1 = 86.0, 214.0, -152.0, -14.0              # hàng rào quanh trại
GATE = (150.0, -14.0, 3.5)                                   # cổng: x, z, nửa bề rộng
POND = (112.0, -98.0, 10.0, 7.5); WL = PL - 0.35             # ao: tâm, bán trục; mực nước
MILL = (197.0, -110.0)
HOUSE = (126.0, -68.0); BARN = (176.0, -67.0); SILO = (179.0, -58.6)
GREEN = (176.0, -95.0, 4.5, 7.0)                             # nhà kính: tâm, nửa rộng (x), nửa dài (z)
WELL = (137.0, -84.0); SCARE = (139.6, -93.5); BOARD = (139.0, -60.2)
PADDOCK = (177.0, 195.0, -140.0, -128.0)
STALL = (160.0, -54.0)
YARD = (133.0, 167.0, -79.0, -58.0)
FIELD = (141.2, 158.8, -104.6, -82.4)
WHEAT = (190.0, 210.0, -86.0, -65.0)                         # ruộng lúa mì trang trí: x0, x1, z0, z1
PUMP = (162.0, 169.0, -104.0, -92.0)                         # luống bí ngô
COOP = (100.0, 110.0, -74.0, -66.0)                          # sân gà rào cọc trắng, chuồng ở đầu phía tây
LAKE_Y = 0.68                                                # mặt hồ chung của game
BED_X = [143, 145, 147, 149, 151, 153, 155, 157]; ROW_A = (-92.0, -84.0); ROW_B = (-103.0, -95.0)
# thứ tự mở luống theo cấp nông trại: 4 luống giữa hàng trước, rồi mỗi cấp thêm 2
BED_LV = {('A', 149): 1, ('A', 151): 1, ('A', 147): 1, ('A', 153): 1, ('A', 145): 2, ('A', 155): 2, ('A', 143): 3, ('A', 157): 3,
          ('B', 149): 4, ('B', 151): 4, ('B', 147): 5, ('B', 153): 5, ('B', 145): 6, ('B', 155): 6, ('B', 143): 7, ('B', 157): 7}

def sm(a, b, v):
    t = np.clip((np.asarray(v, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def noise(x, z, s=1.0):
    return (np.sin(x * 0.071 * s + 1.3) * np.cos(z * 0.063 * s - 0.7) + 0.6 * np.sin((x + z) * 0.043 * s + 2.1) + 0.45 * np.sin(x * 0.19 * s - z * 0.16 * s + 0.4)) / 2.05
def rect_dist(x, z, x0, x1, z0, z1):
    dx = np.maximum(np.maximum(x0 - x, x - x1), 0); dz = np.maximum(np.maximum(z0 - z, z - z1), 0); return np.hypot(dx, dz)
def seg_dist(x, z, pts):
    d = np.full(np.shape(x), 1e9)
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        vx, vz = bx - ax, bz - az; L2 = vx * vx + vz * vz; t = np.clip(((x - ax) * vx + (z - az) * vz) / L2, 0, 1); d = np.minimum(d, np.hypot(x - ax - t * vx, z - az - t * vz))
    return d

def H(x, z):
    """cao độ mặt đất"""
    x = np.asarray(x, float); z = np.asarray(z, float)
    edge = sm(VX0 + 2, VX0 + 46, x) * sm(VX1 - 2, VX1 - 46, x) * sm(VZ0 + 2, VZ0 + 52, z)
    out = rect_dist(x, z, FX0, FX1, FZ0, FZ1)                          # khoảng cách ra ngoài hàng rào
    y = (PL - BASE) * sm(-12, -48, z)                                  # triền nam: từ bờ hồ lên sân
    y = y + 14.0 * sm(-124, -184, z)                                   # đồi thông phía bắc
    y = y + 6.5 * (sm(212, 244, x) + sm(88, 56, x)) * sm(-18, -64, z)  # đồi hai bên
    y = y + (0.9 * sm(2, 34, out) + 0.10 * sm(-124, -132, z) * (out < 1)) * 1.6 * noise(x, z)   # nhấp nhô: mạnh ngoài rào, nhẹ trên đồi trong rào
    y = y + 1.6 * sm(11.5, 5.5, np.hypot(x - MILL[0], z - MILL[1]))    # gò cối xay gió
    r = np.hypot((x - POND[0]) / POND[2], (z - POND[1]) / POND[3]); y = y - 1.5 * np.clip(1 - r * r, 0, 1) ** 0.8     # lòng ao
    return BASE + y * edge

# ---------- atlas 4x4 ô (256 px) ----------
T_PLAIN, T_PLANK, T_SIDING, T_ROOF = (0, 0), (1, 0), (2, 0), (3, 0)
T_WIN, T_DOOR, T_BARNDOOR, T_STONE = (0, 1), (1, 1), (2, 1), (3, 1)
T_SIGN, T_KHO, T_BOARD, T_HAY = (0, 2), (1, 2), (2, 2), (3, 2)
T_BRICK, T_METAL, T_PRE, T_COW = (0, 3), (1, 3), (2, 3), (3, 3)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FONTS = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
def atlas_jpeg():
    im = Image.new('RGB', (1024, 1024), '#ffffff'); d = ImageDraw.Draw(im); R = np.random.default_rng(5)
    def org(t): return t[0] * 256, t[1] * 256
    def speck(t, base, n, amp, w=(2, 14), h=(1, 3)):
        x0, y0 = org(t); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill=base); b = np.array(Image.new('RGB', (1, 1), base).getpixel((0, 0)))
        for _ in range(n):
            x = x0 + R.integers(0, 256); y = y0 + R.integers(0, 256); k = 1 + R.uniform(-amp, amp); c = tuple(int(v) for v in np.clip(b * k, 0, 255))
            d.rectangle([x, y, min(x0 + 255, x + R.integers(*w)), min(y0 + 255, y + R.integers(*h))], fill=c)
    # ván gỗ dọc
    speck(T_PLANK, '#e9e2d6', 900, 0.07, (1, 3), (10, 60)); x0, y0 = org(T_PLANK)
    for k in range(0, 256, 32): d.rectangle([x0 + k, y0, x0 + k + 1, y0 + 255], fill='#a59c8c'); d.line([x0 + k + 3, y0, x0 + k + 3, y0 + 255], fill='#f6f1e8')
    # ván ốp ngang
    speck(T_SIDING, '#ece6da', 900, 0.06, (10, 60), (1, 3)); x0, y0 = org(T_SIDING)
    for k in range(0, 256, 32): d.rectangle([x0, y0 + k, x0 + 255, y0 + k + 2], fill='#a8a092'); d.line([x0, y0 + k + 4, x0 + 255, y0 + k + 4], fill='#f8f4ec')
    # ngói
    speck(T_ROOF, '#dcd6cf', 500, 0.08, (4, 20), (2, 6)); x0, y0 = org(T_ROOF)
    for j, yy in enumerate(range(0, 256, 32)):
        d.rectangle([x0, y0 + yy, x0 + 255, y0 + yy + 3], fill='#8f887f')
        for xx in range(-16 if j % 2 else 0, 256, 32): d.line([x0 + max(0, xx), y0 + yy, x0 + max(0, xx), y0 + yy + 31], fill='#a39b91', width=2)
    # cửa sổ: khung trắng, bốn ô kính, bậu hoa
    x0, y0 = org(T_WIN); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#f1ebdd'); d.rectangle([x0 + 34, y0 + 26, x0 + 221, y0 + 206], fill='#ffffff', outline='#8a8377', width=4)
    for i in range(2):
        for j in range(2): d.rectangle([x0 + 48 + i * 84, y0 + 40 + j * 80, x0 + 122 + i * 84, y0 + 112 + j * 80], fill='#6f9cc0'); d.polygon([(x0 + 52 + i * 84, y0 + 108 + j * 80), (x0 + 96 + i * 84, y0 + 44 + j * 80), (x0 + 112 + i * 84, y0 + 44 + j * 80), (x0 + 68 + i * 84, y0 + 108 + j * 80)], fill='#9fc3df')
    d.rectangle([x0 + 26, y0 + 208, x0 + 229, y0 + 240], fill='#8a5f3c')
    for k in range(12): cx = x0 + 38 + k * 16; d.ellipse([cx - 9, y0 + 196, cx + 9, y0 + 214], fill=['#e8557f', '#f6c945', '#ffffff', '#c96fd6'][k % 4]); d.ellipse([cx - 4, y0 + 212, cx + 6, y0 + 222], fill='#4f8f3c')
    # cửa gỗ
    x0, y0 = org(T_DOOR); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#f1ebdd'); d.rectangle([x0 + 30, y0 + 8, x0 + 225, y0 + 255], fill='#ffffff', outline='#8a8377', width=4); d.rectangle([x0 + 44, y0 + 22, x0 + 211, y0 + 255], fill='#3f7a6a')
    for a, b in ((36, 96), (116, 240)): d.rectangle([x0 + 60, y0 + a, x0 + 120, y0 + b], outline='#2c5b4f', width=4); d.rectangle([x0 + 135, y0 + a, x0 + 195, y0 + b], outline='#2c5b4f', width=4)
    d.rectangle([x0 + 60, y0 + 36, x0 + 120, y0 + 96], fill='#8fb7cf'); d.rectangle([x0 + 135, y0 + 36, x0 + 195, y0 + 96], fill='#8fb7cf'); d.ellipse([x0 + 190, y0 + 140, x0 + 204, y0 + 154], fill='#e8c66a')
    # cửa kho: hai cánh đỏ, nẹp trắng chéo
    x0, y0 = org(T_BARNDOOR); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#b5402f'); d.rectangle([x0 + 4, y0 + 4, x0 + 251, y0 + 255], outline='#f4efe6', width=9)
    d.line([x0 + 128, y0, x0 + 128, y0 + 255], fill='#f4efe6', width=9)
    for a, b in ((8, 124), (132, 248)): d.line([x0 + a, y0 + 8, x0 + b, y0 + 250], fill='#f4efe6', width=8); d.line([x0 + b, y0 + 8, x0 + a, y0 + 250], fill='#f4efe6', width=8)
    # đá hộc
    x0, y0 = org(T_STONE); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#8e877c')
    for j in range(5):
        xx = -R.integers(0, 40)
        while xx < 256:
            w = int(R.integers(38, 78)); k = R.uniform(0.86, 1.1); c = tuple(int(v * k) for v in (198, 190, 176))
            xa, xb = max(0, xx + 3), min(255, xx + w - 3)
            if xb - xa > 22: d.rounded_rectangle([x0 + xa, y0 + j * 51 + 3, x0 + xb, y0 + j * 51 + 48], radius=10, fill=c)
            xx += w
    # biển tên
    def sign(t, lines, bg, fg, sizes, font=FONT, border=True, y_off=0):
        x0, y0 = org(t); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill=bg)
        if border: d.rectangle([x0 + 6, y0 + 6, x0 + 249, y0 + 249], outline=fg, width=4)
        n = len(lines)
        for i, (tx, sz) in enumerate(zip(lines, sizes)):
            f = ImageFont.truetype(font, sz); w = d.textlength(tx, font=f)
            while w > 232 and sz > 12: sz -= 2; f = ImageFont.truetype(font, sz); w = d.textlength(tx, font=f)
            d.text((x0 + 128 - w / 2, y0 + y_off + 256 * (i + 0.5) / n - sz * 0.6), tx, fill=fg, font=f)
    x0, y0 = org(T_SIGN); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#6b4a2e'); d.rectangle([x0 + 5, y0 + 5, x0 + 250, y0 + 108], outline='#ffe9b0', width=3)
    for q, tx in enumerate(('NÔNG TRẠI', 'TRONG MƠ')): f = ImageFont.truetype(FONTS, 38); w = d.textlength(tx, font=f); d.text((x0 + 128 - w / 2, y0 + 10 + q * 46), tx, fill='#ffe9b0', font=f)
    sign(T_KHO, ['KHO', 'NÔNG SẢN'], '#f4efe6', '#8a2a1e', [70, 44], FONTS)
    x0, y0 = org(T_BOARD); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#8a5f3c'); d.rectangle([x0 + 10, y0 + 10, x0 + 245, y0 + 245], fill='#c9a878')
    f = ImageFont.truetype(FONT, 26); w = d.textlength('BẢNG NÔNG TRẠI', font=f); d.rectangle([x0 + 10, y0 + 10, x0 + 245, y0 + 52], fill='#3f7a4a'); d.text((x0 + 128 - w / 2, y0 + 16), 'BẢNG NÔNG TRẠI', fill='#ffffff', font=f)
    for k, (px, py, c) in enumerate([(24, 66, '#fff6c9'), (98, 62, '#ffffff'), (170, 68, '#ffe1e1'), (30, 152, '#e3f3ff'), (104, 150, '#fff6c9'), (176, 154, '#ffffff')]):
        d.rectangle([x0 + px, y0 + py, x0 + px + 60, y0 + py + 74], fill=c, outline='#a8926a'); d.ellipse([x0 + px + 26, y0 + py - 4, x0 + px + 34, y0 + py + 4], fill='#d9362d')
        for q in range(4): d.line([x0 + px + 8, y0 + py + 18 + q * 13, x0 + px + 52 - (q % 2) * 12, y0 + py + 18 + q * 13], fill='#8a8377', width=3)
    speck(T_HAY, '#d9b964', 2600, 0.16, (6, 30), (1, 3))
    # gạch
    x0, y0 = org(T_BRICK); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#d8cfc2')
    for j in range(8):
        for i in range(-1, 5):
            k = R.uniform(0.88, 1.08); c = tuple(int(v * k) for v in (176, 92, 68)); xx = i * 64 + (32 if j % 2 else 0); xa, xb = max(0, xx + 2), min(255, xx + 61)
            if xb > xa: d.rectangle([x0 + xa, y0 + j * 32 + 2, x0 + xb, y0 + j * 32 + 29], fill=c)
    # tôn sóng
    x0, y0 = org(T_METAL)
    for k in range(256): v = int(205 + 34 * math.sin(k / 256 * math.pi * 16)); d.line([x0 + k, y0, x0 + k, y0 + 255], fill=(v, v, min(255, v + 6)))
    # biển chờ xây (nửa trên: nhà kính, nửa dưới: giếng)
    x0, y0 = org(T_PRE); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#f4e7c6'); d.rectangle([x0 + 5, y0 + 5, x0 + 250, y0 + 124], outline='#7a5a34', width=4); d.rectangle([x0 + 5, y0 + 131, x0 + 250, y0 + 250], outline='#7a5a34', width=4)
    for i, (a, b_) in enumerate((('ĐẤT DỰNG', 'NHÀ KÍNH'), ('CHỖ ĐÀO', 'GIẾNG NƯỚC'))):
        for q, tx in enumerate((a, b_)): f = ImageFont.truetype(FONT, 32); w = d.textlength(tx, font=f); d.text((x0 + 128 - w / 2, y0 + i * 128 + 20 + q * 44), tx, fill='#7a5a34', font=f)
    # bò sữa
    x0, y0 = org(T_COW); d.rectangle([x0, y0, x0 + 255, y0 + 255], fill='#f6f3ee')
    for _ in range(9): cx = x0 + R.integers(20, 236); cy = y0 + R.integers(20, 236); rx = R.integers(22, 52); ry = R.integers(18, 44); d.ellipse([max(x0, cx - rx), max(y0, cy - ry), min(x0 + 255, cx + rx), min(y0 + 255, cy + ry)], fill='#2b2826')
    im.save(os.path.join(OUT, 'atlas_farm.jpg'), quality=88); bb = io.BytesIO(); im.save(bb, 'JPEG', quality=86); return bb.getvalue()

# ---------- tiện ích dựng hình ----------
def qrep(b, p, tile, col, nu=1, nv=1, nh=None):
    """tứ giác (đáy trái, đáy phải, đỉnh phải, đỉnh trái) chia nu x nv ô, mỗi ô lặp lại trọn ô atlas"""
    p = np.asarray(p, float)
    if nh is None: nh = np.cross(p[1] - p[0], p[3] - p[0])
    def at(u, v): return (p[0] * (1 - u) + p[1] * u) * (1 - v) + (p[3] * (1 - u) + p[2] * u) * v
    for i in range(nu):
        for j in range(nv): b.quad([at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)], tile, col, nh)
def panel(b, c, n2, w, h, tile, col=(1, 1, 1), off=0.04, sub=None):
    """tấm đứng (cửa, cửa sổ, biển) tâm đáy c=(x,y,z), quay mặt theo n2=(nx,nz); chữ đọc xuôi khi nhìn vào mặt"""
    n2 = np.asarray(n2, float); n2 = n2 / np.linalg.norm(n2); r = np.array([n2[1], -n2[0]]); cx, cy, cz = c; ox, oz = n2 * off
    p0 = (cx - r[0] * w / 2 + ox, cy, cz - r[1] * w / 2 + oz); p1 = (cx + r[0] * w / 2 + ox, cy, cz + r[1] * w / 2 + oz)
    b.quad([p0, p1, (p1[0], cy + h, p1[2]), (p0[0], cy + h, p0[2])], tile, col, np.array([n2[0], 0, n2[1]]), sub=sub)
def wall_box(b, c, ax, hx, hz, y0, y1, col, tile, tw=2.4, th=2.4):
    """bốn mặt tường lặp vân theo kích thước thật"""
    c = np.asarray(c, float); ax = np.asarray(ax, float); az = np.array([-ax[1], ax[0]])
    def Pt(sx, sz, y): q = c + ax * hx * sx + az * hz * sz; return (q[0], y, q[1])
    for a, b_, nd, L in (((-1, -1), (1, -1), -az, 2 * hx), ((1, -1), (1, 1), ax, 2 * hz), ((1, 1), (-1, 1), az, 2 * hx), ((-1, 1), (-1, -1), -ax, 2 * hz)):
        qrep(b, [Pt(*a, y0), Pt(*b_, y0), Pt(*b_, y1), Pt(*a, y1)], tile, col, max(1, round(L / tw)), max(1, round((y1 - y0) / th)), np.array([nd[0], 0, nd[1]]))
def gable_roof(b, c, ax, hl, hw, y0, y1, col, wallcol, walltile, over=0.6, prof=None, tile=T_ROOF):
    """mái hai dốc, nóc chạy dọc ax. prof: [(tỉ lệ ngang 0..1 tính từ mép, cao độ)] cho mái gãy khúc kiểu kho (gambrel)"""
    c = np.asarray(c, float); ax = np.asarray(ax, float); az = np.array([-ax[1], ax[0]])
    prof = prof or [(0.0, y0), (1.0, y1)]
    sl = (prof[1][1] - prof[0][1]) / max(1e-6, (prof[1][0] - prof[0][0]) * hw); pts = [(-over / hw, prof[0][1] - over * sl)] + prof[1:] if over else list(prof)   # kéo mép mái ra ngoài
    def P3(u, w, y): q = c + ax * u + az * w; return (q[0], y, q[1])
    L = hl + over
    for sg in (1, -1):
        for (t0, ya), (t1, yb) in zip(pts[:-1], pts[1:]):
            w0 = sg * hw * (1 - t0); w1 = sg * hw * (1 - t1); n = max(1, round(2 * L / 2.6))
            nh = np.array([az[0] * sg, 1.0, az[1] * sg])
            qrep(b, [P3(-L, w0, ya), P3(L, w0, ya), P3(L, w1, yb), P3(-L, w1, yb)], tile, col, n, max(1, round(math.hypot(hw * (t1 - t0), yb - ya) / 2.4)), nh)
    for sg in (1, -1):                                   # hai đầu hồi (tường)
        nh = np.array([ax[0] * sg, 0, ax[1] * sg]); poly = [P3(sg * hl, -hw, y0)] + [P3(sg * hl, -hw * (1 - t), y) for t, y in prof[1:]] + [P3(sg * hl, hw * (1 - t), y) for t, y in reversed(prof[1:-1])] + [P3(sg * hl, hw, y0)]
        b.poly(poly, wallcol, walltile, nh)
def fence(b, pts, col, h=1.15, step=2.5, rails=(0.45, 0.9), pw=0.14):
    pts = [np.asarray(p, float) for p in pts]
    for a, c in zip(pts[:-1], pts[1:]):
        L = np.hypot(*(c - a)); n = max(1, int(round(L / step))); prev = None
        for k in range(n + 1):
            q = a + (c - a) * k / n; y = float(H(q[0], q[1])); b.box(q, (1, 0), pw / 2, pw / 2, y - 0.1, y + h, col, T_PLAIN)
            if prev is not None:
                for r in rails: b.beam((prev[0][0], prev[1] + r, prev[0][1]), (q[0], y + r, q[1]), 0.05, col, T_PLAIN, h=0.11, caps=False)
            prev = (q, y)

C = dict(cream=lin('#f6f0e2'), white=lin('#fbf8f1'), red=lin('#b5402f'), roof=lin('#a8483a'), roofg=lin('#5f7d5a'), roofd=lin('#7a3a30'), wood=lin('#9a6b43'), woodd=lin('#6b4a2e'), woodl=lin('#c79a63'),
         stone=lin('#c9c2b4'), fencew=lin('#f1ece0'), metal=lin('#c9d0d6'), hay=lin('#e8c96a'), teal=lin('#3f7a6a'), dark=lin('#2b2a28'), green=lin('#4f8f3c'), leaf=lin('#3f7d3a'), brick=lin('#ffffff'),
         soil=lin('#6f4f34'), blue=lin('#4d7fb0'), straw=lin('#d9b45a'), pink=lin('#e8557f'), yellow=lin('#f4cf45'),
         roofb=lin('#5b7189'), roofs=lin('#59626f'), rail=lin('#c39a66'), bark=lin('#5e4330'), logend=lin('#e3c08f'), gold=lin('#ecc75c'), goldd=lin('#b98f38'), pumpkin=lin('#e8822a'), pumpkind=lin('#c9661f'),
         hull=lin('#f4f1ea'), sail=lin('#fbf7ee'), navy=lin('#35557a'), comb=lin('#d8362c'), hen=lin('#b97a45'))
WGL = Buf()          # ô kính sáng đèn của các cửa sổ (vật liệu WinGlow)
def win(b, c, n2, w, h, off=0.04):
    """cửa sổ: tấm khung (ô atlas T_WIN) và bốn ô kính sáng đèn đặt sát phía trước"""
    panel(b, c, n2, w, h, T_WIN, off=off)
    n2 = np.asarray(n2, float); n2 = n2 / np.linalg.norm(n2); r = np.array([n2[1], -n2[0]]); cx, cy, cz = c; o2 = n2 * (off + 0.015)
    for u0, u1 in ((48 / 256, 122 / 256), (132 / 256, 206 / 256)):
        for v0, v1 in ((1 - 112 / 256, 1 - 40 / 256), (1 - 192 / 256, 1 - 120 / 256)):
            WGL.quad([(cx + r[0] * (u - 0.5) * w + o2[0], cy + v * h, cz + r[1] * (u - 0.5) * w + o2[1]) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], T_PLAIN, (1, 1, 1), np.array([n2[0], 0, n2[1]]))

def house(b, cx, cz):
    y = PL; c = (cx, cz); E = (1.0, 0.0)
    b.box(c, E, 4.7, 4.2, y - 0.6, y + 0.45, C['stone'], T_STONE)
    wall_box(b, c, E, 4.5, 4.0, y + 0.45, y + 3.4, C['cream'], T_SIDING, 2.6, 2.95)
    gable_roof(b, c, E, 4.5, 4.0, y + 3.4, y + 7.3, C['roofb'], C['cream'], T_PLANK, over=0.7)
    # mặt trước quay về sân (phía đông)
    fx = cx + 4.5
    panel(b, (fx, y + 0.45, cz), (1, 0), 1.25, 2.3, T_DOOR)
    for dz in (-2.5, 2.5): win(b, (fx, y + 1.15, cz + dz), (1, 0), 1.5, 1.6)
    win(b, (fx, y + 4.2, cz), (1, 0), 1.2, 1.3)                                     # cửa sổ áp mái
    for sz in (-1, 1):
        for dx in (-2.3, 1.2): win(b, (cx + dx, y + 1.15, cz + sz * 4.0), (0, sz), 1.5, 1.6)
    win(b, (cx - 4.5, y + 1.15, cz - 1.5), (-1, 0), 1.5, 1.6); win(b, (cx - 4.5, y + 4.2, cz), (-1, 0), 1.2, 1.3)
    # hiên gỗ có mái che
    b.box((fx + 1.15, cz), E, 1.15, 3.4, y - 0.3, y + 0.4, C['woodl'], T_PLANK, topcol=C['woodl'])
    for dz in (-3.2, 0.0, 3.2):
        if dz: b.box((fx + 2.1, cz + dz), E, 0.09, 0.09, y + 0.4, y + 2.95, C['white'])
    for dz in (-1.6, 1.6): b.beam((fx + 2.1, y + 1.25, cz + dz * 2 - np.sign(dz) * 0.1), (fx + 2.1, y + 1.25, cz + np.sign(dz) * 0.75), 0.06, C['white'], h=0.08)
    b.quad([(fx - 0.05, y + 3.45, cz - 3.7), (fx - 0.05, y + 3.45, cz + 3.7), (fx + 2.55, y + 2.85, cz + 3.7), (fx + 2.55, y + 2.85, cz - 3.7)], T_ROOF, C['roofb'], np.array([0.3, 1, 0]))
    for k in range(2): b.box((fx + 2.55 + k * 0.32, cz), E, 0.16, 0.75, y - 0.3, y + 0.24 - k * 0.2, C['stone'], T_STONE)
    # ống khói
    b.box((cx - 1.8, cz + 1.4), E, 0.42, 0.42, y + 4.6, y + 8.2, C['brick'], T_BRICK); b.box((cx - 1.8, cz + 1.4), E, 0.52, 0.52, y + 8.2, y + 8.4, C['stone'])
    return [(cx - 4.9, cx + 6.95, cz - 4.4, cz + 4.4, 7.5)]

def barn(b, cx, cz):
    y = PL; c = (cx, cz); E = (1.0, 0.0); hl, hw = 6.0, 4.5
    b.box(c, E, hl + 0.15, hw + 0.15, y - 0.6, y + 0.35, C['stone'], T_STONE)
    wall_box(b, c, E, hl, hw, y + 0.35, y + 4.2, C['red'], T_PLANK, 2.4, 3.85)
    prof = [(0.0, y + 4.2), (0.42, y + 6.5), (1.0, y + 7.7)]
    gable_roof(b, c, E, hl, hw, y + 4.2, y + 7.7, C['roofs'], C['red'], T_PLANK, over=0.55, prof=prof)
    fx = cx - hl                                                                                # đầu hồi phía tây quay ra sân
    panel(b, (fx, y + 0.35, cz), (-1, 0), 3.6, 3.3, T_BARNDOOR)
    panel(b, (fx, y + 3.95, cz), (-1, 0), 3.2, 1.25, T_KHO, off=0.06, sub=(0.0, 0.16, 1.0, 0.84))
    win(b, (fx, y + 5.55, cz), (-1, 0), 1.2, 1.2, off=0.06)
    for sz in (-1, 1):
        for dx in (-3.2, 0.0, 3.2): win(b, (cx + dx, y + 1.7, cz + sz * hw), (0, sz), 1.3, 1.4)
        for dx in (-hl, hl): b.box((cx + dx, cz + sz * hw), E, 0.1, 0.1, y + 0.35, y + 4.2, C['white'])        # nẹp góc trắng
    panel(b, (cx + hl, y + 0.35, cz), (1, 0), 3.6, 3.3, T_BARNDOOR)
    return [(cx - hl - 0.3, cx + hl + 0.3, cz - hw - 0.3, cz + hw + 0.3, 8.0)]

def silo(b, cx, cz):
    y = PL; b.prism((cx, cz), 1.9, 1.9, y - 0.3, y + 8.2, 14, C['metal'], T_METAL, cap=False); b.prism((cx, cz), 1.95, 0.0, y + 8.2, y + 9.6, 14, C['roofs'], T_PLAIN)
    b.prism((cx, cz), 1.98, 1.98, y + 2.6, y + 2.8, 14, C['dark'], T_PLAIN, cap=False); b.prism((cx, cz), 1.98, 1.98, y + 5.4, y + 5.6, 14, C['dark'], T_PLAIN, cap=False)

def windmill(b, bl, cx, cz):
    y = float(H(cx, cz)) - 0.1
    b.prism((cx, cz), 2.7, 2.7, y - 1.0, y + 0.5, 8, C['stone'], T_STONE, rot=math.pi / 8)
    b.prism((cx, cz), 2.4, 1.5, y + 0.5, y + 8.6, 8, C['white'], T_PLAIN, cap=False, rot=math.pi / 8)
    for yy in (2.9, 5.6): rr = 2.4 - (yy - 0.5) / 8.1 * 0.9 + 0.03; b.prism((cx, cz), rr, rr - 0.02, y + yy, y + yy + 0.16, 8, C['woodl'], T_PLAIN, cap=False, rot=math.pi / 8)
    b.prism((cx, cz), 1.75, 1.75, y + 8.6, y + 8.9, 8, C['woodd'], T_PLAIN, rot=math.pi / 8)
    b.prism((cx, cz), 1.9, 0.0, y + 8.9, y + 10.9, 8, C['roof'], T_ROOF, rot=math.pi / 8)
    b.box((cx, cz + 2.0), (1, 0), 0.72, 0.3, y + 0.5, y + 2.75, C['woodd'], T_PLANK); panel(b, (cx, y + 0.5, cz + 2.3), (0, 1), 1.1, 2.1, T_DOOR, off=0.03)
    for a, yy in ((math.pi / 2, 4.6), (-math.pi / 4, 5.4), (math.pi * 1.25, 3.4)):
        r = 2.4 - (yy - 0.5) / 8.1 * 0.9 + 0.02; win(b, (cx + math.cos(a) * r, y + yy, cz + math.sin(a) * r), (math.cos(a), math.sin(a)), 0.8, 0.95, off=0.04)
    hub = np.array([cx, y + 8.2, cz + 2.15]); b.beam((cx, y + 8.2, cz + 0.6), hub, 0.3, C['woodd'])
    # cánh quạt: mặt phẳng XY, quay quanh trục z đi qua trục quạt
    bl.box((hub[0], hub[2]), (1, 0), 0.3, 0.14, hub[1] - 0.3, hub[1] + 0.3, C['woodd'], bottom=True)
    for k in range(4):
        a = k * math.pi / 2 + 0.35; d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-math.sin(a), math.cos(a), 0])
        bl.beam(hub + d * 0.2, hub + d * 6.0, 0.16, C['woodd'], h=0.12)
        p0 = hub + d * 1.4 + s * 0.12; p1 = hub + d * 5.9 + s * 0.12; p2 = p1 + s * 1.15; p3 = p0 + s * 1.15
        for sgz in (0.03, -0.03): bl.quad([p0 + (0, 0, sgz), p1 + (0, 0, sgz), p2 + (0, 0, sgz), p3 + (0, 0, sgz)], T_PLAIN, C['fencew'], np.array([0, 0, 1.0 if sgz > 0 else -1.0]))
        for t in np.linspace(0.0, 1.0, 6): q = p0 + (p1 - p0) * t; bl.beam(q + (0, 0, 0.05), q + s * 1.15 + (0, 0, 0.05), 0.05, C['woodd'], h=0.05, caps=False)
        bl.beam(p3 + (0, 0, 0.05), p2 + (0, 0, 0.05), 0.05, C['woodd'], h=0.05, caps=False)
    return hub

def greenhouse(fr, gl, pre):
    cx, cz, hx, hz = GREEN; y = PL; wh, rh = 2.3, 3.9; W = C['white']
    # nền chờ xây: khung gỗ sát đất và biển
    for (a, b2) in (((cx - hx, cz - hz), (cx + hx, cz - hz)), ((cx + hx, cz - hz), (cx + hx, cz + hz)), ((cx + hx, cz + hz), (cx - hx, cz + hz)), ((cx - hx, cz + hz), (cx - hx, cz - hz))):
        pre.beam((a[0], y + 0.12, a[1]), (b2[0], y + 0.12, b2[1]), 0.16, C['woodl'], h=0.24)
    pre.box((cx, cz + hz + 0.9), (1, 0), 0.06, 0.06, y, y + 1.5, C['woodd']); panel(pre, (cx, y + 0.9, cz + hz + 0.9), (0, 1), 1.5, 0.75, T_PRE, off=0.07, sub=(0, 0, 1, 0.5)); panel(pre, (cx, y + 0.9, cz + hz + 0.9), (0, -1), 1.5, 0.75, T_PRE, off=0.07, sub=(0, 0, 1, 0.5))
    # khung
    fr.box((cx, cz), (1, 0), hx + 0.1, hz + 0.1, y - 0.3, y + 0.3, C['stone'], T_STONE, top=False)
    zs = np.linspace(cz - hz, cz + hz, 8)
    for z in zs:
        for sx in (-1, 1): fr.box((cx + sx * hx, z), (1, 0), 0.05, 0.05, y + 0.3, y + wh, W); fr.beam((cx + sx * hx, y + wh, z), (cx, y + rh, z), 0.09, W, h=0.09)
    for sx in (-1, 1): fr.beam((cx + sx * hx, y + wh, cz - hz), (cx + sx * hx, y + wh, cz + hz), 0.09, W, h=0.09); fr.beam((cx + sx * hx, y + 1.25, cz - hz), (cx + sx * hx, y + 1.25, cz + hz), 0.06, W, h=0.06)
    fr.beam((cx, y + rh, cz - hz), (cx, y + rh, cz + hz), 0.1, W, h=0.1)
    for z, nz in ((cz - hz, -1), (cz + hz, 1)):
        fr.beam((cx - hx, y + wh, z), (cx + hx, y + wh, z), 0.08, W, h=0.08)
        for dx in (-1.6, 1.6) if nz > 0 else (-2.2, 0.0, 2.2): fr.box((cx + dx, z), (1, 0), 0.05, 0.05, y + 0.3, y + wh + (hx - abs(dx)) / hx * (rh - wh), W)
    # kính
    for sx in (-1, 1):
        gl.quad([(cx + sx * hx, y + 0.3, cz - hz), (cx + sx * hx, y + 0.3, cz + hz), (cx + sx * hx, y + wh, cz + hz), (cx + sx * hx, y + wh, cz - hz)], T_PLAIN, (1, 1, 1), np.array([sx, 0, 0.0]))
        gl.quad([(cx + sx * hx, y + wh, cz - hz), (cx + sx * hx, y + wh, cz + hz), (cx, y + rh, cz + hz), (cx, y + rh, cz - hz)], T_PLAIN, (1, 1, 1), np.array([sx, 1, 0.0]))
    for z, nz in ((cz - hz, -1.0), (cz + hz, 1.0)):
        if nz < 0: gl.poly([(cx - hx, y + 0.3, z), (cx + hx, y + 0.3, z), (cx + hx, y + wh, z), (cx, y + rh, z), (cx - hx, y + wh, z)], (1, 1, 1), T_PLAIN, (0, 0, nz))
        else:
            for sx in (-1, 1): gl.poly([(cx + sx * 1.6, y + 0.3, z), (cx + sx * hx, y + 0.3, z), (cx + sx * hx, y + wh, z), (cx + sx * 1.6, y + wh + (hx - 1.6) / hx * (rh - wh), z)], (1, 1, 1), T_PLAIN, (0, 0, nz))
            gl.poly([(cx - 1.6, y + 2.3, z), (cx + 1.6, y + 2.3, z), (cx + 1.6, y + wh + (hx - 1.6) / hx * (rh - wh), z), (cx, y + rh, z), (cx - 1.6, y + wh + (hx - 1.6) / hx * (rh - wh), z)], (1, 1, 1), T_PLAIN, (0, 0, nz))
    # bàn ươm cây giống
    R = np.random.default_rng(3)
    for sx in (-1, 1):
        fr.box((cx + sx * 2.4, cz - 0.3), (0, 1), hz - 1.4, 1.0, y + 0.75, y + 0.9, C['woodl'], T_PLANK)
        for z in np.linspace(cz - hz + 1.4, cz + hz - 2.0, 5):
            for dx in (-0.8, 0.8): fr.box((cx + sx * 2.4 + dx, z), (1, 0), 0.05, 0.05, y, y + 0.75, C['woodd'])
        for z in np.arange(cz - hz + 1.5, cz + hz - 2.0, 0.62):
            for dx in (-0.55, 0.0, 0.55):
                hgt = R.uniform(0.18, 0.42); fr.prism((cx + sx * 2.4 + dx, z), 0.2, 0.0, y + 0.9, y + 0.9 + hgt, 5, [C['green'], C['leaf'], lin('#7fb84f')][int(R.integers(3))], rot=R.uniform(0, 6))
    return [(cx - hx - 0.3, cx + hx + 0.3, cz - hz - 0.3, cz + hz + 0.3, 4.2)]

def well(up, pre):
    cx, cz = WELL; y = PL
    for k in range(9): a = k * 2 * math.pi / 9; pre.prism((cx + math.cos(a) * 0.95, cz + math.sin(a) * 0.95), 0.2, 0.14, y - 0.05, y + 0.2, 5, C['stone'], rot=a)
    pre.box((cx + 1.5, cz + 0.6), (1, 0), 0.05, 0.05, y, y + 1.35, C['woodd'])
    for nz in (1, -1): panel(pre, (cx + 1.5, y + 0.8, cz + 0.6), (0, nz), 1.3, 0.62, T_PRE, off=0.06, sub=(0, 0.5, 1, 1))
    up.prism((cx, cz), 1.0, 1.0, y - 0.2, y + 0.85, 12, C['stone'], T_STONE, cap=False); up.prism((cx, cz), 0.78, 0.78, y + 0.55, y + 0.6, 12, lin('#2f6f8f'), T_PLAIN)
    for k in range(12):
        a0 = k * math.pi / 6; a1 = a0 + math.pi / 6; up.quad([(cx + math.cos(a0) * 0.78, y + 0.85, cz + math.sin(a0) * 0.78), (cx + math.cos(a1) * 0.78, y + 0.85, cz + math.sin(a1) * 0.78), (cx + math.cos(a1) * 1.0, y + 0.85, cz + math.sin(a1) * 1.0), (cx + math.cos(a0) * 1.0, y + 0.85, cz + math.sin(a0) * 1.0)], T_STONE, C['stone'], np.array([0, 1.0, 0]))
    for sx in (-1, 1): up.box((cx + sx * 1.0, cz), (1, 0), 0.07, 0.07, y, y + 2.5, C['woodd'])
    up.beam((cx - 1.0, y + 1.95, cz), (cx + 1.0, y + 1.95, cz), 0.12, C['woodl'])
    gable_roof(up, (cx, cz), (1.0, 0.0), 1.15, 0.8, y + 2.5, y + 3.15, C['roof'], C['woodl'], T_PLANK, over=0.15)
    up.beam((cx + 0.2, y + 1.95, cz), (cx + 0.2, y + 1.1, cz), 0.03, C['dark']); up.prism((cx + 0.2, cz), 0.16, 0.2, y + 0.82, y + 1.1, 8, C['woodl'], T_PLANK)

def scarecrow(up):
    cx, cz = SCARE; y = PL
    up.box((cx, cz), (1, 0), 0.05, 0.05, y, y + 2.1, C['woodd']); up.beam((cx - 0.85, y + 1.55, cz), (cx + 0.85, y + 1.55, cz), 0.07, C['woodd'])
    up.box((cx, cz), (1, 0), 0.34, 0.16, y + 0.95, y + 1.72, lin('#c9453b'), T_PLANK)
    for sx in (-1, 1): up.beam((cx + sx * 0.34, y + 1.56, cz), (cx + sx * 0.82, y + 1.5, cz), 0.2, lin('#c9453b'), h=0.2); up.prism((cx + sx * 0.9, cz), 0.1, 0.02, y + 1.38, y + 1.62, 5, C['straw'], T_HAY)
    up.box((cx, cz), (1, 0), 0.3, 0.14, y + 0.55, y + 0.95, lin('#3d4f7a'))
    up.prism((cx, cz), 0.21, 0.21, y + 1.76, y + 2.14, 8, lin('#ead7a8'), T_HAY); up.prism((cx, cz), 0.5, 0.5, y + 2.1, y + 2.14, 10, C['straw'], T_HAY); up.prism((cx, cz), 0.26, 0.05, y + 2.14, y + 2.5, 10, C['straw'], T_HAY)
    for dx in (-0.08, 0.08): panel(up, (cx + dx, y + 1.93, cz + 0.2), (0, 1), 0.05, 0.05, T_PLAIN, C['dark'], off=0.02)

def sprinklers(up):
    y = PL
    for row in (ROW_A, ROW_B):
        for x in (BED_X[0::2] if row is ROW_A else BED_X[1::2]):
            z = row[0] - 0.55 if row is ROW_A else row[1] + 0.55
            up.box((x, z), (1, 0), 0.03, 0.03, y, y + 0.95, C['metal']); up.prism((x, z), 0.09, 0.05, y + 0.95, y + 1.05, 6, lin('#2f6fc0'))
            up.beam((x - 0.22, y + 0.99, z), (x + 0.22, y + 0.99, z), 0.03, C['metal'])
    up.beam((143.0, y + 0.04, ROW_A[0] - 0.55), (157.0, y + 0.04, ROW_A[0] - 0.55), 0.07, C['dark']); up.beam((143.0, y + 0.04, ROW_B[1] + 0.55), (157.0, y + 0.04, ROW_B[1] + 0.55), 0.07, C['dark'])
    up.beam((WELL[0], y + 0.04, WELL[1] - 1.0), (WELL[0], y + 0.04, ROW_A[0] - 0.55), 0.07, C['dark']); up.beam((WELL[0], y + 0.04, ROW_A[0] - 0.55), (143.0, y + 0.04, ROW_A[0] - 0.55), 0.07, C['dark'])

def board(b):
    cx, cz = BOARD; y = PL
    for dz in (-1.0, 1.0): b.box((cx, cz + dz), (1, 0), 0.07, 0.07, y, y + 2.45, C['woodd'])
    b.box((cx, cz), (0, 1), 1.08, 0.05, y + 0.85, y + 2.15, C['woodl'], T_PLANK); panel(b, (cx + 0.05, y + 0.9, cz), (1, 0), 2.0, 1.2, T_BOARD, off=0.02)
    gable_roof(b, (cx, cz), (0.0, 1.0), 1.25, 0.42, y + 2.4, y + 2.75, C['roof'], C['woodl'], T_PLANK, over=0.12)

def gate(b):
    gx, gz, hw = GATE; y = float(H(gx, gz))
    for sx in (-1, 1): b.box((gx + sx * (hw + 0.2), gz), (1, 0), 0.2, 0.2, y - 0.3, y + 5.5, C['woodd'], T_PLANK); b.box((gx + sx * (hw + 0.2), gz), (1, 0), 0.3, 0.3, y - 0.3, y + 0.5, C['stone'], T_STONE)
    b.beam((gx - hw - 0.7, y + 5.4, gz), (gx + hw + 0.7, y + 5.4, gz), 0.26, C['woodd'], T_PLANK); b.beam((gx - hw - 0.4, y + 3.3, gz), (gx + hw + 0.4, y + 3.3, gz), 0.16, C['woodd'], T_PLANK)
    b.box((gx, gz), (1, 0), 2.35, 0.05, y + 3.38, y + 5.28, C['woodl'], T_PLANK)
    for nz in (1, -1): panel(b, (gx, y + 3.42, gz), (0, nz), 4.5, 1.82, T_SIGN, off=0.07, sub=(0.0, 0.01, 1.0, 0.435))
    # hai cánh cổng mở vào trong
    for sx in (-1, 1):
        a = np.array([gx + sx * hw, gz]); d = np.array([sx * 0.35, -0.94]); e = a + d * 3.0; ya = float(H(*a)); ye = float(H(*e))
        for r in (0.3, 0.75, 1.2): b.beam((a[0], ya + r, a[1]), (e[0], ye + r, e[1]), 0.05, C['rail'], h=0.11)
        b.beam((a[0], ya + 0.3, a[1]), (e[0], ye + 1.2, e[1]), 0.05, C['rail'], h=0.09)
        for t in (0.0, 1.0): q = a + d * 3.0 * t; yq = float(H(*q)); b.box(q, (1, 0), 0.06, 0.06, yq, yq + 1.35, C['rail'])

def cow(b, x, z, ang, seed=0):
    y = float(H(x, z)); ax = np.array([math.cos(ang), math.sin(ang)]); az = np.array([-ax[1], ax[0]])
    b.box((x, z), ax, 0.95, 0.36, y + 0.62, y + 1.38, (1, 1, 1), T_COW, bottom=True)
    hc = np.array([x, z]) + ax * 1.2; b.box(hc, ax, 0.3, 0.22, y + 0.95, y + 1.5, (1, 1, 1), T_COW, bottom=True); b.box(hc + ax * 0.3, ax, 0.12, 0.17, y + 0.95, y + 1.2, lin('#e9b7a8'))
    for s in (-1, 1):
        b.prism(hc - ax * 0.12 + az * s * 0.2, 0.05, 0.01, y + 1.5, y + 1.68, 4, lin('#e8dfc9'))
        for f in (-0.7, 0.7): b.box(np.array([x, z]) + ax * f + az * s * 0.24, ax, 0.08, 0.08, y, y + 0.64, lin('#f1ece4') if (seed + (f > 0) + (s > 0)) % 2 else C['dark'])
    b.beam((x - ax[0] * 0.95, y + 1.3, z - ax[1] * 0.95), (x - ax[0] * 1.08, y + 0.7, z - ax[1] * 1.08), 0.05, C['dark'])
def duck(b, x, z, ang):
    ax = np.array([math.cos(ang), math.sin(ang)]); b.box((x, z), ax, 0.26, 0.15, WL - 0.02, WL + 0.2, lin('#fbfbf6'), bottom=False); b.box(np.array([x, z]) + ax * 0.24, ax, 0.09, 0.08, WL + 0.14, WL + 0.4, lin('#fbfbf6')); b.box(np.array([x, z]) + ax * 0.36, ax, 0.06, 0.05, WL + 0.24, WL + 0.3, lin('#f2a02f'))
def hay(b, x, z, ang=0.0, n=3):
    ax = (math.cos(ang), math.sin(ang)); y = PL
    for lv in range(n):
        for k in range(n - lv): b.box((x + ax[0] * (k - (n - lv - 1) / 2) * 1.25, z + ax[1] * (k - (n - lv - 1) / 2) * 1.25), ax, 0.6, 0.38, y + lv * 0.62, y + lv * 0.62 + 0.6, C['hay'], T_HAY)
def crate(b, x, z, y, col):
    b.box((x, z), (1, 0), 0.38, 0.28, y, y + 0.36, C['woodl'], T_PLANK, top=False)
    for i in range(3):
        for j in range(2): b.prism((x - 0.24 + i * 0.24, z - 0.12 + j * 0.24), 0.12, 0.06, y + 0.3, y + 0.46, 5, col)
def bench(b, x, z, ang, y=None):
    """băng ghế gỗ có tựa lưng và tay vịn: tâm (x, z), thân ghế dọc theo góc ang; người ngồi nhìn về hướng (-sin ang, cos ang).
    y: cao độ chân ghế (mặc định theo mặt đất; trên đất dốc mặt ghế nằm ngang, chân dài xuống tới đất)"""
    c = np.array([x, z], float); ax = np.array([math.cos(ang), math.sin(ang)]); az = np.array([-ax[1], ax[0]]); lt, dk = C['woodl'], C['woodd']
    if y is None: hs = [float(H(*(c + ax * s + az * d))) for s in (-0.78, 0.78) for d in (-0.24, 0.17)]; y = max(hs); y0 = min(hs) - 0.08
    else: y0 = y
    for d in (-0.15, 0.0, 0.15): b.box(c + az * d, ax, 0.9, 0.065, y + 0.4, y + 0.45, lt, T_PLANK, bottom=True)              # mặt ngồi ba nan
    for ya, yb in ((0.58, 0.71), (0.77, 0.9)): b.box(c - az * 0.24, ax, 0.9, 0.025, y + ya, y + yb, lt, T_PLANK, bottom=True)   # tựa lưng hai nan
    for s in (-0.78, 0.78):
        q = c + ax * s
        b.box(q + az * 0.17, ax, 0.035, 0.035, y0, y + 0.62, dk); b.box(q - az * 0.24, ax, 0.035, 0.035, y0, y + 0.93, dk)      # chân trước, chân sau
        b.box(q - az * 0.035, ax, 0.035, 0.24, y + 0.33, y + 0.4, dk); b.box(q - az * 0.035, ax, 0.045, 0.27, y + 0.62, y + 0.67, dk)   # thanh đỡ mặt ngồi, tay vịn
def picnic(b, x, z, ang=0.0):
    """bàn picnic liền hai băng ghế: mặt bàn dài theo góc ang"""
    y = float(H(x, z)); c = np.array([x, z], float); ax = np.array([math.cos(ang), math.sin(ang)]); az = np.array([-ax[1], ax[0]]); lt, dk = C['woodl'], C['woodd']
    for d in (-0.29, 0.0, 0.29): b.box(c + az * d, ax, 0.95, 0.135, y + 0.72, y + 0.78, lt, T_PLANK, bottom=True)              # mặt bàn ba tấm
    for sd in (-1, 1):
        for d in (0.7, 0.86): b.box(c + az * sd * d, ax, 0.95, 0.07, y + 0.42, y + 0.47, lt, T_PLANK, bottom=True)             # băng ghế hai nan
    for sx in (-0.7, 0.7):
        q = c + ax * sx
        for sd in (-1, 1): p0 = q + az * sd * 0.85; p1 = q - az * sd * 0.3; b.beam((p0[0], y, p0[1]), (p1[0], y + 0.72, p1[1]), 0.07, dk)   # chân chữ A
        p0 = q - az * 0.9; p1 = q + az * 0.9; b.beam((p0[0], y + 0.39, p0[1]), (p1[0], y + 0.39, p1[1]), 0.07, dk, h=0.06)      # thanh ngang đỡ hai băng ghế

# ---------- vật trang trí thêm (20.12.2026): cuộn rơm, đống củi, bí ngô, thùng gỗ, chuồng gà, ruộng lúa mì, cầu tàu, thuyền buồm ----------
def hcyl(b, c, ax, r, L, yc, col, tile=T_PLAIN, n=12, capcol=None, captile=None):
    """trụ nằm ngang: tâm c=(x,z), trục ax (trên mặt bằng), bán kính r, dài L, cao độ tâm yc"""
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); c3 = np.array([c[0], yc, c[1]]); a3 = np.array([ax[0], 0, ax[1]]); s3 = np.array([-ax[1], 0, ax[0]]); up = np.array([0, 1.0, 0])
    ring = [up * math.cos(t) * r + s3 * math.sin(t) * r for t in np.arange(n + 1) * 2 * np.pi / n]
    for k in range(n): b.quad([c3 - a3 * L / 2 + ring[k], c3 + a3 * L / 2 + ring[k], c3 + a3 * L / 2 + ring[k + 1], c3 - a3 * L / 2 + ring[k + 1]], tile, col, ring[k] + ring[k + 1])
    for sg in (-1, 1): b.poly([c3 + a3 * sg * L / 2 + q for q in ring[:-1]], capcol if capcol is not None else col, captile or tile, a3 * sg)
def round_bale(b, x, z, ang):
    y = float(H(x, z)); hcyl(b, (x, z), (math.cos(ang), math.sin(ang)), 0.78, 1.35, y + 0.74, C['hay'], T_HAY, 12, capcol=lin('#f0d88a'), captile=T_HAY)
def log_pile(b, x, z, ang, rows=(4, 3, 2), L=1.7, r=0.17):
    y = float(H(x, z)); ax = np.array([math.cos(ang), math.sin(ang)]); az = np.array([-ax[1], ax[0]])
    for lv, n in enumerate(rows):
        for k in range(n): hcyl(b, np.array([x, z]) + az * (k - (n - 1) / 2) * 2 * r * 1.02, ax, r, L * (0.94 + 0.1 * ((k + lv) % 2)), y + r + lv * r * 1.74, C['bark'], T_PLAIN, 8, capcol=C['logend'])
    for sg in (-1, 1): b.box(np.array([x, z]) + az * sg * (rows[0] * r + 0.1), ax, 0.05, 0.05, y - 0.1, y + rows[0] * r * 1.25, C['woodd'])
def stump_axe(b, x, z):
    y = float(H(x, z)); b.prism((x, z), 0.3, 0.27, y - 0.05, y + 0.42, 9, C['bark'], T_PLAIN, capcol=C['logend'])
    b.beam((x - 0.05, y + 0.46, z), (x + 0.42, y + 0.96, z + 0.1), 0.045, C['woodl']); b.box((x - 0.03, z), (1, 0), 0.03, 0.1, y + 0.4, y + 0.6, C['metal'])
def pumpkin(b, x, z, s=1.0, col=None):
    y = float(H(x, z)); col = C['pumpkin'] if col is None else np.clip(col, 0, 1)
    b.prism((x, z), 0.17 * s, 0.3 * s, y, y + 0.13 * s, 8, col, cap=False); b.prism((x, z), 0.3 * s, 0.3 * s, y + 0.13 * s, y + 0.25 * s, 8, col, cap=False); b.prism((x, z), 0.3 * s, 0.13 * s, y + 0.25 * s, y + 0.37 * s, 8, C['pumpkind'])
    b.prism((x, z), 0.035 * s, 0.03 * s, y + 0.37 * s, y + 0.5 * s, 5, lin('#6f7f3a'))
def barrel(b, x, z):
    y = float(H(x, z)); b.prism((x, z), 0.27, 0.33, y, y + 0.42, 10, C['wood'], T_PLANK, cap=False); b.prism((x, z), 0.33, 0.27, y + 0.42, y + 0.84, 10, C['wood'], T_PLANK, capcol=C['woodd'])
    for yy in (0.1, 0.42, 0.74): rr = 0.345 - abs(yy - 0.42) * 0.14; b.prism((x, z), rr, rr, y + yy - 0.03, y + yy + 0.03, 10, C['dark'], cap=False)
def milk_can(b, x, z):
    y = float(H(x, z)); b.prism((x, z), 0.17, 0.17, y, y + 0.44, 9, C['metal'], T_METAL, cap=False); b.prism((x, z), 0.17, 0.09, y + 0.44, y + 0.58, 9, C['metal'], cap=False); b.prism((x, z), 0.1, 0.1, y + 0.58, y + 0.66, 9, C['metal'])
def chicken(b, x, z, ang, col):
    y = float(H(x, z)); ax = np.array([math.cos(ang), math.sin(ang)]); c = np.array([x, z])
    b.box(c, ax, 0.17, 0.11, y + 0.12, y + 0.34, col, bottom=True); b.box(c - ax * 0.2, ax, 0.06, 0.07, y + 0.24, y + 0.42, col)
    hc = c + ax * 0.17; b.box(hc, ax, 0.07, 0.07, y + 0.3, y + 0.5, col); b.box(hc, ax, 0.03, 0.02, y + 0.5, y + 0.56, C['comb']); b.box(hc + ax * 0.09, ax, 0.03, 0.025, y + 0.38, y + 0.43, lin('#f2a02f'))
    for s_ in (-0.05, 0.05): b.box(c + np.array([-ax[1], ax[0]]) * s_, ax, 0.012, 0.012, y, y + 0.13, lin('#f2a02f'))
def picket(b, pts, h=0.8, step=0.36):
    """hàng rào cọc trắng"""
    pts = [np.asarray(p, float) for p in pts]; col = C['white']
    for a, c in zip(pts[:-1], pts[1:]):
        L = np.hypot(*(c - a)); d = (c - a) / L; n = max(1, int(round(L / step))); ya = float(H(*a)); yc = float(H(*c))
        for r in (0.22, 0.58): b.beam((a[0], ya + r, a[1]), (c[0], yc + r, c[1]), 0.035, col, T_PLAIN, h=0.07, caps=False)
        for k in range(n + 1):
            q = a + (c - a) * k / n; y = float(H(q[0], q[1])); post = k % 6 == 0
            b.box(q, d, 0.05 if post else 0.035, 0.05 if post else 0.02, y - 0.05, y + (h + 0.12 if post else h), col, T_PLAIN)
def coop(b):
    x0, x1, z0, z1 = COOP; y = PL; cx, cz = x0 + 2.0, (z0 + z1) / 2
    for sx in (-1, 1):
        for sz in (-1, 1): b.box((cx + sx * 0.95, cz + sz * 0.75), (1, 0), 0.06, 0.06, y, y + 0.55, C['woodd'])
    b.box((cx, cz), (1, 0), 1.15, 0.95, y + 0.5, y + 0.62, C['woodl'], T_PLANK, bottom=True)
    wall_box(b, (cx, cz), (1, 0), 1.1, 0.9, y + 0.62, y + 1.75, C['cream'], T_SIDING, 2.2, 1.13)
    gable_roof(b, (cx, cz), (0.0, 1.0), 0.9, 1.1, y + 1.75, y + 2.55, C['red'], C['cream'], T_PLANK, over=0.28)
    panel(b, (cx + 1.1, y + 0.66, cz + 0.2), (1, 0), 0.5, 0.62, T_PLAIN, col=C['dark'], off=0.02)
    win(b, (cx + 1.1, y + 1.0, cz - 0.42), (1, 0), 0.5, 0.52, off=0.03)
    b.beam((cx + 1.15, y + 0.6, cz + 0.2), (cx + 2.5, y + 0.03, cz + 0.2), 0.42, C['woodl'], T_PLANK, h=0.05)
    picket(b, [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)])
    R = np.random.default_rng(11); cols = [lin('#fbfbf6'), lin('#fbfbf6'), C['hen'], lin('#fbfbf6'), lin('#e9d9b8'), C['hen'], lin('#fbfbf6')]
    for k in range(7): chicken(b, R.uniform(x0 + 3.6, x1 - 0.8), R.uniform(z0 + 0.8, z1 - 0.8), R.uniform(0, 6.28), cols[k])
    b.box((x1 - 1.6, z0 + 1.1), (1, 0), 0.5, 0.18, y, y + 0.2, C['woodd'], T_PLANK, topcol=lin('#d9b45a'))
    return [(x0 - 0.2, x1 + 0.2, z0 - 0.2, z1 + 0.2, 0)]
def wheat(b):
    """ruộng lúa mì: mặt lúa gợn sóng (lưới 0,5 m, sọc sáng tối theo luống) và vách bên"""
    x0, x1, z0, z1 = WHEAT; xs = np.arange(x0, x1 + 0.01, 0.5); zs = np.arange(z0, z1 + 0.01, 0.5); R = np.random.default_rng(17); uvc = [M.tile_uv(T_PLAIN, .5, .5)] * 3
    XX, ZZ = np.meshgrid(xs, zs); edge = np.minimum.reduce([XX - x0, x1 - XX, ZZ - z0, z1 - ZZ])
    hh_ = (0.92 + 0.1 * np.sin(XX * 1.7 + ZZ * 0.6) + 0.07 * R.uniform(-1, 1, XX.shape)) * np.clip(0.55 + edge * 0.9, 0, 1); G0 = H(XX, ZZ); YY = G0 + hh_
    stripe = 0.5 + 0.5 * np.cos(XX * 2 * np.pi)
    col = (C['goldd'][None, None] + (C['gold'] - C['goldd'])[None, None] * (0.3 + 0.7 * stripe)[..., None]) * (0.92 + 0.14 * R.uniform(0, 1, XX.shape))[..., None]
    P_ = lambda j, i: (XX[j, i], YY[j, i], ZZ[j, i]); up = np.array([0, 1.0, 0])
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            b.tri([P_(j, i), P_(j, i + 1), P_(j + 1, i + 1)], uvc, np.array([col[j, i], col[j, i + 1], col[j + 1, i + 1]]), up); b.tri([P_(j, i), P_(j + 1, i + 1), P_(j + 1, i)], uvc, np.array([col[j, i], col[j + 1, i + 1], col[j + 1, i]]), up)
    nj, ni = len(zs) - 1, len(xs) - 1
    path = [(0, i) for i in range(ni + 1)] + [(j, ni) for j in range(1, nj + 1)] + [(nj, i) for i in range(ni - 1, -1, -1)] + [(j, 0) for j in range(nj - 1, -1, -1)]
    cxm, czm = (x0 + x1) / 2, (z0 + z1) / 2
    for (ja, ia), (jb, ib) in zip(path[:-1], path[1:]):
        pa = (XX[ja, ia], ZZ[ja, ia]); pb = (XX[jb, ib], ZZ[jb, ib]); nh = np.array([(pa[0] + pb[0]) / 2 - cxm, 0, (pa[1] + pb[1]) / 2 - czm]); nh = np.array([nh[0], 0, 0]) if abs(nh[0]) / (x1 - x0) > abs(nh[2]) / (z1 - z0) else np.array([0, 0, nh[2]])
        b.quad([(pa[0], G0[ja, ia] - 0.05, pa[1]), (pb[0], G0[jb, ib] - 0.05, pb[1]), (pb[0], YY[jb, ib], pb[1]), (pa[0], YY[ja, ia], pa[1])], T_PLAIN, C['goldd'] * 0.85, nh)
    return [(x0 - 0.1, x1 + 0.1, z0 - 0.1, z1 + 0.1, 1)]
def pumpkin_patch(b):
    x0, x1, z0, z1 = PUMP; R = np.random.default_rng(23); y = PL
    for a, c in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))): b.beam((a[0], y + 0.1, a[1]), (c[0], y + 0.1, c[1]), 0.16, C['woodl'], T_PLANK, h=0.2)
    pts = []
    while len(pts) < 22:
        x = R.uniform(x0 + 0.7, x1 - 0.7); z = R.uniform(z0 + 0.7, z1 - 0.7)
        if any(math.hypot(x - p[0], z - p[1]) < 1.0 for p in pts): continue
        pts.append((x, z)); pumpkin(b, x, z, R.uniform(0.8, 1.35), C['pumpkin'] * R.uniform(0.88, 1.08))
        for q in range(3):
            a = R.uniform(0, 6.28); lx = x + math.cos(a) * R.uniform(0.45, 0.7); lz = z + math.sin(a) * R.uniform(0.45, 0.7); s_ = R.uniform(0.22, 0.34)
            b.quad([(lx - s_, y + 0.07, lz - s_ * 0.6), (lx + s_, y + 0.07, lz - s_ * 0.6), (lx + s_ * 0.8, y + 0.13, lz + s_ * 0.7), (lx - s_ * 0.8, y + 0.13, lz + s_ * 0.7)], T_PLAIN, np.clip(lin('#4f8a3a') * R.uniform(0.85, 1.1), 0, 1), np.array([0, 1.0, 0]))
    return [(x0 - 0.15, x1 + 0.15, z0 - 0.15, z1 + 0.15, 0)]
def extrude(b, pts, y0, y1, col, topcol=None, tile=T_PLAIN):
    """đa giác lồi (x, z) dựng đứng từ y0 tới y1, có mặt trên"""
    n = len(pts); cx = sum(p[0] for p in pts) / n; cz = sum(p[1] for p in pts) / n
    for k in range(n):
        a = pts[k]; c = pts[(k + 1) % n]
        b.quad([(a[0], y0, a[1]), (c[0], y0, c[1]), (c[0], y1, c[1]), (a[0], y1, a[1])], tile, col, np.array([(a[0] + c[0]) / 2 - cx, 0, (a[1] + c[1]) / 2 - cz]))
    b.poly([(p[0], y1, p[1]) for p in pts], topcol if topcol is not None else col, tile, (0, 1.0, 0))
def sailboat(b, x, z, ang, s=1.0, sailcol=None):
    ax = np.array([math.cos(ang), math.sin(ang)]); az = np.array([-ax[1], ax[0]]); c = np.array([x, z]); uvc = [M.tile_uv(T_PLAIN, .5, .5)] * 3
    def P(u, w): q = c + ax * u * s + az * w * s; return (q[0], q[1])
    extrude(b, [P(2.3, 0), P(1.2, 0.62), P(-1.7, 0.6), P(-2.0, 0.0), P(-1.7, -0.6), P(1.2, -0.62)], LAKE_Y - 0.05, LAKE_Y + 0.42 * s, C['hull'], lin('#d9c7a6'))
    extrude(b, [P(2.34, 0), P(1.22, 0.65), P(-1.73, 0.63), P(-2.04, 0.0), P(-1.73, -0.63), P(1.22, -0.65)], LAKE_Y + 0.3 * s, LAKE_Y + 0.4 * s, C['navy'])
    m = P(0.35, 0); top = LAKE_Y + 5.4 * s; b.box(m, ax, 0.05 * s, 0.05 * s, LAKE_Y + 0.4 * s, top, C['woodd'])
    sc = C['sail'] if sailcol is None else sailcol; a1 = P(0.22, 0); a2 = P(-1.75, 0); j1 = P(0.48, 0); j2 = P(2.2, 0)
    b.tri([(a1[0], LAKE_Y + 0.95 * s, a1[1]), (a2[0], LAKE_Y + 0.95 * s, a2[1]), (a1[0], top - 0.1 * s, a1[1])], uvc, sc)
    b.tri([(j1[0], LAKE_Y + 0.8 * s, j1[1]), (j2[0], LAKE_Y + 0.6 * s, j2[1]), (j1[0], top - 0.6 * s, j1[1])], uvc, sc * 0.94)
def rowboat(b, x, z, ang):
    ax = np.array([math.cos(ang), math.sin(ang)]); az = np.array([-ax[1], ax[0]]); c = np.array([x, z])
    def P(u, w): q = c + ax * u + az * w; return (q[0], q[1])
    extrude(b, [P(1.5, 0), P(0.8, 0.52), P(-1.2, 0.5), P(-1.4, 0.0), P(-1.2, -0.5), P(0.8, -0.52)], LAKE_Y - 0.05, LAKE_Y + 0.34, C['wood'], C['woodd'])
    for u in (-0.5, 0.4): b.box(P(u, 0), ax, 0.1, 0.48, LAKE_Y + 0.34, LAKE_Y + 0.4, C['woodl'], T_PLANK)
def jetty(b):
    gx = GATE[0]; y = LAKE_Y + 0.38
    for k in range(18): b.box((gx, -2.6 + k), (1, 0), 1.1, 0.46, y, y + 0.09, np.clip(C['woodl'] * (0.9 + 0.07 * (k % 3)), 0, 1), T_PLANK, bottom=True)
    for z in (-2.5, 1.5, 5.5, 9.5, 13.5):
        for sx in (-1, 1): b.box((gx + sx * 1.05, z), (1, 0), 0.08, 0.08, LAKE_Y - 1.2, y + (0.8 if z > 0 else 0.1), C['woodd'])
    for k in range(4): b.box((gx, 15.2 + k), (1, 0), 2.4, 0.46, y, y + 0.09, np.clip(C['woodl'] * (0.9 + 0.07 * (k % 3)), 0, 1), T_PLANK, bottom=True)
    for sx in (-1, 1):
        for z in (15.0, 18.6): b.box((gx + sx * 2.35, z), (1, 0), 0.09, 0.09, LAKE_Y - 1.2, y + 0.85, C['woodd'])
        b.beam((gx + sx * 1.05, y + 0.66, 1.5), (gx + sx * 1.05, y + 0.66, 13.5), 0.05, C['woodd'], h=0.07)

# ---------- dựng vật thể ----------
jpeg = atlas_jpeg()
B = Buf(); BL = Buf(); GF = Buf(); GG = Buf(); PG = Buf(); UW = Buf(); PW = Buf(); US = Buf(); UP = Buf()
blocks = []          # (x0, x1, z0, z1, cao) ô chặn hình chữ nhật
circles = []         # (x, z, r, cao) ô chặn hình tròn
blocks += house(B, *HOUSE); blocks += barn(B, *BARN); silo(B, *SILO); circles.append((SILO[0], SILO[1], 2.2, 9))
HUB = windmill(B, BL, *MILL); circles.append((MILL[0], MILL[1], 3.0, 10))
blocks += greenhouse(GF, GG, PG)
well(UW, PW); circles.append((WELL[0], WELL[1], 1.25, 0))
scarecrow(US); sprinklers(UP); board(B); blocks.append((BOARD[0] - 0.3, BOARD[0] + 0.3, BOARD[1] - 1.25, BOARD[1] + 1.25, 0)); gate(B)
# hàng rào quanh trại (chừa cổng) và chuồng bò
gx, gz, ghw = GATE
fence(B, [(gx - ghw - 0.2, FZ1), (FX0, FZ1), (FX0, FZ0), (FX1, FZ0), (FX1, FZ1), (gx + ghw + 0.2, FZ1)], C['rail'])
px0, px1, pz0, pz1 = PADDOCK; fence(B, [(px0, pz0), (px1, pz0), (px1, pz1), (px0, pz1), (px0, pz0)], C['woodl'], h=1.2, step=2.25); blocks.append((px0 - 0.25, px1 + 0.25, pz0 - 0.25, pz1 + 0.25, 0))
for k, (x, z, a) in enumerate([(182.0, -135.5, 0.4), (188.5, -132.0, 2.6), (191.0, -137.0, 4.4)]): cow(B, x, z, a, k)
B.box((185.5, -129.3), (1, 0), 1.2, 0.3, float(H(185.5, -129.3)), float(H(185.5, -129.3)) + 0.45, C['woodd'], T_PLANK, topcol=lin('#3f7ea6'))
for x, z, a in [(109.0, -99.5, 0.5), (114.5, -96.0, 2.2), (111.0, -94.6, 3.6)]: duck(B, x, z, a)
hay(B, 169.2, -58.4, 0.0, 3); circles.append((169.2, -58.4, 1.9, 0)); hay(B, 183.6, -72.2, 1.57, 2); circles.append((183.6, -72.2, 1.4, 0))
for i, col in enumerate([lin('#d93a3a'), lin('#f08a2a'), lin('#6fb04a')]): crate(B, 163.2 + i * 0.95, -56.4, PL, col)
blocks.append((162.7, 165.7, -56.8, -56.0, 0))
# ghế ngồi (bố trí lại 20.12.2026): ba cụm, ghế nào cũng quay mặt ra cảnh, nằm ngoài tán cây và không chắn lối đi hay điểm check-in
#   hiên nhà: một băng ghế dưới cửa sổ, nhìn ra sân · bờ đông ao vịt: hai băng ghế sát mép nước nhìn qua ao, bàn picnic trên bãi cỏ ngay phía sau
#   đồi thông ngắm hồ: hai băng ghế hai bên cuối lối mòn, chụm nhẹ vào nhau, nhìn xuống trại và mặt hồ
def pond_bank(deg, off=2.0):
    """điểm trên bờ ao cách mép nước off mét, ở góc deg tính từ tâm ao (0 = chính đông); trả về x, z và góc đặt ghế để người ngồi nhìn về tâm ao"""
    t = math.radians(deg); x = POND[0] + (POND[2] + off) * math.cos(t); z = POND[1] + (POND[3] + off) * math.sin(t); return x, z, math.atan2(x - POND[0], POND[1] - z)
SEATS = [dict(k='bench', x=HOUSE[0] + 4.84, z=HOUSE[1] - 2.4, a=-math.pi / 2, y=PL + 0.4, porch=True)]
SEATS += [dict(k='bench', x=x_, z=z_, a=a_) for x_, z_, a_ in (pond_bank(7.0), pond_bank(-17.0))]
SEATS += [dict(k='picnic', x=127.6, z=-98.8, a=math.pi / 2)]
SEATS += [dict(k='bench', x=148.2, z=-149.6, a=-0.12), dict(k='bench', x=151.8, z=-149.6, a=0.12)]
SEAT_B = []; SEAT_C = []                                    # ô chặn của ghế mới (ghế hiên nằm sẵn trong ô chặn của nhà)
for st in SEATS:
    if st['k'] == 'bench':
        bench(B, st['x'], st['z'], st['a'], st.get('y')); st['hl'], st['hd'] = 0.95, 0.4
        if not st.get('porch'): ca, sa = abs(math.cos(st['a'])), abs(math.sin(st['a'])); hx_ = ca * 0.95 + sa * 0.35; hz_ = sa * 0.95 + ca * 0.35; SEAT_B.append((round(st['x'] - hx_, 2), round(st['x'] + hx_, 2), round(st['z'] - hz_, 2), round(st['z'] + hz_, 2), 0))
    else: picnic(B, st['x'], st['z'], st['a']); st['hl'], st['hd'] = 1.05, 1.05; SEAT_C.append((st['x'], st['z'], 1.25, 0))
blocks += SEAT_B; circles += SEAT_C
# vật trang trí thêm: ruộng lúa mì, luống bí ngô, chuồng gà, cuộn rơm, đống củi, thùng gỗ, bình sữa, cầu tàu và thuyền trên hồ
blocks += wheat(B); blocks += pumpkin_patch(B); blocks += coop(B)
for x, z, a in [(196.5, -61.8, 0.3), (203.6, -60.6, 1.9), (118.0, -120.0, 0.9), (125.5, -126.5, 2.4), (168.0, -118.5, 0.2), (99.0, -131.0, 1.2)]: round_bale(B, x, z, a); circles.append((x, z, 1.15, 0))
log_pile(B, 118.3, -69.6, math.pi / 2); blocks.append((117.4, 119.2, -70.7, -68.5, 0)); stump_axe(B, 118.6, -72.6); circles.append((118.6, -72.6, 0.6, 0))
for x, z in [(168.9, -70.5), (168.75, -71.45)]: barrel(B, x, z); circles.append((x, z, 0.5, 0))
for x, z in [(169.0, -63.3), (168.6, -63.75), (169.15, -64.2)]: milk_can(B, x, z)
circles.append((168.9, -63.75, 0.7, 0))
for x, z, s_ in [(161.2, -55.4, 1.2), (161.9, -56.0, 0.9), (166.6, -55.5, 1.05)]: pumpkin(B, x, z, s_)          # vài quả bí bày cạnh quầy nông sản
jetty(B); rowboat(B, 152.6, 9.6, 1.45)
sailboat(B, 121.0, 36.0, 0.5, 1.5); sailboat(B, 176.0, 58.0, 2.7, 1.8); sailboat(B, 98.0, 86.0, 0.2, 2.1, lin('#f6e3c2')); sailboat(B, 214.0, 104.0, 3.3, 2.2)
# cầu ao gỗ
for k in range(7): B.box((118.6 - k * 0.62, -100.6), (1, 0), 0.29, 0.75, WL + 0.18, WL + 0.26, C['woodl'], T_PLANK, bottom=True)
for x in (118.6, 116.2, 114.9):
    for dz in (-0.7, 0.7): B.box((x, -100.6 + dz), (1, 0), 0.06, 0.06, WL - 1.2, WL + 0.2, C['woodd'])

# ---------- mặt đất ----------
def axis(v0, a, b, v1, coarse=5.0, fine=1.0):
    return np.unique(np.round(np.concatenate([np.arange(v0, a, coarse), np.arange(a, b, fine), np.arange(b, v1 + 0.01, coarse), [v1]]), 3))
gxs = axis(VX0, X0, X1, VX1); gzs = axis(VZ0, Z0, Z1, VZ1); GXm, GZm = np.meshgrid(gxs, gzs); GY = H(GXm, GZm)
ROAD = [(150.0, -2.0), (150.0, -58.0)]
PATHS = [([(150.0, -79.0), (150.0, -83.0)], 2.2), ([(133.0, -74.0), (126.0, -84.0), (121.0, -91.0)], 1.0), ([(167.0, -77.0), (171.0, -84.0), (176.0, -86.5)], 1.0),
         ([(167.0, -78.0), (184.0, -84.5), (192.0, -98.0), (196.2, -105.5)], 1.0), ([(150.0, -105.0), (150.0, -122.0), (144.5, -132.0), (152.0, -141.0), (150.0, -147.5)], 0.9), ([(133.0, -66.0), (136.5, -76.0), (137.0, -82.0)], 0.9)]
THU = []            # cây lá thu (x, z, cao, chỉ số màu): điền ở phần cây cối, dùng để rải lá rụng trên mặt đất
LEAF = [lin('#b5532e'), lin('#cf7a2e'), lin('#d99a38'), lin('#dfb84a'), lin('#a8803a')]
def ground_rgb(x, z):
    """màu mặt đất: cỏ ngả vàng theo mảng, lối đi và sân ấm màu, lá rụng quanh gốc cây lá thu"""
    n1 = noise(x, z, 2.3); n2 = noise(x + 31, z - 17, 6.1); n3 = noise(x - 77, z + 45, 1.1); out = rect_dist(x, z, FX0, FX1, FZ0, FZ1)
    g = lin('#74983e')[None, None] + (lin('#98a94b') - lin('#74983e'))[None, None] * np.clip(0.5 + 0.55 * n1, 0, 1)[..., None]
    dry = (sm(0.05, 0.6, n3) * 0.42)[..., None]; g = g * (1 - dry) + lin('#c2ad5e')[None, None] * dry                 # mảng cỏ khô vàng
    g = g * (1 + 0.07 * n2)[..., None]
    hill = np.clip(sm(-126, -150, z) + sm(4, 30, out), 0, 1); hc = lin('#6c8a41')[None, None] + (lin('#a08c42') - lin('#6c8a41'))[None, None] * np.clip(0.5 + 0.6 * n3, 0, 1)[..., None]
    g = g * (1 - hill[..., None]) + hc * hill[..., None] * (1 + 0.08 * n2)[..., None]
    for tx, tz, ts, tc in THU:                                                                                        # lá rụng quanh gốc
        if tc > 4: continue
        d2 = (x - tx) ** 2 + (z - tz) ** 2
        if float(np.min(d2)) > (ts * 0.6) ** 2: continue
        w = (np.exp(-d2 / (2 * (0.27 * ts) ** 2)) * 0.6 * np.clip(0.75 + 0.5 * noise(x * 3.1 + tx, z * 3.1 - tz, 9.0), 0, 1))[..., None]; g = g * (1 - w) + LEAF[tc][None, None] * w
    def mix(col, w): nonlocal g; w = np.clip(w, 0, 1)[..., None]; g = g * (1 - w) + lin(col)[None, None] * w * (1 + 0.05 * n2)[..., None]
    mix('#cdbf9f', 1 - sm(-0.2, 0.9, rect_dist(x, z, *YARD)))
    mix('#cdbf9f', 1 - sm(-0.2, 0.9, rect_dist(x, z, 153.0, 167.0, -58.0, -46.5)))
    mix('#cdbf9f', 1 - sm(-0.2, 0.9, rect_dist(x, z, 167.0, 170.0, -72.0, -62.0)))
    mix('#ba9566', 1 - sm(2.0, 3.0, seg_dist(x, z, ROAD)))
    for pts, hw in PATHS: mix('#ba9566', 1 - sm(hw - 0.2, hw + 0.7, seg_dist(x, z, pts)))
    mix('#a8835a', 1 - sm(-0.2, 0.8, rect_dist(x, z, *FIELD)))
    mix('#b08a4a', 1 - sm(-0.3, 0.9, rect_dist(x, z, *WHEAT)))
    mix('#8f6a45', 1 - sm(-0.2, 0.5, rect_dist(x, z, *PUMP)))
    mix('#c2a878', (1 - sm(-0.3, 0.7, rect_dist(x, z, *COOP))) * 0.85)
    r = np.hypot((x - POND[0]) / POND[2], (z - POND[1]) / POND[3]); mix('#d9cba0', (1 - sm(0.86, 1.02, r)) * 0.9); mix('#7f8f6a', 1 - sm(0.55, 0.8, r))
    mix('#ba9566', 1 - sm(2.6, 3.8, np.hypot(x - MILL[0], z - MILL[1])))
    mix('#9a8a5c', (1 - sm(-0.3, 0.6, rect_dist(x, z, *PADDOCK))) * 0.55)
    return np.clip(g, 0, 1)
# ---------- lưới đi lại ----------
LXv = X0 + np.arange(NX) * CS; LZv = Z0 + np.arange(NZ) * CS; LX, LZ = np.meshgrid(LXv, LZv); HG = H(LX, LZ)
inside = (LX > FX0 + 0.3) & (LX < FX1 - 0.3) & (LZ > FZ0 + 0.3) & (LZ < FZ1 - 0.3)
gatec = (np.abs(LX - gx) < ghw - 0.2) & (LZ >= FZ1 - 0.3) & (LZ < FZ1 + 1.4)      # lòng cổng: bước ra tới ngưỡng cổng là hết
walk = inside | gatec
blk = np.zeros_like(walk); top = HG.copy()
for x0_, x1_, z0_, z1_, hh in blocks:
    m_ = (LX > x0_) & (LX < x1_) & (LZ > z0_) & (LZ < z1_); blk |= m_; top[m_] = np.maximum(top[m_], PL + hh)
for x_, z_, r_, hh in circles:
    m_ = np.hypot(LX - x_, LZ - z_) < r_; blk |= m_; top[m_] = np.maximum(top[m_], HG[m_] + hh)
water = (HG < WL + 0.03) & (np.hypot((LX - POND[0]) / POND[2], (LZ - POND[1]) / POND[3]) < 1.05)
beds = []
for row, (z0_, z1_) in (('A', ROW_A), ('B', ROW_B)):
    for x_ in BED_X:
        blk |= (np.abs(LX - x_) < 0.01) & (LZ > z0_ + 0.01) & (LZ < z1_ - 0.01)
        beds.append(dict(x=float(x_), z=round((z0_ + z1_) / 2, 2), y=PL, l=round(z1_ - z0_, 2), lv=BED_LV[(row, x_)]))
beds.sort(key=lambda d: (d['lv'], abs(d['x'] - 150), d['x']))

# ---------- cây cối, hoa ----------
SPAWN = (150.0, -25.0); PORTAL = (140.6, -21.5)          # vào game đứng trong cổng, quay mặt lên sân; cổng dịch chuyển nằm bên trái lối vào
def P3(x, z, **k): d = dict(x=round(float(x), 2), z=round(float(z), 2), y=round(float(H(x, z)), 2)); d.update(k); return d
# Vùng cấm rải cây: lấy chỗ của ba ghế CŨ (bàn picnic sau nhà, ghế ở cuối lối ra ao, ghế trên đồi) thay cho ghế mới.
# Nhờ vậy dãy số ngẫu nhiên của phần cây cối không đổi: cây, hoa, cỏ toàn trại nằm nguyên chỗ cũ; quanh ghế mới thì dọn riêng ở cuối phần này.
VEG_B = [b_ for b_ in blocks if b_ not in SEAT_B] + [(121.9, 124.1, -82.1, -79.9, 0), (149.0, 151.0, -149.6, -148.9, 0)]
VEG_C = [c_ for c_ in circles if c_ not in SEAT_C] + [(121.5, -92.5, 0.9, 0)]
def free(x, z, r=1.2):
    """chỗ trống: trong rào, không đè nhà, luống, đường, sân, ao"""
    if not (FX0 + 1.5 < x < FX1 - 1.5 and FZ0 + 1.5 < z < FZ1 - 1.5): return False
    for x0_, x1_, z0_, z1_, _ in VEG_B:
        if x0_ - r < x < x1_ + r and z0_ - r < z < z1_ + r: return False
    for x_, z_, r_, _ in VEG_C:
        if math.hypot(x - x_, z - z_) < r_ + r: return False
    if rect_dist(x, z, *YARD) < r + 0.5 or rect_dist(x, z, *FIELD) < r + 1.0 or rect_dist(x, z, 153.0, 167.0, -58.0, -46.5) < r + 0.5: return False
    if seg_dist(x, z, ROAD) < 2.6 + r: return False
    for pts, hw in PATHS:
        if seg_dist(x, z, pts) < hw + r + 0.3: return False
    if math.hypot((x - POND[0]) / (POND[2] + r), (z - POND[1]) / (POND[3] + r)) < 1.0: return False
    if math.hypot(x - STALL[0], z - (STALL[1] + 3)) < 7.5 or math.hypot(x - PORTAL[0], z - PORTAL[1]) < 5.0: return False
    return True
trees = []; flowers = {k: [] for k in ('dot_pink', 'dot_yellow', 'dot_violet', 'dot_red', 'dot_white', 'dot_orange', 'grass', 'bush', 'plant', 'hydrangea', 'flowers_pink', 'flowers_red', 'flowers_violet')}
def tree(x, z, k, s): trees.append(P3(x, z, a=round(float(rng.uniform(0, 6.28)), 2), k=k, s=round(float(s), 2)))
def thu_col(): return int(rng.choice(6, p=[0.2, 0.26, 0.2, 0.16, 0.08, 0.10]))                  # 0 đỏ, 1 cam, 2 hổ phách, 3 vàng, 4 nâu, 5 còn xanh
def thu(x, z, s, c=None):
    """cây lá thu trong trại: game dựng lúc chạy (k = 'thu', c = chỉ số màu tán)"""
    c = thu_col() if c is None else c; d = P3(x, z, a=round(float(rng.uniform(0, 6.28)), 2), k='thu', s=round(float(s), 2), c=c); trees.append(d); THU.append((d['x'], d['z'], d['s'], c))
def fl(k, x, z, s): flowers[k].append([round(float(x), 2), round(float(H(x, z)), 2), round(float(z), 2), round(float(rng.uniform(0, 6.28)), 2), round(float(s), 2)])
for z in np.arange(-20.0, -47.0, -6.5):                                  # hàng mai anh đào hai bên đường vào
    for sx in (-1, 1): tree(150 + sx * 4.7, z, 'sakura', rng.uniform(5.0, 6.2))
for x, z in [(131.5, -56.0), (168.5, -80.5), (131.0, -81.5), (119.5, -61.5), (184.5, -77.0), (186.5, -60.5), (112.5, -63.0), (96.0, -118.0), (212.0, -92.0)]: thu(x, z, rng.uniform(6.4, 8.2))   # cây lá thu quanh sân và nhà
for x, z in [(104.0, -89.5), (120.5, -104.5)]: tree(x, z, 'willow', rng.uniform(6.0, 7.2))
n_ = 0
while n_ < 46:                                                           # cây xanh rải trên bãi cỏ trong trại
    x = rng.uniform(FX0 + 3, FX1 - 3); z = rng.uniform(FZ0 + 3, -52)
    if not free(x, z, 2.2) or any(math.hypot(x - t_['x'], z - t_['z']) < 6.5 for t_ in trees) or (px0 - 3 < x < px1 + 3 and pz0 - 3 < z < pz1 + 3): continue
    if rng.uniform() < 0.14: tree(x, z, 'birch', rng.uniform(5.5, 8.0))
    else: thu(x, z, rng.uniform(6.0, 9.0))
    n_ += 1
for (ax_, az_), (bx_, bz_) in (((FX0 + 3.4, FZ1 - 3.4), (FX0 + 3.4, FZ0 + 3.4)), ((FX0 + 3.4, FZ0 + 3.4), (FX1 - 3.4, FZ0 + 3.4)), ((FX1 - 3.4, FZ0 + 3.4), (FX1 - 3.4, FZ1 - 3.4)), ((FX1 - 3.4, FZ1 - 3.4), (FX0 + 3.4, FZ1 - 3.4))):   # hàng cây lá thu men theo hàng rào
    L_ = math.hypot(bx_ - ax_, bz_ - az_)
    for k in range(1, int(L_ // 10.5)):
        t_ = (k * 10.5 + rng.uniform(-2.2, 2.2)) / L_; x = ax_ + (bx_ - ax_) * t_ + rng.uniform(-0.8, 0.8); z = az_ + (bz_ - az_) * t_ + rng.uniform(-0.8, 0.8)
        if z > -30 and abs(x - 150) < 60: continue                                             # triền hoa phía nam để thoáng tầm nhìn ra hồ
        if not free(x, z, 1.6) or any(math.hypot(x - t2['x'], z - t2['z']) < 5.0 for t2 in trees) or (px0 - 3 < x < px1 + 3 and pz0 - 3 < z < pz1 + 3): continue
        thu(x, z, rng.uniform(7.0, 9.6))
# đồi hoa trên triền nam: từng luống một loài, hai bên đường vào
ROWS_FL = [('hydrangea', 1.05, 2.5), ('dot_violet', 0.62, 1.15), ('flowers_pink', 0.7, 1.3), ('dot_yellow', 0.6, 1.15), ('dot_violet', 0.62, 1.15), ('flowers_red', 0.7, 1.3), ('dot_white', 0.6, 1.15), ('dot_pink', 0.62, 1.15), ('flowers_violet', 0.7, 1.3), ('dot_orange', 0.6, 1.15)]
for sx, (xa, xb) in ((-1, (96.0, 138.0)), (1, (160.5, 204.0))):
    for i, (k, s, st) in enumerate(ROWS_FL):
        z = -19.5 - i * 2.55
        if z < -45.5: break
        for x in np.arange(xa, xb, st):
            xx = x + rng.uniform(-0.12, 0.12); zz = z + 0.35 * math.sin(x * 0.21) + rng.uniform(-0.1, 0.1)
            if math.hypot(xx - STALL[0], zz - (STALL[1] + 4)) < 9.0: continue
            fl(k, xx, zz, s * rng.uniform(0.88, 1.12))
for dz in np.arange(-71.2, -64.6, 1.1):                                  # bồn hoa trước hiên nhà và quanh sân
    if abs(dz + 68) > 1.2: fl('flowers_pink' if int(dz * 3) % 2 else 'flowers_violet', HOUSE[0] + 7.6, dz, 0.6)
for x in np.arange(121.5, 131.0, 1.3): fl('hydrangea', x, HOUSE[1] + 5.0, 1.0); fl('hydrangea', x, HOUSE[1] - 5.0, 1.0)
for x in np.arange(134.0, 147.0, 1.2): fl(['dot_pink', 'dot_yellow', 'dot_white'][int(x) % 3], x, -57.2, 0.55)
for x in np.arange(170.5, 182.0, 1.4): fl('hydrangea', x, BARN[1] - 5.6, 1.05)
for t_ in np.arange(0, 6.28, 0.42):                                      # hoa ven ao
    x = POND[0] + math.cos(t_) * (POND[2] + 1.0); z = POND[1] + math.sin(t_) * (POND[3] + 1.0)
    if free(x, z, 0.2): fl(['dot_pink', 'dot_white', 'dot_violet', 'plant'][int(rng.integers(4))], x, z, 0.6)
n_ = 0
while n_ < 420:                                                          # cỏ, bụi rải bãi cỏ
    x = rng.uniform(FX0 + 1, FX1 - 1); z = rng.uniform(FZ0 + 1, -48 if n_ % 3 else -16)
    if not free(x, z, 0.3) or (z > -47 and abs(x - 150) > 8 and abs(x - 150) < 56 and z < -18): continue
    k = 'grass' if n_ % 4 else ('bush' if n_ % 8 else 'plant'); fl(k, x, z, {'grass': rng.uniform(0.35, 0.6), 'bush': rng.uniform(0.7, 1.15), 'plant': rng.uniform(0.5, 0.9)}[k]); n_ += 1
# thông: phủ đồi ngoài rào, thưa trên đồi trong rào
pines = []
tries = 0
while len(pines) < 1150 and tries < 60000:
    tries += 1; x = rng.uniform(VX0 + 3, VX1 - 3); z = rng.uniform(VZ0 + 3, -9)
    out = float(rect_dist(x, z, FX0, FX1, FZ0, FZ1))
    if out < 2.5: continue
    if abs(x - 150) < 9 and z > FZ1: continue
    dens = 0.25 + 0.75 * float(sm(3, 26, out)); dens *= 0.55 + 0.45 * (noise(x, z, 3.1) > -0.25)
    if z > -30 and out < 30: dens *= 0.35                                # thưa bớt ở triền nam cho thoáng tầm nhìn ra hồ
    if rng.uniform() > dens or any((x - p[0]) ** 2 + (z - p[1]) ** 2 < 9.0 for p in pines[-260:]): continue
    pines.append((round(x, 1), round(z, 1), round(float(H(x, z)), 2), round(float(rng.uniform(8.5, 14.5)), 1)))
thu_far = []                                                             # cây lá thu ngoài rào: (x, z, cao độ gốc, cao, màu)
keep = []
for p in pines:
    out = float(rect_dist(p[0], p[1], FX0, FX1, FZ0, FZ1))
    if out < 85 and rng.uniform() < (0.5 if out < 40 else 0.34): c_ = thu_col(); s_ = round(float(p[3] * rng.uniform(0.62, 0.8)), 1); thu_far.append((p[0], p[1], p[2], s_, c_)); THU.append((p[0], p[1], s_, c_))
    else: keep.append(p)
pines = keep
for sx in (-1, 1):                                                        # vài cây lá thu ở mép hồ, hai bên lối vào
    for x in np.arange(150 + sx * 17, 150 + sx * 66, sx * 8.5):
        xx = float(x + rng.uniform(-1.5, 1.5)); zz = float(-9.6 + rng.uniform(-1.6, 1.4)); c_ = thu_col(); s_ = round(float(rng.uniform(6.2, 8.6)), 1); thu_far.append((round(xx, 1), round(zz, 1), round(float(H(xx, zz)), 2), s_, c_)); THU.append((xx, zz, s_, c_))
n_in = 0; tries = 0
while n_in < 34 and tries < 5000:
    tries += 1; x = rng.uniform(FX0 + 3, FX1 - 3); z = rng.uniform(FZ0 + 2.5, -127)
    if not free(x, z, 2.0) or (px0 - 3 < x < px1 + 3 and pz0 - 3 < z < pz1 + 3) or any((x - p[0]) ** 2 + (z - p[1]) ** 2 < 30 for p in pines[-80:]) or any(math.hypot(x - t_['x'], z - t_['z']) < 4 for t_ in trees): continue
    x = round(x * 2) / 2; z = round(z * 2) / 2; pines.append((x, z, round(float(H(x, z)), 2), round(float(rng.uniform(8.0, 12.5)), 1))); n_in += 1
    blk |= (np.abs(LX - x) < 0.01) & (np.abs(LZ - z) < 0.01)
# quanh ghế mới: bỏ cây có tán trùm lên ghế (tán rộng chừng 0,43 lần chiều cao cây), bỏ hoa cỏ mọc ngay trong chỗ đặt ghế
def seat_rel(st, x, z): ca, sa = math.cos(st['a']), math.sin(st['a']); dx, dz = x - st['x'], z - st['z']; return abs(dx * ca + dz * sa), abs(-dx * sa + dz * ca)
OPEN_SEATS = [st for st in SEATS if not st.get('porch')]
cut = [t_ for t_ in trees if any(math.hypot(t_['x'] - st['x'], t_['z'] - st['z']) < 0.43 * t_['s'] + 0.6 for st in OPEN_SEATS)]
for t_ in cut: trees.remove(t_); THU[:] = [u for u in THU if not (u[0] == t_['x'] and u[1] == t_['z'])]
nfl = 0
for k_, v_ in flowers.items():
    keep_ = [f_ for f_ in v_ if not any(a_ < st['hl'] + 0.15 and d_ < st['hd'] + 0.15 for st in OPEN_SEATS for a_, d_ in [seat_rel(st, f_[0], f_[2])])]; nfl += len(v_) - len(keep_); v_[:] = keep_
cutp = [p for p in pines if FX0 < p[0] < FX1 and FZ0 < p[1] < FZ1 and any(math.hypot(p[0] - st['x'], p[1] - st['z']) < 5.0 for st in OPEN_SEATS)]      # thông trong rào đứng chắn ngay trước ghế
for p in cutp: pines.remove(p); blk[(np.abs(LX - p[0]) < 0.01) & (np.abs(LZ - p[1]) < 0.01)] = False
log('ghế ngồi %d (băng ghế %d, bàn picnic %d); bỏ %d cây trùm lên ghế %s, %d cây thông chắn trước ghế %s, %d khóm hoa cỏ trong chỗ đặt ghế' % (len(SEATS), sum(1 for st in SEATS if st['k'] == 'bench'), sum(1 for st in SEATS if st['k'] == 'picnic'), len(cut), [(t_['k'], t_['x'], t_['z']) for t_ in cut], len(cutp), [(p[0], p[1]) for p in cutp], nfl))
log('cây %d (lá thu trong trại %d, ngoài rào %d), thông %d (trong rào %d), hoa/cỏ %s' % (len(trees), sum(1 for t_ in trees if t_['k'] == 'thu'), len(thu_far), len(pines), n_in - len(cutp), {k: len(v) for k, v in flowers.items() if v}))
json.dump([[p[0], p[1], p[2], p[3]] for p in pines], open(os.path.join(OUT, 'pines.json'), 'w'))

# ---------- lưới mặt đất và tệp farm.glb (sau phần cây cối vì màu đất cần vị trí cây lá thu) ----------
GC = ground_rgb(GXm, GZm)
nzv, nxv = GXm.shape; idx = np.arange(nzv * nxv).reshape(nzv, nxv)
a = idx[:-1, :-1].ravel(); b_ = idx[:-1, 1:].ravel(); c_ = idx[1:, 1:].ravel(); d_ = idx[1:, :-1].ravel()
GI = np.concatenate([np.c_[a, d_, c_], np.c_[a, c_, b_]]); GP = np.c_[GXm.ravel(), GY.ravel(), GZm.ravel()]
fn = np.cross(GP[GI[:, 1]] - GP[GI[:, 0]], GP[GI[:, 2]] - GP[GI[:, 0]]); assert (fn[:, 1] > 0).all()
GN = np.zeros_like(GP); [np.add.at(GN, GI[:, k], fn) for k in range(3)]; GN /= np.linalg.norm(GN, axis=1, keepdims=True)
uv0 = M.tile_uv(T_PLAIN, .5, .5)
meshes = [dict(name='ground', mat=1, P=GP, N=GN, UV=np.tile(uv0, (len(GP), 1)), C=GC.reshape(-1, 3), I=GI)]
# mặt ao
t = np.arange(28) * 2 * np.pi / 28; wp = np.c_[POND[0] + np.cos(t) * POND[2] * 0.93, np.full(28, WL), POND[1] + np.sin(t) * POND[3] * 0.93]; wp = np.vstack([[POND[0], WL, POND[1]], wp])
meshes.append(dict(name='Water', mat=2, P=wp, N=np.tile([0, 1.0, 0], (29, 1)), UV=np.tile(uv0, (29, 1)), C=np.ones((29, 3)), I=np.array([[0, 1 + (k + 1) % 28, 1 + k] for k in range(28)])))
meshes.append(B.mesh('farm_objects', 0))
bm = BL.mesh('windmill_blades', 0); bm['ctr'] = HUB; meshes.append(bm)
meshes.append(WGL.mesh('win_glow', 5))
meshes += [PG.mesh('pre_green', 0), GF.mesh('up_green', 3), GG.mesh('up_green_glass', 4), PW.mesh('pre_well', 0), UW.mesh('up_well', 0), US.mesh('up_scare', 0), UP.mesh('up_sprink', 0)]
tot = M.write_glb(os.path.join(OUT, 'farm.glb'), meshes, jpeg)
ntri = sum(len(m['I']) for m in meshes)
log('farm.glb %.2f MB, %d lưới, %d tam giác (đất %d)' % (tot / 1e6, len(meshes), ntri, len(GI)))

# ---------- lưới: cao độ, vật cao, loại ô ----------
kk = np.where(water, 2, np.where(blk, 3, 1)).astype(np.uint8)
hh = np.where(walk, np.round(HG * 100), -32768).astype('<i2'); tp = np.where(walk, np.round(top * 100), -32768).astype('<i2')
# kiểm tra đi tới được: loang từ điểm xuất phát như game làm
def li(x, z): return int(round((z - Z0) / CS)), int(round((x - X0) / CS))
ok = (hh != -32768) & (kk == 1); reach = np.zeros_like(ok); st = [li(*SPAWN)]; reach[st[0]] = True
while st:
    j, i = st.pop()
    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a2, b2 = j + dj, i + di
        if 0 <= a2 < NZ and 0 <= b2 < NX and ok[a2, b2] and not reach[a2, b2] and abs(int(hh[a2, b2]) - int(hh[j, i])) <= 52: reach[a2, b2] = True; st.append((a2, b2))
def can(x, z):
    j, i = int(math.floor((z - Z0) / CS)), int(math.floor((x - X0) / CS)); return bool(reach[j, i] and reach[j + 1, i] and reach[j, i + 1] and reach[j + 1, i + 1])
CHK = dict(spawn=SPAWN, portal=PORTAL, stall=(STALL[0], STALL[1] + 4.5), stall_side=(STALL[0], STALL[1] + 2.2), board=(BOARD[0] + 1.6, BOARD[1]), kho=(BARN[0] - 7.6, BARN[1]), well=(WELL[0] + 1.9, WELL[1]),
           pond=(123.0, -92.0), mill=(MILL[0], MILL[1] + 4.2), hilltop=(150.0, -147.2), green=(GREEN[0], GREEN[1] + GREEN[3] + 1.6), house=(HOUSE[0] + 8.2, HOUSE[1]), gate_in=(150.0, -16.0))
for x_ in range(142, 160, 2):                                            # lối đi giữa các luống
    for nm, zz in (('A', -88.0), ('B', -99.0), ('gap', -93.6), ('front', -83.0), ('back', -104.0)): CHK['c%d_%s' % (x_, nm)] = (float(x_), zz)
bad = [k for k, (x, z) in CHK.items() if not can(x, z)]
log('ô đi tới được: %d (%.0f%% diện tích trong rào); điểm kiểm tra không tới được: %s' % (reach.sum(), 100 * reach.sum() / max(1, inside.sum()), bad or 'không có'))
assert not bad, bad

# ---------- dữ liệu thế giới ----------
W = dict()
W['spawn'] = P3(*SPAWN); W['portal'] = P3(*PORTAL)
W['audience'] = []; W['booths'] = []; W['kiosks'] = []
W['stalls'] = {'f_nongsan': P3(*STALL)}
W['balloon'] = P3(156.4, -18.4); W['man'] = P3(134.3, -64.6); W['gate'] = P3(150.0, -50.0)
W['checkins'] = [P3(MILL[0] - 0.4, MILL[1] + 4.6, id='f_coixay', name='Cối xay gió', desc='Cối xay gió trắng trên gò phía đông nông trại, cánh quay chậm theo gió đồi.'),
                 P3(150.0, -146.6, id='f_doithong', name='Đồi thông ngắm hồ', desc='Đỉnh đồi phía sau ruộng: nhìn xuống cả nông trại, triền hoa và mặt hồ.'),
                 P3(123.4, -93.6, id='f_aovit', name='Ao vịt', desc='Ao nhỏ phía tây có cầu gỗ, liễu rủ và mấy chú vịt trắng.'),
                 P3(128.0, -32.0, id='f_doihoa', name='Đồi hoa', desc='Triền dốc trồng hoa theo luống: cẩm tú cầu, oải hương và cúc đủ màu, nhìn thẳng ra hồ.')]
W['routes'] = []; W['doors'] = [P3(150.0, -16.2)]; W['lanes'] = []; W['roadY'] = 0
W['explore'] = dict(x=-9999.0, z=-9999.0, y=0.0); W['stamps'] = [W['spawn']] * 8
W['lamps'] = [P3(x, z) for x, z in [(153.6, -27.0), (146.4, -40.0), (134.2, -57.2), (165.8, -79.8), (134.2, -79.8), (169.0, -57.0), (160.0, -82.0), (140.0, -106.5)]]
W['pots'] = [P3(x, z) for x, z in [(146.6, -59.0), (153.4, -59.0), (133.9, -62.6), (133.9, -73.4), (166.2, -73.8), (166.2, -61.0), (146.2, -79.6), (153.8, -79.6)]]
W['trees'] = trees; W['utrees'] = [P3(118.5, -79.5, a=1.3)]
W['flowers'] = {k: v for k, v in flowers.items() if v}; W['flags'] = []
W['pines'] = [v for p in pines for v in p]
W['thu_far'] = [v for p in thu_far for v in p]
W['map_name'] = 'farm'
W['farm'] = dict(beds=beds, bedW=1.0, board=P3(BOARD[0] + 1.4, BOARD[1]), kho=P3(BARN[0] - 7.4, BARN[1]), well=P3(*WELL), green=P3(GREEN[0], GREEN[1] + GREEN[3] + 1.2), scare=P3(*SCARE), mill=[round(float(v), 2) for v in HUB])
W.update(nx=NX, nz=NZ, x0=X0, z0=Z0, step=CS)
W['h'] = base64.b64encode(hh.tobytes()).decode(); W['top'] = base64.b64encode(tp.tobytes()).decode(); W['k'] = base64.b64encode(kk.tobytes()).decode()
# ảnh bản đồ nhỏ: 2 điểm ảnh mỗi mét
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
mi = (srgb(ground_rgb(LX, LZ)) * 255).astype(np.uint8); mi[~inside & ~gatec] = (mi[~inside & ~gatec] * 0.82).astype(np.uint8); mi[water] = (79, 147, 189)
im = Image.fromarray(mi); dr = ImageDraw.Draw(im)
def px(x, z): return ((x - X0) / CS, (z - Z0) / CS)
def rc(x0_, x1_, z0_, z1_, fill, outline=None): dr.rectangle([px(x0_, z0_), px(x1_, z1_)], fill=fill, outline=outline)
rc(HOUSE[0] - 5.2, HOUSE[0] + 5.2, HOUSE[1] - 4.6, HOUSE[1] + 4.6, '#a8483a', '#6b2d24'); rc(BARN[0] - 6.5, BARN[0] + 6.5, BARN[1] - 5, BARN[1] + 5, '#8f3328', '#5a1f18')
rc(GREEN[0] - GREEN[2], GREEN[0] + GREEN[2], GREEN[1] - GREEN[3], GREEN[1] + GREEN[3], '#cfe9ee', '#7fa7ad')
dr.ellipse([px(SILO[0] - 1.9, SILO[1] - 1.9), px(SILO[0] + 1.9, SILO[1] + 1.9)], fill='#c9d0d6', outline='#70777d'); dr.ellipse([px(MILL[0] - 2.6, MILL[1] - 2.6), px(MILL[0] + 2.6, MILL[1] + 2.6)], fill='#f4efe6', outline='#8a8377')
for bd in beds: rc(bd['x'] - 0.5, bd['x'] + 0.5, bd['z'] - bd['l'] / 2, bd['z'] + bd['l'] / 2, '#6f4f34')
rc(WHEAT[0], WHEAT[1], WHEAT[2], WHEAT[3], '#e3c05c', '#b98f38'); rc(PUMP[0], PUMP[1], PUMP[2], PUMP[3], '#8f6a45', '#c79a63'); rc(COOP[0], COOP[1], COOP[2], COOP[3], None, '#fbf8f1'); rc(COOP[0] + 0.9, COOP[0] + 3.1, -71.0, -69.0, '#b5402f')
dr.rectangle([px(FX0, FZ0), px(FX1, FZ1)], outline='#f1ece0'); dr.rectangle([px(px0, pz0), px(px1, pz1)], outline='#c79a63')
dr.line([px(gx - ghw, FZ1), px(gx + ghw, FZ1)], fill='#b89a72', width=3)
im = im.quantize(48, method=Image.MEDIANCUT, dither=Image.NONE); bb = io.BytesIO(); im.save(bb, 'PNG', optimize=True); W['map'] = 'data:image/png;base64,' + base64.b64encode(bb.getvalue()).decode()
im.convert('RGB').resize((NX * 2, NZ * 2), Image.NEAREST).save(os.path.join(OUT, 'map_farm.png'))
open(os.path.join(OUT, 'world_farm.js'), 'w', encoding='utf-8').write('window.WORLD=' + json.dumps(W, ensure_ascii=False, separators=(',', ':')) + ';')
log('world_farm.js %.2f MB (ảnh bản đồ %d KB); lưới %dx%d; luống %d' % (os.path.getsize(os.path.join(OUT, 'world_farm.js')) / 1e6, len(bb.getvalue()) // 1024, NX, NZ, len(beds)))
