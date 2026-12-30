"""Tính lại BUILD_V trong index.html: 8 ký tự đầu sha1 của các tệp dữ liệu nối nhau; cũng ghi vào ?v= của thẻ nv.js.
Chạy từ gốc kho: python3 tools/build_v.py"""
import hashlib, re
FILES = ['market.glb', 'model.glb', 'world.js', 'world_cho.js', 'nv.bin', 'nv.js', 'ho.glb', 'world_ho.js', 'farm.glb', 'world_farm.js', 'kiot.glb', 'kiotdeco.glb', 'cayhoa.glb', 'sankhau1.glb', 'sankhau2.glb', 'sankhau3.glb', 'sankhau4.glb', 'nhanvat.glb', 'anmai.bin', 'xe.glb']
h = hashlib.sha1()
for f in FILES: h.update(open(f, 'rb').read())
v = h.hexdigest()[:8]
s = open('index.html', encoding='utf-8').read()
s = re.sub(r"window\.BUILD_V = '[0-9a-f]{8}'", "window.BUILD_V = '%s'" % v, s)
s = re.sub(r'<script src="nv\.js\?v=[0-9a-z]+"></script>', '<script src="nv.js?v=%s"></script>' % v, s)
open('index.html', 'w', encoding='utf-8').write(s); print('BUILD_V', v)
