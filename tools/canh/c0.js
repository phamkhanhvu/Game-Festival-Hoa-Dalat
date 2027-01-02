/* ===== Chất liệu, trời, nắng chiều, cánh hoa =====
   Một ảnh nhiễu 256 px tự sinh (không tải tệp nào), lấy mẫu theo toạ độ thế giới ở nhiều cỡ lệch nhau nên không thấy hoa văn lặp.
   Shader tự nhận tường / mặt đường / cỏ theo hướng mặt và màu, vì map Chợ và Hồ gộp mọi thứ vào một vật liệu. Đồ họa Thấp: bỏ hết lớp này. */
const CANH = { off:/[?&]nocanh\b/.test(location.search), hi:null, mats:[], tex:null, u:{ cTex:{ value:null }, cGnd:{ value:null }, cBox:{ value:null }, cB:{ value:1 }, cK:{ value:MAP === 'cho' ? 0.95 : MAP === 'ho' ? 0.85 : MAP === 'farm' ? 0.55 : 0.65 } }, gold:0, petal:null };
const canhN = 256;
/* nhiễu giá trị khép kín mép: base ô ở lớp đầu, oct lớp, mỗi lớp mịn gấp đôi */
function canhFbm(seed, base, oct){
  const N = canhN, out = new Float32Array(N * N); let amp = 1;
  for (let o = 0, c = base; o < oct; o++, c *= 2, amp *= 0.56){
    const R = rng(seed + o * 131), g = new Float32Array(c * c); for (let i = 0; i < g.length; i++) g[i] = R();
    for (let y = 0; y < N; y++){ const fy = y * c / N, y0 = fy | 0, ty = fy - y0, v = ty * ty * (3 - 2 * ty), a = (y0 % c) * c, b = ((y0 + 1) % c) * c;
      for (let x = 0; x < N; x++){ const fx = x * c / N, x0 = fx | 0, tx = fx - x0, u = tx * tx * (3 - 2 * tx), x1 = (x0 + 1) % c;
        out[y * N + x] += amp * ((g[a + x0] * (1 - u) + g[a + x1] * u) * (1 - v) + (g[b + x0] * (1 - u) + g[b + x1] * u) * v); } } }
  let lo = 1e9, hi = -1e9; for (const q of out){ if (q < lo) lo = q; if (q > hi) hi = q; } for (let i = 0; i < out.length; i++) out[i] = (out[i] - lo) / (hi - lo); return out;
}
const canhA = canhFbm(11, 4, 6);
function canhTex(){
  const N = canhN, d = new Uint8Array(N * N * 4), F = canhFbm(57, 32, 3), w1 = canhFbm(91, 8, 3), w2 = canhFbm(97, 8, 3), C = 9, R = rng(5), px = [], py = [];
  for (let i = 0; i < C * C; i++){ px.push(R()); py.push(R()); }
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++){ const i = y * N + x;
    /* vết nứt: khoảng cách tới cạnh ô Voronoi, toạ độ bị vặn nên không có đường thẳng */
    const X = x * C / N + (w1[i] - 0.5) * 1.3, Y = y * C / N + (w2[i] - 0.5) * 1.3, cx = Math.floor(X), cy = Math.floor(Y); let a = 9, b = 9;
    for (let n = -1; n <= 1; n++) for (let m = -1; m <= 1; m++){ const k = ((cy + n + C * 4) % C) * C + (cx + m + C * 4) % C, q = Math.hypot(cx + m + px[k] - X, cy + n + py[k] - Y); if (q < a){ b = a; a = q; } else if (q < b) b = q; }
    d[i * 4] = canhA[i] * 255; d[i * 4 + 1] = Math.min(1, (b - a) * 1.6) * 255;
    d[i * 4 + 2] = clamp(0.5 + (F[y * N + (x + 1) % N] - F[y * N + (x + N - 1) % N]) * 1.6, 0, 1) * 255; d[i * 4 + 3] = clamp(0.5 + (F[((y + 1) % N) * N + x] - F[((y + N - 1) % N) * N + x]) * 1.6, 0, 1) * 255; }
  const t = new THREE.DataTexture(d, N, N, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true; return t;
}
/* ảnh nền đất: R = cao độ mặt đất (m, để biết chân tường ở đâu), G = độ tối nơi sát vật cao (tường gặp đường) */
function canhGround(){
  const f = Math.max(1, Math.ceil(Math.max(GR.nx, GR.nz) / 1024)), w = Math.floor(GR.nx / f), h = Math.floor(GR.nz / f), n = w * h, H = new Float32Array(n), O = new Float32Array(n), q = []; let cs = GR.cs * f;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++){ const a = j * f * GR.nx + i * f, c = j * w + i, v = GR.h[a], t = GR.top[a]; const good = GR.ok[a] || (v !== -32768 && !(t !== -32768 && t - v > 120) && GR.k[a] !== 2); H[c] = good ? v * 0.01 : NaN; if (good) q.push(c); O[c] = t !== -32768 && v !== -32768 && t - v > 130 ? 1 : 0; }
  for (let p = 0; p < q.length; p++){ const c = q[p], i = c % w; for (const e of [i > 0 ? c - 1 : -1, i < w - 1 ? c + 1 : -1, c - w, c + w]) if (e >= 0 && e < n && H[e] !== H[e]){ H[e] = H[c]; q.push(e); } }
  const r = Math.max(1, Math.round(0.9 / cs)), T = new Float32Array(n);
  for (let k = 0; k < 2; k++){ for (let j = 0; j < h; j++) for (let i = 0; i < w; i++){ let s = 0; for (let d = -r; d <= r; d++) s += O[j * w + clamp(i + d, 0, w - 1)]; T[j * w + i] = s / (2 * r + 1); }
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++){ let s = 0; for (let d = -r; d <= r; d++) s += T[clamp(j + d, 0, h - 1) * w + i]; O[j * w + i] = s / (2 * r + 1); } }
  const hf = THREE.DataUtils.toHalfFloat, D = new Uint16Array(n * 4); for (let c = 0; c < n; c++){ D[c * 4] = hf(H[c] === H[c] ? H[c] : 0); D[c * 4 + 1] = hf(O[c]); D[c * 4 + 3] = hf(1); }
  const t = new THREE.DataTexture(D, w, h, THREE.RGBAFormat, THREE.HalfFloatType); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
  CANH.u.cBox.value = new THREE.Vector4(GR.x0 - cs / 2, GR.z0 - cs / 2, w * cs, h * cs); return t;
}
const CANH_FS = [
  '{ float cD = length(vViewPosition); vec3 cN = inverseTransformDirection(normal, viewMatrix), cP = vCw, cA = diffuseColor.rgb;',
  '  float cUp = smoothstep(0.6, 0.85, cN.y), cWl = 1.0 - smoothstep(0.25, 0.5, abs(cN.y)); bool cF = abs(cN.y) > 0.55, cX = abs(cN.x) > abs(cN.z);',
  '  vec2 cV = cF ? cP.xz : (cX ? cP.zy : cP.xy); mat2 cR = mat2(0.8, 0.6, -0.6, 0.8);',
  '  vec4 cf = texture2D(cTex, cV * 0.37), cg = texture2D(cTex, cR * cV * 0.043 + 0.37); vec2 gd = texture2D(cGnd, (cP.xz - cBox.xy) / cBox.zw).rg;',
  '  float mx = max(cA.r, max(cA.g, cA.b)), mn = min(cA.r, min(cA.g, cA.b)), lu = dot(cA, vec3(0.3, 0.59, 0.11)), sa = (mx - mn) / (mx + 0.001);',
  '  float gr = smoothstep(0.03, 0.14, (cA.g - max(cA.r, cA.b)) / (mx + 0.001)), asp = cUp * (1.0 - gr) * (1.0 - smoothstep(0.12, 0.26, lu)) * (1.0 - smoothstep(0.35, 0.6, sa));',
  '  float hh = cP.y - gd.r, near = 1.0 - smoothstep(30.0, 110.0, cD), onG = cUp * (1.0 - smoothstep(0.5, 1.6, abs(hh)));',
  /* mọi mặt: mảng sáng tối lớn + hạt nhỏ, hết cảnh nhựa phẳng */
  '  cA *= 1.0 + cK * ((cg.r - 0.5) * mix(0.34, 0.5, cUp) + (cf.r - 0.5) * 0.24 * near);',
  /* cỏ: ngả vàng từng đám */
  '  cA = mix(cA, cA * vec3(1.22, 1.06, 0.72), gr * cUp * cK * smoothstep(0.45, 0.75, cg.r) * 0.6);',
  /* tường: vôi ố vàng, vệt mưa chảy dọc, chân tường ẩm */
  '  float lm = cWl * (1.0 - gr) * smoothstep(0.07, 0.24, lu) * cK, st = texture2D(cTex, vec2(cV.x * 0.47, cV.y * 0.021 + 0.2)).r, top_ = smoothstep(0.4, 2.2, hh);',
  '  cA = mix(cA, cA * vec3(0.98, 0.84, 0.64), lm * smoothstep(0.42, 0.72, cg.r) * 0.6);',
  '  cA = mix(cA, cA * vec3(0.55, 0.54, 0.47), lm * smoothstep(0.52, 0.76, st) * 0.5 * top_);',
  '  cA = mix(cA, cA * vec3(0.46, 0.46, 0.42), lm * (1.0 - smoothstep(0.1, 1.15, hh + (cf.r - 0.5) * 1.1)) * smoothstep(-1.6, -0.3, hh) * 0.62);',
  /* mặt đường: miếng vá, bụi dầu, vết nứt */
  '  if (asp > 0.01 && cD < 130.0){ vec4 ck = texture2D(cTex, cR * cP.xz * 0.071 + 0.13); float pt = smoothstep(0.57, 0.585, texture2D(cTex, cP.xz * 0.019 + 0.6).r);',
  '    cA *= 1.0 - asp * cK * 0.22 * pt; cA = mix(cA, vec3(0.20, 0.155, 0.11), asp * cK * smoothstep(0.55, 0.85, ck.r) * 0.3);',
  '    cA *= 1.0 - asp * cK * 0.62 * (1.0 - smoothstep(0.015, 0.06, ck.g)) * smoothstep(0.46, 0.6, cg.r) * (1.0 - smoothstep(35.0, 120.0, cD)); roughnessFactor = mix(roughnessFactor, mix(0.95, 0.6, smoothstep(0.35, 0.7, ck.r)), asp); }',
  /* nơi tường gặp đất: tối dần vào chân tường */
  '  cA *= 1.0 - onG * 0.5 * smoothstep(0.05, 0.6, gd.g);',
  '  diffuseColor.rgb = cA;',
  /* gồ ghề li ti, tắt dần theo khoảng cách để không nhấp nháy */
  '  vec2 cb = (cf.ba - 0.5) * cK * cB * (cF ? 0.2 + 0.7 * asp : 0.5) * (1.0 - smoothstep(6.0, 32.0, cD)) * (1.0 - step(0.9, metalnessFactor));',
  '  vec3 cm = cN - (cF ? vec3(cb.x, 0.0, cb.y) : cX ? vec3(0.0, cb.y, cb.x) : vec3(cb.x, cb.y, 0.0)); normal = normalize((viewMatrix * vec4(cm, 0.0)).xyz); }'].join('\n');
