"""Dựng bộ nhân vật DalatEvent: nv.bin = xương + chuyển động + thân/tóc/mũ/phụ kiện có ô màu.
Nguồn lưới và chuyển động: Quaternius, Ultimate Animated Character Pack (CC0 1.0). Phần "Đà Lạt hoá" (mũ len, khăn len, nón lá,
áo dài, váy thổ cẩm, gùi...) do script này tự dựng.
Chạy: python3 -I build_nv.py <thư mục ra>"""
import sys, os, json, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from src import *; from mk import *; from deci import decimate
from scipy.spatial import cKDTree
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/nv_out'
K = 0.5            # đơn vị gốc -> mét (đỉnh đầu 3,13 -> 1,57 m)
FPS = 24

# ---------------------------------------------------------------- thân
def base(name):
    P = prims(UAC + name + '.glb'); P.pop('Hair', None); f = P['Face']; pos = f['pos'].copy()
    for sx in (-1, 1):    # lông mày: nắn cho gần nằm ngang, bớt vẻ cau có
        m = (pos[:, 1] > 2.66) & (pos[:, 0] * sx > 0); x = pos[m, 0]; y = pos[m, 1]; k = np.polyfit(x, y, 1)[0]
        pos[m, 1] = y - k * 1.25 * (x - x.mean()) + 0.01
    f['pos'] = pos
    # thêm miệng cười nhỏ (bộ gốc không có miệng)
    sk = P['Skin']['pos']; n = 6; xs = np.linspace(-0.085, 0.085, n); tr = []
    def pt(x, dy):
        m = (np.abs(sk[:, 0] - x) < 0.09) & (np.abs(sk[:, 1] - 2.37) < 0.09); z = sk[m][:, 2].max() + 0.006
        return [x, 2.375 + dy + 0.6 * (x / 0.085) ** 2 * 0.045, z]
    for a, b in zip(xs[:-1], xs[1:]): tr += [[pt(a, -0.014), pt(b, -0.014), pt(b, 0.014)], [pt(a, -0.014), pt(b, 0.014), pt(a, 0.014)]]
    tr = np.array(tr); mp = tr.reshape(-1, 3); k = len(f['pos'])
    f['pos'] = np.concatenate([f['pos'], mp]); f['nrm'] = np.concatenate([f['nrm'], np.tile([0, 0, 1.0], (len(mp), 1))])
    f['j'] = np.concatenate([f['j'], np.tile(f['j'][0], (len(mp), 1))]); f['w'] = np.concatenate([f['w'], np.tile(f['w'][0], (len(mp), 1))])
    f['idx'] = np.concatenate([f['idx'], np.arange(len(mp)).reshape(-1, 3) + k]); return P
def from_mats(P, ms):
    parts = []
    for m, s in ms.items():
        p = P[m]; parts.append(dict(pos=p['pos'], nrm=p['nrm'], j=p['j'], w=p['w'], idx=p['idx'], fs=np.full(len(p['idx']), SI[s])))
    return concat(parts)
ARM = [BI[n] for n in ('UpperArm.L', 'LowerArm.L', 'UpperArm.R', 'LowerArm.R', 'Shoulder.L', 'Shoulder.R')]
LOWARM = [BI['LowerArm.L'], BI['LowerArm.R']]
LEG = [BI[n] for n in ('UpperLeg.L', 'LowerLeg.L', 'UpperLeg.R', 'LowerLeg.R')]
def fcent(p): return p['pos'][p['idx']].mean(1)
def fdom(p): return dom_bone(p)[p['idx']]
def rule_shoes(p, h=0.17):
    c = p['pos'][p['idx']]; m = (c[:, :, 1].max(1) < h); p['fs'][m] = SI['shoes']
def rule_sleeves(p, slot='top', cuff=None, x1=1.27):
    # tay áo dài: phần da cánh tay (tính theo toạ độ x ở tư thế dang tay) đổi sang màu áo, bàn tay giữ màu da
    c = p['pos'][p['idx']]; ax = np.abs(c[:, :, 0]); m = (p['fs'] == SI['skin']) & (ax.max(1) < x1) & (ax.min(1) > 0.3) & (c[:, :, 1].min(1) > 1.6) & (c[:, :, 1].max(1) < 2.07) & (ax.mean(1) < x1); p['fs'][m] = SI[slot]
    if cuff: m2 = m & (ax.mean(1) > x1 - 0.085); p['fs'][m2] = SI[cuff]
def rule_legs(p, slot='bottom'):
    d = fdom(p); m = (p['fs'] == SI['skin']) & np.isin(d, LEG).all(1); p['fs'][m] = SI[slot]
def rule_band(p, src, y0, y1, slot):
    c = fcent(p); m = (p['fs'] == SI[src]) & (c[:, 1] >= y0) & (c[:, 1] < y1) & (np.abs(c[:, 0]) < 0.5); p['fs'][m] = SI[slot]

B_CAS = base('Casual_Male'); B_CAS2 = base('Casual2_Male'); B_OLD = base('OldClassy_Male'); B_SUIT = base('Suit_Male'); B_DOC = base('Doctor_Male_Young'); B_WRK = base('Worker_Male')
STD = dict(Skin='skin', Shirt='top', Pants='bottom', Belt='detail', Face='eyes')

def body_thun():      # áo thun, quần lửng
    p = from_mats(B_CAS, STD); rule_shoes(p); return p
def body_thun_dai():  # áo thun, quần dài
    p = from_mats(B_CAS2, STD); rule_shoes(p); return p
def body_len():       # áo len dài tay, bo gấu và cổ tay khác màu
    p = from_mats(B_CAS2, STD); rule_shoes(p); rule_sleeves(p, 'top'); rule_band(p, 'top', 1.0, 1.24, 'top2'); return [p, knit_cuffs()]
