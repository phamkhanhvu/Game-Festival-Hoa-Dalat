// build_kiot.mjs — gộp 10 mẫu kiot (tools/kiot/src/*.glb) thành một tệp kiot.glb nhẹ cho game.
// Chạy:  cd tools/kiot && npm i && node build_kiot.mjs [thư mục ra, mặc định là gốc repo]
//
// Mỗi mẫu gốc gồm khoảng 15 lưới, mỗi lưới một màu vật liệu, không có ảnh chất liệu. Bản gộp:
//   - mỗi kiot là một nút k01..k10, gốc toạ độ ở mặt đất, mặt trước quay về +Z;
//   - phần đặc: MỘT lưới tô màu theo đỉnh (COLOR_0) nên vẽ một lần; phần bóng đèn và phần kính tách riêng (để tự sáng ban đêm, để trong suốt);
//   - bỏ bớt tam giác thừa (các mặt đồng phẳng, vật tròn nhỏ) với sai số vài mm;
//   - toạ độ nén 16 bit, pháp tuyến 8 bit (KHR_mesh_quantization; GLTFLoader r128 đọc được);
//   - nút.extras.parts: { tên màu: [đỉnh đầu, số đỉnh] } trong lưới đặc, để game đổi màu mái/bạt theo từng quầy; nút.extras.size: khung bao (m).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { MeshoptSimplifier } from 'meshoptimizer';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.join(HERE, 'src');
const OUT = path.resolve(process.argv[2] || path.join(HERE, '..', '..'));
const ERR = 0.004;            // sai số cho phép khi bỏ tam giác (m, trước khi phóng to trong game)
const CREASE = Math.cos(40 * Math.PI / 180);   // hai mặt lệch nhau dưới 40° thì bo mềm, hơn thì giữ cạnh sắc

function readGlb(file){
  const b = fs.readFileSync(file); let off = 12, json = null, bin = null;
  while (off < b.length){ const len = b.readUInt32LE(off), type = b.readUInt32LE(off + 4), ch = b.subarray(off + 8, off + 8 + len); off += 8 + len; if (type === 0x4E4F534A) json = JSON.parse(ch.toString('utf8')); else if (type === 0x004E4942) bin = ch; }
  return { json, bin };
}
function accessor(g, i){
  const a = g.json.accessors[i], bv = g.json.bufferViews[a.bufferView], n = { SCALAR:1, VEC2:2, VEC3:3, VEC4:4 }[a.type];
  const T = { 5126:Float32Array, 5123:Uint16Array, 5125:Uint32Array, 5121:Uint8Array }[a.componentType], sz = T.BYTES_PER_ELEMENT * n, stride = bv.byteStride || sz, base = (bv.byteOffset || 0) + (a.byteOffset || 0);
  const out = new T(a.count * n), dv = new DataView(g.bin.buffer, g.bin.byteOffset, g.bin.byteLength);
  for (let k = 0; k < a.count; k++) for (let c = 0; c < n; c++){ const o = base + k * stride + c * T.BYTES_PER_ELEMENT; out[k * n + c] = T === Float32Array ? dv.getFloat32(o, true) : T === Uint16Array ? dv.getUint16(o, true) : T === Uint32Array ? dv.getUint32(o, true) : dv.getUint8(o); }
  return out;
}
/* gộp các đỉnh trùng vị trí (mẫu gốc tách đỉnh theo từng mặt), bỏ tam giác suy biến */
function weld(P, I){
  const map = new Map(), remap = new Uint32Array(P.length / 3), U = [];
  for (let i = 0; i < remap.length; i++){ const k = Math.round(P[i * 3] * 2e4) + ',' + Math.round(P[i * 3 + 1] * 2e4) + ',' + Math.round(P[i * 3 + 2] * 2e4); let j = map.get(k); if (j === undefined){ j = U.length / 3; map.set(k, j); U.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); } remap[i] = j; }
  const J = []; for (let t = 0; t < I.length; t += 3){ const a = remap[I[t]], b = remap[I[t + 1]], c = remap[I[t + 2]]; if (a !== b && b !== c && a !== c) J.push(a, b, c); }
  return { P:new Float32Array(U), I:new Uint32Array(J) };
}
/* pháp tuyến theo góc gãy: mỗi góc của tam giác lấy trung bình pháp tuyến các mặt kề cùng đỉnh mà lệch dưới 40° */
function shade(P, I){
  const nt = I.length / 3, FN = new Float32Array(nt * 3), FA = new Float32Array(nt), inc = new Map();
  for (let t = 0; t < nt; t++){
    const a = I[t * 3] * 3, b = I[t * 3 + 1] * 3, c = I[t * 3 + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz) || 1e-12; FN[t * 3] = nx / l; FN[t * 3 + 1] = ny / l; FN[t * 3 + 2] = nz / l; FA[t] = l;
    for (let k = 0; k < 3; k++){ const v = I[t * 3 + k]; (inc.get(v) || (inc.set(v, []), inc.get(v))).push(t); }
  }
  const pos = [], nrm = [], idx = [], seen = new Map();
  for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++){
    const v = I[t * 3 + k]; let sx = 0, sy = 0, sz = 0;
    for (const u of inc.get(v)){ if (FN[u * 3] * FN[t * 3] + FN[u * 3 + 1] * FN[t * 3 + 1] + FN[u * 3 + 2] * FN[t * 3 + 2] >= CREASE){ sx += FN[u * 3] * FA[u]; sy += FN[u * 3 + 1] * FA[u]; sz += FN[u * 3 + 2] * FA[u]; } }
    const l = Math.hypot(sx, sy, sz) || 1; sx /= l; sy /= l; sz /= l;
    const key = v + ':' + Math.round(sx * 60) + ',' + Math.round(sy * 60) + ',' + Math.round(sz * 60); let j = seen.get(key);
    if (j === undefined){ j = pos.length / 3; seen.set(key, j); pos.push(P[v * 3], P[v * 3 + 1], P[v * 3 + 2]); nrm.push(sx, sy, sz); }
    idx.push(j);
  }
  return { pos, nrm, idx };
}
/* Bỏ bớt tam giác theo từng khối rời (mỗi tấm ván, bông hoa, bánh xe là một khối kín riêng):
   khối hộp (≤ 12 tam giác) giữ nguyên; vật tròn nhỏ (hoa, quả, bánh) giảm mạnh; trụ và bánh xe giảm số cạnh trong giới hạn sai số. */
