// build_anmai.mjs — nén An và Mai (src/anmai/{An,Mai}_{1,2,3}.glb, mỗi mẫu 50–65 nghìn tam giác) thành anmai.bin cho nv.js (NV.loadAM).
// Chạy:  cd tools/mau3d && node build_anmai.mjs [tệp ra, mặc định ../../anmai.bin]
// Gói gốc của chủ dự án (27.12.2026, "KIOT DALATEVENT • AN VÀ MAI • ĐỨNG NGHỈ VÀ ĐI BỘ"): khung 17 xương, 4 đoạn Idle, Start, Walk, Stop lấy mẫu 60 Hz, mặt quay +Z, chân ở Y = 0.
// Bản nén: mỗi bộ đồ một khối dữ liệu, ghi rõ khoảng đỉnh của từng món (tóc, áo, quần váy, giày, phụ kiện) để ghép rời; bớt mặt theo phần (BUDGET), giữ nguyên đỉnh, pháp tuyến, màu, xương của đỉnh còn lại; mọi cỡ nhân SCALE cho hông ngang bộ nhân vật cũ (để ngồi xe, thuyền vừa chỗ).
//   Giữ hai đoạn Idle (15 khung/giây) và Walk (30 khung/giây); Start, Stop không dùng vì game trộn Idle và Walk trong 0,16 giây như bản HTML xem thử. Váy dài của Mai_1 giữ morph (delta 16 bit).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { MeshoptSimplifier } from 'meshoptimizer';
import { readGlb, accessor } from './glbkit.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url)), OUT = path.resolve(process.argv[2] || path.join(HERE, '..', '..', 'anmai.bin')), SCALE = +(process.env.SCALE || 0.93);
const BUDGET = { Face:5200, Base_Hair:500, Hair:2700, Hands:260, Neck:90, Top:1000, Sleeve:900, Bottom:900, Legs:600, Shoes:640, Acc:900 };
const SKIRT = { An1:['Top'], Mai1:['Bottom'], Mai2:['Bottom'] }, STEP = 0.1;   /* STEP: chẻ tam giác quần, váy cao hơn mức này (mẫu gốc ống quần chỉ có vòng đỉnh ở hai đầu, gối không gập được) */
await MeshoptSimplifier.ready; MeshoptSimplifier.useExperimentalFeatures = true;
const FPS = { Idle:15, Walk:30 }, chunks = []; let off = 0;
const put = ta => { const b = Buffer.from(ta.buffer, ta.byteOffset, ta.byteLength), o = off; chunks.push(b); off += b.length; const p = (4 - off % 4) % 4; if (p){ chunks.push(Buffer.alloc(p)); off += p; } return o; };
const head = { v:1, scale:SCALE, models:[], chars:{} };
/* lấy mẫu một kênh (LINEAR) tại thời điểm t */
function samp(T, V, n, t){ let i = 0; while (i < T.length - 2 && T[i + 1] <= t) i++; const k = Math.max(0, Math.min(1, (t - T[i]) / (T[i + 1] - T[i] || 1))), o = []; let sg = 1;
  if (n === 4){ let d = 0; for (let c = 0; c < 4; c++) d += V[i * 4 + c] * V[i * 4 + 4 + c]; if (d < 0) sg = -1; }
  for (let c = 0; c < n; c++) o.push(V[i * n + c] * (1 - k) + sg * V[(i + 1) * n + c] * k); if (n === 4){ const l = Math.hypot(...o); return o.map(v => v / l); } return o; }
