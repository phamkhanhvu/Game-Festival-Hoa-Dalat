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
  NV.AM_LIST.forEach(([id, name]) => { if (!NV.LIST.body.some(x => x.id === id)) NV.LIST.body.push({ id, name, col:{} }); });   /* nối vào cuối danh sách để mã ngoại hình cũ không đổi */
  MAT = new T.MeshLambertMaterial({ vertexColors:true, skinning:true });
  NV.material = MAT; NV.ready = true; BI = {}; H.bones.forEach((n, i) => BI[n] = i);
  OV_FOOT = [[BI['UpperLeg.L'], BI['LowerLeg.L'], BI['Foot.L']], [BI['UpperLeg.R'], BI['LowerLeg.R'], BI['Foot.R']]];
  return NV;
};
let BI = {}, OV_FOOT = [];

/* ---- An và Mai (anmai.bin, dựng bằng tools/mau3d/build_anmai.mjs từ mẫu của chủ dự án): mỗi bộ đồ là một "thân" trọn gói trong NV.LIST.body (tóc, phụ kiện liền áo quần), lưới riêng, khung 17 xương riêng.
   Idle và Walk là chuyển động gốc của mẫu. Các đoạn khác (chạy, nhảy, bê đồ, reo mừng, cúi nhặt, ngồi) chuyển từ bộ nhân vật chung sang khung này:
   lấy phần quay của từng xương so với tư thế đứng ở bộ chung rồi áp lên tư thế đứng của An, Mai. RIG = bộ xương + chuyển động mà một nhân vật đang dùng (null = bộ chung). ---- */
const AM = { ok:false, body:{}, rig:{} };
NV.AM = AM; NV.AM_LIST = [['an1', 'An · Cà phê'], ['an2', 'An · Đồi thông'], ['an3', 'An · Dạo phố'], ['mai1', 'Mai · Cà phê'], ['mai2', 'Mai · Đồi thông'], ['mai3', 'Mai · Dạo phố']];
NV.isAM = b => !!AM_ID[b]; const AM_ID = {}; NV.AM_LIST.forEach(a => { AM_ID[a[0]] = 1; });
/* màu áo, tóc cho hình đại diện nhỏ trên màn chính */
const AM_COL = { an1:{ top:'#e5a437', hair:'#4a2620' }, an2:{ top:'#1f6b47', hair:'#7a3a22' }, an3:{ top:'#f2cc3a', hair:'#241c24' }, mai1:{ top:'#1e2150', hair:'#4a2028' }, mai2:{ top:'#c3a3e0', hair:'#4a2028' }, mai3:{ top:'#a9c58a', hair:'#4a2028' } };
const AM_MAP = { Root:'Bone', Hips:'Body', Spine:'Torso', Neck:'Neck', Head:'Head', 'Arm.L':'UpperArm.L', 'Forearm.L':'LowerArm.L', 'Hand.L':'Fist.L', 'Arm.R':'UpperArm.R', 'Forearm.R':'LowerArm.R', 'Hand.R':'Fist.R',
  'Thigh.L':'UpperLeg.L', 'Shin.L':'LowerLeg.L', 'Foot.L':'Foot.L', 'Thigh.R':'UpperLeg.R', 'Shin.R':'LowerLeg.R', 'Foot.R':'Foot.R' };
