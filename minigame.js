/* DalatEvent · Minigame vật lý
   - Ném Lon Chợ Đêm (map Chợ, ?map=cho): vuốt lên để ném bóng, lon xếp tháp đổ theo vật lý thật. 3 vòng.
   - Đua Xe Đẩy Bờ Hồ (map Hồ, ?map=ho): đẩy xe 1 km dọc đường Trần Quốc Toản; cọc, thùng, rơm văng theo vật lý;
     né xe máy, ô tô; nhặt bông dã quỳ để được trừ giờ.
   Vật lý: Rapier (lib/rapier.es.js), chỉ tải khi bắt đầu chơi. Mỗi ngày 3 lượt có thưởng cho mỗi trò, chơi thêm thì không thưởng. */
(function(){
'use strict';
const G = window.__game, D = window.__mg, THREE = window.THREE;
const IDLE = { busy:() => false, raceOn:() => false, raceStep(){}, raceSpeed:() => 0, ownFrame:() => false, tick(){} };
if (!G || !D || !THREE || (D.MAP_ID !== 'cho' && D.MAP_ID !== 'ho')){ window.MG = IDLE; return; }

const DAILY = 3, $ = id => document.getElementById(id), clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const TAU = Math.PI * 2, rand = (a, b) => a + Math.random() * (b - a);
const gsap = () => window.gsap;

/* ---------- lượt chơi trong ngày ---------- */
function mgS(){ const S = G.S(), d = D.dateKey(); S.mg = S.mg || {}; if (S.mg.day !== d){ S.mg.day = d; S.mg.can = 0; S.mg.race = 0; } S.mg.best = S.mg.best || {}; return S.mg; }
const playsLeft = k => Math.max(0, DAILY - (mgS()[k] || 0));

/* ---------- Rapier: tải một lần khi cần ---------- */
let RP = null;
function rapier(){
  if (!RP) RP = import(new URL('lib/rapier.es.js', location.href).href).then(async m => { const R = m.default || m; await R.init(); return R; });
  RP.catch(() => { RP = null; });
  return RP;
}

/* ---------- giao diện chung ---------- */
const css = document.createElement('style');
css.textContent = `
#mgGo{position:fixed;left:50%;bottom:calc(env(safe-area-inset-bottom,0px) + 8.6rem);transform:translateX(-50%);z-index:12;border:0;border-radius:1.4rem;padding:.6rem 1.3rem .55rem;
  background:linear-gradient(#ffd84a,#f2a516);box-shadow:0 .25rem 0 #a86a00,0 .5rem 1.2rem rgba(0,0,0,.35);color:#4a2a00;font:800 1.05rem/1.15 system-ui,sans-serif;text-align:center;cursor:pointer}
#mgGo small{display:block;font-weight:700;font-size:.78rem;opacity:.8}
#mgGo[hidden]{display:none}
.mg-ui{position:fixed;inset:0;z-index:30;pointer-events:none;font-family:system-ui,sans-serif;color:#fff}
.mg-ui *{pointer-events:auto}
.mg-top{position:absolute;left:0;right:0;top:calc(env(safe-area-inset-top,0px) + .6rem);display:flex;justify-content:center;gap:.5rem;flex-wrap:wrap;pointer-events:none}
.mg-chip{pointer-events:none;background:rgba(12,24,46,.8);border:.08rem solid rgba(255,200,61,.6);border-radius:2rem;padding:.35rem .85rem;font:800 1rem/1.2 system-ui,sans-serif;white-space:nowrap}
.mg-chip b{color:#ffd84a}
.mg-x{position:absolute;right:.7rem;top:calc(env(safe-area-inset-top,0px) + 3.2rem);border:0;border-radius:1rem;padding:.4rem .8rem;background:rgba(12,24,46,.75);color:#fff;font:700 .9rem system-ui,sans-serif}
.mg-pad{position:absolute;inset:0;touch-action:none}
.mg-hint{position:absolute;left:50%;bottom:calc(env(safe-area-inset-bottom,0px) + 3rem);transform:translateX(-50%);pointer-events:none;background:rgba(12,24,46,.72);padding:.5rem 1rem;border-radius:1rem;font:700 1rem system-ui,sans-serif;white-space:nowrap}
.mg-big{position:absolute;left:50%;top:38%;transform:translate(-50%,-50%);pointer-events:none;font:900 4.2rem/1 system-ui,sans-serif;color:#ffe066;text-shadow:0 .2rem 0 #a85d00,0 0 1.4rem rgba(255,190,60,.8)}
.mg-panel{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(21rem,88vw);background:linear-gradient(#1d3557,#10243f);border:.12rem solid #ffc83d;border-radius:1.2rem;padding:1.1rem 1.1rem 1rem;text-align:center;box-shadow:0 1rem 2.4rem rgba(0,0,0,.5)}
.mg-panel h3{margin:.1rem 0 .4rem;font:900 1.45rem/1.15 system-ui,sans-serif;color:#ffd84a}
.mg-panel p{margin:.35rem 0;font:600 .98rem/1.4 system-ui,sans-serif}
.mg-panel .rw{margin:.6rem 0;padding:.55rem;border-radius:.8rem;background:rgba(255,255,255,.08);font-weight:800}
.mg-panel button{margin:.35rem .25rem 0;border:0;border-radius:1rem;padding:.6rem 1.1rem;font:800 1rem system-ui,sans-serif;cursor:pointer}
.mg-panel .ok{background:linear-gradient(#ffd84a,#f2a516);color:#4a2a00;box-shadow:0 .2rem 0 #a86a00}
.mg-panel .no{background:rgba(255,255,255,.14);color:#fff}
.mg-push{position:absolute;right:calc(env(safe-area-inset-right,0px) + 1.2rem);bottom:calc(env(safe-area-inset-bottom,0px) + 1.6rem);width:7.4rem;height:7.4rem;border-radius:50%;border:.25rem solid #fff;
  background:radial-gradient(circle at 40% 35%,#ffe27a,#f29a16 70%);color:#4a2a00;font:900 1.35rem/1 system-ui,sans-serif;box-shadow:0 .35rem 0 #a86a00,0 .6rem 1.4rem rgba(0,0,0,.4);touch-action:none;user-select:none;-webkit-user-select:none}
.mg-push.on{transform:translateY(.25rem) scale(.96);box-shadow:0 .1rem 0 #a86a00}
.mg-push small{display:block;font-size:.7rem;font-weight:700;margin-top:.2rem}
.mg-speed{position:absolute;right:calc(env(safe-area-inset-right,0px) + 1.4rem);bottom:calc(env(safe-area-inset-bottom,0px) + 9.8rem);pointer-events:none;text-align:right;font:900 2rem/1 system-ui,sans-serif;text-shadow:0 .15rem .4rem rgba(0,0,0,.6)}
.mg-speed small{font-size:.8rem;font-weight:700}
.mg-bar{position:absolute;left:12%;right:12%;top:calc(env(safe-area-inset-top,0px) + 3.4rem);height:.55rem;border-radius:1rem;background:rgba(12,24,46,.7);overflow:hidden;pointer-events:none;border:.06rem solid rgba(255,255,255,.4)}
.mg-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#ffd84a,#ff7a3d)}
.mg-load{position:fixed;inset:0;z-index:31;display:flex;align-items:center;justify-content:center;background:rgba(10,20,38,.82);color:#fff;font:800 1.2rem system-ui,sans-serif;text-align:center;padding:0 2rem}
`;
document.head.appendChild(css);

const go = document.createElement('button'); go.id = 'mgGo'; go.hidden = true; document.body.appendChild(go);
let goKind = null;
go.addEventListener('click', () => { if (goKind === 'can') canStart(); else if (goKind === 'race') raceStart(); });
function loading(msg){ const o = document.createElement('div'); o.className = 'mg-load'; o.textContent = msg; document.body.appendChild(o); return () => o.remove(); }
function panel(ui, html, btns){
  const p = document.createElement('div'); p.className = 'mg-panel'; p.innerHTML = html; const row = document.createElement('div');
  btns.forEach(([t, cls, fn]) => { const b = document.createElement('button'); b.className = cls; b.textContent = t; b.onclick = () => { p.remove(); fn(); }; row.appendChild(b); });
  p.appendChild(row); ui.appendChild(p); if (gsap()) gsap().fromTo(p, { scale:0.6, opacity:0 }, { scale:1, opacity:1, duration:0.45, ease:'back.out(2)' }); return p;
}
function bigText(ui, t, cb){
  const e = document.createElement('div'); e.className = 'mg-big'; e.textContent = t; ui.appendChild(e);
  /* nhịp đếm chạy theo đồng hồ, hiệu ứng GSAP chỉ để nhìn: máy chậm hay khựng thì luật chơi vẫn đúng giờ */
  if (gsap()){ gsap().fromTo(e, { scale:2.2, opacity:0 }, { scale:1, opacity:1, duration:0.35, ease:'back.out(2)' }); gsap().to(e, { opacity:0, scale:0.7, duration:0.25, delay:0.65 }); }
  setTimeout(() => { e.remove(); cb && cb(); }, 950);
}
function canvasTex(w, h, draw){ const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; return t; }
function signTex(text, sub, bg, fg){
  return canvasTex(1024, 256, (g, w, h) => {
    g.fillStyle = bg; g.fillRect(0, 0, w, h); g.strokeStyle = '#ffd84a'; g.lineWidth = 14; g.strokeRect(10, 10, w - 20, h - 20);
    g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '900 108px system-ui,sans-serif'; g.fillText(text, w / 2, sub ? h * 0.42 : h / 2);
    if (sub){ g.font = '700 46px system-ui,sans-serif'; g.fillStyle = '#ffe9a8'; g.fillText(sub, w / 2, h * 0.8); }
  });
}
const std = (c, o) => new THREE.MeshStandardMaterial(Object.assign({ color:new THREE.Color(c).convertSRGBToLinear(), roughness:0.7, metalness:0 }, o || {}));
const basic = c => new THREE.MeshBasicMaterial({ color:c });
function bulbString(parent, x0, x1, y, z, sag, n){
  const cols = [0xffd36b, 0xff7a6b, 0x7be0ff, 0xb6ff7b, 0xff9bd8], geo = new THREE.SphereGeometry(0.06, 8, 6);
  for (let i = 0; i <= n; i++){ const t = i / n, m = new THREE.Mesh(geo, basic(cols[i % cols.length])); m.position.set(x0 + (x1 - x0) * t, y - Math.sin(t * Math.PI) * sag, z); parent.add(m); }
}
function rewardLine(r){ return D.rewardText(r); }
function giveReward(kind, r){
  const s = mgS(); s[kind] = (s[kind] || 0) + 1;
  G.give(r); if (r.coins) D.fxFly(null, r.coins, 'coin'); if (r.gems) setTimeout(() => D.fxFly(null, r.gems, 'gem'), 300);
  D.sfx('level'); G.save(); D.updateHud();
}
function nearestFree(ax, az, ay, rmin, rmax, foot){
  for (let r = rmin; r <= rmax; r += 1) for (let k = 0; k < 24; k++){
    const a = k / 24 * TAU, x = ax + Math.cos(a) * r, z = az + Math.sin(a) * r, h = D.hAt(x, z);
    if (!(Math.abs(h - ay) < 0.6)) continue;
    let ok = true; for (let i = -1; i <= 1 && ok; i++) for (let j = -1; j <= 1 && ok; j++){ const hx = x + i * foot, hz = z + j * foot; if (D.blocked(hx, hz) || Math.abs(D.hAt(hx, hz) - h) > 0.35) ok = false; }
    if (ok) return { x, z, y:h, face:Math.atan2(ax - x, az - z) };
  }
  return null;
}

/* =====================================================================
   NÉM LON CHỢ ĐÊM
   ===================================================================== */
const CAN = { on:false, spot:null, booth:null };
const ROUNDS = [ { rows:[3, 2, 1] }, { rows:[4, 3, 2, 1] }, { rows:[3, 2, 1], twin:true } ];
const TABLE = { z:-4.4, top:0.95, w:2.7, d:0.62 }, CR = 0.13, CH = 0.33, BR = 0.1, BALLS = 3;
const CAN_LABELS = [['SỮA ĐẬU', '#2e8b57'], ['ATISO', '#7a3fa0'], ['CÀ PHÊ', '#6b3a1e'], ['TRÀ', '#c0392b'], ['DÂU', '#e0306a'], ['BẮP', '#e0a41a']];
let canMats = null;
function canMaterials(){
  if (canMats) return canMats;
  const top = std('#d9dde3', { metalness:0.7, roughness:0.3 });
  canMats = CAN_LABELS.map(([t, c]) => [std('#ffffff', { map:canvasTex(256, 128, (g, w, h) => {
    g.fillStyle = c; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,.9)'; g.fillRect(0, 12, w, 8); g.fillRect(0, h - 20, w, 8);
    g.fillStyle = '#fff'; g.font = '900 34px system-ui,sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(t, w / 4, h / 2); g.fillText(t, w * 3 / 4, h / 2);
  }), metalness:0.35, roughness:0.4 }), top, top]);
  return canMats;
}
/* quầy ném lon đặt trong map Chợ, gần quầy Xiên Nướng Chợ Đêm */
function canBoothBuild(){
  const a = (G.WORLD.stalls || {}).c_nuong || G.WORLD.spawn; if (!a) return;
  const sp = nearestFree(a.x, a.z, a.y, 6, 26, 1.6); if (!sp) return; CAN.spot = sp;
  const g = new THREE.Group(); g.position.set(sp.x, sp.y, sp.z); g.rotation.y = sp.face;
  const wood = std('#8a5a2b'), red = std('#c8322a'), cream = std('#fff2d6');
  const box = (w, h, d, m, x, y, z) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true; g.add(o); return o; };
  box(2.6, 0.95, 0.9, red, 0, 0.475, 0); box(2.75, 0.08, 1.0, wood, 0, 0.99, 0);
  [-1.3, 1.3].forEach(x => box(0.1, 2.6, 0.1, wood, x, 1.3, -0.4));
  const roof = box(2.9, 0.12, 1.4, std('#e94a3a'), 0, 2.62, -0.15); roof.rotation.x = 0.12;
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 0.62), new THREE.MeshBasicMaterial({ map:signTex('NÉM LON', 'Trò chơi chợ đêm', '#8a1f18', '#ffffff') }));
  sign.position.set(0, 2.25, 0.08); g.add(sign);
  const cg = new THREE.CylinderGeometry(CR * 1.6, CR * 1.6, CH * 1.6, 16), mats = canMaterials();
  [[3, 1.04], [2, 1.04 + CH * 1.6], [1, 1.04 + CH * 3.2]].forEach(([n, y], r) => { for (let i = 0; i < n; i++){ const c = new THREE.Mesh(cg, mats[(r * 3 + i) % mats.length]); c.position.set((i - (n - 1) / 2) * CR * 3.4, y + CH * 0.8, 0); c.castShadow = true; g.add(c); } });
  bulbString(g, -1.35, 1.35, 2.5, 0.52, 0.18, 12);
  G.WORLD && D.scene.add(g); CAN.booth = g;
}
function canStart(){
  if (CAN.on || RACE.on || D.modalOpen()) return;
  CAN.on = true; go.hidden = true; const done = loading('Đang dựng quầy ném lon…');
  rapier().then(R => { done(); canBuild(R); }).catch(() => { done(); CAN.on = false; D.toast('Không tải được bộ vật lý. Kiểm tra mạng rồi thử lại.', 'bad'); });
}
function canBuild(R){
  const sc = new THREE.Scene(); sc.background = new THREE.Color(0x0e1a33); sc.fog = new THREE.Fog(0x0e1a33, 9, 22);
  const cam = new THREE.PerspectiveCamera(55, 1, 0.05, 60);
  sc.add(new THREE.HemisphereLight(0xbfd4ff, 0x3a2a1a, 0.55));
  const key = new THREE.SpotLight(0xfff0d0, 2.2, 18, 0.6, 0.45, 1.2); key.position.set(0, 4.2, -1.4); key.target.position.set(0, 0.9, TABLE.z); key.castShadow = true; key.shadow.mapSize.set(1024, 1024); sc.add(key, key.target);
  const fill = new THREE.PointLight(0xffb36b, 0.9, 10, 1.5); fill.position.set(0, 2.2, 1.2); sc.add(fill);
  const add = (geo, mat, x, y, z, cast, recv) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = !!cast; m.receiveShadow = !!recv; sc.add(m); return m; };
  /* nền, bàn, phông, hai vách, quầy phía trước */
  add(new THREE.PlaneGeometry(14, 16), std('#3a3530', { roughness:0.95 }), 0, 0, -3, false, true).rotation.x = -Math.PI / 2;
  add(new THREE.BoxGeometry(TABLE.w, 0.08, TABLE.d), std('#9a6a3a'), 0, TABLE.top - 0.04, TABLE.z, true, true);
  add(new THREE.BoxGeometry(TABLE.w - 0.2, TABLE.top - 0.08, 0.06), std('#c8322a'), 0, (TABLE.top - 0.08) / 2, TABLE.z + TABLE.d / 2 - 0.05, false, true);
  const stripes = canvasTex(512, 256, (g, w, h) => { for (let i = 0; i < 16; i++){ g.fillStyle = i % 2 ? '#fff4e6' : '#d9342b'; g.fillRect(i * w / 16, 0, w / 16 + 1, h); } });
  add(new THREE.PlaneGeometry(6.4, 3.6), std('#ffffff', { map:stripes }), 0, 1.8, -6.1, false, true);
  [-3.1, 3.1].forEach(x => { const m = add(new THREE.PlaneGeometry(7, 3.6), std('#2a3f66'), x, 1.8, -2.6, false, true); m.rotation.y = x < 0 ? Math.PI / 2 : -Math.PI / 2; });
  add(new THREE.BoxGeometry(3.4, 0.1, 0.5), std('#7a4a22'), 0, 0.72, 0.9, false, true);
  const sign = add(new THREE.PlaneGeometry(3.6, 0.9), new THREE.MeshBasicMaterial({ map:signTex('NÉM LON', 'Chợ đêm Đà Lạt', '#8a1f18', '#ffffff') }), 0, 3.15, -6.05);
  bulbString(sc, -3, 3, 3.6, -5.8, 0.35, 24); bulbString(sc, -3, 3, 3.7, -2.3, 0.4, 24);
  /* quà bày trên kệ phía sau cho vui mắt */
  for (let i = 0; i < 7; i++){ const m = add(new THREE.SphereGeometry(0.17, 12, 10), std(['#ff7fb0', '#7fd1ff', '#ffd84a', '#9bff7f'][i % 4]), -2.4 + i * 0.8, 2.35, -5.9, true); m.scale.y = 1.25; }

  const world = new R.World({ x:0, y:-9.81, z:0 }); world.timestep = 1 / 60;
  const fixedBox = (hx, hy, hz, x, y, z, fr) => { const b = world.createRigidBody(R.RigidBodyDesc.fixed().setTranslation(x, y, z)); world.createCollider(R.ColliderDesc.cuboid(hx, hy, hz).setFriction(fr == null ? 0.6 : fr).setRestitution(0.2), b); };
  fixedBox(8, 0.5, 9, 0, -0.5, -3, 0.8);
  fixedBox(TABLE.w / 2, 0.04, TABLE.d / 2, 0, TABLE.top - 0.04, TABLE.z, 0.55);
  fixedBox(4, 2, 0.1, 0, 2, -6.2); fixedBox(0.1, 2, 4, -3.15, 2, -2.6); fixedBox(0.1, 2, 4, 3.15, 2, -2.6);

  const ui = document.createElement('div'); ui.className = 'mg-ui'; document.body.appendChild(ui);
  ui.innerHTML = '<div class="mg-pad"></div><div class="mg-top"><span class="mg-chip" data-k="r"></span><span class="mg-chip" data-k="b"></span><span class="mg-chip" data-k="s"></span></div><button class="mg-x">Thoát</button><div class="mg-hint">Vuốt lên để ném · vuốt dài ném cao hơn</div>';
  document.body.classList.add('mg-can');
  const st = { R, world, sc, cam, ui, cans:[], balls:[], round:0, balls_left:BALLS, score:0, cleared:0, phase:'intro', wait:0, acc:0, hint:ui.querySelector('.mg-hint'), exp0:D.renderer.toneMappingExposure, aim:null, lastFall:0 };
  CAN.st = st;
  /* thước ngắm: vòng tròn trên mặt phẳng hàng lon */
  const ret = add(new THREE.RingGeometry(0.07, 0.1, 24), new THREE.MeshBasicMaterial({ color:0xffe066, transparent:true, opacity:0.9, depthTest:false }), 0, 1.2, TABLE.z + TABLE.d / 2 + 0.02); ret.visible = false; ret.renderOrder = 5; st.ret = ret;
  const hand = add(new THREE.SphereGeometry(BR, 18, 14), std('#e8402f', { roughness:0.45 }), 0, 0.98, 0.35); st.hand = hand;
  ui.querySelector('.mg-x').onclick = () => canEnd(true);
  canPad(st, ui.querySelector('.mg-pad'));
  canRound(st);
}
function canHud(st){
  const q = k => st.ui.querySelector(`[data-k="${k}"]`);
  q('r').innerHTML = `Vòng <b>${st.round + 1}</b>/${ROUNDS.length}`;
  q('b').innerHTML = 'Bóng <b>' + '●'.repeat(st.balls_left) + '<span style="opacity:.3">' + '●'.repeat(BALLS - st.balls_left) + '</span></b>';
  q('s').innerHTML = `Điểm <b>${st.score}</b>`;
}
function canRound(st){
  const { R, world } = st;
  st.cans.forEach(c => { world.removeRigidBody(c.b); st.sc.remove(c.m); }); st.cans = [];
  st.balls.forEach(b => { world.removeRigidBody(b.b); st.sc.remove(b.m); }); st.balls = [];
  st.balls_left = BALLS; st.phase = 'intro';
  const geo = new THREE.CylinderGeometry(CR, CR, CH, 20), mats = canMaterials(), rd = ROUNDS[st.round];
  const bases = rd.twin ? [-0.62, 0.62] : [0];
  bases.forEach(bx => rd.rows.forEach((n, r) => { for (let i = 0; i < n; i++){
    const x = bx + (i - (n - 1) / 2) * (CR * 2 + 0.012), y = TABLE.top + CH / 2 + r * (CH + 0.002) + 0.001, z = TABLE.z;
    const b = world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(x, y, z).setCanSleep(true));
    world.createCollider(R.ColliderDesc.cylinder(CH / 2, CR).setDensity(14).setFriction(0.55).setRestitution(0.12), b);
    const m = new THREE.Mesh(geo, mats[(r * 4 + i + st.round) % mats.length]); m.castShadow = true; m.receiveShadow = true; st.sc.add(m);
    st.cans.push({ b, m, down:false });
  } }));
  canSync(st); canHud(st);
  bigText(st.ui, 'VÒNG ' + (st.round + 1), () => { st.phase = 'aim'; });
}
function canSync(st){
  for (const o of st.cans.concat(st.balls)){ const t = o.b.translation(), q = o.b.rotation(); o.m.position.set(t.x, t.y, t.z); o.m.quaternion.set(q.x, q.y, q.z, q.w); }
}
/* vuốt: hướng ngang theo góc vuốt, độ cao điểm ngắm theo độ dài vuốt */
function canAim(st, x0, y0, x1, y1){
  const dy = y0 - y1, dx = x1 - x0, L = Math.hypot(dx, dy) / innerHeight;
  if (dy < innerHeight * 0.04) return null;
  const pow = clamp(L / 0.42, 0.15, 1.1);
  const sx = clamp((x0 / innerWidth - 0.5) * 0.9, -0.45, 0.45);
  const ax = clamp(sx + Math.tan(Math.atan2(dx, dy)) * 2.6, -1.55, 1.55);
  const ay = TABLE.top + 0.04 + pow * 1.1;
  return { sx, ax, ay, pow };
}
function canPad(st, pad){
  let s = null;
  pad.addEventListener('pointerdown', e => { if (st.phase !== 'aim') return; s = { x:e.clientX, y:e.clientY, t:performance.now() }; pad.setPointerCapture(e.pointerId); });
  pad.addEventListener('pointermove', e => { if (!s) return; const a = canAim(st, s.x, s.y, e.clientX, e.clientY); st.aim = a; st.ret.visible = !!a; if (a){ st.ret.position.set(a.ax, a.ay, TABLE.z + TABLE.d / 2 + 0.02); st.hand.position.x = a.sx; } });
  const up = e => {
    if (!s) return; const a = canAim(st, s.x, s.y, e.clientX, e.clientY), dt = Math.max(0.06, (performance.now() - s.t) / 1000); s = null; st.ret.visible = false;
    if (!a || st.phase !== 'aim'){ if (st.phase === 'aim') st.hint.textContent = 'Vuốt mạnh lên phía trên để ném'; return; }
    canThrow(st, a, dt);
  };
  pad.addEventListener('pointerup', up); pad.addEventListener('pointercancel', () => { s = null; st.ret.visible = false; });
}
function canThrow(st, a, dt){
  const { R, world } = st;
  const p0 = { x:a.sx, y:0.98, z:0.35 }, dz = p0.z - TABLE.z;
  const spd = clamp(9 + a.pow * 4 + clamp(0.25 / dt, 0, 2), 9, 15), t = dz / spd;
  const vx = (a.ax - p0.x) / t + rand(-0.15, 0.15), vy = (a.ay - p0.y + 0.5 * 9.81 * t * t) / t + rand(-0.08, 0.08);
  const b = world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(p0.x, p0.y, p0.z).setLinvel(vx, vy, -spd).setAngvel({ x:-12, y:0, z:0 }).setCcdEnabled(true));
  world.createCollider(R.ColliderDesc.ball(BR).setDensity(55).setFriction(0.5).setRestitution(0.35), b);
  const m = new THREE.Mesh(new THREE.SphereGeometry(BR, 18, 14), std('#e8402f', { roughness:0.45 })); m.castShadow = true; st.sc.add(m);
  st.balls.push({ b, m }); st.balls_left--; st.phase = 'fly'; st.wait = 0; st.hand.visible = false; st.hint.style.opacity = 0;
  D.sfx('tap'); canHud(st);
}
function canCheck(st){
  let fell = 0;
  /* lon tính là đổ khi rơi khỏi bàn hoặc nằm lăn ra (trục lon nghiêng quá 55 độ) */
  for (const c of st.cans){ if (c.down) continue; const t = c.b.translation(), q = c.b.rotation(), up = 1 - 2 * (q.x * q.x + q.z * q.z);
    if (t.y < TABLE.top - 0.08 || Math.abs(t.x) > TABLE.w / 2 + 0.05 || Math.abs(t.z - TABLE.z) > TABLE.d / 2 + 0.05 || (up < 0.57 && c.b.isSleeping())){ c.down = true; fell++; } }
  if (fell){ st.score += fell * 10; const now = performance.now(); if (now - st.lastFall > 120){ st.lastFall = now; D.sfx('coin'); } canHud(st); }
  return st.cans.every(c => c.down);
}
function canFrame(dt){
  const st = CAN.st; if (!st) return;
  st.cam.aspect = innerWidth / innerHeight; st.cam.fov = innerHeight > innerWidth ? 54 : 42; st.cam.updateProjectionMatrix();
  st.cam.position.set(0, 1.55, 2.0); st.cam.lookAt(0, 1.12, TABLE.z);
  st.acc = Math.min(st.acc + dt, 0.1); while (st.acc >= 1 / 60){ st.world.step(); st.acc -= 1 / 60; }
  canSync(st);
  if (st.phase === 'fly'){
    st.wait += dt; const all = canCheck(st);
    const settled = st.wait > 1.2 && st.cans.every(c => c.down || c.b.isSleeping() || Math.hypot(c.b.linvel().x, c.b.linvel().y, c.b.linvel().z) < 0.05);
    if (all && st.wait > 0.8){ st.phase = 'done'; canClear(st); }
    else if (settled || st.wait > 4){
      if (st.balls_left > 0){ st.phase = 'aim'; st.hand.visible = true; st.hand.position.x = 0; st.hint.style.opacity = 1; st.hint.textContent = 'Còn ' + st.balls_left + ' bóng · vuốt lên để ném'; }
      else { st.phase = 'done'; canNext(st); }
    }
  }
  D.renderer.toneMappingExposure = 0.95; D.renderer.render(st.sc, st.cam);
}
function canClear(st){
  const bonus = 50 + st.balls_left * 25; st.score += bonus; st.cleared++; canHud(st);
  D.sfx('buy'); D.fxConfetti(30); bigText(st.ui, 'SẠCH BÀN! +' + bonus, () => canNext(st));
}
function canNext(st){
  if (st.round < ROUNDS.length - 1){ st.round++; setTimeout(() => { if (CAN.st === st){ st.hand.visible = true; canRound(st); } }, 500); return; }
  canFinish(st);
}
function canFinish(st){
  st.hand.visible = false; st.hint.style.opacity = 0;
  const ms = mgS(), best = ms.best.can || 0, nb = st.score > best; if (nb) ms.best.can = st.score;
  const left = playsLeft('can'), all = st.cleared === ROUNDS.length;
  const r = { coins:st.score * 6 + (all ? 800 : 0), exp:Math.max(3, Math.round(st.score / 12)) }; if (all) r.gems = 3;
  let rw;
  if (left > 0 && st.score > 0){ giveReward('can', r); rw = 'Thưởng: ' + rewardLine(r) + `<br><small>Còn ${playsLeft('can')}/${DAILY} lượt có thưởng hôm nay</small>`; }
  else if (left > 0){ rw = 'Chưa trúng lon nào, lượt này không tính.'; }
  else rw = 'Hôm nay đã hết 3 lượt có thưởng.<br><small>Vẫn chơi vui được, mai quay lại nhận quà.</small>';
  if (all) D.fxConfetti(40);
  G.save();
  panel(st.ui, `<h3>${all ? 'Ném đâu trúng đó!' : 'Hết bóng rồi!'}</h3><p>Điểm: <b style="font-size:1.4em;color:#ffd84a">${st.score}</b>${nb ? ' · <b>Kỷ lục mới!</b>' : ` · Kỷ lục ${best}`}</p><p>Sạch bàn ${st.cleared}/${ROUNDS.length} vòng</p><div class="rw">${rw}</div>`,
    [['Chơi lại', 'ok', () => { canEnd(false); setTimeout(canStart, 50); }], ['Về chợ', 'no', () => canEnd(true)]]);
}
function canEnd(){
  const st = CAN.st; CAN.st = null; CAN.on = false;
  if (st){
    D.renderer.toneMappingExposure = st.exp0;
    st.sc.traverse(o => { if (o.geometry) o.geometry.dispose(); });
    try { st.world.free(); } catch(e){}
    st.ui.remove();
  }
  document.body.classList.remove('mg-can'); D.resize(); G.save();
}