function canhCompile(sh){
  Object.assign(sh.uniforms, CANH.u);
  sh.vertexShader = 'varying vec3 vCw;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vCw = (modelMatrix * vec4(transformed, 1.0)).xyz;');
  sh.fragmentShader = 'varying vec3 vCw; uniform sampler2D cTex, cGnd; uniform vec4 cBox; uniform float cK, cB;\n' + sh.fragmentShader.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + CANH_FS);
}
const canhNone = () => {};
function canhSet(m){ const on = CANH.hi && !CANH.off; m.onBeforeCompile = on ? canhCompile : canhNone; m.customProgramCacheKey = () => on ? 'canh1' : 'canh0'; m.needsUpdate = true; }
function canhMat(m, nm){
  if (CANH.off || !m.isMeshStandardMaterial || m.transparent || CANH.mats.includes(m) || !/^atlas$|^BASE|granite|concrete|tile|stone|asphalt|blacktop|grass|CO CONG|FUEGO|stucco|cladding/i.test(nm)) return;
  CANH.mats.push(m); canhSet(m);
}
function canhGfx(hi){ if (CANH.hi === hi) return; CANH.hi = hi; if (hi && !CANH.off && !CANH.u.cTex.value){ try { CANH.u.cTex.value = canhTex(); CANH.u.cGnd.value = canhGround(); } catch (e) { console.warn('canh', e); CANH.off = true; } } CANH.mats.forEach(canhSet); }
/* chỉnh màu phim sau ACES: tương phản và độ tươi nhẹ, trắng hơi ấm (không tốn lượt vẽ) */
if (!CANH.off){ const K = 'tonemapping_pars_fragment', s = THREE.ShaderChunk[K], i = s.indexOf('return saturate( color )', s.indexOf('ACESFilmicToneMapping'));
  if (i > 0) THREE.ShaderChunk[K] = s.slice(0, i) + 'color = saturate( color ); color = mix( color, color * color * ( 3.0 - 2.0 * color ), 0.16 ); color = mix( vec3( dot( color, vec3( 0.2126, 0.7152, 0.0722 ) ) ), color, 1.1 ) * vec3( 1.025, 1.0, 0.965 ); return saturate( color )' + s.slice(i + 'return saturate( color )'.length); }