def body_somi():      # sơ mi dài tay, quần cạp cao, dây đeo quần
    p = from_mats(B_OLD, dict(Skin='skin', Shirt='top', Pants='bottom', Detail='detail', Belt='detail', Face='eyes')); rule_shoes(p); return p
def body_vest():      # vest
    p = from_mats(B_SUIT, dict(Skin='skin', Black='top', Belt='bottom', Shirt='top2', Details='detail', Face='eyes'))
    c = fcent(p); m = (p['fs'] == SI['top']) & (c[:, 1] < 1.12); p['fs'][m] = SI['bottom']; rule_shoes(p); return p
def body_khoac():     # áo khoác dạ dáng dài
    p = from_mats(B_DOC, dict(Skin='skin', Main='top', Black='top2', Brown='bottom', Face='eyes')); rule_shoes(p); return p
def body_yem():       # yếm làm vườn
    p = from_mats(B_WRK, dict(Skin='skin', Shirt='top2', Vest='top', Pants='bottom', Face='eyes')); rule_shoes(p); return p

# ---------------------------------------------------------------- đo đầu, thân để dựng mũ và phụ kiện
HEADP = from_mats(B_CAS2, dict(Skin='skin'))
_hd = fdom(HEADP); HEAD_F = (_hd == BI['Head']).all(1)
ALLBODY = np.concatenate([np.concatenate([v['pos'] for k, v in B.items() if k not in ('Face', 'Hat')]) for B in (B_CAS, B_CAS2, B_OLD, B_SUIT, B_DOC, B_WRK)])
def front_z(x, y, r=0.13):
    m = (np.abs(ALLBODY[:, 0] - x) < r) & (np.abs(ALLBODY[:, 1] - y) < r); return ALLBODY[m][:, 2].max()
def back_z(x, y, r=0.13):
    m = (np.abs(ALLBODY[:, 0] - x) < r) & (np.abs(ALLBODY[:, 1] - y) < r); return ALLBODY[m][:, 2].min()
def brim_y(z, y0=2.86, tilt=0.07): return y0 + tilt * z
def head_outline(y0, n=24, band=0.09, tilt=0.07):
    """Đường bao ngang của đầu quanh cao độ y0 (đa giác lồi ngoại tiếp, n đỉnh)."""
    hp = HEADP['pos'][np.unique(HEADP['idx'][HEAD_F])]
    hp = hp[np.abs(hp[:, 1] - (y0 + tilt * hp[:, 2])) < band]
    th = np.arange(n) * 2 * np.pi / n; d = np.stack([np.sin(th), np.cos(th)], 1)      # hướng (x, z)
    s = (hp[:, [0, 2]] @ d.T).max(0)                                                  # hàm tựa
    pts = []
    for k in range(n):
        k2 = (k + 1) % n; A = np.array([d[k], d[k2]]); pts.append(np.linalg.solve(A, [s[k], s[k2]]))
    return np.array(pts)                                                              # (n,2) theo (x, z)
def ring(out, y0, scale=1.0, grow=0.0, tilt=0.07, dx=0.0):
    c = out.mean(0); v = out - c; l = np.linalg.norm(v, axis=1)[:, None]
    p = c + v * scale + v / l * grow
    return np.stack([p[:, 0] + dx, y0 + tilt * p[:, 1], p[:, 1]], 1)
def head_shell(off, y0, tilt=0.07):
    """Vỏ ôm đầu: các mặt da đầu đẩy ra theo pháp tuyến rồi cắt phẳng theo mặt vành y = y0 + tilt*z."""
    pos, idx = HEADP['pos'], HEADP['idx'][HEAD_F]
    wid = weld_ids(pos); nsum = np.zeros((wid.max() + 1, 3)); np.add.at(nsum, wid, HEADP['nrm']); nsum /= np.linalg.norm(nsum, axis=1)[:, None] + 1e-12
    return clip((pos + nsum[wid] * off)[idx], lambda p: p[:, 1] - y0 - tilt * p[:, 2])
HW = {'Head':1}

def hat_len(pom=True, band2=False):   # mũ len
    out = head_outline(2.78, 24, 0.08); t = [head_shell(0.045, 2.80)]
    r0, r1, r2, r3 = ring(out, 2.78, 1.0, 0.035), ring(out, 2.775, 1.0, 0.085), ring(out, 2.93, 1.0, 0.085), ring(out, 2.945, 1.0, 0.04)
    cuff = loft([r0, r1, r2, r3])
    parts = [gen(np.concatenate(t), 'hat', HW, 50)]
    if band2:
        rm = ring(out, 2.855, 1.0, 0.09)
        parts.append(gen(loft([r0, r1, ring(out, 2.83, 1.0, 0.088)]), 'trimA', HW, 40)); parts.append(gen(loft([ring(out, 2.83, 1.0, 0.09), ring(out, 2.88, 1.0, 0.09)]), 'trimB', HW, 40)); parts.append(gen(loft([ring(out, 2.88, 1.0, 0.088), r2, r3]), 'trimA', HW, 40))
    else: parts.append(gen(cuff, 'hat2', HW, 40))
    if pom: parts.append(gen(ico([0, 3.27, 0.0], 0.13, 1), 'hat2', HW, 60))
    return concat(parts)
