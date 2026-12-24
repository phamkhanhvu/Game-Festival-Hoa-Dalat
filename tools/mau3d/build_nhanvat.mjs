// build_nhanvat.mjs — nén 10 nhân vật có khung xương (src/nhanvat/NN_*_Rig.glb, mỗi nhân vật 9–33 nghìn tam giác) thành một tệp nhanvat.glb.
// Chạy:  cd tools/mau3d && npm i && node build_nhanvat.mjs [thư mục ra, mặc định là gốc repo]      (thêm CHI_TIET=1 để in số tam giác từng phần)
//
// Mẫu gốc: mỗi nhân vật một khung 20 xương (Root, Hips, Spine, Chest, Neck, Head, hai bên Shoulder, UpperArm, Forearm, Hand, Thigh, Shin, Foot), 4 lưới tô màu theo đỉnh
// (Arms, Head, Outfit, Props) và hai đoạn chuyển động Idle (3 giây), Walk (1 giây, đi tại chỗ). Nhân vật quay mặt về +Z, chân ở Y = 0, cao khoảng 1,9–2 m.
// Bản nén:
//   - mỗi nhân vật là một nút gốc nvNN (NN = 01…10) gồm cây xương nvNN_<tên xương> và MỘT lưới gắn xương nvNN_mesh (gộp 4 lưới gốc, tô màu theo đỉnh);
//   - bớt mặt từng khối rời theo phần: đầu giữ nhiều nhất (mặt, tóc, mũ), tay, áo quần và đạo cụ bớt mạnh hơn; khối tròn nhỏ của đạo cụ (bông hoa, quả dâu) thay bằng khối tám mặt;
//     mỗi phần mạnh tay dần cho tới khi không quá số tam giác đặt trước (BUDGET). Đỉnh giữ nguyên xương và trọng số gốc (bớt mặt không dời đỉnh);
//   - toạ độ đỉnh để nguyên số thực (lưới gắn xương không dùng phép co giãn của nút), pháp tuyến 8 bit, màu 8 bit, trọng số 8 bit (tổng đúng 255);
//   - chuyển động: chỉ giữ các kênh thật sự đổi theo thời gian (Idle: Spine, Chest, Neck, Head; Walk: thêm Hips, chân và tay tự do), Idle lấy thưa còn 1/3 số khoá.
//     Tên đoạn: nvNN_Idle, nvNN_Walk.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { MeshoptSimplifier } from 'meshoptimizer';
import { readGlb, accessor, components, shade, frame, GlbWriter } from './glbkit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url)), OUT = path.resolve(process.argv[2] || path.join(HERE, '..', '..'));
/* số tam giác tối đa cho từng phần của một nhân vật: đầu (mặt, tóc, mũ) được giữ nhiều nhất */
const BUDGET = { Head:2000, Arms:360, Outfit:600, Props:440 };
await MeshoptSimplifier.ready;
const files = fs.readdirSync(path.join(HERE, 'src', 'nhanvat')).filter(f => /^\d\d_.*\.glb$/.test(f)).sort(); if (files.length !== 10) throw new Error('cần đủ 10 tệp trong src/nhanvat');
const NAMES = ['Chủ quán cà phê', 'Cô gái bán hoa', 'Nông dân trồng dâu', 'Du khách', 'Nghệ sĩ acoustic', 'Cô bán bánh mì', 'Anh giao hàng', 'Nữ họa sĩ', 'Hướng dẫn viên', 'MC Festival Hoa'];
const san = s => s.replace(/[^A-Za-z0-9_]/g, '');