/* nắng chiều: 0 giữa trưa, 1 quanh 16h45 tới 18h; sáng sớm một nửa. Nông trại vốn đã là chiều vàng */
function goldK(){ if (CANH.off || FARM || (typeof S !== 'undefined' && S && S.sky === 'day')) return 0; const h = hourNow(), s = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }; return Math.max(s(15, 16.75, h) * (1 - s(18.2, 19.2, h)), 0.5 * s(5.6, 6.3, h) * (1 - s(7, 8.6, h))); }
/* mây mỏng trên cao: chiếu nhiễu lên một mặt phẳng nên về chân trời mây dẹt lại đúng phối cảnh */
function canhClouds(g, w, h, rgb){
  const W2 = 1024, H2 = 282, c = document.createElement('canvas'); c.width = W2; c.height = H2; const x = c.getContext('2d'), im = x.createImageData(W2, H2), N = canhN, D = im.data;
  const sm = (u, v) => { u = ((u % 1) + 1) % 1 * N; v = ((v % 1) + 1) % 1 * N; const a = u | 0, b = v | 0, p = u - a, q = v - b, a1 = (a + 1) % N, b1 = (b + 1) % N; return (canhA[b * N + a] * (1 - p) + canhA[b * N + a1] * p) * (1 - q) + (canhA[b1 * N + a] * (1 - p) + canhA[b1 * N + a1] * p) * q; };
  for (let j = 0; j < H2; j++){ const th = (j + 0.5) / H2 * 0.55 * Math.PI, y = Math.cos(th), s = Math.sin(th); if (y <= 0.005) continue; const k = s / (y + 0.16), fade = clamp((y - 0.02) / 0.16, 0, 1);
    for (let i = 0; i < W2; i++){ const a = i / W2 * TAU, px = Math.cos(a) * k, pz = Math.sin(a) * k, n = sm(px * 0.17 + 0.1, pz * 0.26 + 0.3) * 0.68 + sm(px * 0.71 + 0.5, pz * 0.93 + 0.7) * 0.32, t = clamp((n - 0.47) / 0.25, 0, 1), o = (j * W2 + i) * 4;
      D[o] = rgb[0]; D[o + 1] = rgb[1]; D[o + 2] = rgb[2]; D[o + 3] = t * t * (3 - 2 * t) * 225 * fade; } }
  x.putImageData(im, 0, 0); g.imageSmoothingQuality = 'high'; g.drawImage(c, 0, 0, w, h * 0.55);
}
/* trời chiều: chân trời ngả cam, mây bắt nắng; trộn theo uGold, không vẽ lại ảnh trời */
function canhSky(m){ if (CANH.off) return; CANH.uGold = { value:0 }; m.onBeforeCompile = sh => { sh.uniforms.uGold = CANH.uGold;
  sh.vertexShader = 'varying vec3 vSd;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vSd = normalize(position);');
  sh.fragmentShader = 'varying vec3 vSd; uniform float uGold;\n' + sh.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\n { float y = clamp(vSd.y, 0.0, 1.0), w = smoothstep(0.35, 0.95, min(diffuseColor.r, 1.0)); vec3 s = mix(vec3(1.0, 0.56, 0.24), vec3(0.62, 0.47, 0.56), smoothstep(0.0, 0.3, y)); s = mix(s, vec3(0.16, 0.26, 0.52), smoothstep(0.2, 0.85, y)); s = mix(s, vec3(1.0, 0.72, 0.48), w * 0.75 * smoothstep(0.04, 0.2, y)); diffuseColor.rgb = mix(diffuseColor.rgb, s, uGold * 0.92); }'); }; }
/* mặt trời đi theo người chơi; nhảy theo đúng cỡ điểm ảnh của bản đồ bóng nên viền bóng không bò khi đi */
const canhV = [0, 1, 2, 3].map(() => new THREE.Vector3());
function sunFollow(){
  const g = CANH.gold, [d, r, u, c] = canhV, T = 110 / 2048; d.set(SUN_OFF[0] + 33 * g, SUN_OFF[1] - 36 * g, SUN_OFF[2] + 9 * g); r.set(0, 1, 0).cross(d).normalize(); u.copy(d).normalize().cross(r); c.set(P.x, P.h, P.z);
  if (!CANH.off){ const a = c.dot(r), b = c.dot(u); c.addScaledVector(r, Math.round(a / T) * T - a).addScaledVector(u, Math.round(b / T) * T - b); }
  sun.target.position.copy(c); sun.position.copy(c).add(d); sun.target.updateMatrixWorld();
}
/* cánh hoa bay: một lưới, một lượt vẽ, chuyển động tính trong shader. Mùa hoa từ tháng 1 tới tháng 3. Chợ, Quảng trường: 80% mai vàng, 20% giấy pháo đỏ; Hồ, Nông trại: mai anh đào */
function canhPetals(){
  const mo = new Date().getMonth(); if (CANH.off || XMAS || (mo > 2 && !/[?&]hoa\b/.test(location.search))) return;
  const n = isTouch ? 420 : 900, R = rng(77), pk = MAP === 'ho' || FARM, g = new THREE.InstancedBufferGeometry(), c = new THREE.Color(), se = new Float32Array(n * 3), ax = new Float32Array(n * 4), co = new Float32Array(n * 3);
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0.3, 0, -0.62, 0, 1, 0, 0.3, 0, 0.62, 0], 3)); g.setIndex([0, 1, 3, 1, 2, 3]);
  for (let i = 0; i < n; i++){ se.set([R() * 40, R() * 11, R() * 40], i * 3); ax.set([R() * 2 - 1, R() * 2 - 1, R() * 2 - 1, 0.045 + R() * 0.045], i * 4);
    c.copy(C(pk ? pick(['#ffc2d6', '#ffb0ca', '#ffe3ec']) : R() < 0.8 ? ['#ffcf24', '#ffe06a', '#f7b90e'][(R() * 3) | 0] : '#d8232a')); co.set([c.r, c.g, c.b], i * 3); }
  g.setAttribute('pS', new THREE.InstancedBufferAttribute(se, 3)); g.setAttribute('pA', new THREE.InstancedBufferAttribute(ax, 4)); g.setAttribute('color', new THREE.InstancedBufferAttribute(co, 3)); g.instanceCount = n;
  const m = new THREE.MeshBasicMaterial({ vertexColors:true, side:THREE.DoubleSide, fog:false }), U = CANH.pu = { uT:{ value:0 }, uC:{ value:new THREE.Vector3() }, uE:{ value:new THREE.Vector3() } };
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U);
    sh.vertexShader = 'attribute vec3 pS; attribute vec4 pA; uniform float uT; uniform vec3 uC, uE;\n' + sh.vertexShader.replace('#include <begin_vertex>', [
      'vec3 B = vec3(40.0, 11.0, 40.0), q = pS; float f = pA.w * 11.0; q.y -= uT * f; q.x += uT * 0.55 + sin(uT * 0.9 + pS.z) * 0.6; q.z += uT * 0.22 + cos(uT * 0.7 + pS.x) * 0.6;',
      'vec3 o = uC - vec3(20.0, 0.3, 20.0); q = mod(q - o, B) + o; float d = distance(q, uE), sz = pA.w * smoothstep(2.6, 4.2, d) * smoothstep(27.0, 14.0, d);',
      'vec3 ax = normalize(pA.xyz + 0.001); float an = uT * (1.4 + pA.w * 20.0) + pS.x * 7.0, sn = sin(an), cs = cos(an); vec3 v = position; v = v * cs + cross(ax, v) * sn + ax * dot(ax, v) * (1.0 - cs); vec3 transformed = q + v * sz;'].join('\n')); };
  const o = new THREE.Mesh(g, m); o.name = 'bay'; o.frustumCulled = false; o.castShadow = false; scene.add(o); CANH.petal = o;
}
function canhTick(dt){
  /* máy không kham nổi (dưới khoảng 26 khung hình/giây kéo dài) thì bỏ lớp chất liệu trong lượt chơi này */
  if (dt && CANH.hi && !CANH.off && document.body.dataset.full === '1'){ CANH.age = (CANH.age || 0) + Math.min(dt, 0.1); if (CANH.age > 12 && dt < 0.25) CANH.slow = dt > 0.038 ? (CANH.slow || 0) + dt : Math.max(0, (CANH.slow || 0) - dt * 0.6);
    if (CANH.slow > 5){ CANH.off = true; CANH.mats.forEach(canhSet); if (CANH.petal) CANH.petal.visible = false; CANH.petal = null; toast('Máy hơi nặng: đã giảm chi tiết tường, đường và cánh hoa để chơi mượt hơn.'); } }
  CANH.u.cB.value = 1 - 0.72 * nightK;      /* đèn đường chiếu sát mặt đất làm gồ ghề lộ quá, nên về đêm giảm bớt */
  const o = CANH.petal; if (!o) return; o.visible = CANH.hi && WX.k !== 'rain'; if (!o.visible) return; const U = CANH.pu; U.uT.value += Math.min(dt || 0, 0.1); U.uC.value.set(P.x, P.h, P.z); U.uE.value.copy(camera.position); o.material.color.setScalar(0.42 + 0.5 * (1 - nightK)); }
