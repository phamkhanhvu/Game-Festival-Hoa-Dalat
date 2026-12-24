// build_sankhau.mjs — nén 4 sân khấu (src/sankhau/*.glb, mỗi cái 68–112 nghìn tam giác, 4–7 MB) thành sankhau1.glb … sankhau4.glb (mỗi tệp khoảng 25 nghìn tam giác, 0,7 MB).
// Chạy:  cd tools/mau3d && npm i && node build_sankhau.mjs [thư mục ra, mặc định là gốc repo]      (thêm CHI_TIET=1 để in số tam giác từng vật liệu)
//
// Mẫu gốc: mỗi vật liệu một lưới (đá, vàng, lá, hoa, thép…), ba lưới LED_* dán ảnh, vài lưới phát sáng (đèn) và kính trong; rộng 34 m, sâu 17 m, mặt trước quay về +Z, chân bệ ở Y = 0.
// Bản nén (game chỉ tải sân khấu đang dùng):
//   - body: mọi lưới đặc gộp thành MỘT lưới tô màu theo đỉnh;  glow: các lưới phát sáng (đèn, viền sáng) gộp thành một lưới tô màu theo đỉnh;
//   - glass: kính trong (một lưới, màu và độ trong ghi ở vật liệu);
//   - LED0: màn hình giữa;  LED1, LED2: hai màn phụ (trái, phải). Toạ độ ảnh trải lại 0–1 theo khung bao từng tấm (gốc ở góc trên trái); ảnh LED gốc không nhúng theo, game tự vẽ nội dung màn hình;
//   - từng khối rời bớt mặt theo hình dạng và kích thước (xem slim), mạnh tay dần cho tới khi cả sân khấu còn không quá BUDGET tam giác;
//   - nút body mang extras: khung bao, khung từng màn hình kèm khoảng ngang dùng được ở 9 mức cao (led[i].box, led[i].rows) và bản đồ độ cao mặt sàn (hmap, ô 0,5 m) để game đặt người đứng trên sàn diễn.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { MeshoptSimplifier } from 'meshoptimizer';
import { readGlb, accessor, worldMatrices, xform, weld, components, shade, frame, GlbWriter } from './glbkit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url)), OUT = path.resolve(process.argv[2] || path.join(HERE, '..', '..'));
await MeshoptSimplifier.ready;
const cat = (dst, src) => { for (let i = 0; i < src.length; i++) dst.push(src[i]); };
/* bớt mặt từng khối rời. K: mức mạnh tay (1 = chuẩn; lớn hơn thì bớt nhiều hơn), dùng để ép tổng số tam giác về mức đặt trước.
   - thanh thẳng mảnh (nan vòm, dây treo): thay bằng lăng trụ ba cạnh không nắp, dày tối thiểu 5 cm cho đỡ nhấp nháy khi nhìn xa;
   - khối tròn (bóng đèn, nụ hoa, tán lá, tán thông): thay bằng khối tám mặt nếu nhỏ, hoặc khối cầu 5 múi 2 vành nếu lớn;
   - khối nhỏ khác (loa, đèn): bớt mạnh, cho phép sai lệch theo kích thước khối;
   - khối vừa (ống, vòm, hoa văn): bớt còn khoảng một phần ba, sai lệch tới vài cm;
   - khối lớn (sàn, bậc, khung màn): chỉ bỏ các mặt thừa trên mặt phẳng. */
