// build_cayhoa.mjs — gộp 10 cây (src/cay) và 10 khóm hoa (src/hoa) thành cayhoa.glb nhẹ cho game.
// Chạy:  cd tools/mau3d && npm i && node build_cayhoa.mjs [thư mục ra, mặc định là gốc repo]
//
// Mẫu gốc: mỗi cây/khóm là một lưới tô màu theo đỉnh, ghép từ vài trăm khối rời nhỏ (cụm lá, cánh hoa, quả), 2–15 nghìn tam giác.
// Game rải hàng trăm cây và hàng nghìn khóm hoa nên phải nhẹ hơn nhiều:
//   - cây: giữ thân cành; tán lá giữ ngẫu nhiên một phần các cụm rồi phóng to cụm còn lại cho tán vẫn dày; mỗi cụm bớt mặt;
//   - khóm hoa: gom cánh thành từng bông (các khối sát nhau), giữ một phần số bông và lá, phóng to bù; bỏ cuống không còn bông.
// Kết quả: nút c01..c10 (cây), h01..h10 (khóm hoa); một lưới, màu theo đỉnh, toạ độ 16 bit; extras.h là chiều cao (m).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { MeshoptSimplifier } from 'meshoptimizer';
import { readGlb, accessor, worldMatrices, xform, weld, components, shade, GlbWriter, rng } from './glbkit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url)), OUT = path.resolve(process.argv[2] || path.join(HERE, '..', '..'));
/* số tam giác mong muốn cho từng mẫu */
const TREE_T = [1700, 1700, 560, 2600, 2600, 2600, 2600, 2200, 1500, 1300];   /* 8–10 là bụi (cẩm tú cầu, dã quỳ, atisô): xử lý như khóm hoa */
const BLOOM_T = [1900, 1800, 1500, 1900, 2000, 1200, 1800, 2000, 1500, 2200];
await MeshoptSimplifier.ready;

