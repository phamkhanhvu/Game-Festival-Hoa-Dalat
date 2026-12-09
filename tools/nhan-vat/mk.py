"""Tiện ích dựng lưới cho bộ nhân vật: mỗi phần là dict(pos, nrm, j, w, idx, fs) với fs = ô màu của từng mặt."""
import numpy as np
from src import BI, BONES
SLOTS = ['skin','hair','top','top2','bottom','shoes','detail','eyes','hat','hat2','scarf','scarf2','bag','bag2','trimA','trimB']
SI = {n:i for i, n in enumerate(SLOTS)}

def weld_ids(pos, tol=1e-4):
    key = np.round(pos / tol).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    return inv.reshape(-1)

def face_normals(pos, idx):
    a, b, c = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
    n = np.cross(b - a, c - a); ar = np.linalg.norm(n, axis=1)
    return n / (ar[:, None] + 1e-20), ar / 2

def corner_normals(pos, idx, angle=40):
    """Pháp tuyến theo góc: mặt kề lệch dưới `angle` độ thì làm mượt, trên thì để cạnh sắc. Trả về (pos2, nrm2, idx2, map đỉnh cũ)."""
    wid = weld_ids(pos); fn, ar = face_normals(pos, idx); cosA = np.cos(np.radians(angle))
    m = len(idx); corner_w = wid[idx]                       # (m,3)
    order = np.argsort(corner_w.reshape(-1), kind='stable'); flat = corner_w.reshape(-1)[order]
    starts = np.r_[0, np.nonzero(np.diff(flat))[0] + 1, len(flat)]
    cn = np.zeros((m, 3, 3))
    for s, e in zip(starts[:-1], starts[1:]):
        cs = order[s:e]; fs = cs // 3; N = fn[fs]; W = ar[fs]
        dots = N @ N.T
        for a, c in enumerate(cs):
            sel = dots[a] >= cosA; v = (N[sel] * W[sel][:, None]).sum(0); l = np.linalg.norm(v)
            cn[c // 3, c % 3] = v / l if l > 1e-12 else N[a]
    # gộp các góc trùng (đỉnh hàn, pháp tuyến gần bằng nhau)
    key = np.concatenate([corner_w.reshape(-1, 1), np.round(cn.reshape(-1, 3) * 50).astype(np.int64)], axis=1)
    uq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    src_v = idx.reshape(-1)[first]
    return pos[src_v], cn.reshape(-1, 3)[first], inv.reshape(-1, 3), src_v

def pack_w(n, spec):
    """spec: {tên xương: trọng số (số hoặc mảng n)} -> (j (n,4), w (n,4))."""
    names = list(spec); W = np.stack([np.broadcast_to(np.asarray(spec[k], float), (n,)) for k in names], 1)
    W = np.clip(W, 0, None); W /= W.sum(1)[:, None]
    J = np.array([BI[k] for k in names])
    order = np.argsort(-W, axis=1)[:, :4]
    w = np.take_along_axis(W, order, 1); j = J[order]
    if w.shape[1] < 4: w = np.pad(w, ((0, 0), (0, 4 - w.shape[1]))); j = np.pad(j, ((0, 0), (0, 4 - j.shape[1])))
    w /= w.sum(1)[:, None]; j[w <= 0] = 0
    return j, w

def gen(tris, slot, wspec, angle=35):
    """tris: (m,3,3) toạ độ; slot: tên ô màu hoặc mảng tên theo mặt; wspec: dict hoặc hàm(pos)->dict."""
    tris = np.asarray(tris, float); m = len(tris)
    pos = tris.reshape(-1, 3); idx = np.arange(m * 3).reshape(m, 3)
    pos2, nrm2, idx2, _ = corner_normals(pos, idx, angle)
    spec = wspec(pos2) if callable(wspec) else wspec
    j, w = pack_w(len(pos2), spec)
    fs = np.full(m, SI[slot]) if isinstance(slot, str) else np.array([SI[s] for s in slot])
    return dict(pos=pos2, nrm=nrm2, j=j, w=w, idx=idx2, fs=fs)

def concat(parts):
    parts = [p for p in parts if p is not None and len(p['idx'])]
    off = np.cumsum([0] + [len(p['pos']) for p in parts])
    return dict(pos=np.concatenate([p['pos'] for p in parts]), nrm=np.concatenate([p['nrm'] for p in parts]),
                j=np.concatenate([p['j'] for p in parts]), w=np.concatenate([p['w'] for p in parts]),
                idx=np.concatenate([p['idx'] + o for p, o in zip(parts, off)]), fs=np.concatenate([p['fs'] for p in parts]))

def finalize(part):
    """Tách đỉnh theo ô màu của mặt, bỏ đỉnh thừa: trả về dict(pos, nrm, j, w, slot (theo đỉnh), idx)."""
    idx, fs = part['idx'], part['fs']
    key = idx.astype(np.int64) * 64 + fs[:, None]
    uq, inv = np.unique(key.reshape(-1), return_inverse=True)
    v = uq // 64; s = uq % 64
    return dict(pos=part['pos'][v], nrm=part['nrm'][v], j=part['j'][v], w=part['w'][v], slot=s.astype(np.uint8), idx=inv.reshape(-1, 3))

def dom_bone(part):
    return part['j'][np.arange(len(part['j'])), part['w'].argmax(1)]

def quads(Q, flip=False):
    """Q: (k,4,3) bốn góc theo vòng -> tam giác."""
    Q = np.asarray(Q, float); t = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    return t[:, ::-1] if flip else t

def loft(rings, close=True, flip=False):
    """Nối các vòng điểm (r,k,3) liên tiếp thành dải tứ giác."""
    rings = np.asarray(rings, float); out = []
    for a, b in zip(rings[:-1], rings[1:]):
        k = len(a); rng = range(k) if close else range(k - 1)
        for i in rng:
            i2 = (i + 1) % k; out.append([a[i], a[i2], b[i2], b[i]])
    return quads(out, flip)

def fan(center, ring, flip=False):
    ring = np.asarray(ring, float); k = len(ring)
    t = np.array([[center, ring[i], ring[(i + 1) % k]] for i in range(k)], float)
    return t[:, ::-1] if flip else t

def box(c, h, rot=None):
    """Hộp tâm c, nửa kích thước h; rot: ma trận 3x3."""
    c = np.asarray(c, float); h = np.asarray(h, float)
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h
    if rot is not None: v = v @ np.asarray(rot).T
    v += c
    f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return quads([[v[i] for i in q] for q in f])

def ico(c, r, sub=0, sq=(1, 1, 1)):
    t = (1 + 5 ** 0.5) / 2
    v = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float)
    f = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    tr = v[f]
    for _ in range(sub):
        a, b, c2 = tr[:, 0], tr[:, 1], tr[:, 2]; ab, bc, ca = (a + b) / 2, (b + c2) / 2, (c2 + a) / 2
        tr = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1), np.stack([ca, bc, c2], 1), np.stack([ab, bc, ca], 1)])
    tr = tr / np.linalg.norm(tr, axis=2)[:, :, None]
    return tr * r * np.asarray(sq, float) + np.asarray(c, float)

def rotx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def roty(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rotz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def orient(tris, axis):
    """Lật các tam giác có pháp tuyến hướng vào trục. axis: 'y' (trục đứng qua x=0, z=z0) hoặc hàm(tâm mặt)->điểm trên trục."""
    tris = np.asarray(tris, float).copy(); c = tris.mean(1); n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    a = axis(c); bad = ((c - a) * n).sum(1) < 0; tris[bad] = tris[bad][:, ::-1]; return tris

def clip(tris, f):
    """Cắt tam giác theo mặt f(p) >= 0 (giữ phần dương)."""
    out = []
    for t in np.asarray(tris, float):
        d = f(t); keep = d >= 0
        if keep.all(): out.append(t); continue
        if not keep.any(): continue
        poly = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]; da, db = d[i], d[(i + 1) % 3]
            if da >= 0: poly.append(a)
            if (da >= 0) != (db >= 0): poly.append(a + (b - a) * (da / (da - db)))
        for i in range(1, len(poly) - 1): out.append([poly[0], poly[i], poly[i + 1]])
    return np.array(out)
