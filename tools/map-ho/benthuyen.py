# Bến thuyền và điểm thuê xe quanh hồ Xuân Hương (yêu cầu của anh Vũ, 16.12.2026): chọn vị trí rồi ghi vào world_ho.js.
# Không dựng lại ho.glb: bến, thuyền, quầy thuê xe đều do index.html dựng lúc chạy từ các mục `docks`, `rents` trong world_ho.js.
#
#   python3 benthuyen.py <world_ho.js vào> <world_ho.js ra>
#
# Bến thuyền (5): tìm ô bờ gần điểm mong muốn nhất mà người chơi đi tới được, phía trước là mặt hồ trống ít nhất 34 m, rộng 11 m.
#   Mỗi bến: x, z, y (chân cầu trên bờ), nx, nz (hướng ra hồ). Cầu dài 12,5 m: đoạn ngang 3,5 m, dốc 3,5 m xuống bè nổi dài 5,5 m (xem DOCK trong index.html).
# Điểm thuê xe (5): ô đi được, không nằm trên lòng đường, nền phẳng, cách vật cản, cách quầy/điểm check-in đủ xa, quay mặt ra đường gần nhất.
#   Mỗi điểm: x, z, y, a (góc quay, mặt quầy nhìn về +z sau khi quay).
# Mặt nước hồ ở cao độ 0 (nút `Water` của ho.glb); bờ kè cao hơn chừng 1,4 m.
import sys, json, base64, io, math, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

# mục thứ năm (nếu có): điều kiện thêm cho vị trí. Bến Thủy Tạ nằm ở mé tây nam đảo vườn (z >= 580) để tránh dãy lan can trắng dọc kè bắc của đảo.
DOCKS = [('b_thuyta', 'Bến thuyền Thủy Tạ', -396, 590, lambda x, z: z >= 580), ('b_thanhthuy', 'Bến thuyền Thanh Thủy', -612, 372), ('b_quangtruong', 'Bến thuyền Quảng trường', -40, 575),
         ('b_doicu', 'Bến thuyền Đồi Cù', 100, 255), ('b_vuonhoa', 'Bến thuyền Vườn hoa', 500, -490)]
RENTS = [('x_thuyta', 'Thuê xe Thủy Tạ', -330, 676), ('x_quangtruong', 'Thuê xe Quảng trường', -45, 618), ('x_thanhthuy', 'Thuê xe Thanh Thủy', -650, 345),
         ('x_doicu', 'Thuê xe Đồi Cù', -55, 332), ('x_vuonhoa', 'Thuê xe Vườn hoa', 520, -518)]
# Thêm 21.12.2026 (anh Vũ: đi bộ giữa các điểm thuê xe quá xa): chia đều các quãng trống trên đường vòng hồ để hai điểm liền nhau cách không quá chừng 340 m.
# Tên theo mốc gần nhất hoặc theo phía bờ hồ. Điểm mới còn phải cách băng ghế 8 m và cách điểm thuê xe khác 120 m; năm điểm đầu giữ nguyên chỗ cũ.
# Mục thứ năm (nếu có): điều kiện thêm cho vị trí (điểm Cầu Ông Đạo không đặt trên đảo cỏ giữa vòng xoay).
RENTS += [('x_ongdao', 'Thuê xe Cầu Ông Đạo', -824, 530, lambda x, z: math.hypot(x + 838, z - 527) > 22), ('x_bonam', 'Thuê xe Bờ Nam', -602, 591), ('x_yersin', 'Thuê xe Công viên Yersin', 240, 518),
          ('x_dongnam', 'Thuê xe Bờ Đông Nam', 371, 224), ('x_bodong', 'Thuê xe Bờ Đông', 509, -81), ('x_dongbac', 'Thuê xe Bờ Đông Bắc', 674, -372),
          ('x_cuoiho', 'Thuê xe Cuối hồ', 795, -642), ('x_daonho', 'Thuê xe Đảo nhỏ', 296, -378), ('x_bobac', 'Thuê xe Bờ Bắc', 310, -122),
          ('x_sangolf', 'Thuê xe Sân golf', 180, 150), ('x_taybac', 'Thuê xe Bờ Tây Bắc', -384, 379)]