/* gộp đỉnh trùng vị trí, màu, xương và trọng số */
function weldSkin(P, C, J, Wt, I){
  const map = new Map(), n = P.length / 3, remap = new Uint32Array(n), o = { P:[], C:[], J:[], W:[] };
  for (let i = 0; i < n; i++){
    let k = Math.round(P[i * 3] * 2e4) + ',' + Math.round(P[i * 3 + 1] * 2e4) + ',' + Math.round(P[i * 3 + 2] * 2e4) + '|' + Math.round(C[i * 3] * 64) + ',' + Math.round(C[i * 3 + 1] * 64) + ',' + Math.round(C[i * 3 + 2] * 64) + '|';
    for (let c = 0; c < 4; c++) if (Wt[i * 4 + c] > 0.004) k += J[i * 4 + c] + ':' + Math.round(Wt[i * 4 + c] * 50) + ',';
    let j = map.get(k); if (j === undefined){ j = o.P.length / 3; map.set(k, j); o.P.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); o.C.push(C[i * 3], C[i * 3 + 1], C[i * 3 + 2]); for (let c = 0; c < 4; c++){ o.J.push(J[i * 4 + c]); o.W.push(Wt[i * 4 + c]); } }
    remap[i] = j; }
  const T = []; for (let t = 0; t < I.length; t += 3){ const a = remap[I[t]], b = remap[I[t + 1]], c = remap[I[t + 2]]; if (a !== b && b !== c && a !== c) T.push(a, b, c); }
  return { P:new Float32Array(o.P), C:new Float32Array(o.C), J:o.J, W:o.W, I:new Uint32Array(T) };
}
/* bớt mặt một phần của nhân vật; trả về các đỉnh và tam giác mới (đỉnh kèm màu, xương, trọng số) */
function slimPart(m, part, K, st, thin){
  const out = { P:[], C:[], J:[], W:[], I:[] }, base = { Head:0.42, Arms:0.42, Outfit:0.4, Props:0.34 }[part] || 0.4;
  const vert = v => { out.P.push(m.P[v * 3], m.P[v * 3 + 1], m.P[v * 3 + 2]); out.C.push(m.C[v * 3], m.C[v * 3 + 1], m.C[v * 3 + 2]); for (let c = 0; c < 4; c++){ out.J.push(m.J[v * 4 + c]); out.W.push(m.W[v * 4 + c]); } return out.P.length / 3 - 1; };
  const keep = idx => { const map = new Map(); for (const v of idx){ let n = map.get(v); if (n === undefined){ n = vert(v); map.set(v, n); } out.I.push(n); } };
  for (const e of components(m.P, m.I)){
    const n = e.idx.length / 3; st.src += n;
    if (n <= 8){ keep(e.idx); st.out += n; continue; }
    const F = frame(m.P, e.idx), d = Math.hypot(F.w[0], F.w[1], F.w[2]);
    /* bó hoa, giỏ đầy quá nhiều khối nhỏ: bỏ bớt cách quãng (thin = phần giữ lại) */
    if (thin < 1 && d < 0.14){ st.small = (st.small || 0) + 1; if (Math.floor(st.small * thin) === Math.floor((st.small - 1) * thin)) continue; }
    /* đạo cụ: khối tròn nhỏ (bông hoa, quả dâu, nút, hạt) thành khối tám mặt; lấy màu, xương của đỉnh đầu tiên */
    if (part === 'Props' && n >= 16 && F.nv <= 70 && F.rmin > 0.72 && F.rmax < 1.28 && F.w[2] > 0.35 * F.w[0] && d < (K > 1.6 ? 0.2 : 0.12)){
      const v0 = e.idx[0], h = F.w.map(v => v / 2), b = out.P.length / 3;
      for (const [a, b2, c] of [[h[0], 0, 0], [-h[0], 0, 0], [0, h[1], 0], [0, -h[1], 0], [0, 0, h[2]], [0, 0, -h[2]]]){
        out.P.push(F.o[0] + F.ax[0][0] * a + F.ax[1][0] * b2 + F.ax[2][0] * c, F.o[1] + F.ax[0][1] * a + F.ax[1][1] * b2 + F.ax[2][1] * c, F.o[2] + F.ax[0][2] * a + F.ax[1][2] * b2 + F.ax[2][2] * c);
        out.C.push(m.C[v0 * 3], m.C[v0 * 3 + 1], m.C[v0 * 3 + 2]); for (let k = 0; k < 4; k++){ out.J.push(m.J[v0 * 4 + k]); out.W.push(m.W[v0 * 4 + k]); } }
      for (const t of [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]) out.I.push(b + t[0], b + t[1], b + t[2]);
      st.out += 8; continue; }
    const target = Math.max(8, Math.round(n * base / K)), err = (part === 'Head' ? 0.004 : 0.007) * K;
    const [si] = MeshoptSimplifier.simplify(new Uint32Array(e.idx), m.P, 3, target * 3, err, ['ErrorAbsolute']), o2 = si.length >= 12 ? si : e.idx;
    keep(o2); st.out += o2.length / 3;
  }
  return out;
}
function build(f){
  const g = readGlb(path.join(HERE, 'src', 'nhanvat', f)), J = g.json, skin = J.skins[0], stat = {};
  const all = { pos:[], nrm:[], col:[], jnt:[], wgt:[], idx:[] };
  J.nodes.forEach(nd => { if (nd.mesh === undefined) return; if (nd.translation || nd.rotation || nd.scale || nd.matrix) throw new Error(f + ': lưới ' + nd.name + ' có phép biến đổi riêng');
    for (const pr of J.meshes[nd.mesh].primitives){ const A = pr.attributes;
      const m = weldSkin(accessor(g, A.POSITION), accessor(g, A.COLOR_0, true), accessor(g, A.JOINTS_0), accessor(g, A.WEIGHTS_0, true), accessor(g, pr.indices));
      /* váy, áo dài nhiều mặt hơn quần áo thường: cho thêm tới 900 tam giác để tà áo không bị thủng */
      const lim = nd.name === 'Outfit' ? Math.max(BUDGET.Outfit, Math.min(900, Math.round(m.I.length / 3 * 0.3))) : BUDGET[nd.name] || 500;
      let K = 1, thin = 1, sl = null, st = null; for (let pass = 0; pass < 14; pass++){ st = { src:0, out:0, K, thin }; sl = slimPart(m, nd.name, K, st, thin); if (st.out <= lim) break; if (K < 5) K *= Math.min(1.5, Math.max(1.1, st.out / lim)); else thin *= Math.max(0.6, Math.min(0.92, lim / st.out)); }
      stat[nd.name] = st;
      /* góc gãy 75°: khối tám mặt, tóc, mũ được tô bóng mượt (ít đỉnh); hộp, cạnh vuông vẫn sắc */
      const s = shade(new Float32Array(sl.P), new Float32Array(sl.C), new Uint32Array(sl.I), 75), b = all.pos.length / 3;
      for (let i = 0; i < s.pos.length; i++){ all.pos.push(s.pos[i]); all.nrm.push(s.nrm[i]); all.col.push(s.col[i]); }
      for (const v of s.src) for (let c = 0; c < 4; c++){ all.jnt.push(sl.J[v * 4 + c]); all.wgt.push(sl.W[v * 4 + c]); }
      for (const i of s.idx) all.idx.push(b + i); } });
  return { g, J, skin, all, stat, tris:all.idx.length / 3 };
}