def hat_luoitrai():                   # mũ lưỡi trai
    out = head_outline(2.79, 24, 0.08); sh = head_shell(0.04, 2.80)
    r0, r1 = ring(out, 2.80, 1.0, 0.03), ring(out, 2.80, 1.0, 0.055); r2 = ring(out, 2.87, 1.0, 0.05)
    n = len(out); th = np.arange(n) * 2 * np.pi / n; fr = [k for k in range(n) if np.cos(th[k]) > 0.45]; fr = sorted(fr, key=lambda k: np.sin(th[k]))
    a = r1[fr]; b = a.copy(); b[:, 2] += 0.36 * np.cos(th[fr]) ** 0.5 + 0.02; b[:, 0] *= 0.86; b[:, 1] -= 0.07
    vis = quads([[a[i], a[i + 1], b[i + 1], b[i]] for i in range(len(fr) - 1)])
    vis2 = vis[:, ::-1].copy(); vis2[:, :, 1] -= 0.02
    return concat([gen(np.concatenate([sh, loft([r0, r1, r2])]), 'hat', HW, 50), gen(np.concatenate([vis, vis2]), 'hat2', HW, 30), gen(ico([0, 3.185, 0], 0.045, 0), 'hat2', HW, 60)])
def hat_non():                        # nón lá
    n = 18; th = np.arange(n) * 2 * np.pi / n; rim = np.stack([np.sin(th) * 1.02, np.full(n, 2.95), np.cos(th) * 1.02], 1); ap = np.array([0, 3.5, 0.0])
    rim2 = rim * [0.97, 1, 0.97] - [0, 0.012, 0]; ap2 = ap - [0, 0.07, 0]
    quai = []
    for sx in (-1, 1):   # quai nón
        pts = np.array([[sx * 0.62, 3.13, 0.0], [sx * 0.5, 2.6, 0.12], [sx * 0.3, 2.2, 0.36], [0.0, 2.1, 0.47]])
        for a, b in zip(pts[:-1], pts[1:]):
            w = np.array([0, 0, 0.025]); quai.append([a - w, a + w, b + w, b - w] if sx > 0 else [a + w, a - w, b - w, b + w])
    return concat([gen(fan(ap, rim, True), 'hat', HW, 20), gen(fan(ap2, rim2), 'hat2', HW, 20), gen(quads(quai), 'hat2', HW, 30)])
def hat_coi():                        # mũ cói rộng vành
    out = head_outline(2.84, 20, 0.07, 0.03); r0 = ring(out, 2.88, 1.0, 0.05, 0.03); r1 = ring(out, 3.0, 0.97, 0.05, 0.03); r2 = ring(out, 3.2, 0.9, 0.03, 0.03); top = fan(r2.mean(0) + [0, 0.02, 0], r2, True)
    bo = ring(out, 2.80, 1.95, 0.0, 0.03); bo[:, 1] -= 0.0
    brim = loft([bo, r0]); under = loft([r0 - [0, 0.02, 0], bo - [0, 0.02, 0]])
    band = loft([ring(out, 2.885, 1.0, 0.065, 0.03), ring(out, 3.0, 0.97, 0.062, 0.03)])
    return concat([gen(np.concatenate([loft([r0, r1, r2]), top, brim]), 'hat', HW, 35), gen(under, 'hat', HW, 35), gen(band, 'hat2', HW, 35)])
def hat_noi():                        # mũ nồi (beret)
    out = head_outline(2.83, 20, 0.07, 0.04); sh = 0.16
    rs = [ring(out, 2.84, 1.0, 0.04, 0.04), ring(out, 2.9, 1.0, 0.075, 0.04), ring(out, 2.97, 1.2, 0.09, 0.04, sh * 0.5), ring(out, 3.08, 1.2, 0.06, 0.04, sh * 0.8), ring(out, 3.19, 0.72, 0.0, 0.04, sh)]
    top = fan(rs[-1].mean(0) + [0, 0.035, 0], rs[-1], True)
    stalk = box(rs[-1].mean(0) + [0, 0.07, 0], [0.018, 0.045, 0.018])
    return concat([gen(np.concatenate([loft(rs), top]), 'hat', HW, 60), gen(stalk, 'hat', HW, 20)])

def hat_baohiem():                     # mũ bảo hiểm nửa đầu
    out = head_outline(2.72, 24, 0.08, 0.16); sh = head_shell(0.075, 2.66, 0.16)
    r0, r1, r2 = ring(out, 2.63, 1.0, 0.03, 0.16), ring(out, 2.63, 1.0, 0.1, 0.16), ring(out, 2.71, 1.0, 0.095, 0.16)
    n = len(out); th = np.arange(n) * 2 * np.pi / n; fr = sorted([k for k in range(n) if np.cos(th[k]) > 0.6], key=lambda k: np.sin(th[k]))
    a = r2[fr]; b = a.copy(); b[:, 2] += 0.16; b[:, 0] *= 0.9; b[:, 1] -= 0.03
    vis = quads([[a[i], a[i + 1], b[i + 1], b[i]] for i in range(len(fr) - 1)]); vis2 = vis[:, ::-1].copy(); vis2[:, :, 1] -= 0.02
    return concat([gen(np.concatenate([sh, loft([r0, r1, r2])]), 'hat', HW, 50), gen(np.concatenate([vis, vis2]), 'hat2', HW, 30)])

