# Sửa nền đường chợ đêm (Nguyễn Thị Minh Khai) của bản đồ Chợ: dải mặt đường rộng 16 m bị địa hình và hai nhánh hẻm phía công viên trùm lên
# (cao hơn mặt đường tới 1 m, có chỗ lấn tới tim đường). Lỗi có từ mô hình gốc, lộ ra sau khi dời gian thương hiệu ra lề và kẻ vạch.
#
#   python3 nenduong.py <market.glb vào> <world_cho.js vào> <market.glb ra> <world_cho.js ra>
#   python3 vach.py <market.glb ra> <world_cho.js ra> <market.glb ra>          # kẻ lại vạch trên nền đã sửa
#
# Cách làm:
#   1. Gỡ vạch của vach.py (sẽ kẻ lại sau).
#   2. Nhận dải mặt đường (các tấm phẳng rộng 16 m, dài 3 m) và bốn mép của nó.
#   3. Mọi tam giác của các lớp nền (địa hình, sân, tấm hẻm; nhận theo cụm liền đỉnh đủ rộng và gần như nằm ngang) được CẮT đúng theo mép dải đường
#      để nền gập đúng ở mép; phần nằm trong lòng dải đường bị ép xuống dưới mặt đường 3 đến 8 cm (không bỏ đi: dải đường chỉ có mặt trên,
#      bỏ nền bên dưới thì nhìn ngang qua mép sẽ thấy trời).
#   4. Ngoài mép dải đường, đỉnh nền không được cao hơn mặt chặn: mặt đường + K x khoảng cách tới mép. Ở hai miệng hẻm (MOUTHS) K = 0,16
#      (dốc 16% từ mép đường lên tới cao độ hẻm cũ, không quá DMAX mét); chỗ khác K = 3 (chỉ ghim đỉnh nằm ngay mép xuống ngang mặt đường, bờ dốc giữ nguyên).
#   5. Dải đường về một màu nhựa (đoạn bắc vốn nhạt hơn); mặt dốc mới ở miệng hẻm cũng màu nhựa.
#   6. Lưới đi lại h/top và cao độ các vật trong world_cho.js ở những ô nền bị hạ được tính lại theo mặt nền mới.
import sys, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import glbio, worldio, vach
from mb import write_glb
from rast import raster
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

A, D, NE = vach.A, vach.D, vach.NE
MOUTHS = [(-8.0, 5.0), (29.5, 39.6)]         # hai miệng hẻm theo trục s
KM, KB, BL, DMAX = 0.16, 3.0, 1.5, 10.0      # dốc ở miệng hẻm, dốc chặn ở chỗ khác, đoạn chuyển giữa hai kiểu, tầm với của mặt chặn
UNDER, DEEP = 0.03, 0.05                     # nền ở mép nằm dưới mặt dải đường UNDER; vào sâu trong lòng đường 0,5 m thì thấp thêm DEEP
YLO, YHI = 1.0, 1.7                          # chỉ xét nền nằm trong khoảng [-YLO, +YHI] quanh mặt đường


def st(xz): q = np.asarray(xz, float) - A; return q @ D, q @ NE