/* quay thế giới của mọi xương ở khung f của một đoạn */
function fkQ(c, f, nb, par){ const W = []; for (let b = 0; b < nb; b++){ const o = (f * nb + b) * 4, q = new T.Quaternion(c.q[o], c.q[o + 1], c.q[o + 2], c.q[o + 3]).normalize(); W.push(par[b] >= 0 ? W[par[b]].clone().multiply(q) : q); } return W; }
NV.loadAM = function(buf){
  const dv = new DataView(buf); if (dv.getUint32(0, true) !== 0x31304d41) throw new Error('anmai.bin sai định dạng');
  const jl = dv.getUint32(4, true), A = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, jl))), D = buf.slice(8 + jl);
  for (const who in A.chars){ const c = A.chars[who], nb = c.bones.length, ib = new Float32Array(D, c.ib, nb * 16), R = { nb, par:Int8Array.from(c.parent), ibq:new Float32Array(nb * 4), ibt:new Float32Array(nb * 3), clips:{}, bi:{}, foot:null };
    const m = new T.Matrix4(), p = new T.Vector3(), q = new T.Quaternion(), s = new T.Vector3();
    for (let b = 0; b < nb; b++){ m.fromArray(ib, b * 16).decompose(p, q, s); q.toArray(R.ibq, b * 4); p.toArray(R.ibt, b * 3); if (BI[AM_MAP[c.bones[b]]] !== undefined) R.bi[AM_MAP[c.bones[b]]] = b; }
    for (const k in c.clips){ const e = c.clips[k], qi = new Int16Array(D, e.q, e.n * nb * 4); R.clips[k] = { n:e.n, fps:e.fps, loop:true, dur:e.n / e.fps, q:Float32Array.from(qi, v => v / 32767), t:new Float32Array(D, e.t, e.n * nb * 3) }; }
    /* chuyển các đoạn còn lại từ bộ chung */
    const src = c.bones.map(n => BI[AM_MAP[n]]), S0 = fkQ(CL.Idle, 0, NB, PAR).map(x => x.invert()), D0 = fkQ(R.clips.Idle, 0, nb, R.par), hip = c.bones.indexOf('Hips'), sh = src[hip], T0 = CL.Idle.t, H0 = R.clips.Idle.t;
    for (const k in CL){ if (R.clips[k]) continue; const e = CL[k], oq = new Float32Array(e.n * nb * 4), ot = new Float32Array(e.n * nb * 3);
      for (let f = 0; f < e.n; f++){ const W = fkQ(e, f, NB, PAR), N = src.map((b, i) => W[b].clone().multiply(S0[b]).multiply(D0[i]));
        for (let b = 0; b < nb; b++){ (R.par[b] >= 0 ? N[R.par[b]].clone().invert().multiply(N[b]) : N[b].clone()).toArray(oq, (f * nb + b) * 4); for (let i = 0; i < 3; i++) ot[(f * nb + b) * 3 + i] = H0[b * 3 + i] + (b === hip ? e.t[(f * NB + sh) * 3 + i] - T0[sh * 3 + i] : 0); } }
      R.clips[k] = { n:e.n, fps:H.fps, loop:e.loop, dur:e.dur, q:oq, t:ot }; }
    AM.rig[who] = R;
    /* váy dài: bước chạy, bước bê đồ ngắn lại một nửa để vải không bị kéo rách */
    const V = AM.rig[who + 'V'] = Object.assign({}, R, { clips:Object.assign({}, R.clips) }), qa = new T.Quaternion(), qb = new T.Quaternion();
    ['Run', 'Run_Carry', 'Walk_Carry'].forEach(k => { const e = V.clips[k] = Object.assign({}, R.clips[k]); e.q = e.q.slice(); c.bones.forEach((n, b) => { if (!/^(Thigh|Shin|Foot)/.test(n)) return; qb.fromArray(R.clips.Idle.q, b * 4); for (let f = 0; f < e.n; f++) qa.fromArray(e.q, (f * nb + b) * 4).slerp(qb, 0.5).toArray(e.q, (f * nb + b) * 4); }); }); }
  A.models.forEach(M => { const n = M.n, q = new Uint16Array(D, M.pos, n * 3), pos = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) pos[i] = M.min[i % 3] + q[i] / 65535 * M.size[i % 3];
    let dl = null; if (M.delta !== undefined){ const d = new Int16Array(D, M.delta, n * 3); dl = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) dl[i] = d[i] / 32767 * M.dk; }
    AM.body[M.id] = { who:M.who, no:+M.id.slice(-1), pieces:M.pieces, pos, dl, mo:M.mo || null, fit:M.fit, nrm:new Int8Array(D, M.nrm, n * 3), col:new Uint16Array(D, M.col, n * 3), ji:new Uint8Array(D, M.ji, n * 4), jw:new Uint8Array(D, M.jw, n * 4), ji2:new Uint8Array(D, M.ji2, n * 4), jw2:new Uint8Array(D, M.jw2, n * 4), idx:new Uint16Array(D, M.idx, M.tri * 3) }; });
  AM.mat = new T.MeshLambertMaterial({ vertexColors:true, skinning:true, side:T.DoubleSide }); AM.matMo = AM.mat.clone(); AM.matMo.morphTargets = true;
  AM.ok = true; return NV;
};

