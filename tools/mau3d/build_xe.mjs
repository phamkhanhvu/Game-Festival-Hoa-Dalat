// build_xe.mjs — nén 8 ô tô cho thuê "Gara phố núi" (src/xe/*.glb, mỗi xe 12–23 nghìn tam giác, tổng 6 MB) thành xe.glb ở gốc repo.
// Chạy: cd tools/mau3d && npm i && node build_xe.mjs
// Mỗi xe hai nút: xe{i} (thân) và banh{i} (một bánh bên trái, gốc ở tâm trục; bánh phải là chính nó xoay nửa vòng quanh trục đứng).
// extras của xe{i}: bán kính bánh r, vị trí bánh w = [x, z trước, z sau]. Đơn vị mét, đầu xe +Z, gốc giữa xe trên mặt đường. Tên, giá, tốc độ nằm ở XE_CARS trong index.html.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { MeshoptSimplifier } from 'meshoptimizer';
import { readGlb, accessor, weld, components, shade, GlbWriter } from './glbkit.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url)), OUT = path.join(HERE, '..', '..'), cars = JSON.parse(fs.readFileSync(path.join(HERE, 'src/xe/cars.json')));
await MeshoptSimplifier.ready;
function slim(g, name, err, keep){
  const nd = g.json.nodes.find(n => n.name === name), pr = g.json.meshes[nd.mesh].primitives[0], w = weld(accessor(g, pr.attributes.POSITION), accessor(g, pr.attributes.COLOR_0), accessor(g, pr.indices)), J = [];
  for (const c of components(w.P, w.I)){ const n = c.idx.length; if (n <= 60){ J.push(...c.idx); continue; }
    const size = Math.max(...c.mx.map((v, i) => v - c.mn[i])), [r] = MeshoptSimplifier.simplify(new Uint32Array(c.idx), w.P, 3, Math.max(36, Math.floor(n * keep / 3) * 3), Math.min(0.5, err / size)); J.push(...r); }
  const s = shade(w.P, w.C, new Uint32Array(J), 38); return { nd, tri:J.length / 3, e:{ pos:s.pos, nrm:s.nrm, col:s.col, idx:s.idx } };
}
const W = new GlbWriter('DalatEvent tools/mau3d/build_xe.mjs', [{ name:'xe', pbrMetallicRoughness:{ metallicFactor:0, roughnessFactor:0.5 }, doubleSided:true }]);
cars.forEach((c, i) => { const g = readGlb(path.join(HERE, 'src/xe', c.id + '.glb')), b = slim(g, 'Body', 0.012, 0.3), q = slim(g, 'Wheel_FL', 0.008, 0.3), f = q.nd.translation, r = g.json.nodes.find(n => n.name === 'Wheel_RL').translation;
  W.node('xe' + i, [{ e:b.e, material:0 }], { r:+c.radius, w:[+f[0].toFixed(3), +f[2].toFixed(3), +r[2].toFixed(3)] }); W.node('banh' + i, [{ e:q.e, material:0 }]); console.log(c.name, 'thân', b.tri, 'bánh', q.tri); });
console.log('xe.glb', W.write(path.join(OUT, 'xe.glb')));