class Road:
    def __init__(self, P, I, up, lab):
        tri = P[I]; S, T = st(tri[:, :, [0, 2]]); wid = np.ptp(T, axis=1); ln = np.ptp(S, axis=1)
        m = (up > 0.99) & (wid > 15.5) & (wid < 16.5) & (ln < 3.3) & (T.min(1) > -8.4) & (T.max(1) < 9.0)
        self.comp = int(np.bincount(lab[m]).argmax()); self.tris = m
        v = np.unique(I[m].reshape(-1)); s, t = st(P[v][:, [0, 2]]); y = P[v, 1]; w = t < 0
        self.cw = np.polyfit(s[w], t[w], 1); self.ce = np.polyfit(s[~w], t[~w], 1)
        o = np.argsort(s[w]); self.ss = s[w][o]; self.sy = y[w][o]; self.sn = float(self.ss[0]); self.so = float(self.ss[-1])

    def y(self, s): return np.interp(np.clip(s, self.sn, self.so), self.ss, self.sy)

    def lines(self):
        """bốn hàm g(x, z) >= 0 ở phía trong dải đường"""
        cw, ce, sn, so = self.cw, self.ce, self.sn, self.so
        return [lambda x, z: (lambda s, t: t - (cw[0] * s + cw[1]))(*st(np.stack([x, z], -1))),
                lambda x, z: (lambda s, t: (ce[0] * s + ce[1]) - t)(*st(np.stack([x, z], -1))),
                lambda x, z: st(np.stack([x, z], -1))[0] - sn,
                lambda x, z: so - st(np.stack([x, z], -1))[0]]

    def dist(self, x, z):
        s, t = st(np.stack([x, z], -1)); tw = self.cw[0] * s + self.cw[1]; te = self.ce[0] * s + self.ce[1]
        a = np.maximum(np.maximum(tw - t, t - te), 0); b = np.maximum(np.maximum(self.sn - s, s - self.so), 0)
        return np.hypot(a, b), s, t

    def cap(self, x, z):
        d, s, t = self.dist(x, z); g = np.full(np.shape(s), np.inf)
        for a, b in MOUTHS: g = np.minimum(g, np.maximum(0, np.maximum(a - s, s - b)))
        tw = self.cw[0] * s + self.cw[1]; te = self.ce[0] * s + self.ce[1]; west = t < tw
        k = np.where(west, KM + (KB - KM) * np.clip(g / BL, 0, 1), KB)
        depth = np.clip(np.minimum(np.minimum(t - tw, te - t), np.minimum(s - self.sn, self.so - s)), 0, 0.5)      # độ sâu vào trong lòng đường
        c = self.y(s) - UNDER - DEEP * depth / 0.5 + k * d
        return np.where((d > DMAX) & (k < KB), 1e9, c), d, s, k


def split(poly, g):
    """Cắt đa giác lồi (danh sách đỉnh, mỗi đỉnh là vectơ thuộc tính, 3 số đầu là xyz) theo đường g = 0. Trả về (phần g >= 0, phần g < 0)."""
    gv = [float(g(p[0], p[2])) for p in poly]; gv = [0.0 if abs(v) < 0.008 else v for v in gv]      # đỉnh cách mép dưới 8 mm coi như nằm trên mép (toạ độ trong tệp làm tròn tới 8,5 mm)
    if min(gv) >= 0: return poly, []
    if max(gv) <= 0: return [], poly
    ins, outs = [], []; n = len(poly)
    for i in range(n):
        a, b, ga, gb = poly[i], poly[(i + 1) % n], gv[i], gv[(i + 1) % n]
        if ga >= 0: ins.append(a)
        if ga <= 0: outs.append(a)
        if (ga > 0 and gb < 0) or (ga < 0 and gb > 0):
            if tuple(a[:3]) > tuple(b[:3]): a, b, ga, gb = b, a, gb, ga      # thứ tự cố định để hai tam giác chung cạnh cắt ra đúng một điểm
            f = ga / (ga - gb); q = a + (b - a) * f; ins.append(q); outs.append(q.copy())
    return ins, outs


