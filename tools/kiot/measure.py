# measure.py [kiot.glb] — đo các mốc của từng mẫu kiot (đơn vị mét của mẫu, chưa phóng to) để điền bảng KIOT_DEF trong index.html:
# mặt trước thân quầy (chỗ gắn bảng tên), mặt quầy, mép mái đón phía trước. Cách đo: chiếu mẫu lên mặt phẳng nhìn từ phía trước (+Z), lấy điểm gần nhất mỗi ô 2 cm.
import sys, json, struct, numpy as np
p = sys.argv[1] if len(sys.argv) > 1 else '../../kiot.glb'
b = open(p, 'rb').read(); jl = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + jl]); bn = b[20 + jl + 8:]
def acc(i):
    a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; n = {'SCALAR':1, 'VEC3':3, 'VEC4':4}[a['type']]; dt = np.dtype({5122:'<i2', 5120:'i1', 5121:'u1', 5123:'<u2', 5125:'<u4'}[a['componentType']])
    st = bv.get('byteStride') or dt.itemsize * n; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    raw = np.frombuffer(bn, dtype=np.uint8, count=st * a['count'], offset=o) if o + st * a['count'] <= len(bn) else np.frombuffer(bn + b'\0' * st, dtype=np.uint8, count=st * a['count'], offset=o)
    return raw.reshape(a['count'], st)[:, :dt.itemsize * n].copy().view(dt).reshape(a['count'], n)
C = 0.02
for nd in J['nodes']:
    T = np.array(nd['translation']); S = np.array(nd['scale']); tris = []
    for pr in J['meshes'][nd['mesh']]['primitives'][:1]:
        P = acc(pr['attributes']['POSITION']).astype(np.float64) / 32767 * S + T; I = acc(pr['indices']).reshape(-1, 3); tris.append(P[I])
    Tr = np.vstack(tris); x0, x1 = Tr[:, :, 0].min(), Tr[:, :, 0].max(); y1 = Tr[:, :, 1].max()
    nx, ny = int((x1 - x0) / C) + 2, int(y1 / C) + 2; D = np.full((ny, nx), -9.0)
    for t in Tr:
        ax, ay, az = t[0]; bx, by, bz = t[1]; cx, cy, cz = t[2]; den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-10: continue
        i0, i1 = int((min(ax, bx, cx) - x0) / C), int((max(ax, bx, cx) - x0) / C) + 1; j0, j1 = max(0, int(min(ay, by, cy) / C)), int(max(ay, by, cy) / C) + 1
        xs = x0 + (np.arange(i0, i1 + 1) + 0.5) * C; ys = (np.arange(j0, j1 + 1) + 0.5) * C; X, Y = np.meshgrid(xs, ys)
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den; w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6); Z = w0 * az + w1 * bz + w2 * cz
        sub = D[j0:j1 + 1, i0:i1 + 1]; hh, ww = sub.shape; m = m[:hh, :ww]; Z = Z[:hh, :ww]; sub[m] = np.maximum(sub[m], Z[m])
    col = lambda xv: int((xv - x0) / C); row = lambda yv: int(yv / C)
    band = D[row(0.42):row(0.72), col(-0.4):col(0.4)]; zf = float(np.median(band[band > -5]))
    rowz = D[row(0.42):row(0.72), :]; okc = np.where((rowz > zf - 0.12).mean(axis=0) > 0.6)[0]; bx0, bx1 = x0 + okc.min() * C, x0 + (okc.max() + 1) * C
    # mép dưới và mép trên của mảng phẳng phía trước thân quầy (quanh x = 0)
    cz = np.array([np.median(D[j, col(-0.35):col(0.35)]) for j in range(ny)])
    j = row(0.55)
    while j > 0 and abs(cz[j - 1] - zf) < 0.08: j -= 1
    ylo = j * C; j = row(0.55)
    while j < ny - 1 and abs(cz[j + 1] - zf) < 0.08: j += 1
    yhi = (j + 1) * C
    # mặt quầy: từ mép trên thân đi lên tới khi tụt sâu vào trong (thấy khoang trong hoặc vách sau)
    j2 = j + 1
    while j2 < ny - 1 and cz[j2] > zf - 0.2: j2 += 1
    ytop = j2 * C
    zsign = float(D[row(ylo) + 2:row(yhi) - 2, col(bx0 + 0.1):col(bx1 - 0.1)].max())
    up = D[row(1.35):, :]; za = float(up.max()); jj = np.where(up.max(axis=1) > za - 0.06)[0]; ya = 1.35 + jj.min() * C; cols = np.where(up[jj.min():jj.min() + 6].max(axis=0) > za - 0.1)[0]; ax0, ax1 = x0 + cols.min() * C, x0 + (cols.max() + 1) * C
    print('%s  cao %.2f rộng [%.2f, %.2f] sâu [%.2f, %.2f] | thân trước z=%.2f (bảng tên z=%.3f), x [%.2f, %.2f], y [%.2f, %.2f] | mặt quầy y≈%.2f | mép mái trước z=%.2f, y từ %.2f, x [%.2f, %.2f]' % (nd['name'], y1, x0, x1, Tr[:, :, 2].min(), Tr[:, :, 2].max(), zf, zsign + 0.012, bx0, bx1, ylo, yhi, ytop, za, ya, ax0, ax1))