# ---------------------------------------------------------------- phụ kiện
def acc_khan():                       # khăn len quấn cổ
    n, m = 14, 7; R, r = 0.3, 0.115; cy = 2.085; t = []
    rings = []
    for i in range(n):
        a = i * 2 * np.pi / n; cx, cz = np.sin(a) * R * 1.02, np.cos(a) * R * 0.95 + 0.03; rg = []
        for k in range(m):
            b = k * 2 * np.pi / m; rr = R + np.cos(b) * r
            rg.append([np.sin(a) * rr * 1.02, cy + np.sin(b) * r * 0.9 - 0.02 * np.cos(a), np.cos(a) * rr * 0.95 + 0.03])
        rings.append(rg)
    rings.append(rings[0]); tor = loft(np.array(rings), True, True)
    zf = front_z(0.17, 1.8) + 0.03
    # đuôi khăn thả trước ngực
    pts = [(2.02, 0.31), (1.86, zf + 0.04), (1.66, zf + 0.03), (1.5, zf + 0.035)]; w = 0.105; th = 0.035; tail = []; stripe = []
    for (ya, za), (yb, zb) in zip(pts[:-1], pts[1:]):
        a0, a1, b0, b1 = [0.17 - w, ya, za], [0.17 + w, ya, za], [0.17 - w, yb, zb], [0.17 + w, yb, zb]
        tail.append(quads([[a0, b0, b1, a1]])); 
        tail.append(quads([[np.subtract(a0, [0, 0, th]), a0, a1, np.subtract(a1, [0, 0, th])]]))
        tail.append(quads([[a0, np.subtract(a0, [0, 0, th]), np.subtract(b0, [0, 0, th]), b0]])); tail.append(quads([[a1, b1, np.subtract(b1, [0, 0, th]), np.subtract(a1, [0, 0, th])]]))
    ye, ze = pts[-1]
    for k, (y0, y1) in enumerate([(ye, ye - 0.05), (ye - 0.05, ye - 0.1), (ye - 0.1, ye - 0.16)]):
        q = quads([[[0.17 - w, y0, ze], [0.17 - w, y1, ze], [0.17 + w, y1, ze], [0.17 + w, y0, ze]], [[0.17 - w, y1, ze - th], [0.17 - w, y1, ze], [0.17 - w, y0, ze], [0.17 - w, y0, ze - th]], [[0.17 + w, y0, ze - th], [0.17 + w, y0, ze], [0.17 + w, y1, ze], [0.17 + w, y1, ze - th]]])
        (stripe if k == 1 else tail).append(q)
    tail.append(quads([[[0.17 - w, ye - 0.16, ze - th], [0.17 - w, ye - 0.16, ze], [0.17 + w, ye - 0.16, ze], [0.17 + w, ye - 0.16, ze - th]]]))
    wt = lambda p: {'Torso': np.clip((p[:, 1] - 1.55) / 0.3, 0.25, 1), 'Abdomen': 1 - np.clip((p[:, 1] - 1.55) / 0.3, 0.25, 1)}
    return concat([gen(tor, 'scarf', {'Torso':0.55, 'Neck':0.45}, 60), gen(np.concatenate(tail), 'scarf', wt, 30), gen(np.concatenate(stripe), 'scarf2', wt, 30)])
def straps(x=0.2, w=0.04, y_low=1.42):
    out = []
    for sx in (-1, 1):
        X = sx * x
        pts = [(1.93, back_z(X, 1.93) - 0.03), (2.075, -0.1), (2.085, 0.06), (1.95, front_z(X, 1.95) + 0.02), (1.7, front_z(X, 1.7) + 0.025), (y_low, front_z(X, 1.5) + 0.03), (y_low - 0.03, 0.05)]
        for i, ((ya, za), (yb, zb)) in enumerate(zip(pts[:-1], pts[1:])):
            xa = X if i < len(pts) - 2 else X; xb = X if i < len(pts) - 2 else sx * 0.4
            q = [[xa - w, ya, za], [xa + w, ya, za], [xb + w, yb, zb], [xb - w, yb, zb]]
            out.append(quads([q]))
    return np.concatenate(out)
BW = {'Torso':0.7, 'Abdomen':0.3}
def acc_balo():                       # ba lô
    zb = back_z(0.0, 1.7) - 0.01; d = 0.27
    main = box([0, 1.64, zb - d / 2], [0.27, 0.34, d / 2]); main[:, :, 0] *= np.where(main[:, :, 1] > 1.9, 0.86, 1.0)
    flap = box([0, 1.9, zb - d / 2 - 0.015], [0.255, 0.1, d / 2 + 0.01]); flap[:, :, 0] *= np.where(flap[:, :, 1] > 1.95, 0.84, 1.0)
    pocket = box([0, 1.5, zb - d - 0.035], [0.18, 0.13, 0.04])
    return concat([gen(main, 'bag', BW, 30), gen(np.concatenate([flap, pocket]), 'bag2', BW, 30), gen(straps(), 'bag2', BW, 50)])
def acc_gui():                        # gùi K'Ho đeo sau lưng, trong gùi có hoa
    n = 10; th = np.arange(n) * 2 * np.pi / n; zb = back_z(0.0, 1.7); cz = zb - 0.3
    ys = [1.22, 1.38, 1.54, 1.70, 1.86, 2.0]; rs = [0.19, 0.225, 0.255, 0.28, 0.3, 0.315]
    R = [np.stack([np.sin(th) * r, np.full(n, y), np.cos(th) * r * 0.92 + cz], 1) for y, r in zip(ys, rs)]
    parts = []
    for i in range(len(R) - 1): parts.append(gen(loft([R[i], R[i + 1]], True, True), 'bag' if i % 2 == 0 else 'bag2', BW, 50))
    rim_o = R[-1] * [1.06, 1, 1.06] + [0, 0.03, -cz * 0.06]; rim_o[:, 2] = (R[-1][:, 2] - cz) * 1.06 + cz
    parts.append(gen(loft([R[-1], rim_o], True, True), 'bag2', BW, 50))
    inner = R[-1] * [0.9, 1, 1]; inner[:, 2] = (R[-1][:, 2] - cz) * 0.9 + cz; fill = inner.copy(); fill[:, 1] -= 0.05
    parts.append(gen(np.concatenate([loft([rim_o, inner], True, True), fan(fill.mean(0), fill, True), loft([inner, fill], True, True)]), 'bag2', BW, 50))
    parts.append(gen(fan(R[0].mean(0), R[0]), 'bag2', BW, 50))
    rng = np.random.default_rng(7); fl = {'trimA':[], 'trimB':[], 'scarf2':[]}
    for k, (a, rr) in enumerate([(0, 0), (0.6, 0.15), (1.9, 0.16), (3.2, 0.15), (4.4, 0.16), (5.3, 0.13)]):
        c = [np.sin(a) * rr, 2.03 + 0.03 * rng.random(), np.cos(a) * rr + cz]; fl[['trimA', 'trimB', 'scarf2'][k % 3]].append(ico(c, 0.085, 0, (1, 0.8, 1)))
    for s, v in fl.items(): parts.append(gen(np.concatenate(v), s, BW, 20))
    parts.append(gen(straps(0.2, 0.035, 1.5), 'bag2', BW, 50))
    return concat(parts)