def main(gin, win, gout, wout):
    M = glbio.load(gin); P, N, UV, C, I = M['P'], M['N'], M['UV'], M['C'][:, :3], M['I']
    j, h, top, kk, pre, post = worldio.load(win)
    mine = vach.own(P, UV, C, I)
    if mine.any(): print('gỡ vạch của vach.py:', int(mine.sum()), 'tam giác (chạy lại vach.py sau bước này)'); I = I[~mine]
    tri = P[I]; nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); L = np.linalg.norm(nrm, axis=1); up = nrm[:, 1] / np.maximum(L, 1e-12); harea = np.abs(nrm[:, 1]) / 2
    key = np.round(P * 1000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); W = inv[I]; n = int(inv.max()) + 1
    nc, lab = connected_components(coo_matrix((np.ones(len(W) * 3), (np.r_[W[:, 0], W[:, 1], W[:, 2]], np.r_[W[:, 1], W[:, 2], W[:, 0]])), shape=(n, n)), directed=False); tl = lab[W[:, 0]]
    R = Road(P, I, up, tl)
    ca = np.bincount(tl, weights=harea, minlength=nc); cu = np.bincount(tl, weights=(up > 0.3) * harea, minlength=nc) / np.maximum(ca, 1e-9)
    gcomp = (ca >= 100) & (cu >= 0.9); gcomp[R.comp] = False
    print('dải đường: cụm', R.comp, '| s = %.2f … %.2f | mép tây t = %.3f%+.4f·s | mép đông t = %.3f%+.4f·s' % (R.sn, R.so, R.cw[1], R.cw[0], R.ce[1], R.ce[0]))
    S, T = st(tri[:, :, [0, 2]]); sc = S.mean(1); ry = R.y(sc)
    tw = R.cw[0] * S + R.cw[1]; te = R.ce[0] * S + R.ce[1]
    win_y = (tri[:, :, 1].min(1) > ry - YLO) & (tri[:, :, 1].max(1) < ry + YHI)
    g = gcomp[tl]
    EPS = 0.01                                                               # toạ độ trong tệp làm tròn tới 8,5 mm: đỉnh nằm trên mép lệch dưới 1 cm không tính là lấn vào
    hit = g & win_y & (S.max(1) > R.sn + EPS) & (S.min(1) < R.so - EPS) & ((T - tw).max(1) > EPS) & ((te - T).max(1) > EPS)
    print('cụm nền:', int(gcomp.sum()), '| tam giác nền chạm lòng dải đường:', int(hit.sum()))
    # thuộc tính theo góc tam giác: xyz, pháp tuyến, uv, màu
    att = np.concatenate([P[I], N[I], UV[I], C[I]], axis=2)                  # (nt, 3, 11)
    keep = ~hit; lines = R.lines(); pieces = []; pcut = []; ncut = ndrop = 0
    for t in np.where(hit)[0]:
        rest = [att[t, 0].copy(), att[t, 1].copy(), att[t, 2].copy()]; outs = []
        for gl in lines:
            rest, o = split(rest, gl)
            if o: outs.append(o)
            if not rest: break
        if rest: ndrop += 1; outs.append(rest)
        if len(outs) > 1: ncut += 1
        for o in outs:
            for q in range(1, len(o) - 1):
                a, b, c = o[0], o[q], o[q + 1]
                if np.linalg.norm(np.cross(b[:3] - a[:3], c[:3] - a[:3])) > 1e-7: pieces.append(np.stack([a, b, c])); pcut.append(len(outs) > 1)
    pieces = np.array(pieces).reshape(-1, 3, 11)
    att2 = np.concatenate([att[keep], pieces]); isg = np.concatenate([g[keep], np.ones(len(pieces), bool)]); isroad = np.concatenate([(tl == R.comp)[keep], np.zeros(len(pieces), bool)])
    print('cắt theo mép dải đường:', ncut, 'tam giác bị cắt,', ndrop, 'cái có phần nằm trong lòng đường;', len(pieces), 'mảnh sau khi cắt')
    # mặt chặn cho mọi đỉnh nền quanh dải đường
    x, y, z = att2[:, :, 0], att2[:, :, 1], att2[:, :, 2]
    cp, d, s, k = R.cap(x, z)
    near = isg[:, None] & (d < DMAX + 1) & (y < R.y(s) + YHI) & (y > R.y(s) - YLO)
    lowered = np.where(near & (y > cp + 0.006 + 0.006 * k), y - cp, 0); att2[:, :, 1] = y - lowered     # dung sai theo độ làm tròn toạ độ của tệp
    print('hạ nền: %d đỉnh góc, nhiều nhất %.2f m' % (int((lowered > 0.005).sum()), lowered.max()))
    for a, b in MOUTHS + [(R.sn - 5, R.sn + 3), (46, R.so)]:
        m = (lowered > 0.005) & (s >= a - BL) & (s <= b + BL)
        if m.any(): print('   s %.0f…%.0f: %d đỉnh, xa mép nhất %.1f m, hạ nhiều nhất %.2f m' % (a, b, int(m.sum()), d[m].max(), lowered[m].max()))
    # màu: dải đường một màu nhựa; mặt dốc ở miệng hẻm cũng màu nhựa
    dark = C[I[R.tris]].reshape(-1, 3); dark = dark[dark.sum(1).argmin()]
    cc = att2[:, :, 8:11]; grey = isroad[:, None] & (cc.max(2) < 0.3)
    nrec = int((grey & (np.abs(cc - dark).max(2) > 0.004)).sum()); cc[grey] = dark
    ramp = near & (((k < KB - 0.01) & (d > 0) & (att2[:, :, 1] > cp - 0.15) & (d <= DMAX)) | ((d == 0) & (lowered > 0)))      # mặt dốc miệng hẻm, và nền bị ép xuống dưới dải đường
    cc[ramp] = dark; att2[:, :, 8:11] = cc
    print('màu: %d đỉnh góc của dải đường đổi về màu nhựa chung' % nrec, np.round(dark, 3), '| %d đỉnh góc mặt dốc miệng hẻm' % int(ramp.sum()))
    # kiểm tra: không còn nền nào nhô trên mặt đường trong lòng dải đường
    gl = [f(att2[:, :, 0], att2[:, :, 2]) for f in lines]; inside = np.minimum.reduce(gl) > 0.02
    bad = isg[:, None] & inside & (att2[:, :, 1] > R.y(s) - 0.02) & (att2[:, :, 1] < R.y(s) + YHI)
    print('kiểm tra: đỉnh nền trong lòng dải đường còn cao hơn (mặt đường − 2 cm) =', int(bad.sum()))
    nt = len(att2); P2 = att2[:, :, 0:3].reshape(-1, 3); N2 = att2[:, :, 3:6].reshape(-1, 3); UV2 = att2[:, :, 6:8].reshape(-1, 2); C2 = att2[:, :, 8:11].reshape(-1, 3)
    # pháp tuyến của các tam giác nền bị hạ: tính lại theo mặt mới
    ch = (lowered > 0.005).any(1) | np.concatenate([np.zeros(int(keep.sum()), bool), np.array(pcut, bool)])
    tn = np.cross(att2[ch, 1, :3] - att2[ch, 0, :3], att2[ch, 2, :3] - att2[ch, 0, :3]); tn /= np.maximum(np.linalg.norm(tn, axis=1, keepdims=True), 1e-12)
    N3 = N2.reshape(nt, 3, 3); N3[ch] = tn[:, None, :]
    nv, ntw, size = write_glb(gout, P2, N3.reshape(-1, 3), UV2, C2, np.arange(nt * 3).reshape(-1, 3), M['img'])
    print('ghi', gout, nv, 'đỉnh', ntw, 'tam giác', '%.2f MB' % (size / 1e6))
    # lưới đi lại: các ô quanh dải đường lấy lại cao độ theo mặt nền mới (chỉ nhận thay đổi theo hướng hạ xuống)
    x0, z0, step = j['x0'], j['z0'], j['step']; nz, nx = h.shape
    def ground_top(t3, sel):
        n3 = np.cross(t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0]); upn = n3[:, 1] / np.maximum(np.linalg.norm(n3, axis=1), 1e-12)
        dd, ss, _ = R.dist(t3[:, :, 0], t3[:, :, 2]); sm = ss.mean(1)
        band = sel & (upn > 0.3) & (dd.min(1) < DMAX + 3) & (t3[:, :, 1].max(1) < R.y(sm) + YHI + 0.3) & (t3[:, :, 1].min(1) > R.y(sm) - YLO - 0.3)
        return raster(t3[band], x0, z0, step, nx, nz)
    G1 = ground_top(att[:, :, :3], g | (tl == R.comp)); G2 = ground_top(att2[:, :, :3], isg | isroad)
    old = h.astype(float) / 100; ok0 = h > -30000
    jj, ii = np.mgrid[0:nz, 0:nx]; dc, sc2, _ = R.dist(x0 + ii * step, z0 + jj * step); ryc = R.y(sc2)
    # (a) ô có tâm nằm trong lòng dải đường mà lưới cũ đi trên phần nền nhô lên: về đúng mặt dải đường
    ina = ok0 & (dc == 0) & (old > ryc + 0.012) & (old < ryc + YHI)
    # (b) ô ngoài mép có mặt nền bị hạ: lấy mặt nền mới (lưới cũ lệch mặt nền cũ tới vài tấc ở chỗ dốc nên so lỏng 0,6 m)
    outb = ok0 & (dc > 0) & ~np.isnan(G1) & ~np.isnan(G2) & (G2 < G1 - 0.012) & (np.abs(old - np.nan_to_num(G1, nan=1e9)) < 0.6)
    newh = np.where(ina, np.where(np.isnan(G2), ryc, G2), np.where(outb, np.nan_to_num(G2), old))
    chg = (ina | outb) & (newh < old - 0.012); dz = np.where(chg, newh - old, 0)
    print('lưới đi lại: %d ô hạ xuống (trong lòng đường %d, ngoài mép %d), nhiều nhất %.2f m' % (int(chg.sum()), int((chg & ina).sum()), int((chg & outb).sum()), -dz.min() if chg.any() else 0))
    eq = top == h; h2 = h.copy(); h2[chg] = np.round(newh[chg] * 100).astype(h.dtype); top2 = top.copy(); top2[chg & eq] = h2[chg & eq]
    def reach(hh):
        # như trong game: chỉ đứng được ở ô đi tới được từ điểm xuất phát, bậc giữa hai ô kề nhau không quá 52 cm
        okc = (hh > -30000) & (kk != 2) & (kk != 3); r = np.zeros(hh.shape, bool); sp = j['spawn']
        st_ = [(int(round((sp['z'] - z0) / step)), int(round((sp['x'] - x0) / step)))]; r[st_[0]] = True; H = hh.astype(np.int32)
        while st_:
            a_, b_ = st_.pop()
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p, q = a_ + da, b_ + db
                if 0 <= p < nz and 0 <= q < nx and okc[p, q] and not r[p, q] and abs(H[p, q] - H[a_, b_]) <= 52: r[p, q] = True; st_.append((p, q))
        return r
    r1, r2 = reach(h), reach(h2); lost = r1 & ~r2; gain = r2 & ~r1
    print('ô đứng được: trước %d, sau %d | mất %d, thêm %d' % (int(r1.sum()), int(r2.sum()), int(lost.sum()), int(gain.sum())))
    if lost.any():
        la, lb = np.nonzero(lost); ls, lt = st(np.stack([x0 + lb * step, z0 + la * step], -1)); print('   ô mất nằm ở s %.1f…%.1f, t %.1f…%.1f' % (ls.min(), ls.max(), lt.min(), lt.max()))
    inr = (dc == 0) & (h > -30000); print('   trong lòng dải đường: %d ô có cao độ, %d ô đứng được (trước %d)' % (int(inr.sum()), int((inr & r2).sum()), int((inr & r1).sum())))
    def dy(xx, zz):
        i = int(round((xx - x0) / step)); jj = int(round((zz - z0) / step))
        return float(dz[jj, i]) if 0 <= i < nx and 0 <= jj < nz and chg[jj, i] else 0.0
    nmv = 0
    for name in ('pots', 'trees', 'checkins', 'kiosks', 'booths'):
        for o in j.get(name, []):
            e = dy(o['x'], o['z'])
            if e and name != 'booths': o['y'] = round(o['y'] + e, 2); nmv += 1
            elif e: print('   gian thương hiệu ở (%.1f, %.1f): nền dưới tâm hạ %.2f m, giữ nguyên cao độ gian' % (o['x'], o['z'], -e))
    for name, lst in j.get('flowers', {}).items():
        for f in lst:
            e = dy(f[0], f[2])
            if e: f[1] = round(f[1] + e, 2); nmv += 1
    for name in ('gate', 'man', 'balloon', 'portal', 'spawn'):
        o = j.get(name)
        if o:
            e = dy(o['x'], o['z'])
            if e: o['y'] = round(o['y'] + e, 2); nmv += 1; print('  ', name, 'hạ', round(-e, 2))
    print('vật trong world_cho.js đi theo nền:', nmv)
    worldio.save(wout, j, h2, top2, kk, pre, post)
    print('ghi', wout)


if __name__ == '__main__':
    main(*sys.argv[1:5])
