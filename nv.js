/* nv.js: bộ nhân vật dùng chung của DalatEvent.
   Lưới và chuyển động gốc: Quaternius, Ultimate Animated Character Pack (CC0 1.0). Trang phục Đà Lạt do tools/nhan-vat/build_nv.py dựng thêm.
   Mỗi nhân vật là một SkinnedMesh duy nhất (thân + tóc + mũ + phụ kiện gộp lại), màu theo đỉnh, chung một bộ xương 21 khớp.
   Tư thế được tính thẳng vào bảng ma trận xương nên không tạo đối tượng Bone nào trong cảnh. */
(function(){
'use strict';
const T = window.THREE, TAU = Math.PI * 2;
const NV = window.NV = { ready:false, K:1 };
let H = null, BUF = null, NB = 0, PAR = null, IBQ = null, IBT = null, MAT = null;
const CL = {}, GEO = [], PART = { body:{}, hair:{}, hat:{}, acc:{} }, TPL = new Map();
NV.LIST = { body:[], hair:[], hat:[], acc:[] };

/* ---- bảng màu: mã ngoại hình dùng chỉ số màu (một ký tự cơ số 36), 0 = màu mặc định của món đồ ---- */
NV.SKIN = ['#e9bd97', '#f3cfae', '#dba97f', '#c98f66', '#a8704c', '#f7dcc4'];
NV.HAIRC = ['#1f1a17', '#2e211a', '#4a3324', '#6b4a2e', '#8a6a3c', '#b08a4a', '#7a2e22', '#9a9a98', '#d8d6d0', '#c0506a', '#3a5f8a'];
NV.PAL = [null,
  '#b5483a', '#d9603f', '#e0a23a', '#f0c94a', '#7fa650', '#3f8a5f', '#2f8f8a', '#3f86b8', '#2f5f9a', '#34435e', '#5a4a8a', '#8a5aa8',
  '#d977a0', '#e8a0b4', '#f3efe6', '#e6dcc4', '#c9b28a', '#b08d62', '#8a6a48', '#5a4636', '#3a2a22', '#9aa0a8', '#6b6f78', '#3d4450',
  '#22252d', '#20243a', '#7a3040', '#c8322e', '#f08a5a', '#a8c8d8', '#cfe0b0', '#f6d6c0', '#6a8a3a', '#d8455a', '#ffffff'];
const CSLOT = ['skin', 'hair', 'top', 'top2', 'bottom', 'shoes', 'hat', 'scarf'];   /* thứ tự các ký tự màu trong mã */
const DEF = { skin:NV.SKIN[0], hair:NV.HAIRC[0], top:'#b5483a', top2:'#ecdcc0', bottom:'#3a4763', shoes:'#3a2a22', detail:'#3a2a20', eyes:'#1d1614', hat:'#b5483a', hat2:'#f0e6d2',
  scarf:'#c8a13a', scarf2:'#f0e6d2', bag:'#5f7a4a', bag2:'#3f4a34', trimA:'#c8322e', trimB:'#f0c23a' };
const SECOND = { hat:'hat2', scarf:'scarf2' };   /* đổi màu chính thì màu phụ lấy theo mặc định của món đồ */

NV.load = function(buf){
  const dv = new DataView(buf); if (dv.getUint32(0, true) !== 0x3130564e) throw new Error('nv.bin sai định dạng');
  const jl = dv.getUint32(4, true); H = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, jl))); BUF = buf.slice(8 + jl);
  NB = H.bones.length; PAR = Int8Array.from(H.parent); NV.K = H.k; NV.SLOTS = H.slots; NV.BONES = H.bones;
  IBQ = new Float32Array(BUF, H.ibq, NB * 4); IBT = new Float32Array(BUF, H.ibt, NB * 3);
  H.geos.forEach(g => {
    const q = new Uint16Array(BUF, g.pos, g.n * 3), pos = new Float32Array(g.n * 3);
    for (let i = 0; i < g.n * 3; i++) pos[i] = g.min[i % 3] + q[i] / 65535 * g.size[i % 3];
    GEO.push({ n:g.n, tri:g.tri, pos, nrm:new Int8Array(BUF, g.nrm, g.n * 3), ji:new Uint8Array(BUF, g.ji, g.n * 4), jw:new Uint8Array(BUF, g.jw, g.n * 4), idx:new Uint16Array(BUF, g.idx, g.tri * 3) });
  });
  ['body', 'hair', 'hat', 'acc'].forEach(k => H[k].forEach(p => { p.items = p.items.map(([gi, off]) => ({ g:GEO[gi], fs:new Uint8Array(BUF, off, GEO[gi].tri) })); PART[k][p.id] = p; NV.LIST[k].push({ id:p.id, name:p.name, col:p.col || {} }); }));
  for (const k in H.clips){ const c = H.clips[k], qi = new Int16Array(BUF, c.q, c.n * NB * 4), q = new Float32Array(qi.length); for (let i = 0; i < qi.length; i++) q[i] = qi[i] / 32767;
    CL[k] = { n:c.n, loop:!!c.loop, dur:(c.loop ? c.n : c.n - 1) / H.fps, q, t:new Float32Array(BUF, c.t, c.n * NB * 3) }; }
  NV.CLIPS = CL;
  MAT = new T.MeshLambertMaterial({ vertexColors:true, skinning:true });
  NV.material = MAT; NV.ready = true; BI = {}; H.bones.forEach((n, i) => BI[n] = i);
  OV_FOOT = [[BI['UpperLeg.L'], BI['LowerLeg.L'], BI['Foot.L']], [BI['UpperLeg.R'], BI['LowerLeg.R'], BI['Foot.R']]];
  return NV;
};
let BI = {}, OV_FOOT = [];