/* món đang mặc của An, Mai: mã ngoại hình dùng lại năm ô màu (tóc, áo, quần váy, giày, mũ = phụ kiện): 0 = theo bộ, 1–3 = lấy của bộ thứ mấy, phụ kiện 4 = không đeo */
const AM_SLOT = { hair:'hair', top:'top', bottom:'bottom', shoes:'shoes', acc:'hat' };
NV.AM_SLOT = AM_SLOT;
NV.AM_PART = { An:{ hair:['Rẽ ngôi', 'Gợn nhẹ', 'Vuốt lệch'], top:['Pha chế', 'Khoác', 'Hoodie'], bottom:['Jeans', 'Kaki', 'Quần ngắn'], shoes:['Bốt da', 'Giày xanh', 'Giày cam'], acc:['Mũ xanh', 'Kính', 'Tai nghe'] }, Mai:{ hair:['Bob', 'Búi cao', 'Hai bên'], top:['Viền thêu', 'Len tím', 'Sơ mi'], bottom:['Váy dài', 'Xếp ly', 'Jeans'], shoes:['Bốt da', 'Thể thao', 'Đỏ'], acc:['Hoa vàng', 'Mũ nồi', 'Nơ đỏ'] } };
NV.amWear = function(L){ const no = +L.b.slice(-1), o = { who:L.b[0] === 'a' ? 'An' : 'Mai' }; for (const k in AM_SLOT){ const v = (L.ci && L.ci[AM_SLOT[k]]) | 0; o[k] = v >= 1 && v <= 3 ? v : k === 'acc' && v === 4 ? 4 : no; } return o; };
/* ghép lưới từ các món; người cùng cách phối dùng chung một lưới (đếm số người dùng) */
const AM_TPL = new Map();
function amGet(L){
  const w = NV.amWear(L), low = w.who.toLowerCase(), key = low + w.hair + w.top + w.bottom + w.shoes + w.acc; let t = AM_TPL.get(key); if (t) return t;
  const use = [['base', 1], ['hair', w.hair], ['top', w.top], ['bottom', w.bottom], ['shoes', w.shoes]]; if (w.acc < 4) use.push(['acc', w.acc]);
  const sel = []; let n = 0, ni = 0; use.forEach(([slot, no]) => { const S = AM.body[low + no]; S.pieces.forEach(p => { if (p[0] === slot){ sel.push([S, p]); n += p[2] - p[1]; ni += p[4] - p[3]; } }); });
  const pos = new Float32Array(n * 3), nrm = new Int8Array(n * 3), col = new Uint16Array(n * 3), ji = new Uint8Array(n * 4), jw = new Uint8Array(n * 4), ji2 = new Uint8Array(n * 4), jw2 = new Uint8Array(n * 4), idx = new Uint16Array(ni), mb = AM.body[low + w.bottom], dl = mb.dl ? new Float32Array(n * 3) : null; let v = 0, q = 0;
  sel.forEach(([S, [, a, b, i0, i1]]) => { pos.set(S.pos.subarray(a * 3, b * 3), v * 3); nrm.set(S.nrm.subarray(a * 3, b * 3), v * 3); col.set(S.col.subarray(a * 3, b * 3), v * 3); ji.set(S.ji.subarray(a * 4, b * 4), v * 4); jw.set(S.jw.subarray(a * 4, b * 4), v * 4); ji2.set(S.ji2.subarray(a * 4, b * 4), v * 4); jw2.set(S.jw2.subarray(a * 4, b * 4), v * 4);
    if (dl && S.dl) dl.set(S.dl.subarray(a * 3, b * 3), v * 3); for (let i = i0; i < i1; i++) idx[q++] = S.idx[i] - a + v; v += b - a; });
  const g = new T.BufferGeometry(), g2 = new T.BufferGeometry(), at = { position:new T.BufferAttribute(pos, 3), normal:new T.BufferAttribute(nrm, 3, true), color:new T.BufferAttribute(col, 3, true) }, ix = new T.BufferAttribute(idx, 1);
  [[g, ji, jw], [g2, ji2, jw2]].forEach(([e, a, b]) => { for (const k in at) e.setAttribute(k, at[k]); e.setAttribute('skinIndex', new T.BufferAttribute(a, 4)); e.setAttribute('skinWeight', new T.BufferAttribute(b, 4, true)); e.setIndex(ix); e.boundingSphere = SPH; e.boundingBox = BOX; });
  /* váy dài của Mai: vải đưa theo nhịp chân bằng morph. g2: vạt váy, tạp dề bám theo chân, dùng khi chạy, nhảy, cúi, ngồi xe */
  if (dl){ g.morphAttributes.position = [new T.BufferAttribute(dl, 3)]; g.morphTargetsRelative = true; }
  t = { key, ref:0, g, g2, rig:AM.rig[w.who + (dl ? 'V' : '')], mo:dl ? mb.mo : null, fit:AM.body[low + w.top].fit, tri:ni / 3 }; AM_TPL.set(key, t); return t;
}
function amFree(t){ if (t && --t.ref <= 0){ AM_TPL.delete(t.key); t.g.dispose(); t.g2.dispose(); } }
NV.amStats = () => AM_TPL.size;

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
  if (AM_COL[L.b]){ const w = NV.amWear(L), k = w.who.toLowerCase(); c.top = AM_COL[k + w.top].top; c.hair = AM_COL[k + w.hair].hair; return c; }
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
  this.rig = null; this.setLook(look);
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
  const A = AM.ok && AM_ID[L.b] ? amGet(L) : null, was = this.rig, old = this.am; if (A) A.ref++; this.rig = A ? A.rig : null; this.mo = A ? A.mo : null; this.am = A;
  if (was !== this.rig){ this.over = null; this.w = 1; if (this.mesh) this.sample(this.st, this.tt, 1); }
  if (!A && old && this.mesh) this.amOld = old;
  if (A){
    if (this.tpl){ release(this.mesh.geometry, this.tpl); this.tpl = null; }
    if (!this.mesh) this.newMesh(A.g, AM.mat); this.mesh.geometry = A.g; this.mesh.material = A.mo ? AM.matMo : AM.mat; this.mesh.morphTargetInfluences = undefined; this.mesh.updateMorphTargets(); if (old) amFree(old); if (was || this.mesh) this.write(); return;
  }
  const t = template(L);
  if (this.tpl === t){ const a = this.mesh.geometry.attributes.color; paint(t, L, a.array); a.needsUpdate = true; return; }   /* cùng hình dáng: chỉ tô lại màu */
  const g = new T.BufferGeometry();
  g.setAttribute('position', t.pos); g.setAttribute('normal', t.nrm); g.setAttribute('skinIndex', t.ji); g.setAttribute('skinWeight', t.jw); g.setIndex(t.index);
  const col = new Uint16Array(t.n * 3); paint(t, L, col);
  g.setAttribute('color', new T.BufferAttribute(col, 3, true)); g.boundingSphere = SPH; g.boundingBox = BOX; t.ref++;
  if (this.mesh){ if (this.tpl) release(this.mesh.geometry, this.tpl); this.tpl = t; this.mesh.geometry = g; this.mesh.material = MAT; this.mesh.morphTargetInfluences = undefined; if (this.amOld){ amFree(this.amOld); this.amOld = null; } if (was !== this.rig) this.write(); return; }
  this.tpl = t; this.newMesh(g, MAT);
};
Char.prototype.newMesh = function(g, mat){
  if (!DUMMY){ DUMMY = []; DINV = []; for (let i = 0; i < NB; i++){ DUMMY.push(new T.Bone()); DINV.push(IDENT); } }
  const sk = new T.Skeleton(DUMMY, DINV), self = this;
  sk.update = function(){ if (this.boneTexture && self.dirty){ this.boneTexture.needsUpdate = true; self.dirty = false; } };
  const m = this.mesh = new T.SkinnedMesh(g, mat); m.bindMode = 'detached'; m.bind(sk, IDENT); m.castShadow = this.shadow; m.receiveShadow = false;
  this.group.add(m);
};
Char.prototype.dispose = function(){ if (!this.mesh) return; if (this.am){ amFree(this.am); this.am = null; } if (this.tpl) release(this.mesh.geometry, this.tpl); this.tpl = null; if (this.mesh.skeleton.boneTexture) this.mesh.skeleton.boneTexture.dispose(); };
/* đưa nhân vật về trạng thái đứng yên (khi lấy lại từ kho để dùng cho người khác) */
Char.prototype.reset = function(){ this.em = null; this.over = null; this.st = 'Idle'; this.w = 1; this.last = 0; this.tt = Math.random() * 4; };
/* lấy mẫu một đoạn chuyển động tại thời điểm tt (giây) rồi trộn vào tư thế hiện tại với trọng số w (1 = thay hẳn) */
Char.prototype.sample = function(name, tt, w){
  this.sn = name;
  const R = this.rig, NBR = R ? R.nb : NB, c = R ? R.clips[name] || R.clips.Idle : CL[name] || CL.Idle, q = this.q, t = this.t; let f = tt * (c.fps || H.fps), i0, i1, k;
  if (c.loop){ f = ((f % c.n) + c.n) % c.n; i0 = Math.floor(f); i1 = (i0 + 1) % c.n; k = f - i0; }
  else { f = Math.max(0, Math.min(c.n - 1, f)); i0 = Math.floor(f); i1 = Math.min(c.n - 1, i0 + 1); k = f - i0; }
  const A = i0 * NBR * 4, B = i1 * NBR * 4, At = i0 * NBR * 3, Bt = i1 * NBR * 3, cq = c.q, ct = c.t, k1 = 1 - k, fq = this.fq, ft = this.ft, w1 = 1 - w;
  if (this.mo){ const mv = this.mo[name], v = mv ? mv[i0] * (1 - k) + mv[i1] * k : 0; this.mv = w < 1 ? (this.fmv || 0) * (1 - w) + v * w : v; }
  for (let b = 0; b < NBR; b++){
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
  const q = this.q, t = this.t, ov = this.over, sk = this.mesh.skeleton, M = sk.boneMatrices, R = this.rig, NBR = R ? R.nb : NB, PA = R ? R.par : PAR, IQ = R ? R.ibq : IBQ, IT = R ? R.ibt : IBT;
  if (this.am && this.am.g2){ const leg = this.am.fit || (this.sn !== 'Idle' && this.sn !== 'Walk' && this.sn !== 'Victory') || (ov && (ov[R.bi['UpperLeg.L']] || ov[R.bi['UpperLeg.R']])), G = leg ? this.am.g2 : this.am.g; if (this.mesh.geometry !== G){ this.mesh.geometry = G; this.mesh.material = this.mo && !leg ? AM.matMo : AM.mat; } }
  if (this.mo && this.mesh.morphTargetInfluences) this.mesh.morphTargetInfluences[0] = this.mv || 0;
  for (let b = 0; b < NBR; b++){
    const o = b * 4, p = b * 3, pa = PA[b]; let x = q[o], y = q[o + 1], z = q[o + 2], w = q[o + 3], px = t[p], py = t[p + 1], pz = t[p + 2];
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
  if (ov && !R) for (const [ul, ll, ft] of OV_FOOT){   /* bàn chân là xương rời (gắn vào gốc) nên phải quay theo đùi rồi theo ống chân */
    for (let s = 0; s < 2; s++){ const pv = s ? ll : ul, e = ov[pv]; if (!e) continue;
      const ax = e[0], ay = e[1], az = e[2], aw = e[3], dx = WP[ft * 3] - WP[pv * 3], dy = WP[ft * 3 + 1] - WP[pv * 3 + 1], dz = WP[ft * 3 + 2] - WP[pv * 3 + 2];
      const ix = aw * dx + ay * dz - az * dy, iy = aw * dy + az * dx - ax * dz, iz = aw * dz + ax * dy - ay * dx, iw = -ax * dx - ay * dy - az * dz;
      WP[ft * 3] = WP[pv * 3] + ix * aw + iw * -ax + iy * -az - iz * -ay; WP[ft * 3 + 1] = WP[pv * 3 + 1] + iy * aw + iw * -ay + iz * -ax - ix * -az; WP[ft * 3 + 2] = WP[pv * 3 + 2] + iz * aw + iw * -az + ix * -ay - iy * -ax;
      const o = ft * 4, x = WQ[o], y = WQ[o + 1], z = WQ[o + 2], w = WQ[o + 3];
      WQ[o] = aw * x + ax * w + ay * z - az * y; WQ[o + 1] = aw * y - ax * z + ay * w + az * x; WQ[o + 2] = aw * z + ax * y - ay * x + az * w; WQ[o + 3] = aw * w - ax * x - ay * y - az * z; } }
  for (let b = 0; b < NBR; b++){
    const o = b * 4, p = b * 3, ax = WQ[o], ay = WQ[o + 1], az = WQ[o + 2], aw = WQ[o + 3], bx = IQ[o], by = IQ[o + 1], bz = IQ[o + 2], bw = IQ[o + 3], tx = IT[p], ty = IT[p + 1], tz = IT[p + 2];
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
  if (state !== this.st){ this.fq.set(this.q); this.ft.set(this.t); this.fmv = this.mv; this.w = 0; this.st = state; this.tt = state === 'Idle' ? Math.random() * 4 : 0; }
  this.tt += dt * this.spd; if (this.w < 1) this.w = Math.min(1, this.w + dt / 0.16);
  const cs = this.rig ? this.rig.clips : CL, c = cs[state] || cs.Idle; let tt = this.tt;
  if (PHASED[state]) tt = phase / TAU * c.dur; else if (state === 'Jump') tt = (0.16 + 0.5 * Math.max(0, Math.min(1, phase))) * c.dur / 1.0417;
  this.sample(state, tt, this.w); this.write();
};
Char.prototype.emote = function(clip, hold){ if (CL[clip]) this.em = { clip, hold:!!hold }; };
/* góc chỉnh thêm cho tay chân trong hệ của nhân vật: { tên xương: [rx, ry, rz] }, null để bỏ */
const E = new T.Euler(), Q = new T.Quaternion();
Char.prototype.setOver = function(o){
  if (!o){ this.over = null; return; }
  const ov = this.over || (this.over = []); ov.length = 0;
  const bi = this.rig ? this.rig.bi : BI;
  for (const k in o){ const b = bi[k]; if (b === undefined) continue; const r = o[k]; Q.setFromEuler(E.set(r[0] || 0, r[1] || 0, r[2] || 0, 'ZYX')); ov[b] = [Q.x, Q.y, Q.z, Q.w]; }
};
/* tư thế ngồi xe của An, Mai: tính góc gập gối, khuỷu để cổ chân và cổ tay tới đúng chỗ (bàn đạp, sàn xe, tay lái).
   p: { lean: độ ngả người (rad), foot:[[x, y, z] trái, phải], hand:[[x, y, z] trái, phải] }, toạ độ theo nhân vật khi chưa phóng to */
const SV = () => new T.Vector3(), QF = (a, b) => new T.Quaternion().setFromUnitVectors(a.clone().normalize(), b.clone().normalize());
function limb(ov, jo, qp, hip, a, b, c, target, pole, end){
  const u = jo(b).sub(jo(a)), l = jo(c).sub(jo(b)), lu = u.length(), ll = l.length(), d = target.clone().sub(hip), L = Math.min(d.length(), (lu + ll) * 0.995); d.normalize();
  const x = (lu * lu - ll * ll + L * L) / (2 * L), h = Math.sqrt(Math.max(0, lu * lu - x * x)), n = pole.clone().addScaledVector(d, -pole.dot(d)).normalize(), nu = d.clone().multiplyScalar(x).addScaledVector(n, h), nl = d.clone().multiplyScalar(L).sub(nu);
  const q1 = QF(u.applyQuaternion(qp), nu), q12 = q1.clone().multiply(qp), q2 = QF(l.applyQuaternion(q12), nl); ov[a] = q1.toArray(); ov[b] = q2.toArray(); if (end) ov[c] = q2.clone().multiply(q12).invert().toArray();
}
Char.prototype.seat = function(p){
  const R = this.rig; if (!R) return; this.over = null; this.sample('Idle', 0, 1); this.write();
  const w = WP.slice(), bi = R.bi, jo = i => new T.Vector3(w[i * 3], w[i * 3 + 1], w[i * 3 + 2]), ov = [], to = bi.Torso, qt = new T.Quaternion().setFromAxisAngle(new T.Vector3(1, 0, 0), p.lean), I = new T.Quaternion(), V = a => new T.Vector3(a[0], a[1], a[2]);
  ov[to] = qt.toArray(); ov[bi.Neck] = new T.Quaternion().setFromAxisAngle(new T.Vector3(1, 0, 0), -p.lean * 0.85).toArray();
  ['.L', '.R'].forEach((k, i) => { const sx = i ? -1 : 1, th = bi['UpperLeg' + k], ar = bi['UpperArm' + k];
    limb(ov, jo, I, jo(th), th, bi['LowerLeg' + k], bi['Foot' + k], V(p.foot[i]), new T.Vector3(sx * 0.12, 0.5, 1), true);
    limb(ov, jo, qt, jo(ar).sub(jo(to)).applyQuaternion(qt).add(jo(to)), ar, bi['LowerArm' + k], bi['Fist' + k], V(p.hand[i]), new T.Vector3(sx * 0.7, -1, -0.3), false); });
  this.over = ov; this.write();
};
NV.make = (look, o) => new Char(look, o);
NV.Char = Char;
NV.stats = () => ({ templates:TPL.size, keys:[...TPL.keys()] });
})();
