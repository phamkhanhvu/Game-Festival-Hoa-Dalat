# Khu Hòa Bình (bản đồ Chợ): mặt đường quanh Rạp Hòa Bình.
#
#   python3 hoabinh.py <market.glb vào> <world_cho.js vào> <market.glb ra> <world_cho.js ra>      # khoảng 5 giây
#   python3 ../build_v.py        # chạy từ gốc kho, đổi BUILD_V
#
# Đầu vào là bản TRƯỚC khi chạy tệp này (market.glb, world_cho.js của commit 967f177). Không chạy chồng lên kết quả: mỗi lần chạy lại chia nhỏ thêm tam giác địa hình.
#
# Lỗi anh Vũ báo 26.12.2026 ("Đường trên Khu Hoà Bình lỗi nhiều lắm"), nguyên nhân tìm được:
#   1. Dải mặt đường (các tấm phẳng màu nhựa của mô hình gốc) nằm CAO hơn địa hình 22 cm trên toàn bản đồ. Từ khi curbs.py bỏ dải lề và đổi mặt đất giữa
#      đường và nhà sang màu nhựa, mép dải đường lộ ra thành một tấm nổi trên nền nhựa thấp hơn, đổ bóng thành vệt tối. Nửa nam của khu (sân trước sân khấu)
#      đã có một tấm phủ riêng nên không thấy; nửa bắc (trước ki-ốt 16 đến 30, các ngã rẽ) thì lộ hết.
#   2. Các tấm vá ở góc ngã rẽ của mô hình gốc bị lật mặt (pháp tuyến hướng xuống): bóng đổ tự che lên chính nó thành mảng sọc.
#   3. Ở các ngã rẽ, các dải đường chồng lên nhau, lệch cao độ vài mm tới vài cm: chỗ thì hai mặt gần trùng nhau, chỗ thì mép dải trên nhô thành bậc.
#      Tấm phủ sân phía nam cũng chỉ cao hơn dải đường bên dưới 1 cm.
#   4. Vạch tim đứt nét của từng dải chạy xuyên qua ngã rẽ, cắt ngang dải khác.
#   5. Màu nền trước dãy ki-ốt loang lổ (đỉnh địa hình 2,5 m pha giữa màu nhựa và màu đất).
#
# Cách sửa (F làm trên toàn bản đồ; các bước khác chỉ trong vùng ZONE, mờ dần trong FADE mét trước viền vùng):
#   F. Tấm nhựa lật mặt: lật lại cho hướng lên.
#   C. Gỡ vạch tim nằm trong ngã rẽ (vạch nằm trên một dải khác hướng với nó quá 35 độ).
#   B. Hai mặt chồng nhau lệch dưới ZGAP (mặt nhựa với mặt nhựa, mặt lát lớn nằm ngay trên mặt nhựa): cắt bỏ phần của mặt nằm dưới. Dọc cạnh biên của mặt trên
#      chừa một dải gối mép LAP để không hở khe; dải đó gập xuống DROP ở mép trong cho hai mặt tách hẳn nhau.
#   A. Nâng địa hình lên ôm dải đường. Tam giác địa hình có phần được nâng thì chia bốn (nút cách nhau 1,25 m):
#        - ngoài mép dải, trong FLAT mét: nền cao hơn mặt dải OVER (1 cm); xa hơn thì hạ dần theo dốc SLOPE cho tới khi gặp nền cũ (tới DMAX mét, quá nữa dốc STEEP);
#        - trong lòng dải, dải rộng BAND tính từ mép vào: nền cũng cao hơn mặt dải OVER, tức nền TRÙM lên mép dải. Mép dải không còn lộ ra nên không còn bậc,
#          không còn vệt bóng (để nền nằm dưới mép dải dù chỉ 3 cm vẫn thấy một đường tối mảnh dọc mép); nền và dải cùng màu, cùng pháp tuyến nên chỗ hai mặt
#          giao nhau không thấy gì;
#        - sâu hơn BAND: nền nằm dưới mặt dải UNDER; sâu quá DEEPIN thì để nguyên (bị che);
#        - chỗ một dải nằm đè lên dải khác, mép nhô từ 1,2 cm tới RAMPMAX: nền vuốt dốc KAPPA từ mép dải trên xuống mặt dải dưới, phủ lên dải dưới;
#        - không nâng qua mặt lát, bậc, sàn (luôn thấp hơn CAPGAP, kể cả trong tầm CAPR quanh mép các mặt đó; vạch sơn trên dải nhựa không tính);
#        - ngoài dải nhựa chỉ nâng tới APRON: nền thấp hơn nữa (đất dốc xuống, bờ) thì nâng ít dần rồi thôi;
#        - mặt nền mới là các mặt phẳng nối nút, nên chỗ dải nhựa gãy bậc giữa hai nút nền có thể nhô quá mức định: hạ dần các nút của tam giác đó (tối đa 8 lượt).
#   D. Địa hình trong tầm RECOL mét quanh dải đường và mọi mặt nhựa trong vùng về đúng một màu nhựa; pháp tuyến của chúng thẳng đứng (mặt nhựa đều màu).
#   E. Lưới đi lại h/top và cao độ các vật trong world_cho.js ở những ô nền được nâng đi theo nền mới (chỉ nâng lên, không hạ).
# Ngoài ra: đỉnh mới tình cờ trùng vị trí (sau khi làm tròn 1 cm của tệp) với đỉnh của một mặt khác loại thì hạ một nấc, để các lần xử lý sau không coi hai mặt là liền nhau.
# Đặt biến môi trường HB_DEBUG=<tệp.npz> để ghi các lưới khảo sát (nền cũ, nền mới, mặt dải, độ nâng…) ra xem.
import sys, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import glbio, worldio
from mb import write_glb
from nenduong import split
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

