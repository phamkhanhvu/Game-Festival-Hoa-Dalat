// glbkit.mjs — đọc GLB, gộp đỉnh, tô bóng theo góc gãy, ghi GLB nén (toạ độ 16 bit, pháp tuyến 8 bit, màu đỉnh 8 bit).
import fs from 'fs';

export function readGlb(file){
  const b = fs.readFileSync(file); let off = 12, json = null, bin = null;
  while (off < b.length){ const len = b.readUInt32LE(off), type = b.readUInt32LE(off + 4), ch = b.subarray(off + 8, off + 8 + len); off += 8 + len; if (type === 0x4E4F534A) json = JSON.parse(ch.toString('utf8')); else if (type === 0x004E4942) bin = ch; }
  return { json, bin };
}
const NUM = { SCALAR:1, VEC2:2, VEC3:3, VEC4:4, MAT4:16 };
const TYP = { 5126:[Float32Array, 'getFloat32'], 5123:[Uint16Array, 'getUint16'], 5125:[Uint32Array, 'getUint32'], 5121:[Uint8Array, 'getUint8'], 5120:[Int8Array, 'getInt8'], 5122:[Int16Array, 'getInt16'] };
/* đọc một accessor thành mảng số; norm = true thì đổi số nguyên chuẩn hoá về 0–1 */
export function accessor(g, i, norm){
  const a = g.json.accessors[i], bv = g.json.bufferViews[a.bufferView], n = NUM[a.type], [T, get] = TYP[a.componentType], bs = T.BYTES_PER_ELEMENT, stride = bv.byteStride || bs * n, base = (bv.byteOffset || 0) + (a.byteOffset || 0);
  const dv = new DataView(g.bin.buffer, g.bin.byteOffset, g.bin.byteLength), div = norm && a.normalized ? ({ 5121:255, 5123:65535, 5120:127, 5122:32767 })[a.componentType] : 0;
  const out = div ? new Float32Array(a.count * n) : new T(a.count * n);
  for (let k = 0; k < a.count; k++) for (let c = 0; c < n; c++){ const v = dv[get](base + k * stride + c * bs, true); out[k * n + c] = div ? v / div : v; }
  return out;
}
/* ma trận thế giới của từng nút (cột trước, như glTF) */
export function worldMatrices(json){
  const mul = (a, b) => { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++){ let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s; } return o; };
  const trs = n => { if (n.matrix) return n.matrix.slice(); const t = n.translation || [0, 0, 0], q = n.rotation || [0, 0, 0, 1], s = n.scale || [1, 1, 1], [x, y, z, w] = q;
    return [(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0, 2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0, 2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0, t[0], t[1], t[2], 1]; };
  const W = new Array(json.nodes.length), walk = (i, p) => { W[i] = p ? mul(p, trs(json.nodes[i])) : trs(json.nodes[i]); (json.nodes[i].children || []).forEach(c => walk(c, W[i])); };
  (json.scenes[json.scene || 0].nodes).forEach(i => walk(i, null)); return W;
}
export const xform = (m, x, y, z) => [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]];
/* gộp đỉnh trùng vị trí và màu; bỏ tam giác suy biến. Trả về P, C (rgb), I và bảng đổi chỉ số */
export function weld(P, C, I){
  const map = new Map(), n = P.length / 3, remap = new Uint32Array(n), U = [], UC = [];
  for (let i = 0; i < n; i++){ const k = Math.round(P[i * 3] * 2e4) + ',' + Math.round(P[i * 3 + 1] * 2e4) + ',' + Math.round(P[i * 3 + 2] * 2e4) + (C ? '|' + Math.round(C[i * 3] * 48) + ',' + Math.round(C[i * 3 + 1] * 48) + ',' + Math.round(C[i * 3 + 2] * 48) : '');
    let j = map.get(k); if (j === undefined){ j = U.length / 3; map.set(k, j); U.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); if (C) UC.push(C[i * 3], C[i * 3 + 1], C[i * 3 + 2]); } remap[i] = j; }
  const J = []; for (let t = 0; t < I.length; t += 3){ const a = remap[I[t]], b = remap[I[t + 1]], c = remap[I[t + 2]]; if (a !== b && b !== c && a !== c) J.push(a, b, c); }
  return { P:new Float32Array(U), C:C ? new Float32Array(UC) : null, I:new Uint32Array(J), remap };
}
/* các khối rời (liên thông theo đỉnh chung) */
export function components(P, I){
  const par = new Int32Array(P.length / 3).map((_, i) => i), find = x => { while (par[x] !== x){ par[x] = par[par[x]]; x = par[x]; } return x; };
  for (let t = 0; t < I.length; t += 3){ const a = find(I[t]); par[find(I[t + 1])] = a; par[find(I[t + 2])] = a; }
  const comp = new Map();
  for (let t = 0; t < I.length; t += 3){ const r = find(I[t]); let e = comp.get(r); if (!e){ e = { idx:[], mn:[1e9, 1e9, 1e9], mx:[-1e9, -1e9, -1e9] }; comp.set(r, e); }
    for (let k = 0; k < 3; k++){ const v = I[t + k]; e.idx.push(v); for (let c = 0; c < 3; c++){ const q = P[v * 3 + c]; if (q < e.mn[c]) e.mn[c] = q; if (q > e.mx[c]) e.mx[c] = q; } } }
  return [...comp.values()];
}
/* pháp tuyến theo góc gãy; giữ màu (và thuộc tính phụ extra[k] = { a:mảng, n:số phần tử }) của đỉnh gốc */
export function shade(P, C, I, creaseDeg, extra){
  const CREASE = Math.cos((creaseDeg || 40) * Math.PI / 180), nt = I.length / 3, FN = new Float32Array(nt * 3), FA = new Float32Array(nt), inc = new Map();
  for (let t = 0; t < nt; t++){
    const a = I[t * 3] * 3, b = I[t * 3 + 1] * 3, c = I[t * 3 + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz) || 1e-12; FN[t * 3] = nx / l; FN[t * 3 + 1] = ny / l; FN[t * 3 + 2] = nz / l; FA[t] = l;
    for (let k = 0; k < 3; k++){ const v = I[t * 3 + k]; (inc.get(v) || (inc.set(v, []), inc.get(v))).push(t); }
  }
  const pos = [], nrm = [], col = [], idx = [], src = [], seen = new Map();
  for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++){
    const v = I[t * 3 + k]; let sx = 0, sy = 0, sz = 0;
    for (const u of inc.get(v)){ if (FN[u * 3] * FN[t * 3] + FN[u * 3 + 1] * FN[t * 3 + 1] + FN[u * 3 + 2] * FN[t * 3 + 2] >= CREASE){ sx += FN[u * 3] * FA[u]; sy += FN[u * 3 + 1] * FA[u]; sz += FN[u * 3 + 2] * FA[u]; } }
    const l = Math.hypot(sx, sy, sz) || 1; sx /= l; sy /= l; sz /= l;
    const key = v + ':' + Math.round(sx * 60) + ',' + Math.round(sy * 60) + ',' + Math.round(sz * 60); let j = seen.get(key);
    if (j === undefined){ j = pos.length / 3; seen.set(key, j); pos.push(P[v * 3], P[v * 3 + 1], P[v * 3 + 2]); nrm.push(sx, sy, sz); if (C) col.push(C[v * 3], C[v * 3 + 1], C[v * 3 + 2]); src.push(v); }
    idx.push(j);
  }
  return { pos, nrm, col, idx, src };
}
/* trục chính của một khối (PCA): tâm c, ba trục ax (dài → ngắn), bề rộng w theo từng trục, tâm khung theo trục m */
export function frame(P, idx){
  const vs = [...new Set(idx)], c = [0, 0, 0]; for (const v of vs){ c[0] += P[v * 3]; c[1] += P[v * 3 + 1]; c[2] += P[v * 3 + 2]; } c.forEach((v, i) => c[i] = v / vs.length); const cov = [0, 0, 0, 0, 0, 0];
  for (const v of vs){ const x = P[v * 3] - c[0], y = P[v * 3 + 1] - c[1], z = P[v * 3 + 2] - c[2]; cov[0] += x * x; cov[1] += x * y; cov[2] += x * z; cov[3] += y * y; cov[4] += y * z; cov[5] += z * z; }
  let A = [[cov[0], cov[1], cov[2]], [cov[1], cov[3], cov[4]], [cov[2], cov[4], cov[5]]], V = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  for (let it = 0; it < 24; it++){ let p = 0, q = 1, mx = Math.abs(A[0][1]); if (Math.abs(A[0][2]) > mx){ mx = Math.abs(A[0][2]); p = 0; q = 2; } if (Math.abs(A[1][2]) > mx){ mx = Math.abs(A[1][2]); p = 1; q = 2; } if (mx < 1e-14) break;
    const th = 0.5 * Math.atan2(2 * A[p][q], A[q][q] - A[p][p]), cs = Math.cos(th), sn = Math.sin(th);
    for (let k = 0; k < 3; k++){ const akp = A[k][p], akq = A[k][q]; A[k][p] = cs * akp - sn * akq; A[k][q] = sn * akp + cs * akq; }
    for (let k = 0; k < 3; k++){ const apk = A[p][k], aqk = A[q][k]; A[p][k] = cs * apk - sn * aqk; A[q][k] = sn * apk + cs * aqk; }
    for (let k = 0; k < 3; k++){ const vkp = V[k][p], vkq = V[k][q]; V[k][p] = cs * vkp - sn * vkq; V[k][q] = sn * vkp + cs * vkq; } }
  const ax = [0, 1, 2].sort((a, b) => A[b][b] - A[a][a]).map(i => [V[0][i], V[1][i], V[2][i]]), w = [], m = [];
  ax.forEach(a => { let lo = 1e9, hi = -1e9; for (const v of vs){ const t = (P[v * 3] - c[0]) * a[0] + (P[v * 3 + 1] - c[1]) * a[1] + (P[v * 3 + 2] - c[2]) * a[2]; if (t < lo) lo = t; if (t > hi) hi = t; } w.push(hi - lo); m.push((hi + lo) / 2); });
  const o = [0, 1, 2].map(k => c[k] + ax[0][k] * m[0] + ax[1][k] * m[1] + ax[2][k] * m[2]);   /* tâm khung bao theo trục chính */
  let rmin = 1e9, rmax = 0; for (const v of vs){ let r = 0; for (let i = 0; i < 3; i++){ const t = ((P[v * 3] - o[0]) * ax[i][0] + (P[v * 3 + 1] - o[1]) * ax[i][1] + (P[v * 3 + 2] - o[2]) * ax[i][2]) / Math.max(1e-6, w[i] / 2); r += t * t; } r = Math.sqrt(r); if (r < rmin) rmin = r; if (r > rmax) rmax = r; }
  return { o, ax, w, nv:vs.length, rmin, rmax };
}
/* ----- ghi GLB ----- */
export class GlbWriter {
  constructor(generator, materials){ this.chunks = []; this.blen = 0;
    this.J = { asset:{ version:'2.0', generator }, extensionsUsed:['KHR_mesh_quantization'], extensionsRequired:['KHR_mesh_quantization'], scene:0, scenes:[{ nodes:[] }], nodes:[], meshes:[], accessors:[], bufferViews:[], buffers:[{ byteLength:0 }], materials }; }
  view(buf, target, stride){ const o = this.blen; this.chunks.push(buf); this.blen += buf.length; const p = ((this.blen + 3) & ~3) - this.blen; if (p){ this.chunks.push(Buffer.alloc(p)); this.blen += p; } const v = { buffer:0, byteOffset:o, byteLength:buf.length }; if (target) v.target = target; if (stride) v.byteStride = stride; this.J.bufferViews.push(v); return this.J.bufferViews.length - 1; }
  acc(o){ this.J.accessors.push(o); return this.J.accessors.length - 1; }
  /* e = { pos, nrm, col?, idx }; toạ độ nguyên 16 bit = (p - ctr) / half * 32767 */
  prim(e, material, ctr, half){
    const n = e.pos.length / 3, pb = Buffer.alloc(n * 8), nb = Buffer.alloc(n * 4), qmn = [32767, 32767, 32767], qmx = [-32767, -32767, -32767];
    for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++){ const q = Math.max(-32767, Math.min(32767, Math.round((e.pos[i * 3 + c] - ctr[c]) / half[c] * 32767))); pb.writeInt16LE(q, i * 8 + c * 2); if (q < qmn[c]) qmn[c] = q; if (q > qmx[c]) qmx[c] = q; nb.writeInt8(Math.max(-127, Math.min(127, Math.round(e.nrm[i * 3 + c] * 127))), i * 4 + c); }
    const at = { POSITION:this.acc({ bufferView:this.view(pb, 34962, 8), componentType:5122, normalized:true, count:n, type:'VEC3', min:qmn, max:qmx }), NORMAL:this.acc({ bufferView:this.view(nb, 34962, 4), componentType:5120, normalized:true, count:n, type:'VEC3' }) };
    if (e.col && e.col.length){ const cb = Buffer.alloc(n * 4); for (let i = 0; i < n; i++){ for (let c = 0; c < 3; c++) cb[i * 4 + c] = Math.max(0, Math.min(255, Math.round(e.col[i * 3 + c] * 255))); cb[i * 4 + 3] = 255; } at.COLOR_0 = this.acc({ bufferView:this.view(cb, 34962), componentType:5121, normalized:true, count:n, type:'VEC4' }); }
    if (e.uv && e.uv.length){ const ub = Buffer.alloc(n * 8); for (let i = 0; i < n * 2; i++) ub.writeFloatLE(e.uv[i], i * 4); at.TEXCOORD_0 = this.acc({ bufferView:this.view(ub, 34962, 8), componentType:5126, count:n, type:'VEC2' }); }
    const big = n > 65535, ib = Buffer.alloc(e.idx.length * (big ? 4 : 2)); e.idx.forEach((v, i) => big ? ib.writeUInt32LE(v, i * 4) : ib.writeUInt16LE(v, i * 2));
    return { attributes:at, indices:this.acc({ bufferView:this.view(ib, 34963), componentType:big ? 5125 : 5123, count:e.idx.length, type:'SCALAR' }), material };
  }
  /* nhúng một ảnh (PNG/JPEG) làm ảnh chất liệu; trả về chỉ số texture */
  image(buf, mimeType){ const J = this.J; J.images = J.images || []; J.textures = J.textures || []; J.samplers = J.samplers || [{ magFilter:9729, minFilter:9987, wrapS:33071, wrapT:33071 }];
    J.images.push({ bufferView:this.view(buf), mimeType }); J.textures.push({ sampler:0, source:J.images.length - 1 }); return J.textures.length - 1; }
  /* thêm một nút lưới; parts: [{ e, material }] dùng chung khung bao */
  node(name, parts, extras){
    const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
    for (const { e } of parts) for (let i = 0; i < e.pos.length; i++){ const c = i % 3; if (e.pos[i] < mn[c]) mn[c] = e.pos[i]; if (e.pos[i] > mx[c]) mx[c] = e.pos[i]; }
    const ctr = mn.map((v, c) => (v + mx[c]) / 2), half = mn.map((v, c) => Math.max(1e-6, (mx[c] - v) / 2));
    this.J.meshes.push({ name, primitives:parts.map(p => this.prim(p.e, p.material, ctr, half)) });
    this.J.nodes.push({ name, mesh:this.J.meshes.length - 1, translation:ctr.map(v => +v.toFixed(5)), scale:half.map(v => +v.toFixed(6)), extras:Object.assign({ size:{ min:mn.map(v => +v.toFixed(3)), max:mx.map(v => +v.toFixed(3)) } }, extras || {}) });
    this.J.scenes[0].nodes.push(this.J.nodes.length - 1); return this.J.nodes.length - 1;
  }
  write(file){
    this.J.buffers[0].byteLength = this.blen;
    let jb = Buffer.from(JSON.stringify(this.J), 'utf8'); if (jb.length % 4) jb = Buffer.concat([jb, Buffer.alloc(4 - jb.length % 4, 0x20)]);
    const bin = Buffer.concat(this.chunks, this.blen), head = Buffer.alloc(12), jh = Buffer.alloc(8), bh = Buffer.alloc(8);
    head.writeUInt32LE(0x46546C67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(12 + 8 + jb.length + 8 + bin.length, 8);
    jh.writeUInt32LE(jb.length, 0); jh.writeUInt32LE(0x4E4F534A, 4); bh.writeUInt32LE(bin.length, 0); bh.writeUInt32LE(0x004E4942, 4);
    fs.writeFileSync(file, Buffer.concat([head, jh, jb, bh, bin])); return 12 + 8 + jb.length + 8 + bin.length;
  }
}
/* bộ sinh số ngẫu nhiên cố định (kết quả dựng lại luôn như nhau) */
export const rng = seed => { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