WATER_Y = 0.0
WATER_BLOCK = [[-394.0, 549.0, -379.6, 553.0]]          # bè thiên nga có sẵn cạnh Thủy Tạ: thuyền không chạy xuyên qua


def load(path):
    s = open(path, encoding='utf-8').read(); a = s.index('{'); b = s.rindex('}') + 1
    return json.loads(s[a:b]), s[:a], s[b:]


def grids(j):
    nx, nz = j['nx'], j['nz']; ax, az = j['h2nx'], j['h2nz']
    a = np.frombuffer(base64.b64decode(j['h2']), dtype='<i2').reshape(az, ax).astype(float)
    fi = np.arange(nx) / 2; i0 = np.minimum(ax - 1, fi.astype(int)); i1 = np.minimum(ax - 1, i0 + 1); u = fi - i0
    fj = np.arange(nz) / 2; j0 = np.minimum(az - 1, fj.astype(int)); j1 = np.minimum(az - 1, j0 + 1); v = fj - j0
    H = np.round((a[j0][:, i0] * (1 - u) + a[j0][:, i1] * u) * (1 - v)[:, None] + (a[j1][:, i0] * (1 - u) + a[j1][:, i1] * u) * v[:, None])      # như lúc game nạp lưới
    k = np.zeros(nx * nz, bool); st = j['blk']; on = st[0] == '1'; p = 0
    for r in st[1:].split(','):
        e = p + int(r)
        if on: k[p:e] = True
        p = e; on = not on
    return H, k.reshape(nz, nx)


def reachable(H, blk, j):
    nz, nx = H.shape; ok = ~blk; idx = np.arange(nz * nx).reshape(nz, nx)
    eh = ok[:, :-1] & ok[:, 1:] & (np.abs(H[:, :-1] - H[:, 1:]) <= 52); ev = ok[:-1, :] & ok[1:, :] & (np.abs(H[:-1, :] - H[1:, :]) <= 52)
    r = np.r_[idx[:, :-1][eh], idx[:-1, :][ev]]; c = np.r_[idx[:, 1:][eh], idx[1:, :][ev]]
    n, lab = connected_components(coo_matrix((np.ones(len(r), np.int8), (r, c)), shape=(nz * nx, nz * nx)), directed=False)
    sp = j['spawn']; L = lab[int(round(sp['z'] - j['z0'])) * nx + int(round(sp['x'] - j['x0']))]
    return (lab == L).reshape(nz, nx) & ok