function load(file){
  const g = readGlb(file), W = worldMatrices(g.json), P = [], C = [], I = [];
  g.json.nodes.forEach((nd, ni) => { if (nd.mesh === undefined) return; for (const pr of g.json.meshes[nd.mesh].primitives){
    const p = accessor(g, pr.attributes.POSITION), c = pr.attributes.COLOR_0 !== undefined ? accessor(g, pr.attributes.COLOR_0, true) : null, cn = c ? c.length / (p.length / 3) : 0, ix = accessor(g, pr.indices), base = P.length / 3;
    for (let i = 0; i < p.length / 3; i++){ const q = xform(W[ni], p[i * 3], p[i * 3 + 1], p[i * 3 + 2]); P.push(q[0], q[1], q[2]); C.push(c ? c[i * cn] : 1, c ? c[i * cn + 1] : 1, c ? c[i * cn + 2] : 1); }
    for (const v of ix) I.push(base + v); } });
  return weld(new Float32Array(P), new Float32Array(C), new Uint32Array(I));
}
function stat(m, e){
  const vs = new Set(e.idx); let r = 0, g = 0, b = 0, cx = 0, cy = 0, cz = 0; for (const v of vs){ r += m.C[v * 3]; g += m.C[v * 3 + 1]; b += m.C[v * 3 + 2]; cx += m.P[v * 3]; cy += m.P[v * 3 + 1]; cz += m.P[v * 3 + 2]; }
  const n = vs.size; e.col = [r / n, g / n, b / n]; e.ctr = [cx / n, cy / n, cz / n]; e.n = e.idx.length / 3; e.size = e.mx.map((v, i) => v - e.mn[i]); e.d = Math.hypot(...e.size);
  const [R, G, B] = e.col, lum = 0.2126 * R + 0.7152 * G + 0.0722 * B;
  e.kind = (R > G && G >= B * 0.95 && lum < 0.22 && R - B > 0.02) ? 'wood' : (G > R * 1.04 && G > B * 1.04) ? 'green' : 'bloom';
  return e;
}
/* bớt mặt một khối; trả về chỉ số tam giác mới (đỉnh vẫn là đỉnh gốc) */
function slim(m, idx, ratio, minTris){
  const n = idx.length / 3, target = Math.max(minTris, Math.round(n * ratio)); if (n <= target) return idx;
  const [si] = MeshoptSimplifier.simplify(new Uint32Array(idx), m.P, 3, target * 3, 1.0, []);
  return si.length >= Math.min(12, idx.length) ? Array.from(si) : idx;
}
/* chép một khối vào lưới ra, có phóng to quanh điểm tâm (ax, ay, az) */
function emit(out, m, idx, s, a, dy){
  const map = new Map(); for (const v of idx){ let j = map.get(v); if (j === undefined){ j = out.P.length / 3; map.set(v, j); out.P.push(a[0] + (m.P[v * 3] - a[0]) * s, a[1] + (m.P[v * 3 + 1] - a[1]) * s + (dy || 0), a[2] + (m.P[v * 3 + 2] - a[2]) * s); out.C.push(m.C[v * 3], m.C[v * 3 + 1], m.C[v * 3 + 2]); } out.I.push(j); }
}
/* khối dẹt nhỏ (cánh hoa, lá): thay bằng một hình thoi 2 tam giác nằm đúng mặt phẳng của nó; khối không dẹt thì trả về null */
function flat(m, e){
  const vs = [...new Set(e.idx)], n = vs.length, c = e.ctr, cov = [0, 0, 0, 0, 0, 0];
  for (const v of vs){ const x = m.P[v * 3] - c[0], y = m.P[v * 3 + 1] - c[1], z = m.P[v * 3 + 2] - c[2]; cov[0] += x * x; cov[1] += x * y; cov[2] += x * z; cov[3] += y * y; cov[4] += y * z; cov[5] += z * z; }
  /* trị riêng, véc-tơ riêng của ma trận đối xứng 3×3 bằng phép quay Jacobi */
  let A = [[cov[0], cov[1], cov[2]], [cov[1], cov[3], cov[4]], [cov[2], cov[4], cov[5]]], V = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  for (let it = 0; it < 24; it++){ let p = 0, q = 1, mx = Math.abs(A[0][1]); if (Math.abs(A[0][2]) > mx){ mx = Math.abs(A[0][2]); p = 0; q = 2; } if (Math.abs(A[1][2]) > mx){ mx = Math.abs(A[1][2]); p = 1; q = 2; } if (mx < 1e-14) break;
    const th = 0.5 * Math.atan2(2 * A[p][q], A[q][q] - A[p][p]), cs = Math.cos(th), sn = Math.sin(th);
    for (let k = 0; k < 3; k++){ const akp = A[k][p], akq = A[k][q]; A[k][p] = cs * akp - sn * akq; A[k][q] = sn * akp + cs * akq; }
    for (let k = 0; k < 3; k++){ const apk = A[p][k], aqk = A[q][k]; A[p][k] = cs * apk - sn * aqk; A[q][k] = sn * apk + cs * aqk; }
    for (let k = 0; k < 3; k++){ const vkp = V[k][p], vkq = V[k][q]; V[k][p] = cs * vkp - sn * vkq; V[k][q] = sn * vkp + cs * vkq; } }
  const ax = [0, 1, 2].sort((a, b) => A[b][b] - A[a][a]).map(i => [V[0][i], V[1][i], V[2][i]]), ext = ax.map(() => [1e9, -1e9, -1, -1]);
  for (const v of vs){ const x = m.P[v * 3] - c[0], y = m.P[v * 3 + 1] - c[1], z = m.P[v * 3 + 2] - c[2]; ax.forEach((a, i) => { const t = x * a[0] + y * a[1] + z * a[2]; if (t < ext[i][0]){ ext[i][0] = t; ext[i][2] = v; } if (t > ext[i][1]){ ext[i][1] = t; ext[i][3] = v; } }); }
  const w = ext.map(x => x[1] - x[0]); if (w[2] > 0.5 * w[1] || w[0] < 1e-5) return null;
  const P = (i, t) => [c[0] + ax[i][0] * t, c[1] + ax[i][1] * t, c[2] + ax[i][2] * t], C = v => [m.C[v * 3], m.C[v * 3 + 1], m.C[v * 3 + 2]];
  return { v:[[...P(0, ext[0][1]), ...C(ext[0][3])], [...P(1, ext[1][1]), ...C(ext[1][3])], [...P(0, ext[0][0]), ...C(ext[0][2])], [...P(1, ext[1][0]), ...C(ext[1][2])]], t:[0, 1, 2, 0, 2, 3] };
}
function emitRaw(out, f, s, a){ const base = out.P.length / 3; for (const q of f.v){ out.P.push(a[0] + (q[0] - a[0]) * s, a[1] + (q[1] - a[1]) * s, a[2] + (q[2] - a[2]) * s); out.C.push(q[3], q[4], q[5]); } for (const i of f.t) out.I.push(base + i); }
function buildTree(file, T, seed){
  const m = load(file), comps = components(m.P, m.I).map(e => stat(m, e)), H = Math.max(...comps.map(e => e.mx[1])), R = rng(seed);
  /* thân cành: giữ thân và cành lớn; cành con giữ một nửa; mỗi đoạn bớt còn khoảng một phần ba số mặt */
  const wood = comps.filter(e => e.kind === 'wood').filter(e => e.d >= 0.16 * H || R() < 0.5), leaf = comps.filter(e => e.kind !== 'wood');
  const order = leaf.map(e => [R(), e]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
  const run = p => { const out = { P:[], C:[], I:[] }, keep = Math.max(1, Math.round(order.length * p)), s = Math.min(1.45, Math.pow(keep / order.length, -0.40));
    for (const e of wood) emit(out, m, slim(m, e.idx, 0.34, 6), 1, e.ctr);
    for (let i = 0; i < keep; i++){ const e = order[i]; emit(out, m, slim(m, e.idx, 0.36, 8), e.d < 0.05 * H ? Math.min(s, 1.25) : s, e.ctr); }
    return out; };
  let lo = 0.05, hi = 1, best = null; for (let k = 0; k < 14; k++){ const p = (lo + hi) / 2, o = run(p); if (o.I.length / 3 > T) hi = p; else { lo = p; best = o; } }
  best = best || run(lo); best.src = m.I.length / 3; best.info = { wood:wood.length, leaf:leaf.length, keep:+lo.toFixed(2) }; return best;
}
function buildBloom(file, T, seed){
  const m = load(file), comps = components(m.P, m.I).map(e => stat(m, e)), H = Math.max(...comps.map(e => e.mx[1])), R = rng(seed);
  const green = comps.filter(e => e.kind !== 'bloom'), stems = green.filter(e => e.size[1] > 2.2 * Math.max(e.size[0], e.size[2]) && e.size[1] > 0.12 * H), leaves = green.filter(e => !stems.includes(e)), bl = comps.filter(e => e.kind === 'bloom');
  /* gom cánh thành từng bông: nhụy/đài (khối từ 20 tam giác) làm tâm, cánh theo tâm gần nhất; mẫu không có tâm rõ thì chọn tâm rải đều */
  let seeds = bl.filter(e => e.n >= 20);
  if (seeds.length < 4){ const k = Math.max(4, Math.round(bl.length / 14)); seeds = [bl[0]]; const dist = bl.map(e => Math.hypot(e.ctr[0] - bl[0].ctr[0], e.ctr[1] - bl[0].ctr[1], e.ctr[2] - bl[0].ctr[2]));
    while (seeds.length < k){ let bi = 0; for (let i = 1; i < bl.length; i++) if (dist[i] > dist[bi]) bi = i; seeds.push(bl[bi]); bl.forEach((e, i) => { dist[i] = Math.min(dist[i], Math.hypot(e.ctr[0] - bl[bi].ctr[0], e.ctr[1] - bl[bi].ctr[1], e.ctr[2] - bl[bi].ctr[2])); }); } }
  const HL = seeds.map(sd => ({ parts:[], ctr:sd.ctr.slice(), d:0 }));
  for (const e of bl){ let bi = 0, bd = 1e9; seeds.forEach((sd, i) => { const d = Math.hypot(e.ctr[0] - sd.ctr[0], e.ctr[1] - sd.ctr[1], e.ctr[2] - sd.ctr[2]); if (d < bd){ bd = d; bi = i; } }); HL[bi].parts.push(e); HL[bi].d = Math.max(HL[bi].d, bd + e.d / 2); }
  const hOrder = HL.map(h => [R() / (0.3 + h.d + (h.ctr[1] / H) * 0.4), h]).sort((a, b) => a[0] - b[0]).map(x => x[1]), lOrder = leaves.map(e => [R() / (0.2 + e.d), e]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
  const run = (ph, pl) => { const out = { P:[], C:[], I:[] }, kh = Math.max(Math.min(3, hOrder.length), Math.round(hOrder.length * ph)), kl = Math.max(6, Math.round(lOrder.length * pl)), sh = Math.min(1.3, Math.pow(kh / hOrder.length, -0.36)), sl = Math.min(1.5, Math.pow(kl / lOrder.length, -0.45));
    const kept = hOrder.slice(0, kh);
    for (const h of kept) for (const e of h.parts){ const f = e.n <= 12 ? flat(m, e) : null; if (f) emitRaw(out, f, sh, h.ctr); else emit(out, m, slim(m, e.idx, 0.45, 8), sh, h.ctr); }
    /* cuống: chỉ giữ cuống nằm ngay dưới một bông còn lại */
    for (const e of stems){ if (kept.some(h => Math.hypot(h.ctr[0] - e.ctr[0], h.ctr[2] - e.ctr[2]) < 0.05 + h.d * 0.5 && h.ctr[1] > e.ctr[1])) emit(out, m, slim(m, e.idx, 0.4, 6), 1, e.ctr); }
    for (let i = 0; i < kl; i++){ const e = lOrder[i], f = flat(m, e), a = [e.ctr[0], e.mn[1], e.ctr[2]]; if (f) emitRaw(out, f, sl, a); else emit(out, m, slim(m, e.idx, 0.6, 4), sl, a); }
    return out; };
  /* giảm dần cho tới khi đạt số tam giác mong muốn: bớt lá trước (còn 45%), rồi mới bớt bông */
  let best = null; for (let k = 0; k <= 24; k++){ const pl = Math.max(0.45, 1 - k * 0.07), ph = k <= 8 ? 1 : Math.max(0.35, 1 - (k - 8) * 0.045); best = run(ph, pl); best.info = { heads:HL.length, leaves:leaves.length, stems:stems.length, ph:+ph.toFixed(2), pl:+pl.toFixed(2) }; if (best.I.length / 3 <= T) break; }
  best.src = m.I.length / 3; return best;
}
const W = new GlbWriter('DalatEvent tools/mau3d/build_cayhoa.mjs', [{ name:'cayhoa', pbrMetallicRoughness:{ baseColorFactor:[1, 1, 1, 1], metallicFactor:0, roughnessFactor:0.85 }, doubleSided:true }]);
const report = [];
for (const [dir, pre, fn, TT] of [['cay', 'c', buildTree, TREE_T], ['hoa', 'h', buildBloom, BLOOM_T]]){
  const files = fs.readdirSync(path.join(HERE, 'src', dir)).filter(f => /^\d\d_.*\.glb$/.test(f)).sort(); if (files.length !== 10) throw new Error('cần đủ 10 tệp trong src/' + dir);
  files.forEach((f, i) => { const o = (pre === 'c' && i >= 7 ? buildBloom : fn)(path.join(HERE, 'src', dir, f), TT[i], 1000 + i * 77 + (pre === 'h' ? 5000 : 0)), s = shade(new Float32Array(o.P), new Float32Array(o.C), new Uint32Array(o.I), pre === 'h' ? 50 : 40);
    const my = Math.max(...s.pos.filter((_, k) => k % 3 === 1)), name = pre + String(i + 1).padStart(2, '0');
    W.node(name, [{ e:s, material:0 }], { file:f, h:+my.toFixed(3) }); report.push([name, f, o.src, s.idx.length / 3, s.pos.length / 3, JSON.stringify(o.info)]); });
}
const bytes = W.write(path.join(OUT, 'cayhoa.glb'));
for (const r of report) console.log(r[0], r[1].padEnd(22), String(r[2]).padStart(6), '→', String(r[3]).padStart(5), 'tam giác,', String(r[4]).padStart(5), 'đỉnh', r[5]);
console.log('cayhoa.glb', bytes, 'byte');
