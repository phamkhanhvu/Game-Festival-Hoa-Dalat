# Bộ dựng lưới cho map Nông trại: gom tam giác theo ô atlas, ghi GLB (bản rút gọn từ tools/map-ho/ho_mesh.py, không phụ thuộc dữ liệu OSM)
import json, struct, math, numpy as np

def lin(h, k=1.0):
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0
    return np.clip(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * k, 0, 1)

COLS = 4; ROWS = 4; INS = 3.0 / 256
def tile_uv(tile, s, t, sub=None):
    c, r = tile
    if sub is not None: s = sub[0] + (sub[2] - sub[0]) * s; t = sub[1] + (sub[3] - sub[1]) * t
    s = INS + (1 - 2 * INS) * s; t = INS + (1 - 2 * INS) * t
    return (c + s) / COLS, (r + t) / ROWS
PLAIN = (0, 0)

class Buf:
    """gom tam giác phẳng có ô atlas"""
    def __init__(s): s.P = []; s.N = []; s.UV = []; s.C = []
    def tri(s, p, uv, col, nh=None):
        p = np.asarray(p, float); n = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(n)
        if L < 1e-10: return
        n /= L; uv = list(uv); col = np.asarray(col, float)
        if nh is not None and np.dot(n, nh) < 0:
            p = p[[0, 2, 1]]; uv = [uv[0], uv[2], uv[1]]; n = -n
            if col.ndim == 2: col = col[[0, 2, 1]]
        for k in range(3): s.P.append(p[k]); s.N.append(n); s.UV.append(uv[k]); s.C.append(col if col.ndim == 1 else col[k])
    def quad(s, p, tile=PLAIN, col=(1, 1, 1), nh=None, sub=None, st=None):
        st = st or [(0, 1), (1, 1), (1, 0), (0, 0)]; uv = [tile_uv(tile, a, b, sub) for a, b in st]; p = np.asarray(p, float)
        if nh is None: nh = np.cross(p[1] - p[0], p[2] - p[0])
        s.tri(p[[0, 1, 2]], [uv[0], uv[1], uv[2]], col, nh); s.tri(p[[0, 2, 3]], [uv[0], uv[2], uv[3]], col, nh)
    def box(s, c, ax, hx, hz, y0, y1, col=(1, 1, 1), tile=PLAIN, top=True, topcol=None, toptile=None, bottom=False, rep=None):
        """hộp xoay: tâm c=(x,z), trục ax (đơn vị, trên mặt bằng), nửa kích thước hx (dọc ax), hz (vuông góc). rep=(u,v): số lần lặp vân trên mỗi mặt bên"""
        c = np.asarray(c, float); ax = np.asarray(ax, float); az = np.array([-ax[1], ax[0]])
        def Pt(sx, sz, y): q = c + ax * hx * sx + az * hz * sz; return (q[0], y, q[1])
        for a, b_, nd in (((-1, -1), (1, -1), -az), ((1, -1), (1, 1), ax), ((1, 1), (-1, 1), az), ((-1, 1), (-1, -1), -ax)):
            s.quad([Pt(*a, y0), Pt(*b_, y0), Pt(*b_, y1), Pt(*a, y1)], tile, col, np.array([nd[0], 0, nd[1]]))
        if top: s.quad([Pt(-1, 1, y1), Pt(1, 1, y1), Pt(1, -1, y1), Pt(-1, -1, y1)], toptile or tile, topcol if topcol is not None else col, np.array([0, 1.0, 0]))
        if bottom: s.quad([Pt(-1, 1, y0), Pt(1, 1, y0), Pt(1, -1, y0), Pt(-1, -1, y0)], tile, col, np.array([0, -1.0, 0]))
    def prism(s, c, r0, r1, y0, y1, n=6, col=(1, 1, 1), tile=PLAIN, cap=True, rot=0.0, capcol=None):
        a = rot + np.arange(n + 1) * 2 * np.pi / n; cs = np.cos(a); sn = np.sin(a)
        for k in range(n):
            p0 = (c[0] + r0 * cs[k], y0, c[1] + r0 * sn[k]); p1 = (c[0] + r0 * cs[k + 1], y0, c[1] + r0 * sn[k + 1]); p2 = (c[0] + r1 * cs[k + 1], y1, c[1] + r1 * sn[k + 1]); p3 = (c[0] + r1 * cs[k], y1, c[1] + r1 * sn[k])
            am = (a[k] + a[k + 1]) / 2; nh = np.array([np.cos(am), 0.3 * np.sign(r0 - r1), np.sin(am)])
            if r1 < 1e-6: s.tri([p0, p1, p2], [tile_uv(tile, 0, 1), tile_uv(tile, 1, 1), tile_uv(tile, .5, 0)], col, nh)
            elif r0 < 1e-6: s.tri([p0, p2, p3], [tile_uv(tile, .5, 1), tile_uv(tile, 1, 0), tile_uv(tile, 0, 0)], col, nh)
            else: s.quad([p0, p1, p2, p3], tile, col, nh)
        if cap and r1 > 1e-6:
            pts = [(c[0] + r1 * cs[k], y1, c[1] + r1 * sn[k]) for k in range(n)]
            for k in range(1, n - 1): s.tri([pts[0], pts[k], pts[k + 1]], [tile_uv(tile, .5, .5)] * 3, capcol if capcol is not None else col, np.array([0, 1.0, 0]))
    def beam(s, p0, p1, w, col, tile=PLAIN, h=None, caps=True):
        """thanh hộp nối hai điểm 3D: rộng w (ngang), cao h (mặc định bằng w)"""
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; L = np.linalg.norm(d)
        if L < 1e-6: return
        d /= L; up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.95 else np.array([1.0, 0, 0]); sd = np.cross(d, up); sd /= np.linalg.norm(sd); u2 = np.cross(sd, d)
        h = w if h is None else h; a = sd * w / 2; b_ = u2 * h / 2
        c0 = [p0 - a - b_, p0 + a - b_, p0 + a + b_, p0 - a + b_]; c1 = [q + d * L for q in c0]
        for i, nd in zip(range(4), (-b_, a, b_, -a)): j = (i + 1) % 4; s.quad([c0[i], c0[j], c1[j], c1[i]], tile, col, nd)
        if caps: s.quad(c0, tile, col, -d); s.quad(c1, tile, col, d)
    def poly(s, pts3, col, tile=PLAIN, nh=(0, 1.0, 0)):
        """đa giác lồi phẳng (quạt tam giác)"""
        for k in range(1, len(pts3) - 1): s.tri([pts3[0], pts3[k], pts3[k + 1]], [tile_uv(tile, .5, .5)] * 3, col, np.asarray(nh, float))
    def arrays(s): return np.array(s.P).reshape(-1, 3), np.array(s.N).reshape(-1, 3), np.array(s.UV).reshape(-1, 2), np.array(s.C).reshape(-1, 3)
    def mesh(s, name, mat=0):
        P, N, UV, C = s.arrays(); return dict(name=name, mat=mat, P=P, N=N, UV=UV, C=C, I=np.arange(len(P)).reshape(-1, 3))