/* =====================================================================
   ĐUA XE ĐẨY BỜ HỒ
   ===================================================================== */
const RACE = { on:false, v:0, track:null, start:null };
const RACE_LEN = 1000, GATE_EVERY = 100;
function trackBuild(){
  const r = (G.WORLD.routes || [])[0]; if (!r || !r.pts || r.pts.length < 10) return null;
  const p = r.pts.map(q => ({ x:q[0], z:q[1], y:q[2], w:q[3] || 6 })), cum = [0];
  for (let i = 1; i < p.length; i++) cum.push(cum[i - 1] + Math.hypot(p[i].x - p[i - 1].x, p[i].z - p[i - 1].z));
  const L = cum[cum.length - 1] + (r.loop ? Math.hypot(p[0].x - p[p.length - 1].x, p[0].z - p[p.length - 1].z) : 0);
  if (r.loop){ p.push(p[0]); cum.push(L); }
  const sp = G.WORLD.spawn; let bi = 0, bd = 1e9; p.forEach((q, i) => { const d = Math.hypot(q.x - sp.x, q.z - sp.z); if (d < bd){ bd = d; bi = i; } });
  return { p, cum, L, loop:!!r.loop, s0:cum[bi] + 18 };
}
function trackAt(T, s, out){
  s = ((s % T.L) + T.L) % T.L; let lo = 0, hi = T.cum.length - 1; while (hi - lo > 1){ const m = (lo + hi) >> 1; if (T.cum[m] <= s) lo = m; else hi = m; }
  const a = T.p[lo], b = T.p[hi], seg = (T.cum[hi] - T.cum[lo]) || 1, t = (s - T.cum[lo]) / seg;
  out = out || {}; out.x = a.x + (b.x - a.x) * t; out.z = a.z + (b.z - a.z) * t; out.w = a.w + (b.w - a.w) * t; out.hx = (b.x - a.x) / seg; out.hz = (b.z - a.z) / seg; return out;
}
/* tìm vị trí trên đường gần (x, z) nhất, chỉ dò quanh vị trí cũ để không nhảy sang đoạn khác */
function trackProj(T, x, z, sHint){
  let best = sHint, bd = 1e9, lat = 0; const q = {};
  for (let s = sHint - 25; s <= sHint + 25; s += 1){ trackAt(T, s, q); const d = (x - q.x) ** 2 + (z - q.z) ** 2; if (d < bd){ bd = d; best = s; lat = (x - q.x) * q.hz - (z - q.z) * q.hx; } }
  trackAt(T, best, q); return { s:best, d:Math.sqrt(bd), lat, w:q.w };
}
function archMesh(text, sub, w, col){
  const g = new THREE.Group(), post = std('#f4f4f4'), h = 4.4;
  [-1, 1].forEach(k => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.2, h, 10), post); m.position.set(k * w / 2, h / 2, 0); m.castShadow = true; g.add(m); });
  /* băng rôn hai mặt, mặt nào cũng đọc xuôi chữ */
  const mat = new THREE.MeshBasicMaterial({ map:signTex(text, sub, col, '#ffffff') });
  [0, Math.PI].forEach(r => { const ban = new THREE.Mesh(new THREE.PlaneGeometry(w, 0.9), mat); ban.position.y = h - 0.5; ban.rotation.y = r; g.add(ban); });
  return g;
}
function raceMarkerBuild(){
  const T = RACE.track = trackBuild(); if (!T) return;
  const a = trackAt(T, T.s0), g = archMesh('ĐUA XE ĐẨY', 'Xuất phát · 1 km bờ hồ', Math.max(8, a.w + 3), '#1d6fb8');
  g.position.set(a.x, D.hAt(a.x, a.z), a.z); g.rotation.y = Math.atan2(a.hx, a.hz); D.scene.add(g); RACE.startArch = g; RACE.start = a;
}
const SPEED_MAX = 12.5, OFF_MAX = 4.5;
function raceStart(){
  if (RACE.on || CAN.on || D.modalOpen() || !RACE.track) return;
  RACE.on = true; RACE.phase = 'load'; go.hidden = true; const done = loading('Đang chuẩn bị đường đua…');
  rapier().then(R => { done(); raceBuild(R); }).catch(() => { done(); RACE.on = false; D.toast('Không tải được bộ vật lý. Kiểm tra mạng rồi thử lại.', 'bad'); });
}
function raceBuild(R){
  const T = RACE.track, P = G.P, sc = D.scene, objs = [];
  const world = new R.World({ x:0, y:-9.81, z:0 }); world.timestep = 1 / 60;
  const at = s => trackAt(T, T.s0 + s);
  /* cổng mỗi 100 m, cổng đích ở 1000 m */
  for (let k = 1; k <= RACE_LEN / GATE_EVERY; k++){
    const q = at(k * GATE_EVERY), fin = k === RACE_LEN / GATE_EVERY, g = archMesh(fin ? 'ĐÍCH' : k * GATE_EVERY + ' m', fin ? 'Đua xe đẩy bờ hồ' : '', Math.max(8, q.w + 3), fin ? '#c8322a' : '#2e7d4f');
    g.position.set(q.x, D.hAt(q.x, q.z), q.z); g.rotation.y = Math.atan2(q.hx, q.hz); sc.add(g); objs.push(g);
  }
  /* bông dã quỳ: mỗi 25 m một bông, lệch ngang ngẫu nhiên */
  const flowers = [], fGeo = new THREE.SphereGeometry(0.11, 10, 8), pGeo = new THREE.SphereGeometry(0.1, 8, 6), petal = basic(0xffc928), core = basic(0x7a4416);
  for (let s = 40; s < RACE_LEN - 10; s += 25){
    const q = at(s), lat = rand(-0.38, 0.38) * q.w, x = q.x + q.hz * lat, z = q.z - q.hx * lat, g = new THREE.Group();
    for (let i = 0; i < 10; i++){ const m = new THREE.Mesh(pGeo, petal); m.scale.set(0.55, 0.55, 1.6); m.position.set(Math.cos(i / 10 * TAU) * 0.2, Math.sin(i / 10 * TAU) * 0.2, 0); m.rotation.z = i / 10 * TAU; m.lookAt(0, 0, 0); g.add(m); }
    g.add(new THREE.Mesh(fGeo, core)); g.position.set(x, D.hAt(x, z) + 1.0, z); sc.add(g); flowers.push({ g, x, z, got:false }); objs.push(g);
  }
  /* chướng ngại có vật lý: cọc giao thông, thùng gỗ, cuộn rơm; mỗi cụm đứng trên một tấm nền cố định theo cao độ mặt đường */
  const obs = [], coneM = std('#ff6a1a'), whiteM = std('#ffffff'), crateM = std('#b07a3e'), hayM = std('#d9b45a', { roughness:0.95 });
  const coneG = new THREE.ConeGeometry(0.22, 0.7, 14), crateG = new THREE.BoxGeometry(0.6, 0.6, 0.6), hayG = new THREE.CylinderGeometry(0.45, 0.45, 0.9, 16);
  for (let s = 70; s < RACE_LEN - 30; s += rand(55, 85)){
    const q = at(s), cy = D.hAt(q.x, q.z), kind = Math.floor(Math.random() * 3), side = Math.random() < 0.5 ? -1 : 1;
    const gb = world.createRigidBody(R.RigidBodyDesc.fixed().setTranslation(q.x, cy - 0.25, q.z)); world.createCollider(R.ColliderDesc.cuboid(9, 0.25, 9).setFriction(0.7), gb);
    const put = (lat, fw, y, mk, col) => { const x = q.x + q.hz * lat + q.hx * fw, z = q.z - q.hx * lat + q.hz * fw;
      const b = world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(x, cy + y, z).setRotation(yawQ(Math.atan2(q.hx, q.hz))).setCanSleep(true)); world.createCollider(col, b);
      const m = mk(); m.castShadow = true; sc.add(m); obs.push({ b, m, hit:false, cy }); objs.push(m); };
    if (kind === 0){ const n = 4 + (Math.random() * 3 | 0), l0 = side * rand(0, 0.15) * q.w; for (let i = 0; i < n; i++) put(l0 + (i - (n - 1) / 2) * 0.75 * side, 0, 0.36, () => { const g = new THREE.Group(), c = new THREE.Mesh(coneG, coneM), st = new THREE.Mesh(new THREE.CylinderGeometry(0.135, 0.165, 0.12, 14), whiteM); st.position.y = 0.02; g.add(c, st); return g; }, R.ColliderDesc.cone(0.35, 0.22).setDensity(40).setFriction(0.6).setRestitution(0.3)); }
    else if (kind === 1){ const l0 = side * rand(0.05, 0.25) * q.w; [[0, 0.3], [0.62, 0.3], [0.31, 0.91]].forEach(([dx, y]) => put(l0 + dx, 0, y, () => new THREE.Mesh(crateG, crateM), R.ColliderDesc.cuboid(0.3, 0.3, 0.3).setDensity(60).setFriction(0.6).setRestitution(0.15))); put(l0 - 0.62, 0.7, 0.3, () => new THREE.Mesh(crateG, crateM), R.ColliderDesc.cuboid(0.3, 0.3, 0.3).setDensity(60).setFriction(0.6)); }
    else { const l0 = side * rand(0, 0.3) * q.w; for (let i = 0; i < 2; i++) put(l0 + i * 1.0 * -side, 0, 0.46, () => { const m = new THREE.Mesh(hayG, hayM); return m; }, R.ColliderDesc.cylinder(0.45, 0.45).setDensity(90).setFriction(0.9).setRestitution(0.05)); }
  }
  /* xe đẩy của người chơi: vật thể động học, tự đẩy văng chướng ngại */
  const cart = new THREE.Group(), cw = std('#a8692e'), cr = std('#e2453b'), wh = std('#2b2b2b');
  const bx = (w, h, d, m, x, y, z) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = true; cart.add(o); };
  bx(0.95, 0.5, 1.25, cw, 0, 0.62, 0); bx(1.0, 0.06, 1.3, cr, 0, 0.9, 0); bx(0.06, 0.06, 0.5, cw, -0.4, 0.95, -0.85); bx(0.06, 0.06, 0.5, cw, 0.4, 0.95, -0.85); bx(0.86, 0.06, 0.06, cw, 0, 0.98, -1.08);
  const wheels = []; [[-0.52, 0.42], [0.52, 0.42], [-0.52, -0.42], [0.52, -0.42]].forEach(([x, z]) => { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.1, 16), wh); w.rotation.z = Math.PI / 2; w.position.set(x, 0.24, z); cart.add(w); wheels.push(w); });
  const umb = new THREE.Mesh(new THREE.ConeGeometry(0.9, 0.45, 12, 1, true), std('#ffd23f', { side:THREE.DoubleSide })); umb.position.set(0, 2.05, 0.1); cart.add(umb);
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1.2, 6), cw); pole.position.set(0, 1.45, 0.1); cart.add(pole);
  sc.add(cart); objs.push(cart);
  const kb = world.createRigidBody(R.RigidBodyDesc.kinematicPositionBased().setTranslation(0, -50, 0)); world.createCollider(R.ColliderDesc.cuboid(0.5, 0.4, 0.68), kb);

  /* đặt người chơi sau vạch xuất phát, quay theo hướng đường */
  const a0 = at(-6), h0 = Math.atan2(a0.hx, a0.hz);
  Object.assign(RACE, { R, world, objs, obs, flowers, cart, kb, wheels, x:a0.x - a0.hx * 1.2, z:a0.z - a0.hz * 1.2, h:h0, v:0, sHint:T.s0 - 7, t:0, got:0, hits:0, crashes:0, gate:0, phase:'count', push:false, stun:0, acc:0, hitT:0, pitch0:D.getPitch() });
  P.x = RACE.x; P.z = RACE.z; P.ang = h0; D.setYaw(h0 + Math.PI); D.setPitch(0.32); D.setDist(innerHeight > innerWidth ? 10 : 8.5);
  document.body.classList.add('mg-race');
  const ui = document.createElement('div'); ui.className = 'mg-ui'; RACE.ui = ui; document.body.appendChild(ui);
  ui.innerHTML = '<div class="mg-top"><span class="mg-chip" data-k="t">0:00.0</span><span class="mg-chip" data-k="g"></span><span class="mg-chip" data-k="f"></span></div><div class="mg-bar"><i></i></div><button class="mg-x">Bỏ cuộc</button>' +
    '<div class="mg-speed"><span data-k="v">0</span><small> km/h</small></div><button class="mg-push" aria-label="Giữ để đẩy xe">ĐẨY<small>giữ để chạy</small></button><div class="mg-hint" style="bottom:auto;top:calc(env(safe-area-inset-top,0px) + 5rem)">Giữ ĐẨY để chạy · cần điều khiển bên trái để lái</div>';
  const pb = ui.querySelector('.mg-push'), on = e => { e.preventDefault(); RACE.push = true; pb.classList.add('on'); }, off = () => { RACE.push = false; pb.classList.remove('on'); };
  pb.addEventListener('pointerdown', on); pb.addEventListener('pointerup', off); pb.addEventListener('pointercancel', off); pb.addEventListener('pointerleave', off);
  ui.querySelector('.mg-x').onclick = () => raceEnd();
  raceHud();
  let n = 3; const tickDown = () => { if (!RACE.on) return; if (n > 0){ D.sfx('tap'); bigText(ui, String(n--), tickDown); } else { D.sfx('buy'); RACE.phase = 'run'; bigText(ui, 'ĐI!'); setTimeout(() => { const h = ui.querySelector('.mg-hint'); if (h) h.style.opacity = 0; }, 2500); } };
  setTimeout(tickDown, 300);
}
function yawQ(a){ return { x:0, y:Math.sin(a / 2), z:0, w:Math.cos(a / 2) }; }
const fmtT = t => Math.floor(t / 60) + ':' + (t % 60).toFixed(1).padStart(4, '0');
function raceHud(){
  const u = RACE.ui; if (!u) return; const q = k => u.querySelector(`[data-k="${k}"]`);
  q('t').textContent = fmtT(RACE.t); q('g').innerHTML = `Cổng <b>${RACE.gate}</b>/${RACE_LEN / GATE_EVERY}`; q('f').innerHTML = `Dã quỳ <b>${RACE.got}</b>`;
  q('v').textContent = Math.round(Math.abs(RACE.v) * 3.6);
  const pr = clamp((RACE.sHint - RACE.track.s0) / RACE_LEN, 0, 1); u.querySelector('.mg-bar i').style.width = (pr * 100).toFixed(1) + '%';
}
let hudAcc = 0;
function raceStep(dt, mx, my){
  const T = RACE.track, P = G.P; if (!RACE.world) return;
  const run = RACE.phase === 'run', k = D.keys;
  if (run) RACE.t += dt;
  const push = run && (RACE.push || k.KeyW || k.ArrowUp || my < -0.6), brake = run && (k.KeyS || k.ArrowDown || my > 0.6);
  /* lái: chỉ quay được khi xe đang lăn */
  const steer = clamp(mx, -1, 1); RACE.h -= steer * 1.7 * dt * clamp(Math.abs(RACE.v) / 4, 0.25, 1);
  const pj = trackProj(T, RACE.x, RACE.z, RACE.sHint), off = Math.abs(pj.lat) > pj.w * 0.5 + 2.2, vmax = off ? OFF_MAX : SPEED_MAX;
  RACE.stun = Math.max(0, RACE.stun - dt);
  /* dốc: lấy chênh cao mặt đất trước và sau xe 1 m */
  const fx = Math.sin(RACE.h), fz = Math.cos(RACE.h), slope = (D.hAt(RACE.x + fx, RACE.z + fz) - D.hAt(RACE.x - fx, RACE.z - fz)) / 2;
  let a = -9.81 * clamp(slope, -0.3, 0.3) * 0.7;
  if (push && RACE.stun <= 0) a += 6.2 * (1 - clamp(RACE.v / vmax, 0, 1.2));
  if (brake) a -= 9 * Math.sign(RACE.v || 1);
  a -= (off ? 3.2 : 0.8) * Math.sign(RACE.v) * (Math.abs(RACE.v) > 0.05 ? 1 : 0);
  RACE.v += a * dt; if (RACE.v > vmax) RACE.v += (vmax - RACE.v) * Math.min(1, dt * 3); if (!push && Math.abs(RACE.v) < 0.08) RACE.v = 0; RACE.v = clamp(RACE.v, -3, SPEED_MAX + 2);
  /* di chuyển; đụng nhà, tường thì nảy lại */
  const nx = RACE.x + fx * RACE.v * dt, nz = RACE.z + fz * RACE.v * dt, cx = nx + fx * 1.1, cz = nz + fz * 1.1;
  if (D.blocked(cx, cz) || D.blocked(nx, nz)){ if (Math.abs(RACE.v) > 3){ D.sfx('bad'); } RACE.v *= -0.3; }
  else { RACE.x = nx; RACE.z = nz; }
  /* xe cộ trên đường: va vào thì bật lại, choáng nửa giây */
  for (const veh of G.ROUTE_VEH || []){ if (!veh.g) continue; const p = veh.g.position, d = Math.hypot(p.x - (RACE.x + fx * 1.1), p.z - (RACE.z + fz * 1.1));
    if (d < veh.len * 0.5 + 0.8 && RACE.stun <= 0){ RACE.v = -2.5; RACE.stun = 0.7; RACE.crashes++; D.sfx('bad'); D.toast(veh.key === 'moto' ? 'Va phải xe máy! Cẩn thận nhé.' : 'Va phải ô tô! Cẩn thận nhé.', 'bad'); } }
  P.x = RACE.x; P.z = RACE.z; P.ang = RACE.h;
  /* camera bám sau xe */
  let dy = RACE.h + Math.PI - D.getYaw(); dy = Math.atan2(Math.sin(dy), Math.cos(dy)); D.setYaw(D.getYaw() + dy * Math.min(1, dt * 4));
  /* xe đẩy trước mặt người chơi */
  const ch = D.hAt(RACE.x + fx * 1.1, RACE.z + fz * 1.1), py = (ch > -50 ? ch : P.h);
  RACE.cart.position.set(RACE.x + fx * 1.15, py, RACE.z + fz * 1.15); RACE.cart.rotation.y = RACE.h;
  RACE.wheels.forEach(w => { w.rotation.x += RACE.v * dt / 0.24; });
  RACE.kb.setNextKinematicTranslation({ x:RACE.cart.position.x, y:py + 0.62, z:RACE.cart.position.z }); RACE.kb.setNextKinematicRotation(yawQ(RACE.h));
  RACE.acc = Math.min(RACE.acc + dt, 0.1); while (RACE.acc >= 1 / 60){ RACE.world.step(); RACE.acc -= 1 / 60; }
  for (const o of RACE.obs){ const t = o.b.translation(), q = o.b.rotation(); o.m.position.set(t.x, t.y, t.z); o.m.quaternion.set(q.x, q.y, q.z, q.w);
    if (!o.hit){ const lv = o.b.linvel(); if (Math.hypot(lv.x, lv.y, lv.z) > 1.2){ o.hit = true; RACE.hits++; RACE.v *= 0.82; const n = performance.now(); if (n - RACE.hitT > 250){ RACE.hitT = n; D.sfx('bad'); } } }
    if (t.y < o.cy - 6){ o.b.sleep(); o.m.visible = false; } }
  /* nhặt bông dã quỳ */
  for (const f of RACE.flowers){ if (f.got) continue; f.g.rotation.y += dt * 2; if (Math.hypot(f.x - RACE.x - fx, f.z - RACE.z - fz) < 1.5){ f.got = true; RACE.got++; D.sfx('coin'); if (gsap()) gsap().to(f.g.scale, { x:0.01, y:0.01, z:0.01, duration:0.3, onComplete:() => { f.g.visible = false; } }); else f.g.visible = false; } }
  /* tiến độ, cổng, về đích */
  RACE.sHint = pj.s;
  const prog = pj.s - T.s0, gate = Math.floor(clamp(prog, 0, RACE_LEN) / GATE_EVERY);
  if (run && gate > RACE.gate){ RACE.gate = gate; if (gate < RACE_LEN / GATE_EVERY){ D.sfx('tap'); D.toast(`Qua cổng ${gate * GATE_EVERY} m · ${fmtT(RACE.t)}`); } }
  if (run && prog >= RACE_LEN) raceFinish();
  hudAcc += dt; if (hudAcc > 0.1){ hudAcc = 0; raceHud(); }
}
function raceFinish(){
  RACE.phase = 'done'; RACE.push = false;
  const bonus = RACE.got * 1.0, final = Math.max(0, RACE.t - bonus), ms = mgS(), best = ms.best.race || 0, nb = !best || final < best; if (nb) ms.best.race = Math.round(final * 10) / 10;
  const left = playsLeft('race');
  const r = { coins:Math.max(400, Math.round((180 - final) * 25)) + RACE.got * 40, exp:12 + RACE.got }; if (final < 90) r.gems = 3;
  let rw; if (left > 0){ giveReward('race', r); rw = 'Thưởng: ' + rewardLine(r) + `<br><small>Còn ${playsLeft('race')}/${DAILY} lượt có thưởng hôm nay</small>`; }
  else rw = 'Hôm nay đã hết 3 lượt có thưởng.<br><small>Vẫn đua vui được, mai quay lại nhận quà.</small>';
  D.fxConfetti(40); G.save();
  panel(RACE.ui, `<h3>Về đích!</h3><p>Thời gian chạy: <b>${fmtT(RACE.t)}</b></p><p>Dã quỳ ${RACE.got} bông: −${bonus.toFixed(0)} giây</p><p>Thành tích: <b style="font-size:1.4em;color:#ffd84a">${fmtT(final)}</b>${nb ? ' · <b>Kỷ lục mới!</b>' : ' · Kỷ lục ' + fmtT(best)}</p><p style="opacity:.8">Va xe ${RACE.crashes} lần · húc đổ ${RACE.hits} chướng ngại</p><div class="rw">${rw}</div>`,
    [['Đua lại', 'ok', () => { raceEnd(true); setTimeout(raceStart, 60); }], ['Đi dạo tiếp', 'no', () => raceEnd(false)]]);
}
function raceEnd(again){
  if (!RACE.on) return; RACE.on = false; RACE.phase = null; RACE.push = false;
  (RACE.objs || []).forEach(o => { D.scene.remove(o); o.traverse(c => { if (c.geometry) c.geometry.dispose(); }); });
  try { RACE.world && RACE.world.free(); } catch(e){}
  RACE.world = null; RACE.objs = null; if (RACE.ui) RACE.ui.remove(); RACE.ui = null;
  document.body.classList.remove('mg-race'); D.setPitch(RACE.pitch0 || 0.2); D.resize();
  if (again){ const a = trackAt(RACE.track, RACE.track.s0 - 6); G.P.x = a.x - a.hx * 1.2; G.P.z = a.z - a.hz * 1.2; }
  RACE.v = 0; G.save();
}