ZONE = (-125.0, -12.0, -150.0, -12.0)      # x0, x1, z0, z1: đỉnh đồi Khu Hòa Bình (vòng đường quanh rạp và đầu các đường nhánh)
FADE = 10.0                                 # mờ dần trong 10 m cuối trước viền vùng
ST = 0.25                                   # ô lưới khảo sát
OVER, BAND, UNDER, DEEPIN = 0.01, 1.4, 0.03, 3.0   # nền trùm lên mép dải nhựa OVER trong dải rộng BAND tính từ mép vào; sâu hơn thì nằm dưới mặt dải UNDER; quá DEEPIN để nguyên
FLAT, SLOPE, DMAX, STEEP = 1.3, 0.025, 12.0, 0.5
KAPPA, RAMPMAX = 0.08, 0.15                 # chỗ một dải nhựa nằm đè lên dải khác, mép nhô tới RAMPMAX: nền vuốt dốc KAPPA từ mép trên xuống mặt dải dưới
GAPMAX, CAPGAP, CAPR = 0.45, 0.04, 0.9
APRON = 0.26                                # ngoài dải nhựa chỉ nâng nền tới mức này; nền thấp hơn nữa (đất dốc xuống, bờ) thì nâng ít dần rồi thôi
ZGAP, LAP, DROP = 0.025, 0.03, 0.04
RECOL = 18.0
ASPH = np.array([0.106, 0.114, 0.125])
DASH = np.array([0.91, 0.91, 0.87])