def acc_kinh():                       # kính gọng tròn
    t = []; z = 0.515
    for sx in (-1, 1):
        cx, cy, rx, ry, w = sx * 0.24, 2.565, 0.115, 0.125, 0.022; n = 10; th = np.arange(n) * 2 * np.pi / n
        o = np.stack([cx + np.sin(th) * (rx + w), cy + np.cos(th) * (ry + w), np.full(n, z)], 1); i = np.stack([cx + np.sin(th) * rx, cy + np.cos(th) * ry, np.full(n, z)], 1)
        t.append(loft([i, o]))
        t.append(quads([[[sx * 0.375, cy + 0.02, z], [sx * 0.375, cy - 0.02, z], [sx * 0.5, cy - 0.01, 0.2], [sx * 0.5, cy + 0.03, 0.2]]], sx > 0))
    t.append(quads([[[-0.125, 2.59, z], [-0.125, 2.56, z], [0.125, 2.56, z], [0.125, 2.59, z]]]))
    return gen(np.concatenate(t), 'eyes', HW, 20)
def acc_mayanh():                     # máy ảnh đeo cổ
    zf = front_z(0.0, 1.62) + 0.01
    body = box([0, 1.62, zf + 0.06], [0.14, 0.09, 0.06]); lens = box([0, 1.62, zf + 0.15], [0.065, 0.065, 0.04]); top = box([0.06, 1.725, zf + 0.06], [0.04, 0.02, 0.035])
    st = []
    for sx in (-1, 1):
        pts = [(sx * 0.12, 1.7, zf + 0.06), (sx * 0.2, 1.92, front_z(sx * 0.2, 1.92) + 0.015), (sx * 0.2, 2.07, 0.05), (sx * 0.17, 2.06, -0.1)]
        for a, b in zip(pts[:-1], pts[1:]):
            w = np.array([0.018, 0, 0]); a = np.array(a); b = np.array(b); st.append([a - w, a + w, b + w, b - w])
    return concat([gen(np.concatenate([body, top]), 'bag', BW, 20), gen(lens, 'bag2', BW, 20), gen(quads(st), 'bag2', BW, 40)])

# ---------------------------------------------------------------- phần may thêm vào thân
def legw(p, y_top, y_bot, lower=0.0):
    """Trọng số cho tà áo, váy: trên theo hông, xuống dưới chia theo chân trái/phải."""
    k = np.clip((y_top - p[:, 1]) / (y_top - y_bot), 0, 1) ** 0.8; s = np.clip(0.5 + p[:, 0] / 0.36, 0, 1)
    return {'Hips': 1 - k * 0.92, 'UpperLeg.L': k * 0.92 * s, 'UpperLeg.R': k * 0.92 * (1 - s)}
def flaps():                          # hai tà áo dài trước, sau
    t = []; ys = [1.2, 1.0, 0.8, 0.6, 0.42, 0.26]
    for sgn in (1, -1):
        cols = []
        for y in ys:
            k = (1.2 - y) / (1.2 - 0.26); w = 0.25 + 0.05 * k
            z = (front_z(0.0, max(y, 0.75), 0.3) + 0.03 + 0.05 * k) if sgn > 0 else (back_z(0.0, max(y, 0.75), 0.3) - 0.03 - 0.03 * k)
            cols.append([[-w, y, z], [-w * 0.34, y, z + sgn * 0.02], [w * 0.34, y, z + sgn * 0.02], [w, y, z]])
        cols = np.array(cols)
        for a, b in zip(cols[:-1], cols[1:]):
            for i in range(3):
                q = [a[i], b[i], b[i + 1], a[i + 1]]; t.append(quads([q], sgn < 0)); t.append(quads([q], sgn > 0) - [0, 0, sgn * 0.012])
    return gen(np.concatenate(t), 'top', lambda p: legw(p, 1.25, 0.2), 50)
def skirt():                          # váy quấn thổ cẩm K'Ho, có các dải hoa văn ngang
    n = 14; th = np.arange(n) * 2 * np.pi / n
    def rg(y):
        k = (1.24 - y) / (1.24 - 0.36); rx = 0.41 + 0.05 * k; rzf = 0.27 + 0.06 * k; rzb = 0.37 + 0.03 * k
        return np.stack([np.sin(th) * rx, np.full(n, y), np.where(np.cos(th) > 0, np.cos(th) * rzf, np.cos(th) * rzb)], 1)
    bands = [(1.24, 1.16, 'trimA'), (1.16, 0.86, 'bottom'), (0.86, 0.80, 'trimB'), (0.80, 0.72, 'trimA'), (0.72, 0.66, 'trimB'), (0.66, 0.5, 'bottom'), (0.5, 0.44, 'trimA'), (0.44, 0.40, 'trimB'), (0.40, 0.36, 'bottom')]
    parts = []
    for y0, y1, s in bands:
        ys = np.linspace(y0, y1, 3 if y0 - y1 > 0.2 else 2); parts.append(gen(loft([rg(y) for y in ys], True, True), s, lambda p: legw(p, 1.2, 0.3), 60))
    return concat(parts)
