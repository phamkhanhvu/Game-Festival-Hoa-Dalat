#!/usr/bin/env python3
"""Đưa lớp chất liệu, trời, nắng chiều, cánh hoa (c0.js) vào index.html; chạy lại được nhiều lần."""
import sys
p=sys.argv[1]; t=open(p,encoding='utf-8').read(); body=open('/home/claude/sk/canh/c0.js',encoding='utf-8').read()
a,b='/* CANH:BEGIN */','/* CANH:END */'
if a in t: t=t[:t.index(a)]+a+'\n'+body+b+t[t.index(b)+len(b):]
else:
    k="const isTouch = window.matchMedia && window.matchMedia('(pointer:coarse)').matches;\n"; assert t.count(k)==1; t=t.replace(k,k+a+'\n'+body+b+'\n')
P=[
("  const k = dayK(); if (Math.abs(k - lastK) < 0.003) return; lastK = k;\n","  const k = dayK(), gk = goldK(); if (Math.abs(k - lastK) < 0.003 && Math.abs(gk - CANH.gold) < 0.003) return; lastK = k; CANH.gold = gk;\n"),
("  renderer.toneMappingExposure = 0.52 + 0.22 * k;\n","  renderer.toneMappingExposure = 0.52 + 0.22 * k;\n  /* nắng chiều: nắng hổ phách xiên thấp, trời bù sáng lạnh, mặt đất hắt ấm lên */\n  if (gk > 0 || CANH.gw){ CANH.gw = gk > 0; const c = CANH.c || (CANH.c = ['#ffb964', '#c4cdf2', '#f4c79a', '#7c8a5e', '#b9794a'].map(x => new THREE.Color(x))); sun.color.lerp(c[0], gk * 0.85); sun.intensity += 0.5 * gk * k; hemi.color.lerp(c[1], gk * 0.7); hemi.intensity += 0.1 * gk; hemi.groundColor.copy(c[3]).lerp(c[4], gk); scene.fog.color.lerp(c[2], gk * (0.35 + 0.5 * k)); if (CANH.uGold) CANH.uGold.value = gk * (0.3 + 0.7 * k); }\n"),
("      if ('metalness' in m){ m.metalness = 0; m.roughness","      canhMat(m, nm);\n      if ('metalness' in m){ m.metalness = 0; m.roughness"),
("    for (let i = 0; i < 13; i++){\n      const cx = R() * w, cy","    if (!CANH.off && !FARM) canhClouds(g, w, h, [255, 255, 255]);      /* mây mỏng trên cao thay các cụm mây tròn */\n    for (let i = 0; i < (CANH.off || FARM ? 13 : 0); i++){\n      const cx = R() * w, cy"),
("  sky.name = 'sky'; sky.position.set(150, 0, -100); scene.add(sky);\n","  if (!FARM) canhSky(sky.material);\n  sky.name = 'sky'; sky.position.set(150, 0, -100); scene.add(sky);\n"),
("  renderer.shadowMap.enabled = hi; sun.castShadow = hi;\n","  renderer.shadowMap.enabled = hi; sun.castShadow = hi; canhGfx(hi);\n"),
("  sun.position.set(P.x + SUN_OFF[0], P.h + SUN_OFF[1], P.z + SUN_OFF[2]); sun.target.position.set(P.x, P.h, P.z); sun.target.updateMatrixWorld();","  sunFollow();"),
("function renderScene(dt){\n","canhPetals();\nfunction renderScene(dt){\n  canhTick(dt);\n"),
]
for x,y in P:
    if y in t: continue
    assert t.count(x)==1,(t.count(x),x[:70]); t=t.replace(x,y)
open(p,'w',encoding='utf-8').write(t); print('canh ok',len(t))