/* ---- mã ngoại hình: 'N' + thân + tóc + mũ + phụ kiện (mặt nạ bit) + 8 ký tự màu ---- */
const b36 = n => (n | 0).toString(36), u36 = c => { const v = parseInt(c, 36); return v === v ? v : 0; };
NV.encode = function(L){
  const B = NV.LIST, bi = Math.max(0, B.body.findIndex(x => x.id === L.b)), hi = B.hair.findIndex(x => x.id === L.h) + 1, ti = B.hat.findIndex(x => x.id === L.hat) + 1;
  let m = 0; (L.acc || []).forEach(a => { const i = B.acc.findIndex(x => x.id === a); if (i >= 0) m |= 1 << i; });
  return 'N' + b36(bi) + b36(hi) + b36(ti) + b36(m) + CSLOT.map(s => b36((L.ci && L.ci[s]) || 0)).join('');
};
NV.decode = function(code){
  const B = NV.LIST, s = String(code || '');
  if (s[0] !== 'N' || s.length < 5) return null;
  const L = { b:(B.body[u36(s[1])] || B.body[0]).id, h:(B.hair[u36(s[2]) - 1] || {}).id || '', hat:(B.hat[u36(s[3]) - 1] || {}).id || '', acc:[], ci:{} }, m = u36(s[4]);
  B.acc.forEach((a, i) => { if (m >> i & 1) L.acc.push(a.id); });
  CSLOT.forEach((k, i) => { const v = u36(s[5 + i] || '0'); if (v) L.ci[k] = v; });
  return L;
};
NV.valid = code => NV.ready && typeof code === 'string' && /^N[0-9a-z]{4,12}$/.test(code) && !!NV.decode(code);
NV.colorsOf = function(L){
  const c = Object.assign({}, DEF), body = PART.body[L.b] || H.body[0];
  Object.assign(c, body.col || {});
  if (L.hat && PART.hat[L.hat]) Object.assign(c, PART.hat[L.hat].col || {});
  (L.acc || []).forEach(a => { if (PART.acc[a]) Object.assign(c, PART.acc[a].col || {}); });
  const ci = L.ci || {};
  CSLOT.forEach(k => { const v = ci[k]; if (!v) return; const pal = k === 'skin' ? NV.SKIN : k === 'hair' ? NV.HAIRC : NV.PAL, hex = k === 'skin' || k === 'hair' ? pal[(v - 1) % pal.length] : pal[v % pal.length]; if (hex) c[k] = hex; });
  if (L.c) Object.assign(c, L.c);   /* màu ghi thẳng (nhân vật cố định trong game) */
  return c;
};
/* ngoại hình ngẫu nhiên cho người đi đường: chủ yếu đồ ấm kiểu Đà Lạt */
const W_BODY = [['len', 30], ['khoac', 22], ['thund', 14], ['somi', 8], ['aodai', 7], ['thun', 5], ['yem', 3], ['vest', 3]];
function wpick(a, r){ let s = 0; a.forEach(x => s += x[1]); let v = r() * s; for (const x of a){ v -= x[1]; if (v <= 0) return x[0]; } return a[0][0]; }
NV.randomShape = function(rnd){
  const r = rnd || Math.random, fem = r() < 0.5, b = wpick(W_BODY, r), L = { b, h:'', hat:'', acc:[], ci:{}, fem };
  L.h = fem || b === 'aodai' ? ['duoi', 'dai', 'bui', 'ngang', 'xoa'][Math.floor(r() * 5)] : ['ngan', 'dinh', 'vuot', 'xoan', 'ngan', 'rau'][Math.floor(r() * (r() < 0.25 ? 6 : 5))];
  const hr = r(); if (b !== 'aodai' && b !== 'vest'){ if (hr < 0.2) L.hat = r() < 0.6 ? 'len' : 'lentron'; else if (hr < 0.26) L.hat = 'luoitrai'; else if (hr < 0.31) L.hat = fem ? 'coi' : 'noi'; else if (hr < 0.34) L.hat = 'non'; }
  else if (b === 'aodai' && hr < 0.3) L.hat = 'non';
  if (b !== 'aodai' && r() < 0.38) L.acc.push('khan');
  if (b !== 'aodai' && b !== 'vest'){ const ar = r(); if (ar < 0.2) L.acc.push('balo'); else if (ar < 0.3) L.acc.push('mayanh'); }
  if (r() < 0.12) L.acc.push('kinh');
  return L;
};
const TOPS = [1, 2, 3, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 18, 22, 26, 28, 29, 33], BOT = [10, 20, 21, 23, 24, 25, 19, 17], COAT = [18, 17, 23, 24, 26, 20, 16, 6, 10];
NV.randomColors = function(L, rnd){
  const r = rnd || Math.random, pk = a => a[Math.floor(r() * a.length)], b = L.b, ci = L.ci = {};
  ci.skin = pk([1, 1, 2, 2, 3, 3, 3, 4, 6, 5]); ci.hair = L.h === 'rau' ? 8 + Math.floor(r() * 2) : r() < 0.82 ? 1 + Math.floor(r() * 4) : 1 + Math.floor(r() * 7);
  if (b === 'aodai'){ ci.top = pk([33, 13, 14, 15, 3, 7, 29, 12, 27, 5]); if (r() < 0.25) ci.bottom = 24; }
  else if (b === 'vest'){ if (r() < 0.5){ const v = pk([24, 10, 23, 26]); ci.top = v; ci.bottom = v; } }
  else if (b === 'khoac'){ ci.top = pk(COAT); ci.top2 = pk([15, 16, 1, 9, 22, 30]); ci.bottom = pk(BOT); }
  else if (b === 'khonu' || b === 'khonam'){ }
  else { ci.top = pk(TOPS); ci.bottom = pk(BOT); if (b === 'len' && r() < 0.4) ci.top2 = pk([15, 16, 24, 3]); if (b === 'yem'){ ci.bottom = ci.top; ci.top2 = pk([15, 16, 4, 14]); } }
  if (L.hat === 'len' || L.hat === 'lentron' || L.hat === 'noi' || L.hat === 'luoitrai' || L.hat === 'baohiem') ci.hat = pk(TOPS);
  if ((L.acc || []).includes('khan')) ci.scarf = pk([1, 3, 4, 6, 9, 13, 15, 27, 28, 5, 22]);
  return L;
};
NV.random = rnd => NV.randomColors(NV.randomShape(rnd), rnd);