/* ---------- mỗi khung hình: dựng điểm vào trò chơi, hiện nút khi đứng gần ---------- */
let built = false, goAcc = 0;
function tick(dt){
  if (!G.ready()) return;
  if (!built){ built = true; try { if (D.MAP_ID === 'cho') canBoothBuild(); else raceMarkerBuild(); } catch(e){ console.warn('minigame', e); } }
  goAcc += dt; if (goAcc < 0.2) return; goAcc = 0;
  if (CAN.on || RACE.on || D.modalOpen()){ go.hidden = true; return; }
  const P = G.P; let kind = null, label = '';
  if (CAN.spot && Math.hypot(P.x - CAN.spot.x, P.z - CAN.spot.z) < 4.5){ kind = 'can'; label = 'Chơi Ném Lon'; }
  else if (RACE.start && Math.hypot(P.x - RACE.start.x, P.z - RACE.start.z) < 9){ kind = 'race'; label = 'Đua Xe Đẩy 1 km'; }
  if (!kind){ go.hidden = true; return; }
  const left = playsLeft(kind), best = mgS().best[kind];
  const html = label + '<small>' + (left ? `Còn ${left}/${DAILY} lượt có thưởng hôm nay` : 'Hết lượt có thưởng · vẫn chơi vui được') + (best ? ' · Kỷ lục ' + (kind === 'race' ? fmtT(best) : best) : '') + '</small>';
  if (goKind !== kind || go.innerHTML !== html){ goKind = kind; go.innerHTML = html; }
  if (go.hidden){ go.hidden = false; if (gsap()) gsap().fromTo(go, { y:20, opacity:0 }, { y:0, opacity:1, duration:0.35, ease:'back.out(2)' }); }
}

window.MG = {
  busy:() => CAN.on || RACE.on,
  raceOn:() => RACE.on && !!RACE.world,
  raceStep, raceSpeed:() => Math.abs(RACE.v),
  ownFrame:dt => { if (!CAN.on || !CAN.st) return false; canFrame(dt); return true; },
  tick,
  _dbg:{ CAN, RACE, canStart, raceStart, mgS }
};
})();