function slim(P, I){
  const par = new Int32Array(P.length / 3).map((_, i) => i), find = x => { while (par[x] !== x){ par[x] = par[par[x]]; x = par[x]; } return x; };
  for (let t = 0; t < I.length; t += 3){ const a = find(I[t]); par[find(I[t + 1])] = a; par[find(I[t + 2])] = a; }
  const comp = new Map();
  for (let t = 0; t < I.length; t += 3){ const r = find(I[t]); let e = comp.get(r); if (!e){ e = { idx:[], mn:[1e9, 1e9, 1e9], mx:[-1e9, -1e9, -1e9] }; comp.set(r, e); }
    for (let k = 0; k < 3; k++){ const v = I[t + k]; e.idx.push(v); for (let c = 0; c < 3; c++){ const q = P[v * 3 + c]; if (q < e.mn[c]) e.mn[c] = q; if (q > e.mx[c]) e.mx[c] = q; } } }
  const out = [];
  for (const e of comp.values()){
    const n = e.idx.length / 3, d = Math.hypot(e.mx[0] - e.mn[0], e.mx[1] - e.mn[1], e.mx[2] - e.mn[2]);
    if (n <= 12){ out.push(...e.idx); continue; }
    const small = d < 0.12, mid = d < 0.4, target = small ? Math.max(8, Math.round(n * 0.4)) : mid ? Math.max(12, Math.round(n * 0.5)) : Math.round(n * 0.55), err = small ? 0.35 * d : mid ? 0.06 * d : 2 * ERR;
    const [si] = MeshoptSimplifier.simplify(new Uint32Array(e.idx), P, 3, target * 3, err, ['ErrorAbsolute']);
    out.push(...(si.length >= 12 ? si : e.idx));   /* khối bị thu còn quá ít mặt thì giữ bản gốc */
  }
  return new Uint32Array(out);
}
const pad4 = n => (n + 3) & ~3;