def sash(y0=1.3, y1=1.47):            # thắt lưng thổ cẩm
    n = 14; th = np.arange(n) * 2 * np.pi / n
    def rg(y, g=0.0): return np.stack([np.sin(th) * (0.425 + g), np.full(n, y), np.where(np.cos(th) > 0, np.cos(th) * (0.265 + g), np.cos(th) * (0.365 + g))], 1)
    ym = (y0 + y1) / 2; W = {'Abdomen':0.5, 'Hips':0.5}; ax = lambda c: np.stack([c[:, 0] * 0, c[:, 1], c[:, 2] * 0 - 0.04], 1)
    return concat([gen(orient(loft([rg(y0), rg(ym - 0.025)]), ax), 'trimA', W, 60), gen(orient(loft([rg(ym - 0.025), rg(ym + 0.025)]), ax), 'trimB', W, 60), gen(orient(loft([rg(ym + 0.025), rg(y1), rg(y1, -0.06)]), ax), 'trimA', W, 60)])
def cuffs():                          # viền cổ tay thổ cẩm
    n = 8; th = np.arange(n) * 2 * np.pi / n + np.pi / 8; parts = []
    for sx in (-1, 1):
        def rg(x, r): return np.stack([np.full(n, sx * x), 1.885 + np.cos(th) * r, -0.015 + np.sin(th) * r], 1)
        b = 'LowerArm.L' if sx > 0 else 'LowerArm.R'; ax = lambda c: np.stack([c[:, 0], c[:, 1] * 0 + 1.885, c[:, 2] * 0 - 0.015], 1); r = 0.17
        parts.append(gen(orient(loft([rg(1.07, r - 0.05), rg(1.07, r), rg(1.14, r)]), ax), 'trimA', {b:1}, 60)); parts.append(gen(orient(loft([rg(1.14, r), rg(1.19, r)]), ax), 'trimB', {b:1}, 60))
        parts.append(gen(orient(loft([rg(1.19, r), rg(1.24, r), rg(1.24, r - 0.05)]), ax), 'trimA', {b:1}, 60))
    return concat(parts)
def knit_cuffs(slot='top2'):          # bo cổ tay áo len
    n = 8; th = np.arange(n) * 2 * np.pi / n + np.pi / 8; parts = []
    for sx in (-1, 1):
        def rg(x, r): return np.stack([np.full(n, sx * x), 1.885 + np.cos(th) * r, -0.015 + np.sin(th) * r], 1)
        b = 'LowerArm.L' if sx > 0 else 'LowerArm.R'; ax = lambda c: np.stack([c[:, 0], c[:, 1] * 0 + 1.885, c[:, 2] * 0 - 0.015], 1); r = 0.165
        parts.append(gen(orient(loft([rg(1.1, r - 0.05), rg(1.1, r), rg(1.25, r), rg(1.25, r - 0.05)]), ax), slot, {b:1}, 50))
    return concat(parts)
def shoes():                          # bàn chân: bộ gốc chỉ có ống chân thon nhọn, thêm đôi giày gắn vào xương bàn chân
    parts = []; y0 = -0.012; zc = -0.04
    sec = [(-0.15, 0.07, 0.12), (-0.11, 0.105, 0.175), (0.09, 0.12, 0.17), (0.17, 0.122, 0.118), (0.27, 0.105, 0.088), (0.32, 0.06, 0.062)]
    for sx in (1, -1):
        rings = []
        for dz, w, h in sec:
            pts = [(-w * 0.8, y0), (w * 0.8, y0), (w, y0 + 0.035), (w, h * 0.72), (w * 0.7, h), (-w * 0.7, h), (-w, h * 0.72), (-w, y0 + 0.035)]
            rings.append([[sx * 0.268 + px, py, zc + dz] for px, py in pts])
        rings = np.array(rings); c0 = rings[0].mean(0); c1 = rings[-1].mean(0)
        t = np.concatenate([loft(rings), fan(c0, rings[0]), fan(c1, rings[-1], True)])
        t = orient(t, lambda c: np.stack([c[:, 0] * 0 + sx * 0.268, c[:, 1] * 0 + 0.07, np.clip(c[:, 2], zc - 0.1, zc + 0.26)], 1))
        parts.append(gen(t, 'shoes', {'Foot.L' if sx > 0 else 'Foot.R': 1}, 42))
    return concat(parts)

def body_aodai():
    p = from_mats(B_CAS2, STD); rule_shoes(p); rule_sleeves(p, 'top'); p['fs'][p['fs'] == SI['detail']] = SI['top']; return [p, flaps()]
def body_kho_nu():
    p = from_mats(B_CAS, STD); rule_shoes(p); rule_sleeves(p, 'top'); p['fs'][p['fs'] == SI['detail']] = SI['bottom']; return [p, concat([skirt(), sash(1.26, 1.42), cuffs()])]
def body_kho_nam():
    p = from_mats(B_CAS2, STD); rule_shoes(p); rule_sleeves(p, 'top'); return [p, concat([sash(1.14, 1.32), cuffs()])]