def rast(ts, x0, z0, nx, nz, out, mode='max', lo=None, hi=None, vals=None, vout=None):
    """Rải tam giác lên lưới ST (tâm ô tại x0 + i·ST). mode 'max': lấy mặt cao nhất; 'minwin': lấy mặt thấp nhất nằm trong khoảng [lo, hi] của từng ô."""
    for q, t in enumerate(ts):
        xs = t[:, 0]; zs = t[:, 2]
        i0 = max(0, int(np.ceil((xs.min() - x0) / ST))); i1 = min(nx - 1, int(np.floor((xs.max() - x0) / ST)))
        j0 = max(0, int(np.ceil((zs.min() - z0) / ST))); j1 = min(nz - 1, int(np.floor((zs.max() - z0) / ST)))
        if i1 < i0 or j1 < j0: continue
        X, Z = np.meshgrid(x0 + np.arange(i0, i1 + 1) * ST, z0 + np.arange(j0, j1 + 1) * ST)
        d = (zs[1] - zs[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (zs[0] - zs[2])
        if abs(d) < 1e-12: continue
        a = ((zs[1] - zs[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Z - zs[2])) / d; b = ((zs[2] - zs[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Z - zs[2])) / d; c = 1 - a - b
        mk = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        if not mk.any(): continue
        y = a * t[0, 1] + b * t[1, 1] + c * t[2, 1]; sub = out[j0:j1 + 1, i0:i1 + 1]
        if mode == 'max': u = mk & (np.isnan(sub) | (y > sub))
        else: u = mk & (y >= lo[j0:j1 + 1, i0:i1 + 1]) & (y <= hi[j0:j1 + 1, i0:i1 + 1]) & (np.isnan(sub) | (y < sub))
        sub[u] = y[u]
        if vals is not None: vout[j0:j1 + 1, i0:i1 + 1][u] = vals[q]
    return out


def tri_overlap(a, b):
    """Phần chung (đa giác lồi trên mặt bằng) của hai tam giác a, b (3x2). Trả về mảng điểm hoặc None."""
    poly = [p for p in a]
    for i in range(3):
        p0 = b[i]; p1 = b[(i + 1) % 3]; p2 = b[(i + 2) % 3]; e = p1 - p0; n = np.array([-e[1], e[0]])
        if n @ (p2 - p0) < 0: n = -n
        out = []; m = len(poly)
        for k in range(m):
            u = poly[k]; v = poly[(k + 1) % m]; du = n @ (u - p0); dv = n @ (v - p0)
            if du >= 0: out.append(u)
            if (du > 0 and dv < 0) or (du < 0 and dv > 0): out.append(u + (v - u) * (du / (du - dv)))
        poly = out
        if len(poly) < 3: return None
    return np.array(poly)


def parea(p): x = p[:, 0]; z = p[:, 1]; return 0.5 * abs(np.dot(x, np.roll(z, -1)) - np.dot(z, np.roll(x, -1)))


def plane_y(t, x, z):
    a, b, c = t; d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
    u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d; v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
    return u * a[1] + v * b[1] + (1 - u - v) * c[1]


def poly_area3(p):
    q = np.array([v[:3] for v in p]); return 0.5 * np.linalg.norm(sum(np.cross(q[k] - q[0], q[k + 1] - q[0]) for k in range(1, len(q) - 1))) if len(q) >= 3 else 0.0


def edges_in(txz):
    """Ba cạnh của tam giác txz (3x2): điểm đầu và pháp tuyến đơn vị hướng vào trong."""
    out = []
    for i in range(3):
        p0 = txz[i]; p1 = txz[(i + 1) % 3]; p2 = txz[(i + 2) % 3]; e = p1 - p0; n = np.array([-e[1], e[0]]); n = n / max(np.linalg.norm(n), 1e-12)
        if n @ (p2 - p0) < 0: n = -n
        out.append((p0, n))
    return out


def subtract(piece, txz, laps):
    """piece: đa giác lồi (danh sách vectơ thuộc tính, 3 số đầu là xyz) của mặt nằm dưới; txz: tam giác (3x2) của mặt nằm trên.
    Trả về (các mảnh nằm ngoài tam giác, giữ nguyên; các dải gối mép; diện tích phần bị bỏ).
    Dải gối mép: dọc cạnh biên thứ i (laps[i] > 0) của mặt trên, phần mặt dưới lấn vào trong laps[i] mét được giữ lại để không hở khe, nhưng gập xuống DROP ở mép trong
    cho hai mặt tách hẳn nhau (để nguyên thì hai mặt gần trùng nhau trong dải đó vẫn nhấp nháy thành một đường chấm)."""
    E = edges_in(txz); outs = []; rest = piece
    for p0, n in E:
        rest, o = split(rest, (lambda p0, n: (lambda x, z: (x - p0[0]) * n[0] + (z - p0[1]) * n[1]))(p0, n))
        if o: outs.append(o)
        if not rest: return [piece], [], 0.0
    if poly_area3(rest) <= 0.02: return [piece], [], 0.0
    bands = []
    for (p0, n), lap in zip(E, laps):
        if lap <= 0 or not rest: continue
        far, band = split(rest, (lambda p0, n, lap: (lambda x, z: (x - p0[0]) * n[0] + (z - p0[1]) * n[1] - lap))(p0, n, float(lap)))
        if band:
            band = [v.copy() for v in band]
            for v in band: v[1] -= DROP * min(1.0, max(0.0, ((v[0] - p0[0]) * n[0] + (v[2] - p0[1]) * n[1]) / lap))
            bands.append(band)
        rest = far
    return outs, bands, (poly_area3(rest) if rest else 0.0)


def main(gin, win, gout, wout):
    M = glbio.load(gin); P, N, UV, C, I = M['P'], M['N'], M['UV'], M['C'][:, :3], M['I']
    j, h, top, kk, pre, post = worldio.load(win)
    X0, X1, Z0, Z1 = ZONE; MG = 16.0; bx0, bz0 = X0 - MG, Z0 - MG; nx = int((X1 - X0 + 2 * MG) / ST) + 1; nz = int((Z1 - Z0 + 2 * MG) / ST) + 1
    key = np.round(P * 1000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); nv = int(inv.max()) + 1
    def analyse(I):
        tri = P[I]; nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); L = np.linalg.norm(nrm, axis=1); up = nrm[:, 1] / np.maximum(L, 1e-12); harea = np.abs(nrm[:, 1]) / 2
        W = inv[I]; flat = up > 0.9; sel = np.where(flat)[0]
        _, lab = connected_components(coo_matrix((np.ones(len(sel) * 2), (np.r_[W[sel, 0], W[sel, 1]], np.r_[W[sel, 1], W[sel, 2]])), shape=(nv, nv)), directed=False)
        tl = lab[W[:, 0]].copy(); tl[~flat] = -1
        return tri, L, up, harea, W, sel, lab, tl
    tri, L, up, harea, W, sel, lab, tl = analyse(I)
    # F. tấm nhựa bị lật mặt (thứ tự đỉnh ngược, pháp tuyến hướng xuống): các tấm vá ở góc ngã rẽ của mô hình gốc. Bóng đổ tự che thành sọc, có tấm tối hẳn.
    #    Lật lại cho hướng lên trên toàn bản đồ trước khi làm các bước khác (tấm lật mặt không được tính là mặt đường ở các bước sau nếu để nguyên).
    cm0 = C[I].mean(1); asph0 = np.abs(cm0 - np.array([0.11, 0.11, 0.13])).max(1) < 0.03
    ca0 = np.bincount(tl[sel], weights=harea[sel], minlength=lab.max() + 1); road0 = (tl >= 0) & asph0 & (ca0[np.maximum(tl, 0)] >= 40)          # mặt nhựa thuộc cụm rộng từ 40 m2
    roadv = np.zeros(nv, bool); roadv[W[road0].ravel()] = True
    down = (up < -0.9) & asph0 & roadv[W].all(1) & (L / 2 > 0.5)
    badn = (road0 & (N[I][:, :, 1].mean(1) < 0.5)) | down
    if down.any(): I = I.copy(); I[down] = I[down][:, [0, 2, 1]]
    if badn.any(): N = N.copy(); N[np.unique(I[badn])] = np.array([0.0, 1.0, 0.0])
    print('tấm nhựa lật mặt hoặc có pháp tuyến hướng xuống: %d tam giác, %.0f m2 trên toàn bản đồ (đã lật hướng lên)' % (int(badn.sum()), float((L[badn] / 2).sum())))
    if down.any(): tri, L, up, harea, W, sel, lab, tl = analyse(I)
    flat = up > 0.9
    ids, cnt = np.unique(tl[sel], return_counts=True); TER = int(ids[cnt.argmax()])
    cm = C[I].mean(1); ca = np.bincount(tl[sel], weights=harea[sel], minlength=lab.max() + 1)
    # địa hình: cụm nằm ngang lớn nhất, cộng các tam giác dốc dùng toàn đỉnh của cụm đó
    terv = np.zeros(nv, bool); terv[W[tl == TER].ravel()] = True
    fam = (tl == TER) | ((tl == -1) & terv[W].all(1) & (up > 0.2))
    # các mặt nhựa phủ trên địa hình: dải đường của mô hình gốc và tấm phủ sân (cụm nằm ngang màu nhựa, rộng từ 40 m2)
    rib = np.zeros(len(I), bool); strip = np.zeros(len(I), bool); nrib = 0
    for cid in ids:
        if cid == TER or ca[cid] < 40: continue
        t = np.where(tl == cid)[0]
        if np.abs(cm[t].mean(0) - np.array([0.11, 0.11, 0.13])).max() < 0.03 and np.ptp(tri[t][:, :, 1]) < 20:
            rib[t] = True; nrib += 1
            if ca[cid] / len(t) > 5.0: strip[t] = True          # dải đường thật (tấm lớn); tấm phủ sân là lưới 2,5 m
    inbb = (tri[:, :, 0].max(1) > bx0) & (tri[:, :, 0].min(1) < bx0 + nx * ST) & (tri[:, :, 2].max(1) > bz0) & (tri[:, :, 2].min(1) < bz0 + nz * ST)
    print('địa hình: cụm %d, %d tam giác (kể cả %d tam giác dốc) | mặt nhựa phủ: %d cụm, %d tam giác (%d là dải đường), trong vùng %d' % (TER, int(fam.sum()), int((fam & (tl != TER)).sum()), nrib, int(rib.sum()), int(strip.sum()), int((rib & inbb).sum())))
    # ---- lưới khảo sát ----
    T = rast(tri[fam & inbb & (up > 0.5)], bx0, bz0, nx, nz, np.full((nz, nx), np.nan))
    R = rast(tri[rib & inbb], bx0, bz0, nx, nz, np.full((nz, nx), np.nan))
    oth = inbb & ~fam & ~rib & (up > 0.5)
    Tn = np.where(np.isnan(T), 1e9, T)
    def samp0(a, x, z):
        i = np.clip(np.round((np.asarray(x) - bx0) / ST).astype(int), 0, nx - 1); jq = np.clip(np.round((np.asarray(z) - bz0) / ST).astype(int), 0, nz - 1); return a[jq, i]
    oc = tri[oth].mean(1); orr = samp0(R, oc[:, 0], oc[:, 2]); paint = np.isfinite(orr) & (oc[:, 1] > orr) & (oc[:, 1] < orr + 0.06)          # vạch sơn nằm ngay trên dải nhựa: không phải mặt chặn
    oi = np.where(oth)[0]; oth[oi[paint]] = False
    SL = rast(tri[oth], bx0, bz0, nx, nz, np.full((nz, nx), np.nan), mode='minwin', lo=Tn - 0.05, hi=Tn + 1.6)
    inr = np.isfinite(R)
    dist, (jn, in_) = nd.distance_transform_edt(~inr, sampling=ST, return_indices=True); Rn = R[jn, in_]
    # mép nhô giữa hai dải nhựa chồng nhau: G là mặt dải cao nhất quanh đó hạ dần theo dốc KAPPA (nón); chỗ G cao hơn mặt dải tại chỗ là dải thấp nằm cạnh mép dải cao
    rr = int(round(RAMPMAX / KAPPA / ST)) + 1; cy, cx = np.mgrid[-rr:rr + 1, -rr:rr + 1]; cd = np.hypot(cy, cx) * ST; cone = np.where(cd <= RAMPMAX / KAPPA + ST, -KAPPA * cd, -1e9)
    G = nd.grey_dilation(np.where(inr, R, -1e9), structure=cone); gr = np.where(inr, G - R, 0.0)
    ramp = inr & (gr > 0.012) & (gr <= RAMPMAX)
    low = nd.grey_erosion(np.where(inr, R, 1e9), size=3); stp = np.where(inr, R - low, 0.0); lipc = inr & (stp > 0.02) & (stp <= RAMPMAX)      # ô ở mép trên của một bậc nhỏ giữa hai dải
    E = lipc | (inr & ~nd.binary_erosion(inr))                                      # mép cần được nền trùm lên: viền ngoài của vùng dải nhựa và mép trên các bậc nhỏ
    depth = nd.distance_transform_edt(inr & ~E, sampling=ST)
    S = np.where(inr, np.where(ramp, G + OVER, np.where(depth <= BAND, R + OVER, R - UNDER)), Rn + OVER - SLOPE * np.clip(dist - FLAT, 0, DMAX - FLAT) - STEEP * np.maximum(dist - DMAX, 0))
    cap = nd.minimum_filter(np.where(np.isnan(SL), 1e9, SL - CAPGAP), footprint=np.hypot(*np.mgrid[-4:5, -4:5]) * ST <= CAPR + 1e-9)
    S = np.minimum(S, cap)
    need = S - T
    ok = np.isfinite(T) & (need <= GAPMAX)
    lab2, n2 = nd.label(ok | inr); keepl = np.unique(lab2[inr]); reach = np.isin(lab2, keepl[keepl > 0]) & ok
    jj, ii = np.mgrid[0:nz, 0:nx]; gx = bx0 + ii * ST; gz = bz0 + jj * ST
    fade = np.clip(np.minimum(np.minimum(gx - X0, X1 - gx), np.minimum(gz - Z0, Z1 - gz)) / FADE, 0, 1)
    eff = np.where(inr, need, np.where(need <= APRON, need, np.maximum(0.0, APRON - 2 * (need - APRON))))
    U = np.where(reach & (need > 0), eff, 0.0) * fade
    U[inr & (depth > DEEPIN) & ~ramp] = 0.0                # sâu trong lòng dải đường: nền bị che, để nguyên
    U[U < 0.004] = 0.0
    print('lưới khảo sát %dx%d ô %.2f m | ô có dải nhựa %d | ô nền cần nâng %d (%.0f m2), nâng nhiều nhất %.2f m, trung bình %.3f m | dải vuốt giữa hai dải nhựa chồng nhau: %.0f m2' % (nx, nz, ST, int(inr.sum()), int((U > 0).sum()), (U > 0).sum() * ST * ST, U.max(), U[U > 0].mean() if (U > 0).any() else 0, (ramp & (fade > 0)).sum() * ST * ST))
    def samp(a, x, z):
        i = np.clip(np.round((np.asarray(x) - bx0) / ST).astype(int), 0, nx - 1); jq = np.clip(np.round((np.asarray(z) - bz0) / ST).astype(int), 0, nz - 1); return a[jq, i]
    # ---- đo trước khi sửa: mép dải nhựa trong vùng cao hơn nền sát ngoài bao nhiêu ----
    def edge_steps(Tq):
        edge = inr & ~nd.binary_erosion(inr); out1 = nd.binary_dilation(inr, iterations=2) & ~inr & np.isfinite(Tq) & (fade >= 1)
        jo, io = np.nonzero(out1); return (Rn[jo, io] - Tq[jo, io])
    s0 = edge_steps(T)
    # ---- thuộc tính theo góc tam giác ----
    att = np.concatenate([P[I], N[I], UV[I], C[I]], axis=2)                  # (nt, 3, 11)
    # ---- C. vạch tim nằm trong ngã rẽ ----
    c3 = C[I]; ar3 = L / 2
    dash = inbb & (up > 0.9) & (np.abs(c3 - DASH).max((1, 2)) < 0.025) & (ar3 < 0.6) & (ar3 > 0.02)
    sidx = np.where(strip & inbb)[0]; sxz = tri[sidx][:, :, [0, 2]]; slo = sxz.min(1); shi = sxz.max(1)
    e = np.stack([sxz[:, 1] - sxz[:, 0], sxz[:, 2] - sxz[:, 1], sxz[:, 0] - sxz[:, 2]], 1); el = np.linalg.norm(e, axis=2); sd = e[np.arange(len(sidx)), el.argmin(1)]; sd = sd / np.maximum(np.linalg.norm(sd, axis=1, keepdims=True), 1e-9)   # hướng dọc đường của từng tấm: cạnh ngắn nhất
    drop_dash = np.zeros(len(I), bool)
    for t in np.where(dash)[0]:
        q = tri[t][:, [0, 2]]; c = q.mean(0); ed = np.stack([q[1] - q[0], q[2] - q[1], q[0] - q[2]]); u = ed[np.linalg.norm(ed, axis=1).argmax()]; u = u / max(np.linalg.norm(u), 1e-9)
        if not (X0 < c[0] < X1 and Z0 < c[1] < Z1): continue
        cand = np.where((slo[:, 0] <= c[0]) & (shi[:, 0] >= c[0]) & (slo[:, 1] <= c[1]) & (shi[:, 1] >= c[1]))[0]
        for k in cand:
            a, b, cc = sxz[k]; d = (b[1] - cc[1]) * (a[0] - cc[0]) + (cc[0] - b[0]) * (a[1] - cc[1])
            if abs(d) < 1e-12: continue
            w0 = ((b[1] - cc[1]) * (c[0] - cc[0]) + (cc[0] - b[0]) * (c[1] - cc[1])) / d; w1 = ((cc[1] - a[1]) * (c[0] - cc[0]) + (a[0] - cc[0]) * (c[1] - cc[1])) / d
            if min(w0, w1, 1 - w0 - w1) < 0: continue
            if abs(tri[t][:, 1].mean() - plane_y(tri[sidx[k]], c[0], c[1])) > 0.3: continue
            if abs(u @ sd[k]) < 0.82: drop_dash[t] = True; break           # lệch hướng trên 35 độ: vạch đang nằm trên dải khác
    print('vạch tim trong vùng: %d tam giác, gỡ %d tam giác nằm trong ngã rẽ' % (int(dash.sum()), int(drop_dash.sum())))
    # ---- B. hai mặt chồng nhau gần như cùng cao độ: mặt nhựa với mặt nhựa, và mặt lát lớn nằm ngay trên mặt nhựa ----
    slab = inbb & ~fam & ~rib & (tl >= 0) & (ca[np.maximum(tl, 0)] >= 20) & (cm.max(1) < 0.8)          # mặt lát, sân (cụm từ 20 m2), không tính vạch sơn
    cover = rib | slab
    ridx = np.where(cover & inbb)[0]; isr = rib[ridx]; rxz = tri[ridx][:, :, [0, 2]]; rlo = rxz.min(1); rhi = rxz.max(1)
    # cạnh biên của từng cụm (cạnh chỉ thuộc một tam giác của cụm): chỉ chừa gối mép LAP ở cạnh biên, cạnh trong cắt đúng
    ra = np.where(cover)[0]; ek = np.sort(np.stack([W[ra][:, [0, 1]], W[ra][:, [1, 2]], W[ra][:, [2, 0]]], 1), axis=2).reshape(-1, 2); ekey = (ek[:, 0].astype(np.int64) * nv + ek[:, 1]) * 65536 + np.repeat(tl[ra] % 65536, 3)
    _, einv, ecnt = np.unique(ekey, return_inverse=True, return_counts=True); bnd = np.zeros((len(I), 3), bool); bnd[ra] = (ecnt[einv.ravel()] == 1).reshape(-1, 3)
    laps = np.where(bnd[ridx], LAP, 0.0)
    under = {}                     # tam giác mặt nhựa nằm dưới -> danh sách tam giác nằm trên
    for a in np.where(isr)[0]:
        cand = np.where((rlo[:, 0] < rhi[a, 0] - 0.02) & (rhi[:, 0] > rlo[a, 0] + 0.02) & (rlo[:, 1] < rhi[a, 1] - 0.02) & (rhi[:, 1] > rlo[a, 1] + 0.02))[0]
        for b in cand:
            if b == a or (isr[b] and b < a): continue
            ov = tri_overlap(rxz[a], rxz[b])
            if ov is None or parea(ov) < 0.03: continue
            c = ov.mean(0)
            if not (X0 < c[0] < X1 and Z0 < c[1] < Z1): continue
            ya = plane_y(tri[ridx[a]], c[0], c[1]); yb = plane_y(tri[ridx[b]], c[0], c[1])
            if abs(ya - yb) >= ZGAP: continue
            if isr[b]: lo_, hi_ = (a, b) if ya < yb else (b, a)
            elif yb >= ya - 0.004: lo_, hi_ = a, b             # mặt lát nằm trên (hoặc trùng) mặt nhựa: bỏ phần mặt nhựa bên dưới
            else: continue
            under.setdefault(lo_, []).append(hi_)
    pieces = []; pnew = []; cut_area = 0.0; ncut = 0; kill = np.zeros(len(I), bool)
    for lo_, ups in under.items():
        t = ridx[lo_]; cur = [[att[t, 0].copy(), att[t, 1].copy(), att[t, 2].copy()]]; a0 = poly_area3(cur[0]); changed = False
        for hi_ in ups:
            nxt = []
            for pc in cur:
                outs, bands, gone = subtract(pc, rxz[hi_], laps[hi_])
                nxt.extend(outs); nxt.extend(bands); changed = changed or gone > 0 or len(bands) > 0
            cur = nxt
        if not changed: continue
        kill[t] = True; ncut += 1; a1 = 0.0
        for pc in cur:
            for q in range(1, len(pc) - 1):
                a, b, c = pc[0], pc[q], pc[q + 1]
                if np.linalg.norm(np.cross(b[:3] - a[:3], c[:3] - a[:3])) > 2e-4:
                    pieces.append(np.stack([a, b, c])); a1 += 0.5 * np.linalg.norm(np.cross(b[:3] - a[:3], c[:3] - a[:3]))
                    pnew.append([bool(np.abs(att[t, :, :3] - v_[:3]).max(1).min() > 1e-4) for v_ in (a, b, c)])          # đỉnh mới sinh ra do cắt (không phải đỉnh gốc của tam giác)
        cut_area += a0 - a1
    print('mặt nhựa chồng nhau lệch dưới %.1f cm: %d tam giác bị cắt, bỏ %.0f m2 mặt nằm dưới, còn %d mảnh' % (ZGAP * 100, ncut, cut_area, len(pieces)))
    # ---- A. nâng địa hình ----
    tidx = np.where(fam & inbb)[0]; tt = att[tidx]; n = len(tidx)                 # (n, 3, 11)
    mid = (tt[:, [0, 1, 2]] + tt[:, [1, 2, 0]]) / 2
    pts = np.concatenate([tt[:, :, [0, 2]].reshape(-1, 2), mid[:, :, [0, 2]].reshape(-1, 2)]); _, first, pinv = np.unique(np.round(pts * 1000).astype(np.int64), axis=0, return_index=True, return_inverse=True); pinv = pinv.ravel()
    Un = samp(U, pts[first, 0], pts[first, 1]).astype(float)                      # độ nâng tại từng nút (đỉnh và trung điểm cạnh); nút trùng vị trí dùng chung một giá trị
    vi = pinv[:n * 3].reshape(n, 3); mi = pinv[n * 3:].reshape(n, 3)
    act = np.maximum(Un[vi].max(1), Un[mi].max(1)) > 0; na = int(act.sum()); newt = []
    if na:
        a_ = tt[act]; m_ = mid[act]; va = vi[act]; ma = mi[act]
        sub = np.stack([np.stack([a_[:, 0], m_[:, 0], m_[:, 2]], 1), np.stack([m_[:, 0], a_[:, 1], m_[:, 1]], 1), np.stack([m_[:, 2], m_[:, 1], a_[:, 2]], 1), np.stack([m_[:, 0], m_[:, 1], m_[:, 2]], 1)], 1).reshape(-1, 3, 11)
        sid = np.stack([np.stack([va[:, 0], ma[:, 0], ma[:, 2]], 1), np.stack([ma[:, 0], va[:, 1], ma[:, 1]], 1), np.stack([ma[:, 2], ma[:, 1], va[:, 2]], 1), np.stack([ma[:, 0], ma[:, 1], ma[:, 2]], 1)], 1).reshape(-1, 3)
        # mặt nền mới là mặt phẳng nối các nút cách nhau 1,25 m; chỗ dải nhựa hay mặt lát gãy bậc giữa hai nút thì nền có thể nhô lên: hạ các nút của tam giác đó cho tới khi
        # nền không trùm lên mép dải nhựa quá OVER + 6 mm, và nằm dưới mặt lát, bậc, sàn (cũng như phần lòng dải nhựa) ít nhất 2 cm
        nearramp = nd.binary_dilation(ramp, iterations=6)
        LIM = np.minimum(np.where(inr, np.where(nearramp, np.maximum(G, R) + OVER + 0.008, np.where(depth <= BAND + 1.3, R + OVER + 0.006, R - 0.02)), 1e9), np.where(np.isfinite(SL) & (SL > Tn + 0.002), SL - 0.02, 1e9))
        for it in range(8):
            worst = 0.0; nfix = 0
            for q in np.where(Un[sid].max(1) > 0)[0]:
                t3 = sub[q, :, :3].copy(); t3[:, 1] += Un[sid[q]]; xs = t3[:, 0]; zs = t3[:, 2]
                i0 = max(0, int(np.ceil((xs.min() - bx0) / ST))); i1 = min(nx - 1, int(np.floor((xs.max() - bx0) / ST))); j0 = max(0, int(np.ceil((zs.min() - bz0) / ST))); j1 = min(nz - 1, int(np.floor((zs.max() - bz0) / ST)))
                if i1 < i0 or j1 < j0: continue
                Xc, Zc = np.meshgrid(bx0 + np.arange(i0, i1 + 1) * ST, bz0 + np.arange(j0, j1 + 1) * ST); d = (zs[1] - zs[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (zs[0] - zs[2])
                if abs(d) < 1e-12: continue
                w0 = ((zs[1] - zs[2]) * (Xc - xs[2]) + (xs[2] - xs[1]) * (Zc - zs[2])) / d; w1 = ((zs[2] - zs[0]) * (Xc - xs[2]) + (xs[0] - xs[2]) * (Zc - zs[2])) / d; w2 = 1 - w0 - w1
                mk = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
                if not mk.any(): continue
                v = ((w0 * t3[0, 1] + w1 * t3[1, 1] + w2 * t3[2, 1]) - LIM[j0:j1 + 1, i0:i1 + 1])[mk].max()
                if v > 0.001: Un[sid[q]] = np.maximum(0.0, Un[sid[q]] - v - 0.002); nfix += 1; worst = max(worst, v)
            print('   lượt %d: %d tam giác nền còn chạm mặt phủ (nhiều nhất %.3f m), đã hạ nút' % (it + 1, nfix, worst))
            if nfix == 0: break
        sub[:, :, 1] += Un[sid]; sub[:, :, 3:6] = np.array([0.0, 1.0, 0.0]); newt = sub
    kill[tidx[act]] = True
    print('địa hình: %d tam giác có phần được nâng, chia thành %d' % (na, len(newt)))
    keep = ~kill & ~drop_dash
    att2 = np.concatenate([att[keep]] + ([np.array(pieces).reshape(-1, 3, 11)] if pieces else []) + ([newt] if na else []))
    isfam = np.concatenate([fam[keep], np.zeros(len(pieces), bool), np.ones(len(newt), bool)])
    # ---- tách các đỉnh mới khỏi đỉnh của mặt khác loại ----
    # Tệp lưu toạ độ làm tròn khoảng 1 cm. Đỉnh mới (nền được nâng, mảnh cắt) tình cờ rơi đúng vào đỉnh của một mặt khác loại thì hai mặt bị coi là liền nhau
    # ở lần xử lý sau (cụm địa hình nuốt luôn tấm phủ sân, mặt lát). Hạ đỉnh mới đó xuống một nấc làm tròn.
    cls = np.concatenate([np.where(fam[keep], 0, np.where(rib[keep], 1, 2)), np.ones(len(pieces), int), np.zeros(len(newt), int)])
    isnew = np.concatenate([np.zeros((int(keep.sum()), 3), bool), np.array(pnew, bool).reshape(-1, 3), (Un[sid] > 0) if na else np.zeros((0, 3), bool)])
    pmn = P.min(0); pmx = P.max(0); pctr = (pmn + pmx) / 2; psc = float(((pmx - pmn) / 2).max()); qstep = psc / 32767
    for it in range(4):
        p3 = att2[:, :, :3]; nn3 = np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]); fl3 = nn3[:, 1] > 0.9 * np.maximum(np.linalg.norm(nn3, axis=1), 1e-12)
        q = np.round((p3 - pctr) / psc * 32767).astype(np.int64); qk = (q[:, :, 0] + 40000) * 100000 * 100000 + (q[:, :, 1] + 40000) * 100000 + (q[:, :, 2] + 40000)
        kf = qk[fl3].ravel(); cf = np.repeat(cls[fl3], 3); uk, ki = np.unique(kf, return_inverse=True); has = np.zeros((len(uk), 3), bool); has[ki, cf] = True
        multi = dict(zip(uk[has.sum(1) > 1].tolist(), has[has.sum(1) > 1].tolist()))
        hit = np.zeros(isnew.shape, bool)
        for a_, b_ in zip(*np.nonzero(isnew & fl3[:, None])):
            hs = multi.get(int(qk[a_, b_]))
            if hs and (hs[2] or (cls[a_] == 0 and hs[1])): hit[a_, b_] = True          # nền trùng mặt nhựa hoặc mặt lát; mảnh mặt nhựa trùng mặt lát
        if not hit.any(): break
        att2[:, :, 1][hit] -= 1.25 * qstep; print('   tách %d đỉnh góc mới trùng vị trí với đỉnh của mặt khác loại (hạ %.1f mm)' % (int(hit.sum()), 1250 * qstep))
    # ---- D. màu nền quanh dải đường ----
    x, z = att2[:, :, 0], att2[:, :, 2]; dd = samp(dist, x, z); ff = samp(fade, x, z); cc = att2[:, :, 8:11]
    inside = (x > bx0) & (x < bx0 + (nx - 1) * ST) & (z > bz0) & (z < bz0 + (nz - 1) * ST)
    green = (cc[:, :, 1] > cc[:, :, 0] + 0.04) & (cc[:, :, 1] > cc[:, :, 2] + 0.04)
    rc = np.round(C[I[rib & inbb]].reshape(-1, 3), 3); uq, uc_ = np.unique(rc, axis=0, return_counts=True); ASPH = uq[uc_.argmax()]          # màu nhựa đúng của dải đường trong vùng
    w = np.where(isfam[:, None] & inside & ~green, ff * np.clip((RECOL + 4 - dd) / 4, 0, 1), 0.0)
    nrec = int(((w > 0.02) & (np.abs(cc - ASPH).max(2) > 0.02)).sum()); att2[:, :, 8:11] = cc + (ASPH - cc) * w[:, :, None]
    isrib2 = np.concatenate([rib[keep], np.ones(len(pieces), bool), np.zeros(len(newt), bool)])
    wr = np.where(isrib2[:, None] & inside, ff, 0.0); att2[:, :, 8:11] = att2[:, :, 8:11] + (ASPH - att2[:, :, 8:11]) * wr[:, :, None]          # các mặt nhựa trong vùng về đúng một màu
    nn = att2[:, :, 3:6]; lev = ((w > 0.5) | (wr > 0.5)) & (nn[:, :, 1] > 0.985); nn[lev] = np.array([0.0, 1.0, 0.0]); att2[:, :, 3:6] = nn          # nền nhựa gần như phẳng: pháp tuyến thẳng đứng cho mặt nhựa đều màu
    print('màu: %d đỉnh góc địa hình trong tầm %.0f m quanh dải đường đổi về màu nhựa' % (nrec, RECOL), np.round(ASPH, 3))
    # ---- đo sau khi sửa ----
    t3 = att2[:, :, :3]; n3 = np.cross(t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0]); upn = n3[:, 1] / np.maximum(np.linalg.norm(n3, axis=1), 1e-12)
    ib2 = (t3[:, :, 0].max(1) > bx0) & (t3[:, :, 0].min(1) < bx0 + nx * ST) & (t3[:, :, 2].max(1) > bz0) & (t3[:, :, 2].min(1) < bz0 + nz * ST)
    T2 = rast(t3[isfam & ib2 & (upn > 0.5)], bx0, bz0, nx, nz, np.full((nz, nx), np.nan))
    nt = len(att2)
    nvw, ntw, size = write_glb(gout, att2[:, :, 0:3].reshape(-1, 3), att2[:, :, 3:6].reshape(-1, 3), att2[:, :, 6:8].reshape(-1, 2), att2[:, :, 8:11].reshape(-1, 3), np.arange(nt * 3).reshape(-1, 3), M['img'])
    print('ghi', gout, nvw, 'đỉnh', ntw, 'tam giác (trước %d)' % len(I), '%.2f MB' % (size / 1e6))
    s1 = edge_steps(T2)
    def dist_txt(s): return 'trung vị %.3f | dưới 6 cm: %.0f%% | 6–12 cm: %.0f%% | trên 12 cm: %.0f%%' % (np.median(s), (s < 0.06).mean() * 100, ((s >= 0.06) & (s < 0.12)).mean() * 100, (s >= 0.12).mean() * 100)
    print('mép dải nhựa cao hơn nền sát ngoài (%d điểm đo trong vùng):' % len(s0)); print('   trước:', dist_txt(s0)); print('   sau:  ', dist_txt(s1))
    top_ok = np.where(nd.binary_dilation(ramp, iterations=6), np.maximum(G, R), R) + OVER + 0.014
    over = np.isfinite(T2) & inr & (T2 > top_ok); print('kiểm tra: ô nền trùm lên mặt dải nhựa quá mức định (%.1f cm, hoặc mặt vuốt ở chỗ hai dải chồng nhau): %d, trong đó do lần nâng này %d (trước khi sửa đã có %d)' % ((OVER + 0.014) * 100, int(over.sum()), int((over & (T2 > T + 0.004)).sum()), int((np.isfinite(T) & inr & (T > top_ok)).sum())))
    lip = edge_steps(T2); print('mép dải nhựa sau khi sửa: nền sát ngoài cao hơn mặt dải ở %.0f%% điểm đo, thấp hơn trên 1,5 cm ở %.0f%%' % ((lip <= 0).mean() * 100, (lip > 0.015).mean() * 100))
    ov2 = np.isfinite(T2) & np.isfinite(SL) & (T2 > SL - 0.015) & (T2 > T + 0.004); print('kiểm tra: ô nền được nâng chạm mặt lát, bậc, sàn:', int(ov2.sum()))
    import os
    if os.environ.get('HB_DEBUG'): np.savez(os.environ['HB_DEBUG'], T=T, T2=T2, R=R, SL=SL, U=U, Rn=Rn, dist=dist, fade=fade, bx0=bx0, bz0=bz0, need=need, reach=reach, cap=cap)
    # ---- E. lưới đi lại và vật trong world_cho.js ----
    wx0, wz0, step = j['x0'], j['z0'], j['step']; wnz, wnx = h.shape
    wj, wi = np.mgrid[0:wnz, 0:wnx]; wxx = wx0 + wi * step; wzz = wz0 + wj * step
    inw = (wxx > bx0 + 1) & (wxx < bx0 + (nx - 2) * ST) & (wzz > bz0 + 1) & (wzz < bz0 + (nz - 2) * ST)
    dU = np.where(inw, np.nan_to_num(samp(T2, wxx, wzz) - samp(T, wxx, wzz)), 0.0); told = samp(T, wxx, wzz); old = h.astype(float) / 100
    tnew = samp(T2, wxx, wzz)
    chg = inw & (h > -30000) & (dU > 0.006) & np.isfinite(tnew) & (tnew > old + 0.006) & (tnew < old + 0.5)          # nền mới cao hơn mặt đang đứng (kể cả chỗ nền vuốt lên trên mặt dải nhựa)
    h2 = h.copy(); h2[chg] = np.round(tnew[chg] * 100).astype(h.dtype); eq = top == h; top2 = top.copy(); top2[chg & eq] = h2[chg & eq]
    print('lưới đi lại: %d ô nâng lên, nhiều nhất %.2f m' % (int(chg.sum()), float((tnew[chg] - old[chg]).max()) if chg.any() else 0))
    def reachf(hh):
        okc = (hh > -30000) & (kk != 2) & (kk != 3); r = np.zeros(hh.shape, bool); sp = j['spawn']
        st_ = [(int(round((sp['z'] - wz0) / step)), int(round((sp['x'] - wx0) / step)))]; r[st_[0]] = True; H = hh.astype(np.int32)
        while st_:
            a_, b_ = st_.pop()
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                p, q = a_ + da, b_ + db
                if 0 <= p < wnz and 0 <= q < wnx and okc[p, q] and not r[p, q] and abs(H[p, q] - H[a_, b_]) <= 52: r[p, q] = True; st_.append((p, q))
        return r
    r1, r2 = reachf(h), reachf(h2); print('ô đứng được: trước %d, sau %d | mất %d, thêm %d' % (int(r1.sum()), int(r2.sum()), int((r1 & ~r2).sum()), int((r2 & ~r1).sum())))
    def dy(xx, zz):
        i = int(round((xx - wx0) / step)); jq = int(round((zz - wz0) / step))
        return float(h2[jq, i] - h[jq, i]) / 100 if 0 <= i < wnx and 0 <= jq < wnz and chg[jq, i] else 0.0
    moved = {}
    def bump(name, o, kx='x', ky='y', kz='z'):
        e_ = dy(o[kx], o[kz])
        if e_ and abs(o[ky] - (h[int(round((o[kz] - wz0) / step)), int(round((o[kx] - wx0) / step))] / 100)) < 0.35: o[ky] = round(o[ky] + e_, 2); moved[name] = moved.get(name, 0) + 1; return e_
        return 0.0
    for name in ('pots', 'trees', 'checkins', 'kiosks', 'stamps', 'rents', 'audience'):
        for o in j.get(name, []):
            if isinstance(o, dict) and 'y' in o: bump(name, o)
    for name, o in (j.get('stalls') or {}).items():
        if isinstance(o, dict) and 'y' in o: bump('stalls', o)
    for name, lst in j.get('flowers', {}).items():
        for f in lst:
            e_ = dy(f[0], f[2])
            if e_: f[1] = round(f[1] + e_, 2); moved['flowers'] = moved.get('flowers', 0) + 1
    for name in ('gate', 'man', 'balloon', 'portal', 'spawn'):
        o = j.get(name)
        if isinstance(o, dict) and 'y' in o: bump(name, o)
    print('vật trong world_cho.js đi theo nền:', moved)
    worldio.save(wout, j, h2, top2, kk, pre, post); print('ghi', wout)


if __name__ == '__main__':
    main(*sys.argv[1:5])
