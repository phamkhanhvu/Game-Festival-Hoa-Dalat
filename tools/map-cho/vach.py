# Vạch kẻ đường cho bản đồ Chợ: đường chợ đêm Nguyễn Thị Minh Khai (đoạn có gian thương hiệu) và vòng xoay trước chợ.
# Các tuyến xe khác trong market.glb đã có vạch tim đường đứt nét từ trước (3 m vạch, 3 m trống, rộng 0,18 m); tệp này không đụng tới.
#
#   python3 vach.py <market.glb vào> <world_cho.js> <market.glb ra>
#
# Vạch là các tấm phẳng nằm trên mặt nhựa LIFT mét, chia đoạn dài không quá 1 m, mỗi đỉnh lấy cao độ đúng theo tam giác mặt đất bên dưới
# (không lấy theo lưới đi lại 0,5 m) để không chìm, không nổi khi đường dốc. Đoạn nào có đỉnh không nằm trên mặt nhựa thì bỏ.
# Chạy lại trên tệp đã có vạch thì các vạch cũ do tệp này sinh ra được gỡ trước: nhận theo màu đỉnh (trắng của tệp này có kênh xanh dương 0,88,
# vạch có sẵn của mô hình là 0,87; vàng chỉ tệp này dùng).
import sys, io, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import glbio, worldio
from mb import write_glb
from PIL import Image

LIFT = 0.025
UVW = (0.4375, 0.0625)                       # ô trắng trơn của atlas (cùng ô với vạch có sẵn)
WHITE = (0.91, 0.91, 0.88)                   # gần như màu vạch có sẵn (0.91, 0.91, 0.87); lệch kênh xanh dương để nhận ra vạch của tệp này
YELLOW = (0.87, 0.55, 0.06)                  # vạch tim đôi màu vàng
# đường chợ đêm: gốc A, hướng D (về phía nam), NE vuông góc (về phía dãy nhà)
A = np.array([54.5, 75.0]); B = np.array([84.5, 184.0]); D = (B - A) / np.linalg.norm(B - A); NE = np.array([D[1], -D[0]])
S0, S1 = 10.0, 165.4                         # đoạn kẻ vạch dọc
CROSS = [16.0, 68.0, 143.0, 168.0]           # tâm các vạch qua đường (68 và 143 trùng hai cầu thang lên công viên)
CROSS_L, CROSS_GAP = 3.6, 1.0                # bề rộng lối qua đường, khoảng hở giữa vạch dọc và vạch qua đường
SIDE_ST = (27.5, 44.0)                       # miệng đường nhánh phía công viên: vạch mép tây ngắt ở đây
T_EDGE, T_LANE = 7.2, 3.6
RB = (31.52, 11.40)                          # tâm vòng xoay
RB_EDGE, RB_LANE = 15.75, 21.5               # vạch liền quanh đảo, vạch đứt nét chia làn
R6_FILL = (6, [310.6 + 6.0 * k for k in range(8)])   # tuyến xe số 6: nối tiếp vạch tim có sẵn (dừng ở s = 306) tới trước cầu đi bộ; tâm từng vạch 3 m


def xz(s, t): return A + D * s + NE * t


class Ground:
    """Tra cao độ mặt đất đúng theo tam giác của mô hình."""
    def __init__(self, P, I, col, h, j):
        tri = P[I]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); L = np.linalg.norm(n, axis=1)
        self.keep = np.where(n[:, 1] / np.maximum(L, 1e-12) > 0.5)[0]; self.tri = tri[self.keep]; self.dark = col[self.keep].max(1) < 0.3
        self.h = h; self.x0, self.z0, self.step = j['x0'], j['z0'], j['step']
        self.cs = 2.0; self.bx0 = P[:, 0].min(); self.bz0 = P[:, 2].min(); self.b = {}
        mn = np.floor((self.tri[:, :, [0, 2]].min(1) - [self.bx0, self.bz0]) / self.cs).astype(int); mx = np.floor((self.tri[:, :, [0, 2]].max(1) - [self.bx0, self.bz0]) / self.cs).astype(int)
        for k in range(len(self.tri)):
            if (mx[k] - mn[k]).max() > 40: continue                      # tấm nền khổng lồ ngoài rìa: không cần
            for a in range(mn[k, 0], mx[k, 0] + 1):
                for b in range(mn[k, 1], mx[k, 1] + 1): self.b.setdefault((a, b), []).append(k)

    def nav(self, x, z):
        i = int(round((x - self.x0) / self.step)); jj = int(round((z - self.z0) / self.step)); best = None
        for r in range(0, 4):
            for dj in range(-r, r + 1):
                for di in range(-r, r + 1):
                    if max(abs(di), abs(dj)) != r: continue
                    a, b = jj + dj, i + di
                    if 0 <= a < self.h.shape[0] and 0 <= b < self.h.shape[1] and self.h[a, b] > -30000:
                        v = self.h[a, b] / 100.0
                        if best is None or v > best: best = v
            if best is not None: return best
        return None

    def at(self, x, z):
        """(y, là_nhựa) của mặt trên cùng không cao quá mặt đi lại 0,45 m; None nếu không có."""
        ref = self.nav(x, z)
        if ref is None: return None
        ks = self.b.get((int(np.floor((x - self.bx0) / self.cs)), int(np.floor((z - self.bz0) / self.cs))), [])
        if not ks: return None
        t = self.tri[ks]; ax, az, bx, bz, cx, cz = t[:, 0, 0], t[:, 0, 2], t[:, 1, 0], t[:, 1, 2], t[:, 2, 0], t[:, 2, 2]
        d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); ok = np.abs(d) > 1e-12; d = np.where(ok, d, 1)
        u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d; v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d; w = 1 - u - v
        y = u * t[:, 0, 1] + v * t[:, 1, 1] + w * t[:, 2, 1]
        m = ok & (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6) & (y <= ref + 0.45)
        if not m.any(): return None
        k = np.argmax(np.where(m, y, -1e9)); return float(y[k]), bool(self.dark[np.array(ks)[k]])