const W = new GlbWriter('DalatEvent tools/mau3d/build_nhanvat.mjs', [{ name:'nhanvat', pbrMetallicRoughness:{ baseColorFactor:[1, 1, 1, 1], metallicFactor:0, roughnessFactor:0.85 }, doubleSided:true }]), G = W.J;
G.skins = []; G.animations = [];
files.forEach((f, fi) => {
  const r = build(f);
  const { g, J, skin, all } = r, id = 'nv' + String(fi + 1).padStart(2, '0'), n = all.pos.length / 3;
  /* ----- lưới ----- */
  const pb = Buffer.alloc(n * 12), nb = Buffer.alloc(n * 4), cb = Buffer.alloc(n * 4), jb = Buffer.alloc(n * 4), wb = Buffer.alloc(n * 4), mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (let i = 0; i < n; i++){
    for (let c = 0; c < 3; c++){ const v = all.pos[i * 3 + c]; pb.writeFloatLE(v, i * 12 + c * 4); const vf = Math.fround(v); if (vf < mn[c]) mn[c] = vf; if (vf > mx[c]) mx[c] = vf;
      nb.writeInt8(Math.max(-127, Math.min(127, Math.round(all.nrm[i * 3 + c] * 127))), i * 4 + c); cb[i * 4 + c] = Math.max(0, Math.min(255, Math.round(all.col[i * 3 + c] * 255))); }
    cb[i * 4 + 3] = 255;
    /* trọng số 8 bit, tổng đúng 255: phần dư dồn vào xương nặng nhất; xương có trọng số 0 ghi chỉ số 0 */
    const w = [0, 1, 2, 3].map(c => all.wgt[i * 4 + c]), sum = w[0] + w[1] + w[2] + w[3] || 1, q = w.map(v => Math.round(v / sum * 255)); let big = 0; for (let c = 1; c < 4; c++) if (q[c] > q[big]) big = c; q[big] += 255 - (q[0] + q[1] + q[2] + q[3]);
    for (let c = 0; c < 4; c++){ wb[i * 4 + c] = q[c]; jb[i * 4 + c] = q[c] ? all.jnt[i * 4 + c] : 0; } }
  const ib = Buffer.alloc(all.idx.length * 2); all.idx.forEach((v, i) => ib.writeUInt16LE(v, i * 2)); if (n > 65535) throw new Error(f + ': quá nhiều đỉnh');
  const prim = { attributes:{
    POSITION:W.acc({ bufferView:W.view(pb, 34962, 12), componentType:5126, count:n, type:'VEC3', min:mn, max:mx }), NORMAL:W.acc({ bufferView:W.view(nb, 34962, 4), componentType:5120, normalized:true, count:n, type:'VEC3' }),
    COLOR_0:W.acc({ bufferView:W.view(cb, 34962, 4), componentType:5121, normalized:true, count:n, type:'VEC4' }), JOINTS_0:W.acc({ bufferView:W.view(jb, 34962, 4), componentType:5121, count:n, type:'VEC4' }),
    WEIGHTS_0:W.acc({ bufferView:W.view(wb, 34962, 4), componentType:5121, normalized:true, count:n, type:'VEC4' }) }, indices:W.acc({ bufferView:W.view(ib, 34963), componentType:5123, count:all.idx.length, type:'SCALAR' }), material:0 };
  G.meshes.push({ name:id + '_mesh', primitives:[prim] });
  /* ----- cây xương ----- */
  const first = G.nodes.length, nodeOf = new Map(); skin.joints.forEach((ji, k) => nodeOf.set(ji, first + k));
  skin.joints.forEach(ji => { const s = J.nodes[ji], o = { name:id + '_' + san(s.name) }; for (const k of ['translation', 'rotation', 'scale']) if (s[k]) o[k] = s[k].map(v => +v.toFixed(6)); const ch = (s.children || []).filter(c => nodeOf.has(c)).map(c => nodeOf.get(c)); if (ch.length) o.children = ch; G.nodes.push(o); });
  const isChild = new Set(); skin.joints.forEach(ji => (J.nodes[ji].children || []).forEach(c => isChild.add(c))); const roots = skin.joints.filter(ji => !isChild.has(ji)).map(ji => nodeOf.get(ji)); if (roots.length !== 1) throw new Error(f + ': khung xương phải có một gốc');
  const ibm = accessor(g, skin.inverseBindMatrices), ibb = Buffer.alloc(ibm.length * 4); ibm.forEach((v, i) => ibb.writeFloatLE(v, i * 4));
  G.skins.push({ name:id, joints:skin.joints.map(ji => nodeOf.get(ji)), skeleton:roots[0], inverseBindMatrices:W.acc({ bufferView:W.view(ibb), componentType:5126, count:skin.joints.length, type:'MAT4' }) });
  G.nodes.push({ name:id + '_mesh', mesh:G.meshes.length - 1, skin:G.skins.length - 1 });
  G.nodes.push({ name:id, children:[roots[0], G.nodes.length - 1], extras:{ name:NAMES[fi], file:f, tris:r.tris, height:+mx[1].toFixed(2) } });
  G.scenes[0].nodes.push(G.nodes.length - 1);
  /* ----- chuyển động ----- */
  for (const a of J.animations){ const step = a.name === 'Idle' ? 3 : 1, an = { name:id + '_' + a.name, channels:[], samplers:[] }, tcache = new Map();
    for (const ch of a.channels){ if (!nodeOf.has(ch.target.node)) continue; const s = a.samplers[ch.sampler], t = accessor(g, s.input), v = accessor(g, s.output), nc = ch.target.path === 'rotation' ? 4 : 3; if (t.length <= 2) continue;
      let vary = 0; for (let i = nc; i < v.length; i++) vary = Math.max(vary, Math.abs(v[i] - v[i % nc])); if (vary < 1e-4) continue;
      const ks = []; for (let i = 0; i < t.length; i += step) ks.push(i); if (ks[ks.length - 1] !== t.length - 1) ks.push(t.length - 1);
      const key = ks.join(','); let ta = tcache.get(key); if (ta === undefined){ const tb = Buffer.alloc(ks.length * 4); ks.forEach((i, k) => tb.writeFloatLE(t[i] - t[0], k * 4)); ta = W.acc({ bufferView:W.view(tb), componentType:5126, count:ks.length, type:'SCALAR', min:[0], max:[Math.fround(t[ks[ks.length - 1]] - t[0])] }); tcache.set(key, ta); }
      const vb = Buffer.alloc(ks.length * nc * 4); ks.forEach((i, k) => { for (let c = 0; c < nc; c++) vb.writeFloatLE(v[i * nc + c], (k * nc + c) * 4); });
      an.samplers.push({ input:ta, output:W.acc({ bufferView:W.view(vb), componentType:5126, count:ks.length, type:nc === 4 ? 'VEC4' : 'VEC3' }), interpolation:'LINEAR' }); an.channels.push({ sampler:an.samplers.length - 1, target:{ node:nodeOf.get(ch.target.node), path:ch.target.path } }); }
    if (an.channels.length) G.animations.push(an); }
  if (process.env.CHI_TIET) console.log('   ', Object.entries(r.stat).map(([k, v]) => k + ' ' + v.src + '→' + v.out + ' (K=' + v.K.toFixed(1) + (v.thin < 1 ? ', giữ ' + Math.round(v.thin * 100) + '% khối nhỏ' : '') + ')').join('   '));
  console.log(id, NAMES[fi].padEnd(20), Object.values(r.stat).reduce((s, v) => s + v.src, 0), '→', r.tris, 'tam giác,', n, 'đỉnh');
});
const bytes = W.write(path.join(OUT, 'nhanvat.glb'));
console.log('nhanvat.glb', bytes, 'byte,', G.animations.length, 'đoạn chuyển động');