def main(win, wout):
    j, pre, post = load(win); H, blk = grids(j); nz, nx = H.shape; x0, z0 = j['x0'], j['z0']
    reach = reachable(H, blk, j)
    water = blk & (H <= 142); lab, n = ndimage.label(water); lake = lab == (1 + int(np.argmax(ndimage.sum(water, lab, range(1, n + 1)))))
    print('ô đi tới được:', int(reach.sum()), '| mặt hồ:', int(lake.sum()), 'ô')
    objs = [(t['x'], t['z']) for t in j['trees']] + [(l['x'], l['z']) for l in j['lamps']]; objs = np.array(objs)
    keep = [(s['x'], s['z']) for s in j['stalls'].values()] + [(c['x'], c['z']) for c in j['checkins']] + [(j['spawn']['x'], j['spawn']['z']), (j['portal']['x'], j['portal']['z'])]; keep = np.array(keep)
    seats = np.array([(b_[0], b_[1]) for b_ in j.get('benches', [])] + [(1e9, 1e9)])          # băng ghế ven hồ (gen_ho.py): điểm thuê xe không đè lên ghế
    def cell(x, z): return int(round(z - z0)), int(round(x - x0))
    def inb(a, b): return 0 <= a < nz and 0 <= b < nx
    # ---- bến thuyền
    shore = reach & ndimage.binary_dilation(lake, iterations=2)
    dbuild = ndimage.distance_transform_edt(~(blk & ~water))          # khoảng cách tới nhà, gốc cây (ô chặn không phải nước)
    docks = []
    for did, name, tx, tz, *more in DOCKS:
        ta, tb = cell(tx, tz); best = None; okp = more[0] if more else None
        ys, xs = np.nonzero(shore[max(0, ta - 90):ta + 91, max(0, tb - 90):tb + 91]); ys += max(0, ta - 90); xs += max(0, tb - 90)
        for a, b in zip(ys, xs):
            w = lake[max(0, a - 8):a + 9, max(0, b - 8):b + 9]; wy, wx = np.nonzero(w)
            if len(wy) < 20: continue
            n_ = np.array([wx.mean() - min(8, b), wy.mean() - min(8, a)]); L = np.hypot(*n_)
            if L < 1.5: continue
            n_ /= L; t_ = np.array([-n_[1], n_[0]]); x, z = b + x0, a + z0; good = True
            if (okp and not okp(x, z)) or dbuild[a, b] < 10.0: continue                # chân cầu cách công trình ít nhất 10 m
            for s in range(3, 35):
                for q in range(-5, 6):
                    p, r = cell(x + n_[0] * s + t_[0] * q, z + n_[1] * s + t_[1] * q)
                    if not inb(p, r) or not lake[p, r]: good = False; break
                if not good: break
            if not good: continue
            for s in (1.5, 3.0):                                                   # trên bờ phía sau chân cầu phải đứng được, phẳng
                p, r = cell(x - n_[0] * s, z - n_[1] * s)
                if not inb(p, r) or not reach[p, r] or abs(H[p, r] - H[a, b]) > 25: good = False
            if not good or np.hypot(objs[:, 0] - x, objs[:, 1] - z).min() < 3.0 or np.hypot(keep[:, 0] - x, keep[:, 1] - z).min() < 7.0: continue
            d = math.hypot(x - tx, z - tz)
            if best is None or d < best[0]: best = (d, x, z, H[a, b] / 100, n_)
        if best is None: print('!! không tìm được chỗ cho', name); continue
        d, x, z, y, n_ = best; docks.append({'id': did, 'name': name, 'x': round(float(x), 1), 'z': round(float(z), 1), 'y': round(float(y), 2), 'nx': round(float(n_[0]), 3), 'nz': round(float(n_[1]), 3)})
        print('bến %-26s (%.0f, %.0f) cao %.2f, hướng ra hồ (%.2f, %.2f), cách điểm mong muốn %.0f m' % (name, x, z, y, n_[0], n_[1], d))
    # ---- điểm thuê xe
    m = j['map']; im = np.asarray(Image.open(io.BytesIO(base64.b64decode(m.split(',')[-1]))).convert('RGB')).astype(int)
    mm = np.kron(im, np.ones((2, 2, 1), dtype=int))[:nz, :nx]; pad = np.zeros((nz, nx, 3), int); pad[:mm.shape[0], :mm.shape[1]] = mm; mm = pad
    r0 = j['routes'][0]['pts'][0]; rc = mm[cell(r0[0], r0[1])]; road = np.abs(mm - rc).sum(2) < 24
    print('màu lòng đường trên bản đồ nhỏ:', rc.tolist(), '| ô đường:', int(road.sum()))
    droad, (ir, jr) = ndimage.distance_transform_edt(~road, return_indices=True)
    dblk = ndimage.distance_transform_edt(~blk)
    soft = None                                          # lưới nhãn của gen_ho.py (stage.npz, labs.json cạnh tệp này): ô cỏ, công viên, bờ hồ
    try:
        import os; here = os.path.dirname(os.path.abspath(__file__)); LB = json.load(open(os.path.join(here, 'labs.json'))); LR = np.load(os.path.join(here, 'stage.npz'))['LR']
        if LR.shape == (nz, nx): soft = np.isin(LR, [LB.index(l_) + 1 for l_ in ('bank', 'park', 'garden', 'grass', 'land', 'golf')])
    except Exception as e: print('không đọc được lưới nhãn:', e)
    if soft is None: print('!! thiếu stage.npz/labs.json của gen_ho.py: điểm thuê xe mới không được kiểm tra nền cỏ, vị trí có thể khác bản đã ghi')
    rents = []
    for ri, (rid, name, tx, tz, *more) in enumerate(RENTS):
        ta, tb = cell(tx, tz); best = None; okp = more[0] if more else None; strict = ri >= 5          # điểm thêm sau: cả quầy và chỗ để xe nằm trên cỏ, không vướng cây, đèn, ghế
        for a in range(max(4, ta - 70), min(nz - 4, ta + 71)):
            for b in range(max(4, tb - 70), min(nx - 4, tb + 71)):
                if not reach[a, b] or road[a, b] or dblk[a, b] < 4.0 or not (3.5 <= droad[a, b] <= 16): continue
                w = np.s_[a - 3:a + 4, b - 3:b + 4]
                if not reach[w].all() or road[w].any() or np.ptp(H[w]) > 22: continue
                x, z = b + x0, a + z0
                if np.hypot(objs[:, 0] - x, objs[:, 1] - z).min() < 3.6 or np.hypot(keep[:, 0] - x, keep[:, 1] - z).min() < 9.0: continue
                if any(math.hypot(x - d_['x'], z - d_['z']) < 9 for d_ in docks): continue
                if okp and not okp(x, z): continue
                if strict:
                    if np.hypot(seats[:, 0] - x, seats[:, 1] - z).min() < 8.0 or any(math.hypot(x - r_['x'], z - r_['z']) < 120 for r_ in rents): continue
                    ang_ = math.atan2(jr[a, b] - b, ir[a, b] - a); c_, s_ = math.cos(ang_), math.sin(ang_)      # quầy quay mặt ra đường: (u, v) -> (x + c*u + s*v, z - s*u + c*v)
                    du = (objs[:, 0] - x) * c_ - (objs[:, 1] - z) * s_; dv = (objs[:, 0] - x) * s_ + (objs[:, 1] - z) * c_
                    if ((np.abs(du) < 4.1) & (dv > -2.6) & (dv < 2.1)).any(): continue                  # cây, đèn nằm trong chỗ đặt quầy và xe
                    if soft is not None and not all(soft[cell(x + c_ * u_ + s_ * v_, z - s_ * u_ + c_ * v_)] for u_ in np.arange(-3.4, 3.41, 0.85) for v_ in np.arange(-1.9, 1.41, 0.55)): continue
                # từ quầy ra tới mép đường gần nhất phải đi thẳng được, không vướng tường thấp hay bậc
                ra, rb = ir[a, b], jr[a, b]; n_ = int(max(abs(ra - a), abs(rb - b))); okl = True; hp = H[a, b]
                for q in range(1, n_):
                    pa, pb = int(round(a + (ra - a) * q / n_)), int(round(b + (rb - b) * q / n_))
                    if not reach[pa, pb] or abs(H[pa, pb] - hp) > 18: okl = False; break
                    hp = H[pa, pb]
                if not okl: continue
                sc = math.hypot(x - tx, z - tz) + abs(droad[a, b] - 5.5) * 2
                if best is None or sc < best[0]: best = (sc, a, b)
        if best is None: print('!! không tìm được chỗ cho', name); continue
        sc, a, b = best; x, z = b + x0, a + z0; dx, dz = jr[a, b] - b, ir[a, b] - a; ang = math.atan2(dx, dz)
        rents.append({'id': rid, 'name': name, 'x': round(float(x), 1), 'z': round(float(z), 1), 'y': round(float(H[a, b] / 100), 2), 'a': round(ang, 3)})
        print('thuê xe %-24s (%.0f, %.0f) cao %.2f, cách đường %.1f m, quay %.0f°, cách điểm mong muốn %.0f m' % (name, x, z, H[a, b] / 100, droad[a, b], math.degrees(ang), math.hypot(x - tx, z - tz)))
    j['docks'] = docks; j['rents'] = rents; j['waterY'] = WATER_Y; j['waterBlock'] = WATER_BLOCK
    open(wout, 'w', encoding='utf-8').write(pre + json.dumps(j, ensure_ascii=False, separators=(',', ':')) + post)
    print('ghi', wout)


if __name__ == '__main__':
    main(*sys.argv[1:3])