await MeshoptSimplifier.ready;
const files = fs.readdirSync(SRC).filter(f => /^\d\d_.*\.glb$/.test(f)).sort();
if (files.length !== 10) throw new Error('cần đủ 10 tệp trong ' + SRC + ', đang có ' + files.length);
const kiots = [], report = [];
for (const f of files){
  const g = readGlb(path.join(SRC, f)), no = +f.slice(0, 2), parts = { body:[], light:null, glass:null }, stat = { src:0, out:0 };
  const B = { pos:[], nrm:[], col:[], idx:[], parts:{} }, extra = {};
  for (const node of g.json.nodes){
    if (node.rotation || node.scale || (node.translation && node.translation.some(v => v))) throw new Error(f + ': nút có phép biến đổi, chưa hỗ trợ');
    for (const pr of g.json.meshes[node.mesh].primitives){
      const m = g.json.materials[pr.material], name = m.name.replace(/\.\d+$/, ''), pbr = m.pbrMetallicRoughness || {}, c = pbr.baseColorFactor || [1, 1, 1, 1];
      const w = weld(accessor(g, pr.attributes.POSITION), accessor(g, pr.indices)); stat.src += accessor(g, pr.indices).length / 3;
      const si = slim(w.P, w.I);
      const s = shade(w.P, si); stat.out += s.idx.length / 3;
      const kind = m.alphaMode === 'BLEND' ? 'glass' : name === 'light' ? 'light' : 'body';
      if (kind === 'body'){
        const base = B.pos.length / 3; B.parts[name] = [base, s.pos.length / 3];
        B.pos.push(...s.pos); B.nrm.push(...s.nrm); for (let i = 0; i < s.pos.length / 3; i++) B.col.push(c[0], c[1], c[2]); for (const i of s.idx) B.idx.push(base + i);
      } else {
        const E = extra[kind] || (extra[kind] = { pos:[], nrm:[], idx:[], color:c });
        const base = E.pos.length / 3; E.pos.push(...s.pos); E.nrm.push(...s.nrm); for (const i of s.idx) E.idx.push(base + i);
      }
    }
  }
  kiots.push({ no, file:f, body:B, light:extra.light || null, glass:extra.glass || null });
  report.push({ no, file:f, tris_src:stat.src, tris:stat.out, verts:B.pos.length / 3 + (extra.light ? extra.light.pos.length / 3 : 0) + (extra.glass ? extra.glass.pos.length / 3 : 0) });
}

/* ----- ghi GLB ----- */
const chunks = []; let blen = 0;
const J = { asset:{ version:'2.0', generator:'DalatEvent tools/kiot/build_kiot.mjs' }, extensionsUsed:['KHR_mesh_quantization'], extensionsRequired:['KHR_mesh_quantization'], scene:0, scenes:[{ nodes:[] }], nodes:[], meshes:[], accessors:[], bufferViews:[], buffers:[{ byteLength:0 }],
  materials:[
    { name:'kiot', pbrMetallicRoughness:{ baseColorFactor:[1, 1, 1, 1], metallicFactor:0, roughnessFactor:0.75 }, doubleSided:true },
    { name:'kiot_light', pbrMetallicRoughness:{ baseColorFactor:[1, 0.745, 0.352, 1], metallicFactor:0, roughnessFactor:0.6 }, emissiveFactor:[1, 0.745, 0.352], doubleSided:true },
    { name:'kiot_glass', pbrMetallicRoughness:{ baseColorFactor:[0.571, 0.784, 0.776, 0.32], metallicFactor:0, roughnessFactor:0.2 }, alphaMode:'BLEND', doubleSided:true },
    { name:'kiot_glass_green', pbrMetallicRoughness:{ baseColorFactor:[0.238, 0.491, 0.491, 0.32], metallicFactor:0, roughnessFactor:0.2 }, alphaMode:'BLEND', doubleSided:true } ] };
