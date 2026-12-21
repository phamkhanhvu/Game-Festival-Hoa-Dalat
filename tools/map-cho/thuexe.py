# Điểm thuê xe đạp, xe máy ở map Chợ Đà Lạt (yêu cầu của anh Vũ, 21.12.2026): chọn vị trí rồi ghi mục `rents` vào world_cho.js.
# Không dựng lại market.glb: quầy thuê xe do index.html dựng lúc chạy (cùng mã với map hồ, xem "Thuyền trên hồ, bến thuyền và điểm thuê xe").
#
#   python3 tools/map-cho/thuexe.py world_cho.js world_cho.js
#
# Mỗi điểm: id, name, x, z, y, a (góc quay; mặt quầy nhìn về +z sau khi quay). Quầy cùng chỗ để xe chiếm 6,8 m × 3,3 m.
# Cách chọn (giống tools/map-ho/benthuyen.py): quanh điểm mong muốn, lấy ô gần nhất mà cả chỗ đặt quầy đi tới được, không nằm trên lòng đường
# (màu lòng đường trên bản đồ nhỏ), nền phẳng (chênh không quá 22 cm), cách tim làn xe chạy ít nhất nửa bề rộng làn + 2,5 m, không vướng cây, chậu, cờ,
# cách quầy hàng, gian hàng, ki-ốt, điểm check-in, sân khấu, khán giả, con tem, cổng, điểm xuất hiện ít nhất 8 m; quầy quay mặt ra mép đường gần nhất.
import sys, json, base64, io, math, numpy as np
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

# Mục thứ năm (nếu có) là góc quay tính bằng độ: đặt quầy đúng toạ độ đã ghi, chỉ kiểm tra lại (đi tới được, phẳng, không vướng vật, không nằm trong làn xe chạy).
# Điểm trên đường Nguyễn Thị Minh Khai đặt tay vào khoảng trống giữa hai nhóm gian thương hiệu, cùng hàng với các gian (lưng dựa tường công viên, mặt quay ra đường).
# Quanh điểm xuất hiện không còn chỗ nào ngoài lòng đường: mép tây là dãy gian tài trợ, mép đông là dãy sạp có mái, trong công viên thì khuất sau gian hàng và dưới tán cây.
RENTS = [('xc_minhkhai', 'Thuê xe Nguyễn Thị Minh Khai', 76.0, 176.0, 105.4), ('xc_cho', 'Thuê xe Chợ Đà Lạt', 0, 25), ('xc_hoabinh', 'Thuê xe Khu Hòa Bình', -52, -30), ('xc_chodem', 'Thuê xe Chợ đêm', 85, 50)]
U = np.arange(-3.4, 3.41, 0.425); V = np.arange(-1.9, 1.41, 0.4125)          # các điểm kiểm tra trong chỗ đặt quầy (u: ngang quầy, v: ra phía trước)


def load(path):
    s = open(path, encoding='utf-8').read(); a = s.index('{'); b = s.rindex('}') + 1
    return json.loads(s[a:b]), s[:a], s[b:]