/* ---- khuôn lưới gộp theo tổ hợp thân|tóc|mũ|phụ kiện: các bảng đỉnh dùng chung cho mọi nhân vật cùng tổ hợp ---- */
function template(L){
  const acc = (L.acc || []).slice().sort(), key = [L.b, L.h || '', L.hat || '', acc.join('+')].join('|');
  let t = TPL.get(key); if (t) return t;
  const items = []; const hat = L.hat && PART.hat[L.hat];
  (PART.body[L.b] || H.body[0]).items.forEach(it => items.push({ it }));
  if (L.h && PART.hair[L.h]) PART.hair[L.h].items.forEach(it => items.push({ it, cut:hat ? hat.cut : null }));
  if (hat) hat.items.forEach(it => items.push({ it }));
  acc.forEach(a => { if (PART.acc[a]) PART.acc[a].items.forEach(it => items.push({ it })); });
  let nv = 0, nt = 0; items.forEach(x => { nv += x.it.g.n; nt += x.it.g.tri; });
  /* tách đỉnh theo (đỉnh gốc, ô màu) */
  const pos = [], nrm = [], ji = [], jw = [], slot = [], idx = new Uint16Array(nt * 3); let ni = 0, n = 0;
  items.forEach(x => {
    const g = x.it.g, fs = x.it.fs, map = new Map();
    for (let f = 0; f < g.tri; f++){
      const a = g.idx[f * 3], b = g.idx[f * 3 + 1], c = g.idx[f * 3 + 2];
      if (x.cut){ const y0 = x.cut[0] * H.k, tl = x.cut[1], P = g.pos;   /* đội mũ: bỏ các mặt tóc có đỉnh nhô lên trên vành mũ */
        if (P[a * 3 + 1] >= y0 + tl * P[a * 3 + 2] || P[b * 3 + 1] >= y0 + tl * P[b * 3 + 2] || P[c * 3 + 1] >= y0 + tl * P[c * 3 + 2]) continue; }
      const s = fs[f];
      for (let k = 0; k < 3; k++){
        const v = g.idx[f * 3 + k], kk = v * 16 + s; let m = map.get(kk);
        if (m === undefined){ m = n++; map.set(kk, m); pos.push(g.pos[v * 3], g.pos[v * 3 + 1], g.pos[v * 3 + 2]); nrm.push(g.nrm[v * 3], g.nrm[v * 3 + 1], g.nrm[v * 3 + 2]);
          ji.push(g.ji[v * 4], g.ji[v * 4 + 1], g.ji[v * 4 + 2], g.ji[v * 4 + 3]); jw.push(g.jw[v * 4], g.jw[v * 4 + 1], g.jw[v * 4 + 2], g.jw[v * 4 + 3]); slot.push(s); }
        idx[ni++] = m;
      }
    }
  });
  t = { key, ref:0, n, tri:ni / 3, slot:Uint8Array.from(slot),
    pos:new T.BufferAttribute(Float32Array.from(pos), 3), nrm:new T.BufferAttribute(Int8Array.from(nrm), 3, true),
    ji:new T.BufferAttribute(Uint8Array.from(ji), 4), jw:new T.BufferAttribute(Uint8Array.from(jw), 4, true), index:new T.BufferAttribute(idx.slice(0, ni), 1) };
  TPL.set(key, t); return t;
}
const SPH = new T.Sphere(new T.Vector3(0, 0.85, 0), 1.35), BOX = new T.Box3(new T.Vector3(-0.9, -0.1, -0.9), new T.Vector3(0.9, 1.9, 0.9));
const IDENT = new T.Matrix4(); let DUMMY = null, DINV = null;
function linear(hex, out){ const c = new T.Color(hex).convertSRGBToLinear(); out[0] = c.r; out[1] = c.g; out[2] = c.b; return out; }