function view(buf, target, stride){ const o = blen; chunks.push(buf); blen += buf.length; const p = pad4(blen) - blen; if (p){ chunks.push(Buffer.alloc(p)); blen += p; } const v = { buffer:0, byteOffset:o, byteLength:buf.length }; if (target) v.target = target; if (stride) v.byteStride = stride; J.bufferViews.push(v); return J.bufferViews.length - 1; }
function acc(o){ J.accessors.push(o); return J.accessors.length - 1; }
for (const k of kiots){
  /* khung bao chung của cả kiot: toạ độ nguyên 16 bit = (p - tâm) / nửa cạnh * 32767, nút mang phép co giãn ngược lại */
  const all = [k.body, k.light, k.glass].filter(Boolean), mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (const e of all) for (let i = 0; i < e.pos.length; i++){ const c = i % 3; if (e.pos[i] < mn[c]) mn[c] = e.pos[i]; if (e.pos[i] > mx[c]) mx[c] = e.pos[i]; }
  const ctr = mn.map((v, c) => (v + mx[c]) / 2), half = mn.map((v, c) => Math.max(1e-6, (mx[c] - v) / 2));
  const prim = (e, material, withColor) => {
    const n = e.pos.length / 3, pb = Buffer.alloc(n * 8), nb = Buffer.alloc(n * 4), qmn = [32767, 32767, 32767], qmx = [-32767, -32767, -32767];
    for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++){ const q = Math.max(-32767, Math.min(32767, Math.round((e.pos[i * 3 + c] - ctr[c]) / half[c] * 32767))); pb.writeInt16LE(q, i * 8 + c * 2); if (q < qmn[c]) qmn[c] = q; if (q > qmx[c]) qmx[c] = q; nb.writeInt8(Math.max(-127, Math.min(127, Math.round(e.nrm[i * 3 + c] * 127))), i * 4 + c); }
    const at = { POSITION:acc({ bufferView:view(pb, 34962, 8), componentType:5122, normalized:true, count:n, type:'VEC3', min:qmn, max:qmx }), NORMAL:acc({ bufferView:view(nb, 34962, 4), componentType:5120, normalized:true, count:n, type:'VEC3' }) };
    if (withColor){ const cb = Buffer.alloc(n * 4); for (let i = 0; i < n; i++){ for (let c = 0; c < 3; c++) cb[i * 4 + c] = Math.max(0, Math.min(255, Math.round(e.col[i * 3 + c] * 255))); cb[i * 4 + 3] = 255; } at.COLOR_0 = acc({ bufferView:view(cb, 34962), componentType:5121, normalized:true, count:n, type:'VEC4' }); }
    const big = n > 65535, ib = Buffer.alloc(e.idx.length * (big ? 4 : 2)); e.idx.forEach((v, i) => big ? ib.writeUInt32LE(v, i * 4) : ib.writeUInt16LE(v, i * 2));
    return { attributes:at, indices:acc({ bufferView:view(ib, 34963), componentType:big ? 5125 : 5123, count:e.idx.length, type:'SCALAR' }), material };
  };
  const prims = [prim(k.body, 0, true)];
  if (k.light) prims.push(prim(k.light, 1, false));
  if (k.glass) prims.push(prim(k.glass, Math.abs(k.glass.color[0] - 0.238) < 0.01 ? 3 : 2, false));
  const name = 'k' + String(k.no).padStart(2, '0');
  J.meshes.push({ name, primitives:prims });
  J.nodes.push({ name, mesh:J.meshes.length - 1, translation:ctr.map(v => +v.toFixed(5)), scale:half.map(v => +v.toFixed(6)), extras:{ file:k.file, parts:k.body.parts, size:{ min:mn.map(v => +v.toFixed(3)), max:mx.map(v => +v.toFixed(3)) } } });
  J.scenes[0].nodes.push(J.nodes.length - 1);
}
J.buffers[0].byteLength = blen;
let jb = Buffer.from(JSON.stringify(J), 'utf8'); if (jb.length % 4) jb = Buffer.concat([jb, Buffer.alloc(4 - jb.length % 4, 0x20)]);
const bin = Buffer.concat(chunks, blen), head = Buffer.alloc(12), jh = Buffer.alloc(8), bh = Buffer.alloc(8);
head.writeUInt32LE(0x46546C67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(12 + 8 + jb.length + 8 + bin.length, 8);
jh.writeUInt32LE(jb.length, 0); jh.writeUInt32LE(0x4E4F534A, 4); bh.writeUInt32LE(bin.length, 0); bh.writeUInt32LE(0x004E4942, 4);
fs.writeFileSync(path.join(OUT, 'kiot.glb'), Buffer.concat([head, jh, jb, bh, bin]));
for (const r of report) console.log(String(r.no).padStart(2), r.file.padEnd(34), 'tam giác', String(r.tris_src).padStart(6), '→', String(r.tris).padStart(6), ' đỉnh', r.verts);
console.log('tổng tam giác', report.reduce((s, r) => s + r.tris_src, 0), '→', report.reduce((s, r) => s + r.tris, 0), '| kiot.glb', fs.statSync(path.join(OUT, 'kiot.glb')).size, 'byte');