class Marks:
    def __init__(self, g): self.g = g; self.P = []; self.C = []; self.I = []; self.skip = 0; self.n = {}

    def strip(self, pts, w, col, kind):
        """pts: các điểm tim vạch (x, z) cách nhau không quá 1 m. Mỗi đoạn giữa hai điểm liền nhau là một tấm; đoạn có đỉnh ngoài mặt nhựa thì bỏ."""
        pts = np.asarray(pts, float); n = len(pts); rows = []
        for i in range(n):
            d = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; d = d / max(np.hypot(*d), 1e-9); nr = np.array([-d[1], d[0]]) * w / 2
            row = []
            for q in (pts[i] - nr, pts[i] + nr):
                r = self.g.at(q[0], q[1]); row.append(None if r is None or not r[1] else (q[0], r[0] + LIFT, q[1]))
            rows.append(row)
        for i in range(n - 1):
            q = rows[i] + rows[i + 1]
            if any(v is None for v in q): self.skip += 1; continue
            b = len(self.P); self.P += [q[0], q[1], q[3], q[2]]; self.C += [col] * 4
            a_, b_, c_ = np.array(q[0]), np.array(q[1]), np.array(q[3])
            if np.cross(b_ - a_, c_ - a_)[1] > 0: self.I += [[b, b + 1, b + 2], [b, b + 2, b + 3]]
            else: self.I += [[b, b + 2, b + 1], [b, b + 3, b + 2]]
            self.n[kind] = self.n.get(kind, 0) + 1

    def line(self, p0, p1, w, col, kind):
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); L = np.hypot(*(p1 - p0)); m = max(1, int(np.ceil(L / 1.0)))
        self.strip([p0 + (p1 - p0) * k / m for k in range(m + 1)], w, col, kind)

    def arc(self, c, r, a0, a1, w, col, kind):
        L = abs(a1 - a0) * r; m = max(1, int(np.ceil(L / 0.9)))
        self.strip([(c[0] + r * np.cos(a0 + (a1 - a0) * k / m), c[1] + r * np.sin(a0 + (a1 - a0) * k / m)) for k in range(m + 1)], w, col, kind)


def intervals(a, b, holes):
    """[a, b] trừ các khoảng hở."""
    out = [(a, b)]
    for h0, h1 in sorted(holes):
        nxt = []
        for x0, x1 in out:
            if h1 <= x0 or h0 >= x1: nxt.append((x0, x1)); continue
            if h0 > x0: nxt.append((x0, h0))
            if h1 < x1: nxt.append((h1, x1))
        out = nxt
    return [(x0, x1) for x0, x1 in out if x1 - x0 > 0.5]