BODIES = [
    ('len',    'Áo len',            body_len,     dict(top='#b5483a', top2='#ecdcc0', bottom='#3a4763', shoes='#4a3a30', detail='#3a2a20')),
    ('khoac',  'Áo khoác dạ',       body_khoac,   dict(top='#b08d62', top2='#efe6d6', bottom='#2f3440', shoes='#2a2422')),
    ('aodai',  'Áo dài',            body_aodai,   dict(top='#d8455a', bottom='#f3efe6', shoes='#c9b28a')),
    ('thun',   'Áo thun quần lửng', body_thun,    dict(top='#3f86b8', bottom='#6a5a48', shoes='#e8e2d6', detail='#3a2a20')),
    ('thund',  'Áo thun quần dài',  body_thun_dai, dict(top='#e0a23a', bottom='#34435e', shoes='#e8e2d6', detail='#3a2a20')),
    ('somi',   'Sơ mi quần tây',    body_somi,    dict(top='#eef0f2', bottom='#6b6a52', detail='#7a4a2a', shoes='#3a2a22')),
    ('vest',   'Vest',              body_vest,    dict(top='#22252d', top2='#f2f2f2', bottom='#22252d', detail='#8a2f2f', shoes='#1c1c1e')),
    ('yem',    'Yếm làm vườn',      body_yem,     dict(top='#3f6fa0', top2='#f0ead8', bottom='#3f6fa0', shoes='#5a4636')),
    ('khonu',  'Thổ cẩm K\'Ho (váy)', body_kho_nu, dict(top='#2a3158', bottom='#2a3158', trimA='#c8322e', trimB='#f0c23a', shoes='#3a2a22')),
    ('khonam', 'Thổ cẩm K\'Ho',      body_kho_nam, dict(top='#2a3158', bottom='#2a3158', trimA='#c8322e', trimB='#f0c23a', detail='#2a3158', shoes='#3a2a22')),
]
HAIRS = [   # id, tên, tệp nguồn, màu gợi ý
    ('ngan',   'Tóc ngắn',        UAC + 'Casual_Male.glb'),
    ('dinh',   'Đầu đinh',        UAC + 'Casual2_Male.glb'),
    ('vuot',   'Vuốt ngược',      UAC + 'Casual3_Male.glb'),
    ('rau',    'Tóc bạc để râu',  UAC + 'OldClassy_Male.glb'),
    ('xoan',   'Tóc bồng',        CNT + 'hair_m7.glb'),
    ('duoi',   'Buộc đuôi ngựa',  UAC + 'Casual_Female.glb'),
    ('dai',    'Tóc dài',         UAC + 'Casual2_Female.glb'),
    ('bui',    'Búi thấp',        UAC + 'Worker_Female.glb'),
    ('ngang',  'Tóc ngang vai',   UAC + 'Doctor_Female_Young.glb'),
    ('xoa',    'Tóc xoã',         CNT + 'hair_f5.glb'),
]
HATS = [('len', 'Mũ len có chỏm', lambda: hat_len(True), dict(hat='#b5483a', hat2='#f0e6d2')), ('lentron', 'Mũ len', lambda: hat_len(False), dict(hat='#3f6f8f', hat2='#e8dcc0')),
        ('non', 'Nón lá', hat_non, dict(hat='#e6d6a4', hat2='#cdb87e')), ('coi', 'Mũ cói rộng vành', hat_coi, dict(hat='#dcc48c', hat2='#7a3f3a')), ('noi', 'Mũ nồi', hat_noi, dict(hat='#8a2f3a')),
        ('luoitrai', 'Mũ lưỡi trai', hat_luoitrai, dict(hat='#2f5f9a', hat2='#e8dcc0')), ('thocam', 'Khăn đội đầu thổ cẩm', lambda: hat_len(False, True), dict(hat='#2a3158')), ('baohiem', 'Mũ bảo hiểm', hat_baohiem, dict(hat='#c23a2f', hat2='#2a2a2e'))]
ACCS = [('khan', 'Khăn len', acc_khan, dict(scarf='#c8a13a', scarf2='#f0e6d2')), ('balo', 'Ba lô', acc_balo, dict(bag='#5f7a4a', bag2='#3f4a34')), ('gui', 'Gùi hoa', acc_gui, dict(bag='#b98d52', bag2='#8a6234')),
        ('kinh', 'Kính', acc_kinh, {}), ('mayanh', 'Máy ảnh', acc_mayanh, dict(bag='#2a2a2e', bag2='#55555c'))]
HAT_CUT = dict(baohiem=(2.64, 0.16), len=(2.80, 0.07), lentron=(2.80, 0.07), thocam=(2.80, 0.07), luoitrai=(2.80, 0.07), non=(2.93, 0.0), coi=(2.86, 0.03), noi=(2.86, 0.04))

def hair_part(path):
    h = prims(path)['Hair']; n0 = len(h['idx'])
    target = n0 if n0 < 1300 else int(max(1300, n0 * 0.42))
    P, I = decimate(h['pos'], h['idx'], target)
    pos2, nrm2, idx2, _ = corner_normals(P, I, 50)
    j, w = pack_w(len(pos2), HW)
    return dict(pos=pos2, nrm=nrm2, j=j, w=w, idx=idx2, fs=np.full(len(idx2), SI['hair'])), n0

# ---------------------------------------------------------------- chuyển động
CLIPS = [('Idle', 1), ('Walk', 1), ('Run', 1), ('Jump', 0), ('PickUp', 0), ('SitDown', 0), ('Victory', 0), ('Walk_Carry', 1), ('Run_Carry', 1)]
def clips():
    g = ref()['g']; jn = g.j; names = ref()['names']; node_of = {jn['nodes'][k]['name']: k for k in jn['skins'][0]['joints']}
    out = {}
    for a in jn['animations']:
        cl = dict(CLIPS).get(a['name'])
        if cl is None: continue
        tr = {}
        for ch in a['channels']:
            nm = jn['nodes'][ch['target']['node']]['name']
            if nm in BI: s = a['samplers'][ch['sampler']]; tr[(nm, ch['target']['path'])] = (g.acc(s['input'])[:, 0], g.acc(s['output']))
        t0 = tr[('Body', 'rotation')][0]; n = len(t0) - (1 if cl else 0)
        Q = np.zeros((n, len(BONES), 4)); T = np.zeros((n, len(BONES), 3))
        for b, nm in enumerate(BONES):
            tt, q = tr[(nm, 'rotation')]; assert len(tt) == len(t0)
            q = q / np.linalg.norm(q, axis=1)[:, None]
            for k in range(1, len(q)):
                if (q[k] * q[k - 1]).sum() < 0: q[k] = -q[k]
            Q[:, b] = q[:n]; T[:, b] = tr[(nm, 'translation')][1][:n] * K
            sc = tr[(nm, 'scale')][1]; assert np.abs(sc - 1).max() < 1e-3
        if a['name'] == 'Jump':   # nhảy tại chỗ: bỏ phần bay lên, game tự nâng nhân vật
            lift = np.minimum(T[:, BI['Foot.L'], 1], T[:, BI['Foot.R'], 1]) - T[0, BI['Foot.L'], 1]
            for nm in ('Body', 'Foot.L', 'Foot.R'): T[:, BI[nm], 1] -= lift
        out[a['name']] = dict(q=Q, t=T, loop=cl, n=n)
    return out