def main(win, wout):
    W, pre, post = load(win); nx, nz, x0, z0, st = W['nx'], W['nz'], W['x0'], W['z0'], W['step']
    h = np.frombuffer(base64.b64decode(W['h']), '<i2').reshape(nz, nx).astype(int); k = np.frombuffer(base64.b64decode(W['k']), np.uint8).reshape(nz, nx)
    def cell(x, z): return int(round((z - z0) / st)), int(round((x - x0) / st))
    # ô đi tới được từ điểm xuất hiện, bậc tối đa 52 cm như trong game
    ok = (h != -32768) & (k != 2) & (k != 3); idx = np.arange(nz * nx).reshape(nz, nx)
    eh = ok[:, :-1] & ok[:, 1:] & (np.abs(h[:, :-1] - h[:, 1:]) <= 52); ev = ok[:-1, :] & ok[1:, :] & (np.abs(h[:-1, :] - h[1:, :]) <= 52)
    r_ = np.r_[idx[:, :-1][eh], idx[:-1, :][ev]]; c_ = np.r_[idx[:, 1:][eh], idx[1:, :][ev]]
    n, lab = connected_components(coo_matrix((np.ones(len(r_), np.int8), (r_, c_)), shape=(nz * nx, nz * nx)), directed=False)
    sp = W['spawn']; a0, b0 = cell(sp['x'], sp['z']); reach = (lab == lab[a0 * nx + b0]).reshape(nz, nx) & ok
    # lòng đường: màu của ô đầu tiên trên tuyến xe chạy, lấy từ bản đồ nhỏ (1 điểm ảnh = 2 ô)
    im = np.asarray(Image.open(io.BytesIO(base64.b64decode(W['map'].split(',')[-1]))).convert('RGB')).astype(int)
    mm = np.kron(im, np.ones((2, 2, 1), dtype=int)); pad = np.zeros((nz, nx, 3), int); pad[:min(nz, mm.shape[0]), :min(nx, mm.shape[1])] = mm[:nz, :nx]; mm = pad
    p0 = W['routes'][0]['pts'][0]; rc = mm[cell(p0[0], p0[1])]; road = np.abs(mm - rc).sum(2) < 30
    droad, (ir, jr) = ndimage.distance_transform_edt(~road, return_indices=True); droad = droad * st
    print('ô đi tới được:', int(reach.sum()), '| màu lòng đường:', rc.tolist(), '| ô đường:', int(road.sum()))
    pts = lambda key: [(o['x'], o['z']) for o in W.get(key, []) if isinstance(o, dict) and 'x' in o]
    objs = np.array(pts('trees') + pts('pots') + pts('flags') + pts('lamps') + pts('utrees') + [(1e9, 1e9)])
    keep = np.array([(v['x'], v['z']) for v in W['stalls'].values()] + pts('booths') + pts('kiosks') + pts('checkins') + pts('audience') + pts('stamps') + [(W[q]['x'], W[q]['z']) for q in ('spawn', 'portal', 'stage', 'balloon', 'man', 'gate') if isinstance(W.get(q), dict)])
    segs = np.array([(p[i][0], p[i][1], p[i + 1][0], p[i + 1][1], (p[i][3] if len(p[i]) > 3 else 4)) for r in W['routes'] for p in [r['pts']] for i in range(len(p) - 1)])
    def droute(x, z):                                    # khoảng cách tới mép làn xe chạy gần nhất
        ax, az, bx, bz, w = segs.T; vx, vz = bx - ax, bz - az; t = np.clip(((x - ax) * vx + (z - az) * vz) / np.maximum(vx * vx + vz * vz, 1e-9), 0, 1)
        return float((np.hypot(x - ax - t * vx, z - az - t * vz) - w / 2).min())
    rents = []
    for rid, name, tx, tz, *fix in RENTS:
        ta, tb = cell(tx, tz); best = None; R = int(40 / st)
        if fix:                                          # chỗ đặt tay: chỉ kiểm tra
            ang = math.radians(fix[0]); c, s = math.cos(ang), math.sin(ang); cs = [cell(tx + c * u + s * v, tz - s * u + c * v) for u in U for v in V]
            bad = [m for m, t in (('có ô không đi tới được', any(not reach[p, q] for p, q in cs)), ('nền chênh quá 30 cm', np.ptp([h[p, q] for p, q in cs]) > 30), ('nằm trong làn xe chạy', droute(tx, tz) < 2.5),
                                  ('sát quầy, gian hàng hoặc điểm xuất hiện', np.hypot(keep[:, 0] - tx, keep[:, 1] - tz).min() < 6.0), ('vướng cây, chậu, cờ', bool(((np.abs((objs[:, 0] - tx) * c - (objs[:, 1] - tz) * s) < 4.0) & (np.abs((objs[:, 0] - tx) * s + (objs[:, 1] - tz) * c + 0.25) < 2.25)).any()))) if t]
            if bad: print('!! chỗ đặt tay của', name, 'không đạt:', ', '.join(bad)); continue
            rents.append({'id': rid, 'name': name, 'x': round(float(tx), 1), 'z': round(float(tz), 1), 'y': round(float(h[ta, tb] / 100), 2), 'a': round(ang, 3)})
            print('thuê xe %-22s (%.1f, %.1f) cao %.2f, đặt tay, quay %.0f°, chênh nền %d cm, cách làn xe %.1f m' % (name, tx, tz, h[ta, tb] / 100, fix[0], np.ptp([h[p, q] for p, q in cs]), droute(tx, tz))); continue
        for a in range(max(8, ta - R), min(nz - 8, ta + R + 1), 2):
            for b in range(max(8, tb - R), min(nx - 8, tb + R + 1), 2):
                if not reach[a, b] or road[a, b] or not (1.5 <= droad[a, b] <= 14): continue
                x, z = b * st + x0, a * st + z0; sc = math.hypot(x - tx, z - tz) + abs(droad[a, b] - 4.5) * 2
                if best is not None and sc >= best[0]: continue
                ang = math.atan2(jr[a, b] - b, ir[a, b] - a); c, s = math.cos(ang), math.sin(ang); good = True; hs = []
                for u in U:
                    for v in V:
                        p, q = cell(x + c * u + s * v, z - s * u + c * v)
                        if not (0 <= p < nz and 0 <= q < nx) or not reach[p, q] or road[p, q]: good = False; break
                        hs.append(h[p, q])
                    if not good: break
                if not good or max(hs) - min(hs) > 22: continue
                du = (objs[:, 0] - x) * c - (objs[:, 1] - z) * s; dv = (objs[:, 0] - x) * s + (objs[:, 1] - z) * c
                if ((np.abs(du) < 4.0) & (dv > -2.5) & (dv < 2.0)).any(): continue
                if np.hypot(keep[:, 0] - x, keep[:, 1] - z).min() < 8.0 or droute(x, z) < 2.5: continue
                if any(math.hypot(x - r['x'], z - r['z']) < 60 for r in rents): continue
                best = (sc, a, b, ang)
        if best is None: print('!! không tìm được chỗ cho', name); continue
        sc, a, b, ang = best; x, z = b * st + x0, a * st + z0
        rents.append({'id': rid, 'name': name, 'x': round(float(x), 1), 'z': round(float(z), 1), 'y': round(float(h[a, b] / 100), 2), 'a': round(ang, 3)})
        print('thuê xe %-22s (%.1f, %.1f) cao %.2f, cách mép đường %.1f m, quay %.0f°, cách điểm mong muốn %.0f m' % (name, x, z, h[a, b] / 100, droad[a, b], math.degrees(ang), math.hypot(x - tx, z - tz)))
    W['rents'] = rents
    open(wout, 'w', encoding='utf-8').write(pre + json.dumps(W, ensure_ascii=False, separators=(',', ':')) + post)
    print('ghi', wout)


if __name__ == '__main__':
    main(*sys.argv[1:3])