for (const who of ['An', 'Mai']) for (const no of [1, 2, 3]){
  const g = readGlb(path.join(HERE, 'src', 'anmai', who + '_' + no + '.glb')), J = g.json, sk = J.skins[0], NJ = sk.joints.length;
  const P = [], N = [], C = [], Ji = [], Jw = [], Ji2 = [], Jw2 = [], I = [], D = []; let src = 0, morph = false; const st = [], pieces = [];
  for (const nd of J.nodes){ if (nd.mesh === undefined) continue; if (no > 1 && nd.name.startsWith('Base_')) continue;   /* đầu, tay, cổ giống nhau ở ba bộ: chỉ cất một lần */
    const v0 = P.length / 3, i0 = I.length; const pr = J.meshes[nd.mesh].primitives[0], A = pr.attributes;
    const pos = Float32Array.from(accessor(g, A.POSITION)), nrm = accessor(g, A.NORMAL), col = accessor(g, A.COLOR_0, true), ji = accessor(g, A.JOINTS_0), jw = accessor(g, A.WEIGHTS_0, true), idx = Uint32Array.from(accessor(g, pr.indices)), dl = pr.targets ? accessor(g, pr.targets[0].POSITION) : null, n = pos.length / 3, cc = col.length / n;
    const part = nd.name.startsWith('Base_') ? (nd.name === 'Base_Hair' ? 'Base_Hair' : nd.name.slice(5)) : nd.name.split('_')[0], lim = Math.min(idx.length / 3, dl ? 2000 : BUDGET[part] || 400); src += idx.length / 3;
    const ext = { pos:Array.from(pos), nrm:Array.from(nrm), col:Array.from(col), ji:Array.from(ji), jw:Array.from(jw), dl:dl ? Array.from(dl) : null };
    /* chẻ đôi cạnh dài theo chiều cao; đỉnh giữa lấy trung bình hai đầu, cùng cạnh thì dùng chung đỉnh */
    function split(tr){ const mid = new Map(), T = [], Q = []; for (let i = 0; i < tr.length; i += 3) Q.push([tr[i], tr[i + 1], tr[i + 2]]);
      const m2 = (a, b) => { const k = a < b ? a + '_' + b : b + '_' + a; let m = mid.get(k); if (m !== undefined) return m; m = ext.pos.length / 3; mid.set(k, m); for (const [n0, w] of [['pos', 3], ['nrm', 3], ['col', cc], ['dl', 3]]) if (ext[n0]) for (let c = 0; c < w; c++) ext[n0].push((ext[n0][a * w + c] + ext[n0][b * w + c]) / 2);
        const W = {}; for (const v of [a, b]) for (let c = 0; c < 4; c++){ const w = ext.jw[v * 4 + c]; if (w) W[ext.ji[v * 4 + c]] = (W[ext.ji[v * 4 + c]] || 0) + w / 2; } const o = Object.entries(W).sort((p, q) => q[1] - p[1]).slice(0, 4); while (o.length < 4) o.push([0, 0]); o.forEach(e => { ext.ji.push(+e[0]); ext.jw.push(e[1]); }); return m; };
      while (Q.length){ const t = Q.pop(), y = t.map(v => ext.pos[v * 3 + 1]), d = [0, 1, 2].map(i => Math.abs(y[i] - y[(i + 1) % 3])), e = d.indexOf(Math.max(...d)); if (d[e] <= STEP || Math.min(...y) > 0.88){ T.push(...t); continue; } const a = t[e], b = t[(e + 1) % 3], c = t[(e + 2) % 3], m = m2(a, b); Q.push([a, m, c], [m, b, c]); }
      return T; }
    /* thuộc tính giữ khi bớt mặt: pháp tuyến, màu, trọng số xương (không có thì gối, khuỷu mất vòng đỉnh, chân tay không gập được) */
    const NA = 6 + NJ, at = new Float32Array(n * NA); for (let i = 0; i < n; i++){ for (let c = 0; c < 4; c++) at[i * NA + 6 + ji[i * 4 + c]] += jw[i * 4 + c]; for (let c = 0; c < 3; c++){ at[i * NA + c] = nrm[i * 3 + c]; at[i * NA + 3 + c] = Math.sqrt(col[i * cc + c]); } }
    let out = idx; if (idx.length / 3 > lim){ let e = 0.03; [out] = MeshoptSimplifier.simplifyWithAttributes(idx, pos, 3, at, NA, [0.25, 0.25, 0.25, 1.6, 1.6, 1.6, ...new Array(NJ).fill(0.6)], null, lim * 3, 1, []); }
    if (part === 'Legs' || (SKIRT[who + no] || []).includes(part)) out = split(out);
    st.push(part + ' ' + idx.length / 3 + '→' + out.length / 3);
    const map = new Map(); for (const v of out){ let m = map.get(v); if (m === undefined){ m = P.length / 3; map.set(v, m); for (let c = 0; c < 3; c++){ P.push(ext.pos[v * 3 + c] * SCALE); N.push(ext.nrm[v * 3 + c]); C.push(ext.col[v * cc + c]); D.push(dl ? ext.dl[v * 3 + c] * SCALE : 0); } for (let c = 0; c < 4; c++){ Ji.push(ext.ji[v * 4 + c]); Jw.push(ext.jw[v * 4 + c]); } skirt(part, ext.pos[v * 3], ext.pos[v * 3 + 1], ext.ji, ext.jw, v, Ji2, Jw2); if (part === 'Legs') for (let c = 4; c; c--){ Ji[Ji.length - c] = Ji2[Ji2.length - c]; Jw[Jw.length - c] = Jw2[Jw2.length - c]; } } I.push(m); }
    pieces.push([nd.name.startsWith('Base_') ? 'base' : { Hair:'hair', Top:'top', Sleeve:'top', Bottom:'bottom', Legs:'bottom', Shoes:'shoes', Acc:'acc' }[part], v0, P.length / 3, i0, I.length]);
    if (dl) morph = true; }
  /* bộ trọng số thứ hai cho váy, tạp dề: vạt dưới hông bám theo đùi và ống chân, dùng khi chạy, nhảy, ngồi xe (Idle, Walk vẫn dùng trọng số gốc) */
  function skirt(part, x, y, ji, jw, v, A, B){
    const leg = part === 'Legs' && y > 0.2 && y < 0.8, top = 0.88;
    if (!leg && (!SKIRT[who + no] || !SKIRT[who + no].includes(part) || y > top)){ for (let c = 0; c < 4; c++){ A.push(ji[v * 4 + c]); B.push(jw[v * 4 + c]); } return; }
    const ss = (a, b, t) => { t = Math.max(0, Math.min(1, (t - a) / (b - a))); return t * t * (3 - 2 * t); }, bn = k => sk.joints.findIndex(j => J.nodes[j].name === k), L = ss(-0.13, 0.13, x), th = 1 - ss(top - 0.13, top, y), sh = 1 - ss(0.36, 0.52, y);
    if (leg){ const k = 1 - ss(0.4, 0.56, y), z = x > 0 ? '.L' : '.R'; A.push(bn('Thigh' + z), bn('Shin' + z), 0, 0); B.push(1 - k, k, 0, 0); return; }   /* ống quần gập ở gối */
    if (sh > 0){ A.push(bn('Thigh.L'), bn('Thigh.R'), bn('Shin.L'), bn('Shin.R')); B.push(L * (1 - sh), (1 - L) * (1 - sh), L * sh, (1 - L) * sh); } else { A.push(bn('Hips'), bn('Thigh.L'), bn('Thigh.R'), 0); B.push(1 - th, L * th, (1 - L) * th, 0); }
  }
  const n = P.length / 3, mn = [0, 1, 2].map(c => { let m = 1e9; for (let i = c; i < P.length; i += 3) m = Math.min(m, P[i]); return m; }), sz = [0, 1, 2].map(c => { let m = -1e9; for (let i = c; i < P.length; i += 3) m = Math.max(m, P[i]); return m - mn[c]; });
  const wq = Jw => { const w8 = new Uint8Array(n * 4); for (let i = 0; i < n; i++){ const s = Jw[i * 4] + Jw[i * 4 + 1] + Jw[i * 4 + 2] + Jw[i * 4 + 3], a = [0, 1, 2, 3].map(c => Math.round(Jw[i * 4 + c] / s * 255)); a[a.indexOf(Math.max(...a))] += 255 - (a[0] + a[1] + a[2] + a[3]); w8.set(a, i * 4); } return w8; };
  const M = { id:who.toLowerCase() + no, who, n, tri:I.length / 3, min:mn, size:sz, pos:put(Uint16Array.from(P, (v, i) => Math.round((v - mn[i % 3]) / sz[i % 3] * 65535))), nrm:put(Int8Array.from(N, v => Math.max(-127, Math.min(127, Math.round(v * 127))))), col:put(Uint16Array.from(C, v => Math.max(0, Math.min(65535, Math.round(v * 65535))))), ji:put(Uint8Array.from(Ji)), jw:put(wq(Jw)), idx:put(Uint16Array.from(I)) };
  M.pieces = pieces;   /* món rời: [ô, đỉnh đầu, đỉnh cuối, chỉ số đầu, chỉ số cuối]; nv.js ghép tuỳ ý giữa ba bộ */
  if (who + no === 'An1') M.fit = 1;   /* tạp dề: đi bộ cũng dùng trọng số thứ hai, không thì đùi đâm xuyên vạt trước */
  { M.ji2 = put(Uint8Array.from(Ji2)); M.jw2 = put(wq(Jw2)); }
  if (morph){ let m = 0; for (const v of D) m = Math.max(m, Math.abs(v)); M.dk = m; M.delta = put(Int16Array.from(D, v => Math.round(v / m * 32767))); }
  /* khung xương và chuyển động: theo thứ tự khớp của skin (cha đứng trước con) */
  const par = sk.joints.map(j => sk.joints.findIndex(p => (J.nodes[p].children || []).includes(j))), names = sk.joints.map(j => J.nodes[j].name), ibm = accessor(g, sk.inverseBindMatrices);
  par.forEach((p, i) => { if (p >= i) throw new Error('khớp cha phải đứng trước con'); });
  const ib = Float32Array.from(ibm, (v, i) => i % 16 >= 12 && i % 16 < 15 ? v * SCALE : v), clips = {};
  for (const cn of ['Idle', 'Walk']){ const a = J.animations.find(x => x.name === cn), ch = a.channels.map(c => ({ node:c.target.node, path:c.target.path, T:accessor(g, a.samplers[c.sampler].input), V:accessor(g, a.samplers[c.sampler].output) })), dur = Math.max(...ch.map(c => c.T[c.T.length - 1])), nf = Math.round(dur * FPS[cn]), q = new Int16Array(nf * NJ * 4), t = new Float32Array(nf * NJ * 3), mo = new Float32Array(nf);
    for (let f = 0; f < nf; f++){ const tm = f / FPS[cn]; sk.joints.forEach((j, b) => { const nd = J.nodes[j], cr = ch.find(c => c.node === j && c.path === 'rotation'), ct = ch.find(c => c.node === j && c.path === 'translation'); const r = cr ? samp(cr.T, cr.V, 4, tm) : nd.rotation || [0, 0, 0, 1], tt = ct ? samp(ct.T, ct.V, 3, tm) : nd.translation || [0, 0, 0];
        for (let c = 0; c < 4; c++) q[(f * NJ + b) * 4 + c] = Math.round(r[c] * 32767); for (let c = 0; c < 3; c++) t[(f * NJ + b) * 3 + c] = tt[c] * SCALE; }); const cw = ch.find(c => c.path === 'weights'); if (cw) mo[f] = samp(cw.T, cw.V, 1, tm)[0]; }
    clips[cn] = { n:nf, fps:FPS[cn], q, t, mo:morph ? mo : null, dur, paths:[...new Set(ch.map(c => c.path))] }; }
  const C0 = head.chars[who]; if (!C0){ head.chars[who] = { bones:names, parent:par, ib:put(ib), clips:Object.fromEntries(Object.entries(clips).map(([k, c]) => [k, { n:c.n, fps:c.fps, q:put(c.q), t:put(c.t) }])), _q:clips }; }
  else for (const k in clips) for (let i = 0; i < clips[k].q.length; i++) if (Math.abs(clips[k].q[i] - C0._q[k].q[i]) > 60) throw new Error(M.id + ': chuyển động ' + k + ' khác bộ đầu');
  if (morph) M.mo = Object.fromEntries(Object.entries(clips).map(([k, c]) => [k, Array.from(c.mo, v => +v.toFixed(3))]));
  head.models.push(M); console.log(M.id, src, '→', M.tri, 'tam giác', n, 'đỉnh |', st.join(', '), morph ? 'morph ' + Math.min(...M.mo.Walk) + '..' + Math.max(...M.mo.Walk) : '', clips.Walk.paths.join('+'));
}
for (const k in head.chars) delete head.chars[k]._q;
let js = Buffer.from(JSON.stringify(head)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)]); const h8 = Buffer.alloc(8); h8.write('AM01', 0); h8.writeUInt32LE(js.length, 4);
fs.writeFileSync(OUT, Buffer.concat([h8, js, ...chunks])); console.log(OUT, fs.statSync(OUT).size, 'byte');