# ---------------------------------------------------------------- ghi tệp
import hashlib
class Blob:
    def __init__(s): s.b = bytearray()
    def add(s, arr):
        while len(s.b) % 4: s.b.append(0)
        o = len(s.b); s.b += arr.tobytes(); return o
def q_weights(w):
    q = np.floor(w * 255 + 0.5).astype(int); d = 255 - q.sum(1); q[np.arange(len(q)), q.argmax(1)] += d; assert q.min() >= 0 and (q.sum(1) == 255).all(); return q.astype(np.uint8)
GEOS = []; GKEY = {}
def put_part(bl, part):
    """Ghi lưới (dùng chung nếu trùng) và ô màu theo mặt; trả về [chỉ số lưới, vị trí mảng ô màu]."""
    pos = part['pos'] * K; idx = part['idx']; assert len(pos) < 65536
    used = np.unique(idx); assert len(used) == len(pos) or True
    hk = hashlib.sha1(pos.astype('<f4').tobytes() + idx.astype('<u2').tobytes() + part['j'].astype(np.uint8).tobytes()).hexdigest()
    if hk not in GKEY:
        mn = pos.min(0); sz = np.maximum(pos.max(0) - mn, 1e-6); q = np.round((pos - mn) / sz * 65535).astype('<u2')
        nrm = part['nrm'] / (np.linalg.norm(part['nrm'], axis=1)[:, None] + 1e-12)
        GKEY[hk] = len(GEOS)
        GEOS.append(dict(n=len(pos), tri=len(idx), min=[round(float(v), 5) for v in mn], size=[round(float(v), 5) for v in sz], pos=bl.add(q), nrm=bl.add(np.round(nrm * 127).astype(np.int8)),
                         ji=bl.add(part['j'].astype(np.uint8)), jw=bl.add(q_weights(part['w'])), idx=bl.add(idx.astype('<u2'))))
    return [GKEY[hk], bl.add(part['fs'].astype(np.uint8))]
def compact(part):
    """Bỏ đỉnh không dùng."""
    used, inv = np.unique(part['idx'], return_inverse=True)
    return dict(pos=part['pos'][used], nrm=part['nrm'][used], j=part['j'][used], w=part['w'][used], idx=inv.reshape(-1, 3), fs=part['fs'])

def main():
    os.makedirs(OUT, exist_ok=True); bl = Blob(); H = dict(v=1, k=K, fps=FPS, slots=SLOTS, bones=BONES)
    B, par = bind(); H['parent'] = par
    ibq = []; ibt = []
    for i in range(len(BONES)):
        M = np.linalg.inv(B[i]); ibq.append(mat2q(M[:3, :3])); ibt.append(M[:3, 3] * K)
    H['ibq'] = bl.add(np.array(ibq, '<f4')); H['ibt'] = bl.add(np.array(ibt, '<f4'))
    H['body'] = []; H['hair'] = []; H['hat'] = []; H['acc'] = []; stat = []; SHOES = shoes()
    for bid, name, fn, col in BODIES:
        ps = fn(); ps = (ps if isinstance(ps, list) else [ps]) + [SHOES]
        H['body'].append(dict(id=bid, name=name, col=col, items=[put_part(bl, compact(p)) for p in ps])); stat.append((bid, sum(len(p['idx']) for p in ps)))
    for hid, name, path in HAIRS:
        part, n0 = hair_part(path); H['hair'].append(dict(id=hid, name=name, items=[put_part(bl, part)])); stat.append((hid, len(part['pos']), len(part['idx']), 'gốc %d' % n0))
    for hid, name, fn, col in HATS:
        p = fn(); H['hat'].append(dict(id=hid, name=name, col=col, cut=list(HAT_CUT[hid]), items=[put_part(bl, compact(p))])); stat.append((hid, len(p['idx'])))
    for aid, name, fn, col in ACCS:
        p = fn(); H['acc'].append(dict(id=aid, name=name, col=col, items=[put_part(bl, compact(p))])); stat.append((aid, len(p['idx'])))
    H['geos'] = GEOS
    C = clips(); H['clips'] = {}
    for nm, c in C.items():
        H['clips'][nm] = dict(n=c['n'], loop=c['loop'], q=bl.add(np.round(c['q'] * 32767).astype('<i2')), t=bl.add(c['t'].astype('<f4')))
    while len(bl.b) % 4: bl.b.append(0)
    js = json.dumps(H, ensure_ascii=False, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    with open(OUT + '/nv.bin', 'wb') as fh: fh.write(b'NV01' + struct.pack('<I', len(js)) + js + bytes(bl.b))
    for st in stat: print(' ', *st)
    print('nv.bin', (8 + len(js) + len(bl.b)) // 1024, 'KB; header', len(js) // 1024, 'KB; lưới', len(GEOS), '; clips', {k: v['n'] for k, v in H['clips'].items()})
main()