def avenue(m):
    holes = [(c - CROSS_L / 2 - CROSS_GAP, c + CROSS_L / 2 + CROSS_GAP) for c in CROSS]
    for s0, s1 in intervals(S0, S1, holes):
        for t in (-0.19, 0.19): m.line(xz(s0, t), xz(s1, t), 0.16, YELLOW, 'tim đôi')                 # vạch tim đôi liền
        m.line(xz(s0, T_EDGE), xz(s1, T_EDGE), 0.18, WHITE, 'mép')                                   # mép phía dãy nhà
        for t in (-T_LANE, T_LANE):                                                                  # chia làn: 3 m vạch, 6 m trống, canh giữa từng đoạn
            n = int((s1 - s0 - 3.0) // 9.0) + 1; off = (s1 - s0 - (n * 9.0 - 6.0)) / 2
            for k in range(n): m.line(xz(s0 + off + k * 9.0, t), xz(s0 + off + k * 9.0 + 3.0, t), 0.18, WHITE, 'chia làn')
    for s0, s1 in intervals(S0, S1, holes + [SIDE_ST]): m.line(xz(s0, -T_EDGE), xz(s1, -T_EDGE), 0.18, WHITE, 'mép')   # mép phía công viên, ngắt ở miệng đường nhánh
    for c in CROSS:                                                                                  # vạch qua đường: 14 sọc 0,5 m, cách tim 1 m
        for k in range(14):
            t = -6.5 + k; m.line(xz(c - CROSS_L / 2, t), xz(c + CROSS_L / 2, t), 0.5, WHITE, 'qua đường')


def roundabout(m):
    m.arc(RB, RB_EDGE, 0, 2 * np.pi, 0.18, WHITE, 'vòng xoay liền')
    n = 18; da = 2 * np.pi / n; dash = 3.0 / RB_LANE
    for k in range(n): m.arc(RB, RB_LANE, k * da, k * da + dash, 0.18, WHITE, 'vòng xoay đứt')


def route_fill(m, j):
    ri, cens = R6_FILL; r = j['routes'][ri]; p = np.array(r['pts'])[:, :2]
    if r.get('loop'): p = np.vstack([p, p[:1]])
    seg = np.hypot(*(p[1:] - p[:-1]).T); cum = np.concatenate([[0], np.cumsum(seg)])
    def at(s):
        i = min(len(seg) - 1, max(0, int(np.searchsorted(cum, s, side='right')) - 1)); return p[i] + (p[i + 1] - p[i]) * (s - cum[i]) / seg[i]
    for c in cens: m.strip([at(c - 1.5 + 0.75 * k) for k in range(5)], 0.18, WHITE, 'nối vạch tim tuyến 6')


def own(P, UV, C, I):
    """Tam giác vạch do tệp này sinh ra (nhận theo ô trắng của atlas và màu đỉnh)."""
    tri = P[I]; uvc = UV[I].mean(1); c3 = C[I][:, :, :3]
    def same(col): return (np.abs(c3 - np.round(np.array(col) * 255) / 255).max((1, 2)) < 0.003)
    return (np.abs(uvc - UVW).max(1) < 0.02) & (same(WHITE) | same(YELLOW)) & (np.ptp(tri[:, :, 1], axis=1) < 0.4)


def main(gin, win, gout):
    M = glbio.load(gin); P, N, UV, C, I = M['P'], M['N'], M['UV'], M['C'][:, :3], M['I']
    j, h, top, k, pre, post = worldio.load(win)
    # gỡ vạch cũ của chính tệp này: tam giác nằm ngang dùng ô trắng, màu đúng bảng màu của tệp và nằm trong vùng tệp này kẻ
    mine = own(P, UV, C, I)
    if mine.any(): print('gỡ vạch cũ:', int(mine.sum()), 'tam giác'); I = I[~mine]
    im = np.asarray(Image.open(io.BytesIO(M['img'])).convert('RGB')).astype(float) / 255; H, W = im.shape[:2]
    uvc = UV[I].mean(1); col = im[np.clip((uvc[:, 1] % 1.0) * H, 0, H - 1).astype(int), np.clip((uvc[:, 0] % 1.0) * W, 0, W - 1).astype(int)] * C[I].mean(1)
    g = Ground(P, I, col, h, j); m = Marks(g)
    avenue(m); roundabout(m); route_fill(m, j)
    nP = np.array(m.P); nI = np.array(m.I) + len(P)
    print('vạch mới (số tấm):', m.n, '| bỏ vì ngoài mặt nhựa:', m.skip, '| tam giác thêm:', len(nI))
    P2 = np.concatenate([P, nP]); N2 = np.concatenate([N, np.tile([0.0, 1.0, 0.0], (len(nP), 1))]); UV2 = np.concatenate([UV, np.tile(UVW, (len(nP), 1))]); C2 = np.concatenate([C, np.array(m.C)])
    I2 = np.concatenate([I, nI]); used = np.unique(I2); remap = np.full(len(P2), -1); remap[used] = np.arange(len(used))
    nv, nt, size = write_glb(gout, P2[used], N2[used], UV2[used], C2[used], remap[I2], M['img'])
    print('ghi', gout, nv, 'đỉnh', nt, 'tam giác', '%.2f MB' % (size / 1e6))


if __name__ == '__main__':
    main(*sys.argv[1:4])
