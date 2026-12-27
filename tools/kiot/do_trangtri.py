# do_trangtri.py [kiot.glb] [các mẫu, vd 1,2,3] [trần đo, mặc định 1.5] — đo chỗ đặt đồ trang trí trên từng mẫu quầy (đơn vị mét của mẫu, chưa phóng to),
# để điền bảng DC_K trong index.html: pl = bệ dưới chân [nửa rộng, mép trước z, cao]; ct = năm chỗ trống trên mặt quầy.
# In ra: khung bao của bệ (phần thấp dưới 0,2 m, kể cả chậu hoa có sẵn ở hai góc trước), rồi bản đồ độ cao nhìn từ trên xuống của phần dưới trần đo
# (mỗi ô 5 cm; số = độ cao tính bằng cm chia 2, ví dụ 47 = 94 cm; hàng trên là phía sau, hàng dưới là mặt tiền). Mặt quầy là vùng số bằng nhau rộng nhất;
# ô cao hơn là hàng hoá, tủ kính, cột. Chỗ trống để đặt đồ là dải ô bằng độ cao mặt quầy ở sát mép trước.
import sys, json, struct, numpy as np
p = sys.argv[1] if len(sys.argv) > 1 else '../../kiot.glb'
only = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [1, 2, 3, 4, 5, 6, 7]; ymax = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
b = open(p, 'rb').read(); jl = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + jl]); bn = b[20 + jl + 8:]
def acc(i):
    a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; n = {'SCALAR':1, 'VEC3':3, 'VEC4':4}[a['type']]; dt = np.dtype({5122:'<i2', 5120:'i1', 5121:'u1', 5123:'<u2', 5125:'<u4'}[a['componentType']])
    st = bv.get('byteStride') or dt.itemsize * n; o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    raw = np.frombuffer(bn + b'\0' * 64, dtype=np.uint8, count=st * a['count'], offset=o)
    return raw.reshape(a['count'], st)[:, :dt.itemsize * n].copy().view(dt).reshape(a['count'], n)
C = 0.05; np.random.seed(1)
for nd in J['nodes']:
    no = int(nd['name'][1:3])
    if no not in only: continue
    T = np.array(nd['translation']); S = np.array(nd['scale']); tris = []
    for pr in J['meshes'][nd['mesh']]['primitives']:
        P = acc(pr['attributes']['POSITION']).astype(np.float64) / 32767 * S + T; I = acc(pr['indices']).reshape(-1, 3); tris.append(P[I])
    Tr = np.vstack(tris); x0, x1, z0, z1 = Tr[:, :, 0].min(), Tr[:, :, 0].max(), Tr[:, :, 2].min(), Tr[:, :, 2].max()
    nx, nz = int((x1 - x0) / C) + 1, int((z1 - z0) / C) + 1; H = np.zeros((nz, nx)); L = np.zeros((nz, nx))
    for t in Tr:      # rải điểm trên từng tam giác, giữ điểm cao nhất mỗi ô
        e1, e2 = t[1] - t[0], t[2] - t[0]; area = np.linalg.norm(np.cross(e1, e2)) / 2; n = max(4, int(area / (C * C * 0.1)))
        u = np.random.rand(n, 2); m = u.sum(1) > 1; u[m] = 1 - u[m]; pts = t[0] + u[:, :1] * e1 + u[:, 1:] * e2
        ix = np.clip(((pts[:, 0] - x0) / C).astype(int), 0, nx - 1); iz = np.clip(((pts[:, 2] - z0) / C).astype(int), 0, nz - 1)
        lo = pts[:, 1] < 0.2; np.maximum.at(L, (iz[lo], ix[lo]), pts[lo, 1]); hi = pts[:, 1] < ymax; np.maximum.at(H, (iz[hi], ix[hi]), pts[hi, 1])
    m = L > 0.02; zs, xs = np.where(m)
    print('k%02d  khung cả mẫu x[%.2f %.2f] z[%.2f %.2f]' % (no, x0, x1, z0, z1))
    if len(zs): print('     bệ và vật thấp dưới chân: x[%.2f %.2f] z[%.2f %.2f], cao phổ biến %.2f' % (x0 + xs.min() * C, x0 + (xs.max() + 1) * C, z0 + zs.min() * C, z0 + (zs.max() + 1) * C, float(np.median(L[m]))))
    print('     x (dm): ' + ' '.join('%+3.0f' % ((x0 + (i + 0.5) * C) * 10) for i in range(nx)))
    for iz in range(nz):
        zc = z0 + (iz + 0.5) * C
        if zc < -0.45: continue
        print('   z=%5.2f | %s' % (zc, ' '.join('%3d' % round(H[iz, ix] * 50) if H[iz, ix] > 0.02 else '  .' for ix in range(nx))))