function slim(P, I, K, st){
  const hard = { pos:[], idx:[] }, soft = { pos:[], idx:[] }; let out = hard; const keep = idx => { const map = new Map(); for (const v of idx){ let n = map.get(v); if (n === undefined){ n = out.pos.length / 3; map.set(v, n); out.pos.push(P[v * 3], P[v * 3 + 1], P[v * 3 + 2]); } out.idx.push(n); } };
  const note = (k, a, b) => { if (st){ st[k] = st[k] || [0, 0, 0]; st[k][0]++; st[k][1] += a; st[k][2] += b; } };
  for (const e of components(P, I)){
    const n = e.idx.length / 3; out = hard; if (n <= 12){ keep(e.idx); note('giữ', n, n); continue; }
    const F = frame(P, e.idx), d = Math.hypot(F.w[0], F.w[1], F.w[2]), pt = (a, b, c) => { soft.pos.push(F.o[0] + F.ax[0][0] * a + F.ax[1][0] * b + F.ax[2][0] * c, F.o[1] + F.ax[0][1] * a + F.ax[1][1] * b + F.ax[2][1] * c, F.o[2] + F.ax[0][2] * a + F.ax[1][2] * b + F.ax[2][2] * c); };
    if (F.w[1] < 0.14 && F.w[0] > 8 * F.w[1] && n <= 40){   /* thanh thẳng mảnh */
      out = soft; const b = out.pos.length / 3, r = Math.max(0.05, Math.max(F.w[1], F.w[2]) * 0.58), h = F.w[0] / 2;
      for (const t of [-h, h]) for (let k = 0; k < 3; k++){ const an = k * 2.0944; pt(t, Math.cos(an) * r, Math.sin(an) * r); }
      for (let k = 0; k < 3; k++){ const k2 = (k + 1) % 3; out.idx.push(b + k, b + k2, b + 3 + k, b + k2, b + 3 + k2, b + 3 + k); }
      note('thanh', n, 6); continue; }
    if (n >= 16 && F.nv <= 70 && F.rmin > 0.72 && F.rmax < 1.28 && F.w[2] > 0.3 * F.w[0]){   /* khối tròn */
      out = soft; const b = out.pos.length / 3, h = F.w.map(v => v / 2);
      if (d < 0.95 || K > 2.6){ pt(h[0], 0, 0); pt(-h[0], 0, 0); pt(0, h[1], 0); pt(0, -h[1], 0); pt(0, 0, h[2]); pt(0, 0, -h[2]);
        for (const t of [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]) out.idx.push(b + t[0], b + t[1], b + t[2]); note('tám mặt', n, 8); continue; }
      /* cầu 5 múi, 2 vành: trục cực là trục gần phương đứng nhất */
      const pi = [0, 1, 2].sort((x, y) => Math.abs(F.ax[y][1]) - Math.abs(F.ax[x][1]))[0], qa = (pi + 1) % 3, qb = (pi + 2) % 3, put = (tp, ta, tb) => { const v = [0, 0, 0]; v[pi] = tp * h[pi]; v[qa] = ta * h[qa]; v[qb] = tb * h[qb]; pt(v[0], v[1], v[2]); };
      put(1, 0, 0); put(-1, 0, 0); for (const [tp, off] of [[0.5, 0], [-0.5, 0.6283]]) for (let k = 0; k < 5; k++){ const an = k * 1.2566 + off; put(tp, Math.cos(an) * 0.92, Math.sin(an) * 0.92); }
      for (let k = 0; k < 5; k++){ const k2 = (k + 1) % 5; out.idx.push(b, b + 2 + k, b + 2 + k2, b + 1, b + 7 + k2, b + 7 + k, b + 2 + k, b + 7 + k, b + 2 + k2, b + 2 + k2, b + 7 + k, b + 7 + k2); }
      note('cầu', n, 20); continue; }
    const small = d < 1.1, mid = d < 6.5, ratio = (small ? 0.3 : mid ? 0.3 : 0.6) / K, err = small ? 0.12 * d * K : mid ? Math.min(0.05 * K, 0.03 * d) : 0.012 * K, target = Math.max(small ? 8 : 12, Math.round(n * ratio));
    const [si] = MeshoptSimplifier.simplify(new Uint32Array(e.idx), P, 3, target * 3, err, ['ErrorAbsolute']), o2 = si.length >= 12 ? si : e.idx;
    keep(o2); note(small ? 'nhỏ' : mid ? 'vừa' : 'lớn', n, o2.length / 3);
  }
  return { hard:{ P:new Float32Array(hard.pos), I:new Uint32Array(hard.idx) }, soft:{ P:new Float32Array(soft.pos), I:new Uint32Array(soft.idx) } };
}
const files = fs.readdirSync(path.join(HERE, 'src', 'sankhau')).filter(f => /^\d\d_.*\.glb$/.test(f)).sort(); if (files.length !== 4) throw new Error('cần đủ 4 tệp trong src/sankhau');
const BUDGET = 26000;
for (const f of files){ let K = 1, res = null;
  for (let pass = 0; pass < 6; pass++){ res = build(f, K); if (res.stat.out <= BUDGET) break; K *= Math.min(1.6, Math.max(1.12, res.stat.out / BUDGET)); }
  const bytes = res.W.write(path.join(OUT, 'sankhau' + res.no + '.glb'));
  if (process.env.CHI_TIET) for (const [k, v] of Object.entries(res.stat.by)) console.log('   ', k.padEnd(16), Object.entries(v).map(([c, x]) => c + ':' + x[0] + ' khối ' + x[1] + '→' + x[2]).join('   '));
  console.log('sankhau' + res.no + '.glb', f.padEnd(34), res.stat.src, '→', res.stat.out, 'tam giác,', bytes, 'byte, K=' + K.toFixed(2), JSON.stringify(Object.assign({}, res.info, { hmap:'…' })));
}
function build(f, K){
  const g = readGlb(path.join(HERE, 'src', 'sankhau', f)), Wm = worldMatrices(g.json), no = +f.slice(0, 2), stat = { src:0, out:0, by:{} };
  const B = { pos:[], nrm:[], col:[], idx:[] }, G = { pos:[], nrm:[], col:[], idx:[] }, GL = { pos:[], nrm:[], idx:[], color:null }, LED = [];   /* LED[0]: màn giữa, các phần tử sau: màn phụ từ trái sang phải */
  /* bản đồ độ cao mặt sàn (mặt nằm ngang hướng lên, thấp hơn 2,4 m), ô 0,5 m: game dùng để đặt người đứng trên sàn */
  const HX = 69, HZ = 35, hmap = new Float32Array(HX * HZ), areaY = new Map();
  const floorTri = (P, a, b, c) => {
    const ax = P[a * 3], ay = P[a * 3 + 1], az = P[a * 3 + 2], bx = P[b * 3], by = P[b * 3 + 1], bz = P[b * 3 + 2], cx = P[c * 3], cy = P[c * 3 + 1], cz = P[c * 3 + 2];
    const nx = (by - ay) * (cz - az) - (bz - az) * (cy - ay), ny = (bz - az) * (cx - ax) - (bx - ax) * (cz - az), nz = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax), l = Math.hypot(nx, ny, nz); if (l < 1e-9 || Math.abs(ny) / l < 0.97) return;
    const y = (ay + by + cy) / 3; if (y > 2.4) return; const k = Math.round(y * 20) / 20; areaY.set(k, (areaY.get(k) || 0) + l / 2);
    const i0 = Math.max(0, Math.floor((Math.min(ax, bx, cx) + 17.25) / 0.5)), i1 = Math.min(HX - 1, Math.ceil((Math.max(ax, bx, cx) + 17.25) / 0.5)), j0 = Math.max(0, Math.floor((Math.min(az, bz, cz) + 8.75) / 0.5)), j1 = Math.min(HZ - 1, Math.ceil((Math.max(az, bz, cz) + 8.75) / 0.5));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++){ const x = -17 + i * 0.5, z = -8.5 + j * 0.5, d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (Math.abs(d) < 1e-12) continue;
      const u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d, v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d; if (u < -0.02 || v < -0.02 || u + v > 1.02) continue; if (y > hmap[j * HX + i]) hmap[j * HX + i] = y; } };
  g.json.nodes.forEach((nd, ni) => { if (nd.mesh === undefined) return; for (const pr of g.json.meshes[nd.mesh].primitives){
    const m = g.json.materials[pr.material], pbr = m.pbrMetallicRoughness || {}, c = pbr.baseColorFactor || [1, 1, 1, 1], p0 = accessor(g, pr.attributes.POSITION), ix = accessor(g, pr.indices), P = new Float32Array(p0.length);
    for (let i = 0; i < p0.length / 3; i++){ const q = xform(Wm[ni], p0[i * 3], p0[i * 3 + 1], p0[i * 3 + 2]); P[i * 3] = q[0]; P[i * 3 + 1] = q[1]; P[i * 3 + 2] = q[2]; }
    stat.src += ix.length / 3;
    if (/^LED_/.test(nd.name || '')){   /* màn hình: giữ nguyên lưới; toạ độ ảnh trải lại 0–1 theo khung bao của tấm (game tự vẽ nội dung) */
      const E = { pos:[], nrm:[], uv:[], idx:[], main:/Trung_Tam/i.test(nd.name) }; let mn = [1e9, 1e9], mx = [-1e9, -1e9];
      for (let i = 0; i < P.length / 3; i++){ mn = [Math.min(mn[0], P[i * 3]), Math.min(mn[1], P[i * 3 + 1])]; mx = [Math.max(mx[0], P[i * 3]), Math.max(mx[1], P[i * 3 + 1])]; }
      for (let i = 0; i < P.length / 3; i++){ E.pos.push(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); E.nrm.push(0, 0, 1); E.uv.push((P[i * 3] - mn[0]) / (mx[0] - mn[0]), 1 - (P[i * 3 + 1] - mn[1]) / (mx[1] - mn[1])); }
      for (const v of ix) E.idx.push(v); stat.out += ix.length / 3;
      /* màn hình không phải hình chữ nhật (vòm, bình hành): ghi khoảng ngang còn nằm trong màn ở 9 mức cao (10%…90% tính từ mép trên) để game đặt chữ không bị cắt */
      const chord = t => { let lo = 1e9, hi = -1e9; const v = t; for (let k = 0; k < E.idx.length; k += 3){ const q = [0, 1, 2].map(j => [E.uv[E.idx[k + j] * 2], E.uv[E.idx[k + j] * 2 + 1]]);
        for (let j = 0; j < 3; j++){ const a = q[j], b2 = q[(j + 1) % 3]; if ((a[1] - v) * (b2[1] - v) > 0 || a[1] === b2[1]) continue; const u = a[0] + (b2[0] - a[0]) * (v - a[1]) / (b2[1] - a[1]); if (u < lo) lo = u; if (u > hi) hi = u; } } return hi > lo ? [+lo.toFixed(3), +hi.toFixed(3)] : [0.5, 0.5]; };
      E.box = [mn[0], mn[1], mx[0], mx[1], P[2]].map(v => +v.toFixed(2)); E.rows = [1, 2, 3, 4, 5, 6, 7, 8, 9].map(k => chord(k / 10)); LED.push(E);
      continue; }
    const em = m.emissiveFactor || [0, 0, 0], glow = Math.max(...em) > 0.5, glass = m.alphaMode === 'BLEND';
    if (!glow && !glass) for (let t = 0; t < ix.length; t += 3) floorTri(P, ix[t], ix[t + 1], ix[t + 2]);
    const st = (stat.by[m.name] = stat.by[m.name] || {}), w = weld(P, null, ix), sl = slim(w.P, w.I, K, st);
    for (const [part, crease] of [[sl.hard, 40], [sl.soft, 179]]){ if (!part.I.length) continue;
      const s = shade(part.P, null, part.I, crease); stat.out += s.idx.length / 3;
      if (glass){ const base = GL.pos.length / 3; cat(GL.pos, s.pos); cat(GL.nrm, s.nrm); for (const i of s.idx) GL.idx.push(base + i); GL.color = GL.color || c; continue; }
      const E = glow ? G : B, base = E.pos.length / 3, col = glow ? em.map((v, i) => Math.max(v, c[i])) : c;
      cat(E.pos, s.pos); cat(E.nrm, s.nrm); for (let i = 0; i < s.pos.length / 3; i++) E.col.push(col[0], col[1], col[2]); for (const i of s.idx) E.idx.push(base + i); }
  } });
  const mats = [{ name:'body', pbrMetallicRoughness:{ baseColorFactor:[1, 1, 1, 1], metallicFactor:0, roughnessFactor:0.8 }, doubleSided:true },
    { name:'glow', pbrMetallicRoughness:{ baseColorFactor:[1, 1, 1, 1], metallicFactor:0, roughnessFactor:0.6 }, emissiveFactor:[1, 1, 1], doubleSided:true },
    { name:'glass', pbrMetallicRoughness:{ baseColorFactor:GL.color || [0.5, 0.6, 0.6, 0.25], metallicFactor:0, roughnessFactor:0.2 }, alphaMode:'BLEND', doubleSided:true },
    { name:'led', pbrMetallicRoughness:{ baseColorFactor:[1, 1, 1, 1], metallicFactor:0, roughnessFactor:1 }, doubleSided:true }];
  const W = new GlbWriter('DalatEvent tools/mau3d/build_sankhau.mjs', mats);
  LED.sort((a, b) => (b.main ? 1 : 0) - (a.main ? 1 : 0) || a.box[0] - b.box[0]); if (!LED.length || !LED[0].main) throw new Error(f + ': thiếu màn hình giữa');
  const all = [B, G, GL, ...LED].filter(e => e.pos.length); let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9]; for (const e of all) for (let i = 0; i < e.pos.length; i++){ const c = i % 3; mn[c] = Math.min(mn[c], e.pos[i]); mx[c] = Math.max(mx[c], e.pos[i]); }
  /* cao độ sàn diễn: mức có diện tích lớn nhất trong khoảng 1,2–2,2 m; bản đồ độ cao ghi thành chuỗi, mỗi ô hai ký tự: độ cao tính bằng cm, viết theo cơ số 36 */
  let deck = 0, da = 0; for (const [y, a] of areaY) if (y >= 1.2 && y <= 2.2 && a > da){ da = a; deck = y; }
  let hs = ''; for (let i = 0; i < HX * HZ; i++) hs += Math.min(1295, Math.round(hmap[i] * 100)).toString(36).padStart(2, '0');
  const info = { file:f, deck:+deck.toFixed(2), min:mn.map(v => +v.toFixed(2)), max:mx.map(v => +v.toFixed(2)), led:LED.map(E => ({ box:E.box, rows:E.rows })), hmap:{ x0:-17, z0:-8.5, cell:0.5, nx:HX, nz:HZ, d:hs } };
  W.node('body', [{ e:B, material:0 }], info); if (G.pos.length) W.node('glow', [{ e:G, material:1 }]); if (GL.pos.length) W.node('glass', [{ e:GL, material:2 }]);
  LED.forEach((E, i) => W.node('LED' + i, [{ e:E, material:3 }]));
  return { W, no, stat, info };
}
