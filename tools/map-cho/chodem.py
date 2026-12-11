# Đường chợ đêm (Nguyễn Thị Minh Khai) của map Chợ: gỡ dãy sạp trang trí (lều bạt + quầy màu, dựng sẵn trong market.glb)
# ở một bên hoặc cả hai bên đường, rồi dời 12 gian thương hiệu (WORLD.booths) từ giữa lòng đường ra đứng thành hàng ở lề phía công viên,
# quay mặt ra đường. Yêu cầu của anh Vũ ngày 11.12.2026: "bỏ dãy gian hàng này, đưa các gian hàng của mình vào đó, đừng để giữa đường nữa".
#   python3 chodem.py <market.glb vào> <world_cho.js vào> <market.glb ra> <world_cho.js ra> [west|both]
# Cần numpy, scipy, pillow. Sau khi chạy: python3 tools/build_v.py (đổi BUILD_V).
# Gian có thêm hai trường nx, nz (hướng mặt tiền); index.html đọc hai trường này để xoay gian, tính chỗ đứng trước gian và vùng chặn.
import sys, io, base64, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import glbio, worldio
from mb import write_glb
from rast import raster
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image

A = np.array([54.5, 75.0]); B = np.array([84.5, 184.0])                 # tim đường (theo vị trí cũ của các gian)
D = (B - A) / np.linalg.norm(B - A); NE = np.array([D[1], -D[0]])        # D: dọc đường về phía nam; NE: vuông góc, về phía đông
def st(x, z): q = np.stack([np.asarray(x) - A[0], np.asarray(z) - A[1]], -1); return q @ D, q @ NE
def xz(s, t): p = A + D * s + NE * t; return float(p[0]), float(p[1])
# vị trí gian mới dọc lề tây (s tính từ đầu đường phía chợ), xếp theo thứ tự WORLD.booths: Kim Cương, Vàng, Bạc, tài trợ.
# Chừa: ngã ba (s < 49,5), cột đèn (65,8; 117,8; 143,8), cầu thang lên công viên (67..69,5 và quanh 142), bậc thềm cao (89..109,5).
SLOTS = [53.0, 60.5, 73.0, 79.5, 86.0, 113.5, 122.0, 130.0, 138.0, 148.0, 155.2, 162.4]
T0 = 9.4                                                                 # tâm gian cách tim đường (mép đường nhựa ở 8 m)
HALF_W, BACK, FRONT = 2.95, 1.8, 1.35                                    # nửa bề ngang gian (tính cả mái), khoảng lùi sau và nhô trước so với tâm gian