def write_glb(path, meshes, jpeg):
    """meshes: [dict(name, mat, P, N, UV, C(n×3 tuyến tính), I)]; vật liệu: 0 atlas, 1 BASE_ground (màu đỉnh), 2 Water, 3 atlas_lit, 4 Glass, 5 WinGlow (ô kính sáng đèn)"""
    def pad4(b, c=b'\0'): return b + c * ((4 - len(b) % 4) % 4)
    bin_ = b''; acc = []; bvs = []; ms = []; nodes = []
    for m in meshes:
        P = np.asarray(m['P'], float); mn = P.min(0); mx = P.max(0); ctr = m.get('ctr', (mn + mx) / 2); ctr = np.asarray(ctr, float); sc = float(max(np.abs(P - ctr).max(), 1e-6))
        V = np.zeros(len(P), dtype=[('p', '<i2', 3), ('pad', '<i2'), ('n', 'i1', 3), ('pad2', 'i1'), ('uv', '<u2', 2), ('c', 'u1', 4)])
        V['p'] = np.round((P - ctr) / sc * 32767).astype(np.int16); V['n'] = np.round(np.clip(m['N'], -1, 1) * 127).astype(np.int8); V['uv'] = np.round(np.clip(m['UV'], 0, 1) * 65535).astype(np.uint16)
        V['c'] = np.concatenate([np.round(np.clip(m['C'], 0, 1) * 255).astype(np.uint8), np.full((len(P), 1), 255, np.uint8)], 1)
        raw = np.frombuffer(V.tobytes(), dtype=np.dtype((np.void, 20))); uniq, inv = np.unique(raw, return_inverse=True)
        I2 = inv.ravel()[np.asarray(m['I']).ravel()].astype('<u4'); Vq = np.frombuffer(uniq.tobytes(), dtype=V.dtype); nv = len(uniq)
        ib = I2.tobytes(); vb = uniq.tobytes(); o0 = len(bin_); bin_ += pad4(ib); o1 = len(bin_); bin_ += pad4(vb)
        b0 = len(bvs); bvs += [dict(buffer=0, byteOffset=o0, byteLength=len(ib), target=34963), dict(buffer=0, byteOffset=o1, byteLength=len(vb), byteStride=20, target=34962)]
        a0 = len(acc)
        acc += [dict(type='SCALAR', componentType=5125, count=int(len(I2)), bufferView=b0, byteOffset=0),
                dict(type='VEC3', componentType=5122, count=nv, max=[int(v) for v in Vq['p'].max(0)], min=[int(v) for v in Vq['p'].min(0)], normalized=True, bufferView=b0 + 1, byteOffset=0),
                dict(type='VEC3', componentType=5120, count=nv, normalized=True, bufferView=b0 + 1, byteOffset=8),
                dict(type='VEC2', componentType=5123, count=nv, normalized=True, bufferView=b0 + 1, byteOffset=12),
                dict(type='VEC4', componentType=5121, count=nv, normalized=True, bufferView=b0 + 1, byteOffset=16)]
        at = dict(POSITION=a0 + 1, NORMAL=a0 + 2, COLOR_0=a0 + 4)
        if m['mat'] in (0, 3): at['TEXCOORD_0'] = a0 + 3
        ms.append(dict(name=m['name'], primitives=[dict(attributes=at, mode=4, material=m['mat'], indices=a0)]))
        nodes.append(dict(name=m['name'], translation=[float(v) for v in ctr], scale=[sc, sc, sc], mesh=len(ms) - 1))
    oi = len(bin_); bin_ += pad4(jpeg); bvs.append(dict(buffer=0, byteOffset=oi, byteLength=len(jpeg)))
    j = dict(asset=dict(generator='dalatevent-map-farm', version='2.0'), accessors=acc, bufferViews=bvs,
             samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], textures=[dict(source=0, sampler=0)], images=[dict(name='atlas', mimeType='image/jpeg', bufferView=len(bvs) - 1)],
             buffers=[dict(byteLength=len(bin_))],
             materials=[dict(name='atlas', doubleSided=True, pbrMetallicRoughness=dict(roughnessFactor=0.9, metallicFactor=0, baseColorTexture=dict(index=0))),
                        dict(name='BASE_ground', doubleSided=False, pbrMetallicRoughness=dict(roughnessFactor=0.95, metallicFactor=0)),
                        dict(name='Water', doubleSided=False, alphaMode='BLEND', pbrMetallicRoughness=dict(baseColorFactor=[0.10, 0.30, 0.36, 0.86], roughnessFactor=0.12, metallicFactor=0)),
                        dict(name='atlas_lit', doubleSided=True, emissiveFactor=[0.3, 0.3, 0.3], emissiveTexture=dict(index=0), pbrMetallicRoughness=dict(roughnessFactor=0.9, metallicFactor=0, baseColorTexture=dict(index=0))),
                        dict(name='Glass', doubleSided=True, alphaMode='BLEND', pbrMetallicRoughness=dict(baseColorFactor=[0.78, 0.90, 0.95, 0.30], roughnessFactor=0.15, metallicFactor=0)),
                        dict(name='WinGlow', doubleSided=True, emissiveFactor=[1.0, 0.56, 0.17], pbrMetallicRoughness=dict(baseColorFactor=[0.22, 0.13, 0.05, 1.0], roughnessFactor=0.6, metallicFactor=0))],
             meshes=ms, nodes=nodes, scenes=[dict(name='Scene', nodes=list(range(len(nodes))))], scene=0, extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'])
    js = pad4(json.dumps(j, separators=(',', ':')).encode(), b' '); total = 12 + 8 + len(js) + 8 + len(bin_)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total)); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack('<II', len(bin_), 0x004E4942)); f.write(bin_)
    return total