/* ---- nhân vật ---- */
function Char(look, o){
  o = o || {};
  this.group = new T.Group(); this.mesh = null; this.shadow = !!o.shadow;
  this.st = 'Idle'; this.tt = Math.random() * 4; this.w = 1; this.last = 0; this.em = null; this.over = null; this.spd = 1;
  this.q = new Float32Array(NB * 4); this.t = new Float32Array(NB * 3); this.fq = new Float32Array(NB * 4); this.ft = new Float32Array(NB * 3);
  this.group.userData = { real:true, nv:this, shirt:[] };
  this.setLook(look);
  this.sample('Idle', this.tt, 1); this.write();
}
function paint(t, L, col){
  const cs = NV.colorsOf(L), lut = [], tmp = [0, 0, 0];
  NV.SLOTS.forEach((s, i) => { linear(cs[s] || '#ff00ff', tmp); lut[i] = [Math.round(tmp[0] * 65535), Math.round(tmp[1] * 65535), Math.round(tmp[2] * 65535)]; });
  for (let i = 0; i < t.n; i++){ const c = lut[t.slot[i]]; col[i * 3] = c[0]; col[i * 3 + 1] = c[1]; col[i * 3 + 2] = c[2]; }
}
/* trả lưới của một nhân vật: các bảng đỉnh dùng chung chỉ được giải phóng khi không còn nhân vật nào dùng khuôn đó */
function release(g, t){
  if (--t.ref > 0){ g.deleteAttribute('position'); g.deleteAttribute('normal'); g.deleteAttribute('skinIndex'); g.deleteAttribute('skinWeight'); g.setIndex(null); }
  else TPL.delete(t.key);
  g.dispose();
}
Char.prototype.setLook = function(look){
  const L = typeof look === 'string' ? (NV.decode(look) || NV.decode('N0100')) : look; this.look = L;
  const t = template(L);
  if (this.tpl === t){ const a = this.mesh.geometry.attributes.color; paint(t, L, a.array); a.needsUpdate = true; return; }   /* cùng hình dáng: chỉ tô lại màu */
  const g = new T.BufferGeometry();
  g.setAttribute('position', t.pos); g.setAttribute('normal', t.nrm); g.setAttribute('skinIndex', t.ji); g.setAttribute('skinWeight', t.jw); g.setIndex(t.index);
  const col = new Uint16Array(t.n * 3); paint(t, L, col);
  g.setAttribute('color', new T.BufferAttribute(col, 3, true)); g.boundingSphere = SPH; g.boundingBox = BOX; t.ref++;
  if (this.mesh){ release(this.mesh.geometry, this.tpl); this.tpl = t; this.mesh.geometry = g; return; }
  this.tpl = t;
  if (!DUMMY){ DUMMY = []; DINV = []; for (let i = 0; i < NB; i++){ DUMMY.push(new T.Bone()); DINV.push(IDENT); } }
  const sk = new T.Skeleton(DUMMY, DINV), self = this;
  sk.update = function(){ if (this.boneTexture && self.dirty){ this.boneTexture.needsUpdate = true; self.dirty = false; } };
  const m = this.mesh = new T.SkinnedMesh(g, MAT); m.bindMode = 'detached'; m.bind(sk, IDENT); m.castShadow = this.shadow; m.receiveShadow = false;
  this.group.add(m);
};
Char.prototype.dispose = function(){ if (!this.mesh || !this.tpl) return; release(this.mesh.geometry, this.tpl); this.tpl = null; if (this.mesh.skeleton.boneTexture) this.mesh.skeleton.boneTexture.dispose(); };
/* đưa nhân vật về trạng thái đứng yên (khi lấy lại từ kho để dùng cho người khác) */
Char.prototype.reset = function(){ this.em = null; this.over = null; this.st = 'Idle'; this.w = 1; this.last = 0; this.tt = Math.random() * 4; };
/* lấy mẫu một đoạn chuyển động tại thời điểm tt (giây) rồi trộn vào tư thế hiện tại với trọng số w (1 = thay hẳn) */
Char.prototype.sample = function(name, tt, w){
  const c = CL[name] || CL.Idle, q = this.q, t = this.t; let f = tt * H.fps, i0, i1, k;
  if (c.loop){ f = ((f % c.n) + c.n) % c.n; i0 = Math.floor(f); i1 = (i0 + 1) % c.n; k = f - i0; }
  else { f = Math.max(0, Math.min(c.n - 1, f)); i0 = Math.floor(f); i1 = Math.min(c.n - 1, i0 + 1); k = f - i0; }
  const A = i0 * NB * 4, B = i1 * NB * 4, At = i0 * NB * 3, Bt = i1 * NB * 3, cq = c.q, ct = c.t, k1 = 1 - k, fq = this.fq, ft = this.ft, w1 = 1 - w;
  for (let b = 0; b < NB; b++){
    const o = b * 4, p = b * 3;
    let x = cq[A + o], y = cq[A + o + 1], z = cq[A + o + 2], ww = cq[A + o + 3], x2 = cq[B + o], y2 = cq[B + o + 1], z2 = cq[B + o + 2], w2 = cq[B + o + 3];
    if (x * x2 + y * y2 + z * z2 + ww * w2 < 0){ x2 = -x2; y2 = -y2; z2 = -z2; w2 = -w2; }
    x = x * k1 + x2 * k; y = y * k1 + y2 * k; z = z * k1 + z2 * k; ww = ww * k1 + w2 * k;
    let tx = ct[At + p] * k1 + ct[Bt + p] * k, ty = ct[At + p + 1] * k1 + ct[Bt + p + 1] * k, tz = ct[At + p + 2] * k1 + ct[Bt + p + 2] * k;
    if (w < 1){
      let fx = fq[o], fy = fq[o + 1], fz = fq[o + 2], fw = fq[o + 3]; if (x * fx + y * fy + z * fz + ww * fw < 0){ fx = -fx; fy = -fy; fz = -fz; fw = -fw; }
      x = fx * w1 + x * w; y = fy * w1 + y * w; z = fz * w1 + z * w; ww = fw * w1 + ww * w;
      tx = ft[p] * w1 + tx * w; ty = ft[p + 1] * w1 + ty * w; tz = ft[p + 2] * w1 + tz * w;
    }
    const l = 1 / Math.sqrt(x * x + y * y + z * z + ww * ww);
    q[o] = x * l; q[o + 1] = y * l; q[o + 2] = z * l; q[o + 3] = ww * l; t[p] = tx; t[p + 1] = ty; t[p + 2] = tz;
  }
};
const WQ = new Float32Array(32 * 4), WP = new Float32Array(32 * 3);
/* tính ma trận xương từ tư thế hiện tại (kèm các góc chỉnh tay chân nếu có) và ghi vào bảng của lưới */
Char.prototype.write = function(){
  const q = this.q, t = this.t, ov = this.over, sk = this.mesh.skeleton, M = sk.boneMatrices;
  for (let b = 0; b < NB; b++){
    const o = b * 4, p = b * 3, pa = PAR[b]; let x = q[o], y = q[o + 1], z = q[o + 2], w = q[o + 3], px = t[p], py = t[p + 1], pz = t[p + 2];
    if (pa >= 0){
      const a = pa * 4, ax = WQ[a], ay = WQ[a + 1], az = WQ[a + 2], aw = WQ[a + 3];
      /* vị trí = cha + quay(cha, t) */
      const ix = aw * px + ay * pz - az * py, iy = aw * py + az * px - ax * pz, iz = aw * pz + ax * py - ay * px, iw = -ax * px - ay * py - az * pz;
      px = ix * aw + iw * -ax + iy * -az - iz * -ay + WP[pa * 3]; py = iy * aw + iw * -ay + iz * -ax - ix * -az + WP[pa * 3 + 1]; pz = iz * aw + iw * -az + ix * -ay - iy * -ax + WP[pa * 3 + 2];
      const nx = aw * x + ax * w + ay * z - az * y, ny = aw * y - ax * z + ay * w + az * x, nz = aw * z + ax * y - ay * x + az * w, nw = aw * w - ax * x - ay * y - az * z;
      x = nx; y = ny; z = nz; w = nw;
    }
    if (ov && ov[b]){ const e = ov[b], ax = e[0], ay = e[1], az = e[2], aw = e[3];
      const nx = aw * x + ax * w + ay * z - az * y, ny = aw * y - ax * z + ay * w + az * x, nz = aw * z + ax * y - ay * x + az * w, nw = aw * w - ax * x - ay * y - az * z; x = nx; y = ny; z = nz; w = nw; }
    WQ[o] = x; WQ[o + 1] = y; WQ[o + 2] = z; WQ[o + 3] = w; WP[p] = px; WP[p + 1] = py; WP[p + 2] = pz;
  }
  if (ov) for (const [ul, ll, ft] of OV_FOOT){   /* bàn chân là xương rời (gắn vào gốc) nên phải quay theo đùi rồi theo ống chân */
    for (let s = 0; s < 2; s++){ const pv = s ? ll : ul, e = ov[pv]; if (!e) continue;
      const ax = e[0], ay = e[1], az = e[2], aw = e[3], dx = WP[ft * 3] - WP[pv * 3], dy = WP[ft * 3 + 1] - WP[pv * 3 + 1], dz = WP[ft * 3 + 2] - WP[pv * 3 + 2];
      const ix = aw * dx + ay * dz - az * dy, iy = aw * dy + az * dx - ax * dz, iz = aw * dz + ax * dy - ay * dx, iw = -ax * dx - ay * dy - az * dz;
      WP[ft * 3] = WP[pv * 3] + ix * aw + iw * -ax + iy * -az - iz * -ay; WP[ft * 3 + 1] = WP[pv * 3 + 1] + iy * aw + iw * -ay + iz * -ax - ix * -az; WP[ft * 3 + 2] = WP[pv * 3 + 2] + iz * aw + iw * -az + ix * -ay - iy * -ax;
      const o = ft * 4, x = WQ[o], y = WQ[o + 1], z = WQ[o + 2], w = WQ[o + 3];
      WQ[o] = aw * x + ax * w + ay * z - az * y; WQ[o + 1] = aw * y - ax * z + ay * w + az * x; WQ[o + 2] = aw * z + ax * y - ay * x + az * w; WQ[o + 3] = aw * w - ax * x - ay * y - az * z; } }
  for (let b = 0; b < NB; b++){
    const o = b * 4, p = b * 3, ax = WQ[o], ay = WQ[o + 1], az = WQ[o + 2], aw = WQ[o + 3], bx = IBQ[o], by = IBQ[o + 1], bz = IBQ[o + 2], bw = IBQ[o + 3], tx = IBT[p], ty = IBT[p + 1], tz = IBT[p + 2];
    const x = aw * bx + ax * bw + ay * bz - az * by, y = aw * by - ax * bz + ay * bw + az * bx, z = aw * bz + ax * by - ay * bx + az * bw, w = aw * bw - ax * bx - ay * by - az * bz;
    const ix = aw * tx + ay * tz - az * ty, iy = aw * ty + az * tx - ax * tz, iz = aw * tz + ax * ty - ay * tx, iw = -ax * tx - ay * ty - az * tz;
    const m = b * 16, x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
    M[m] = 1 - (yy + zz); M[m + 1] = xy + wz; M[m + 2] = xz - wy; M[m + 3] = 0; M[m + 4] = xy - wz; M[m + 5] = 1 - (xx + zz); M[m + 6] = yz + wx; M[m + 7] = 0; M[m + 8] = xz + wy; M[m + 9] = yz - wx; M[m + 10] = 1 - (xx + yy); M[m + 11] = 0;
    M[m + 12] = WP[p] + ix * aw + iw * -ax + iy * -az - iz * -ay; M[m + 13] = WP[p + 1] + iy * aw + iw * -ay + iz * -ax - ix * -az; M[m + 14] = WP[p + 2] + iz * aw + iw * -az + ix * -ay - iy * -ax; M[m + 15] = 1;
  }
  this.dirty = true; if (sk.boneTexture) sk.boneTexture.needsUpdate = true;
};
/* state: 'Idle' | 'Walk' | 'Run' | 'Jump' | tên đoạn khác. phase: với Walk/Run là pha bước chân (rad, 2π = một chu kỳ hai bước); với Jump là tiến độ 0..1 */
const PHASED = { Walk:1, Run:1, Walk_Carry:1, Run_Carry:1 };
Char.prototype.tick = function(state, phase){
  const now = performance.now(), dt = this.last ? Math.min(0.1, (now - this.last) / 1000) : 0.016; this.last = now;
  if (this.em){
    if (state !== 'Idle' && !this.em.hold) this.em = null;                                                   /* đang đi thì bỏ động tác */
    else if (this.st === this.em.clip && !this.em.hold && this.tt >= CL[this.em.clip].dur) this.em = null;   /* làm xong */
    else state = this.em.clip;
  }
  if (state !== this.st){ this.fq.set(this.q); this.ft.set(this.t); this.w = 0; this.st = state; this.tt = state === 'Idle' ? Math.random() * 4 : 0; }
  this.tt += dt * this.spd; if (this.w < 1) this.w = Math.min(1, this.w + dt / 0.16);
  const c = CL[state] || CL.Idle; let tt = this.tt;
  if (PHASED[state]) tt = phase / TAU * c.dur; else if (state === 'Jump') tt = (0.16 + 0.5 * Math.max(0, Math.min(1, phase))) * c.dur / 1.0417;
  this.sample(state, tt, this.w); this.write();
};
Char.prototype.emote = function(clip, hold){ if (CL[clip]) this.em = { clip, hold:!!hold }; };
/* góc chỉnh thêm cho tay chân trong hệ của nhân vật: { tên xương: [rx, ry, rz] }, null để bỏ */
const E = new T.Euler(), Q = new T.Quaternion();
Char.prototype.setOver = function(o){
  if (!o){ this.over = null; return; }
  const ov = this.over || (this.over = []); ov.length = 0;
  for (const k in o){ const b = BI[k]; if (b === undefined) continue; const r = o[k]; Q.setFromEuler(E.set(r[0] || 0, r[1] || 0, r[2] || 0, 'ZYX')); ov[b] = [Q.x, Q.y, Q.z, Q.w]; }
};
NV.make = (look, o) => new Char(look, o);
NV.Char = Char;
NV.stats = () => ({ templates:TPL.size, keys:[...TPL.keys()] });
})();