def components(P, I, sel):
    """Thành phần liên thông (theo đỉnh trùng vị trí) của các tam giác được chọn: trả về danh sách mảng chỉ số tam giác."""
    idx = np.nonzero(sel)[0]; Ir = I[sel]
    key = np.round(P / 0.01).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel(); W = wid[Ir]; n = wid.max() + 1
    e = np.concatenate([W[:, [0, 1]], W[:, [1, 2]]]); nc, lab = connected_components(coo_matrix((np.ones(len(e), bool), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    tl = lab[W[:, 0]]; order = np.argsort(tl, kind='stable'); tls = tl[order]; cuts = np.r_[0, np.nonzero(np.diff(tls))[0] + 1, len(tls)]
    return [idx[order[a:b]] for a, b in zip(cuts[:-1], cuts[1:])]

def find_trees(P, I, comps):
    """Cây dựng sẵn (tán, có thể kèm thân) dọc lề tây: gom các khối nhỏ, cao theo tâm trùng nhau.
    Trả về danh sách dict(s, t, rad = bán kính tán, crown = [mảng chỉ số tam giác], trunk = mảng chỉ số tam giác hoặc None, cy0 = đáy tán, ty0 = đáy thân, big)."""
    cand = []
    for t in comps:
        if len(t) > 40: continue
        p = P[I[t].reshape(-1)]; mn = p.min(0); mx = p.max(0); sz = mx - mn
        if sz[0] > 7.5 or sz[2] > 7.5: continue
        s_, t_ = st((mn[0] + mx[0]) / 2, (mn[2] + mx[2]) / 2)
        if 46 < s_ < 170 and -15 < t_ < -10.4: cand.append((float(s_), float(t_), sz, mn, t))
    trees = []
    for s_, t_, sz, mn, t in cand:
        if sz[1] < 2.0 or max(sz[0], sz[2]) < 2.0: continue                # tán cây: rộng và cao
        for tr in trees:
            if abs(tr['s'] - s_) < 1.0 and abs(tr['t'] - t_) < 1.0: tr['rad'] = max(tr['rad'], max(sz[0], sz[2]) / 2); tr['crown'].append(t); tr['cy0'] = min(tr['cy0'], float(mn[1])); break
        else: trees.append(dict(s=s_, t=t_, rad=max(sz[0], sz[2]) / 2, crown=[t], trunk=None, cy0=float(mn[1]), ty0=None, big=len(t) == 33))
    for s_, t_, sz, mn, t in cand:                                         # thân cây: khối hẹp nằm đúng tâm tán
        if max(sz[0], sz[2]) >= 2.0: continue
        for tr in trees:
            if abs(tr['s'] - s_) < 0.8 and abs(tr['t'] - t_) < 0.8 and tr['trunk'] is None: tr['trunk'] = t; tr['ty0'] = float(mn[1]); break
    return trees

def find_tents(P, I, comps, side):
    kill = []; boxes = []; cnt = dict(post=0, canopy=0, counter=0)
    for t in comps:
        c = len(t)
        if c not in (8, 10): continue
        p = P[I[t].reshape(-1)]; mn = p.min(0); mx = p.max(0); sz = mx - mn; s, tt = st((mn[0] + mx[0]) / 2, (mn[2] + mx[2]) / 2)
        if not (-12 < s < 172 and 6.5 < abs(tt) < 12.5): continue
        if side == 'west' and tt > 0: continue
        kind = None
        if c == 8 and sz[0] < 0.2 and sz[2] < 0.2 and 2.2 < sz[1] < 2.8: kind = 'post'
        elif c == 8 and 0.7 < sz[1] < 1.1 and 2.8 < sz[0] < 5 and 2.8 < sz[2] < 5: kind = 'canopy'
        elif c == 10 and 0.6 < sz[1] < 1.1 and 1.5 < sz[0] < 4.2 and 1.5 < sz[2] < 4.2: kind = 'counter'
        if not kind: continue
        cnt[kind] += 1; kill.append(t)
        if kind != 'post': boxes.append((mn[0], mn[2], mx[0], mx[2]))
    return np.concatenate(kill), boxes, cnt

def main(gin, win, gout, wout, side='west'):
    M = glbio.load(gin); P, N, UV, C, I = M['P'], M['N'], M['UV'], M['C'][:, :3], M['I']
    j, h, top, k, pre, post = worldio.load(win); X0, Z0, S = j['x0'], j['z0'], j['step']; nz, nx = h.shape
    hf0 = h.astype(float); hf0[h <= -32000] = np.nan
    cen = P[I].mean(1); comps = components(P, I, (cen[:, 0] > 20) & (cen[:, 0] < 140) & (cen[:, 2] > 50) & (cen[:, 2] < 270))
    kill, boxes, cnt = find_tents(P, I, comps, side)
    keep = np.ones(len(I), bool); keep[kill] = False
    print('sạp gỡ:', cnt, '->', len(kill), 'tam giác')
    # ---- cây dựng sẵn ở mép lề, tán trùm lên chỗ gian mới: lùi vào trong công viên ----
    P = P.copy(); N = N.copy(); UV = UV.copy(); C = C.copy(); I = I.copy(); blocks = []
    def ground(s_, t_, r=1.5):
        x, z = xz(s_, t_); jj_, ii_ = int(round((z - Z0) / S)), int(round((x - X0) / S)); w = int(r / S); sub = hf0[jj_ - w:jj_ + w + 1, ii_ - w:ii_ + w + 1]
        return float(np.nanmedian(sub)) / 100.0 if np.isfinite(sub).any() else np.nan
    trees = find_trees(P, I, comps); ref = next(tr for tr in trees if tr['big'] and tr['trunk'] is not None)      # thân mẫu để ghép cho cây mất thân
    rv = np.unique(I[ref['trunk']].reshape(-1)); rP, rN, rUV, rC = P[rv].copy(), N[rv].copy(), UV[rv].copy(), C[rv].copy(); rmap = {int(v): i for i, v in enumerate(rv)}
    rI = np.vectorize(rmap.get)(I[ref['trunk']]); rax = np.array([(rP[:, 0].min() + rP[:, 0].max()) / 2, rP[:, 1].min(), (rP[:, 2].min() + rP[:, 2].max()) / 2]); addI = []
    for tr in trees:
        s_, t_, rad = tr['s'], tr['t'], tr['rad']
        if not any(abs(s_ - b) < HALF_W + rad for b in SLOTS): continue
        tn = -max(-t_, T0 + BACK + 0.4 + rad); dt = t_ - tn
        if dt < 0.2: continue
        g_new = ground(s_, tn, 1.0); parts = tr['crown'] + ([tr['trunk']] if tr['trunk'] is not None else [])
        tris = np.concatenate(parts); vid = np.unique(I[tris].reshape(-1))
        # thân cắm xuống đất 30 cm. Cây mất thân (bị bậc kè công viên nuốt mất từ trước): đặt lại tán đúng tầm và ghép thân mẫu
        dy = (g_new - 0.3 - tr['ty0']) if tr['trunk'] is not None else (g_new + (2.8 if tr['big'] else 1.8) - tr['cy0'])
        nv = len(P); P = np.concatenate([P, P[vid]]); N = np.concatenate([N, N[vid]]); UV = np.concatenate([UV, UV[vid]]); C = np.concatenate([C, C[vid]])   # nhân bản đỉnh rồi mới dời
        rm = {int(v): nv + i for i, v in enumerate(vid)}; I[tris] = np.vectorize(rm.get)(I[tris])
        P[nv:, 0] -= NE[0] * dt; P[nv:, 2] -= NE[1] * dt; P[nv:, 1] += dy
        ox, oz = xz(s_, t_); boxes.append((ox - 0.6, oz - 0.6, ox + 0.6, oz + 0.6)); nxz = xz(s_, tn); blocks.append(nxz)
        if tr['trunk'] is None:
            n0 = len(P); q = rP.copy(); q[:, 0] += nxz[0] - rax[0]; q[:, 2] += nxz[1] - rax[2]; q[:, 1] += g_new - 0.3 - rax[1]
            P = np.concatenate([P, q]); N = np.concatenate([N, rN]); UV = np.concatenate([UV, rUV]); C = np.concatenate([C, rC]); addI.append(rI + n0)
        print('  cây ở s %.1f: tán %.1f m, lùi %.1f m vào công viên (cách tim %.1f -> %.1f m), đổi cao độ %+.2f m%s' % (s_, rad, dt, -t_, -tn, dy, '' if tr['trunk'] is not None else ', ghép thêm thân'))
    if addI: I = np.concatenate([I] + addI); keep = np.concatenate([keep, np.ones(sum(len(a_) for a_ in addI), bool)])
    I2 = I[keep]
    # ---- lưới đi lại dưới chân các sạp đã gỡ: lấy lại cao độ mặt nền còn lại ----
    aff = np.zeros(h.shape, bool)
    for x0, z0, x1, z1 in boxes:
        i0 = max(0, int(np.floor((x0 - X0) / S)) - 1); i1 = min(nx - 1, int(np.ceil((x1 - X0) / S)) + 1); j0 = max(0, int(np.floor((z0 - Z0) / S)) - 1); j1 = min(nz - 1, int(np.ceil((z1 - Z0) / S)) + 1); aff[j0:j1 + 1, i0:i1 + 1] = True
    jj, ii = np.nonzero(aff); bx0, bx1, bz0, bz1 = X0 + ii.min() * S - 1, X0 + ii.max() * S + 1, Z0 + jj.min() * S - 1, Z0 + jj.max() * S + 1
    tri = P[I2]; inb = (tri[:, :, 0].max(1) > bx0) & (tri[:, :, 0].min(1) < bx1) & (tri[:, :, 2].max(1) > bz0) & (tri[:, :, 2].min(1) < bz1); tr = tri[inb]
    nrm = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]); up = np.abs(nrm[:, 1]) > 0.5 * (np.linalg.norm(nrm, axis=1) + 1e-12)
    # mặt nền: tam giác nằm ngang, không cao quá mặt đường tại chỗ 1,3 m (loại tán cây, mái)
    cs, ct = st(tr[:, :, 0].mean(1), tr[:, :, 2].mean(1)); hc = h.astype(float); hc[h <= -32000] = np.nan
    def road_y(s):
        x, z = xz(s, 0); return np.nanmedian(hc[int(round((z - Z0) / S)) - 2:int(round((z - Z0) / S)) + 3, int(round((x - X0) / S)) - 2:int(round((x - X0) / S)) + 3]) / 100.0
    ry = {int(s): road_y(s) for s in range(-16, 176)}; ref = np.array([ry.get(int(np.clip(round(v), -16, 175)), np.nan) for v in cs])
    ground = up & (tr[:, :, 1].max(1) < ref + 1.3)
    sub = (slice(jj.min(), jj.max() + 1), slice(ii.min(), ii.max() + 1)); gx0 = X0 + ii.min() * S; gz0 = Z0 + jj.min() * S; gnx = ii.max() - ii.min() + 1; gnz = jj.max() - jj.min() + 1
    Hg = raster(tr[ground], gx0, gz0, S, gnx, gnz); Ha = raster(tr, gx0, gz0, S, gnx, gnz)
    a = aff[sub]; ok = a & ~np.isnan(Hg); hs = h[sub]; ts = top[sub]; ks = k[sub]
    was_blk = int((a & (hs <= -32000)).sum())
    hs[ok] = np.round(Hg[ok] * 100).astype(h.dtype); ts[ok] = np.round(np.fmax(Hg, Ha)[ok] * 100).astype(top.dtype); ks[ok & (ks == 3)] = 0
    print('ô lưới dưới sạp: %d, trước bị chặn %d, nay đi được %d, còn trống %d' % (a.sum(), was_blk, ok.sum(), (a & (hs <= -32000)).sum()))
    for x, z in blocks:                                                     # gốc cây ở vị trí mới: chặn các ô quanh thân
        for jj_ in range(int((z - 0.45 - Z0) / S), int((z + 0.45 - Z0) / S) + 2):
            for ii_ in range(int((x - 0.45 - X0) / S), int((x + 0.45 - X0) / S) + 2):
                if (X0 + ii_ * S - x) ** 2 + (Z0 + jj_ * S - z) ** 2 <= 0.45 ** 2: h[jj_, ii_] = -32768
    # ---- gian thương hiệu: xếp một hàng ở lề tây, quay mặt ra đường ----
    hf = h.astype(float); hf[h <= -32000] = np.nan
    def hat(x, z):
        jj_, ii_ = int(round((z - Z0) / S)), int(round((x - X0) / S)); return hf[jj_, ii_]
    booths = []
    for n_, s in enumerate(SLOTS):
        x, z = xz(s, -T0)
        foot = [hat(*xz(s + ds, -(T0 + dt))) for ds in np.arange(-2.5, 2.6, 0.5) for dt in np.arange(-1.2, 1.7, 0.5)]; foot = [v for v in foot if not np.isnan(v)]
        y = np.percentile(foot, 92) / 100.0                                 # sàn gian ngang mức nền cao nhất dưới gian; chỗ nền thấp hơn có bệ che (index.html)
        booths.append(dict(x=round(x, 2), z=round(z, 2), y=round(float(y), 2), nx=round(float(NE[0]), 4), nz=round(float(NE[1]), 4), face=1))
        print('  gian %2d: s %5.1f  x %6.2f z %6.2f y %.2f  nền dưới gian %.2f..%.2f (bệ cao nhất %.2f m)' % (n_ + 1, s, x, z, y, min(foot) / 100, max(foot) / 100, y - min(foot) / 100))
    old = j['booths']; j['booths'] = booths
    # ---- cây, chậu, hoa trang trí vướng chỗ gian mới thì gỡ ----
    def hit(x, z, pad):
        for b in booths:
            dx, dz = x - b['x'], z - b['z']; u = dx * D[0] + dz * D[1]; v = dx * NE[0] + dz * NE[1]
            if abs(u) < HALF_W + pad and -BACK - pad < v < FRONT + pad + 1.6: return True
        return False
    rem = {}
    for key, pad in (('trees', 2.2), ('pots', 0.6), ('utrees', 2.2), ('lamps', 0.4)):
        if isinstance(j.get(key), list):
            n0 = len(j[key]); j[key] = [o for o in j[key] if not hit(o['x'], o['z'], pad)]; rem[key] = n0 - len(j[key])
    if isinstance(j.get('flowers'), dict):
        for kf, arr in j['flowers'].items():
            n0 = len(arr); j['flowers'][kf] = [f for f in arr if not hit(f[0], f[2], 0.3)]; rem['flowers'] = rem.get('flowers', 0) + n0 - len(j['flowers'][kf])
    print('vật trang trí gỡ vì vướng gian:', rem)
    # ---- bản đồ nhỏ (1 điểm ảnh = 1 m): xoá vệt sạp ----
    b = base64.b64decode(j['map'].split(',')[1]); mm = np.asarray(Image.open(io.BytesIO(b)).convert('RGB')).copy(); src = mm.copy(); px = 0
    DASH = np.array([120, 112, 104])                                        # màu vệt vật cản (sạp) trên bản đồ nhỏ
    isdash = lambda c: np.abs(c.astype(int) - DASH).max(-1) < 14
    for x0, z0, x1, z1 in boxes:
        for zz in range(int(np.floor(z0 - Z0)) - 1, int(np.ceil(z1 - Z0)) + 2):
            for xx in range(int(np.floor(x0 - X0)) - 1, int(np.ceil(x1 - X0)) + 2):
                if not (2 < zz < mm.shape[0] - 3 and 2 < xx < mm.shape[1] - 3) or not isdash(src[zz, xx]): continue
                nb = src[zz - 3:zz + 4, xx - 3:xx + 4].reshape(-1, 3); nb = nb[~isdash(nb)]
                if len(nb):
                    u, c_ = np.unique(nb, axis=0, return_counts=True); mm[zz, xx] = u[c_.argmax()]; px += 1
    buf = io.BytesIO(); Image.fromarray(mm).save(buf, format='PNG'); j['map'] = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
    print('bản đồ nhỏ: sửa', px, 'điểm ảnh')
    used, inv = np.unique(I2, return_inverse=True); I3 = inv.reshape(-1, 3)                     # bỏ đỉnh không còn dùng
    nv, nt, size = write_glb(gout, P[used], N[used], UV[used], C[used], I3, M['img'])
    worldio.save(wout, j, h, top, k, pre, post)
    print('glb: %d tam giác, %.2f MB' % (nt, size / 1e6))

if __name__ == '__main__':
    main(*sys.argv[1:6])
