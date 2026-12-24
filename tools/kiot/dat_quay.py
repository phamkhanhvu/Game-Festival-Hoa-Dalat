#!/usr/bin/env python3
"""Dời quầy có sẵn trong tệp thế giới (world_cho.js, world_ho.js...).

Quầy cũ của mỗi bản đồ lấy vị trí từ WORLD.stalls trong tệp thế giới; quầy thêm sau khai bằng at:[x, z, hướng] trong STALLS_ALL (index.html).
Công cụ này chỉ sửa mục "stalls": đặt lại x, z, y (cao độ mặt nền tại đó, lấy từ game: __game.hAt) và f (hướng mặt tiền theo góc phần tư:
0 = +Z, 1 = +X, 2 = -Z, 3 = -X). Các mục khác của tệp giữ nguyên từng ký tự.

    python3 tools/kiot/dat_quay.py world_cho.js '[["c_mut", -40, 12, 14.1, 0], ["c_len", -35, -52, 15.15, 3]]'

Sau khi chạy nhớ chạy lại: python3 tools/build_v.py
"""
import json, re, sys

def main(path, moves):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'"stalls":(\{(?:[^{}]|\{[^{}]*\})*\})', s)
    if not m: raise SystemExit('không thấy mục stalls trong ' + path)
    st = json.loads(m.group(1))
    for sid, x, z, y, f in moves:
        if sid not in st: raise SystemExit('không có quầy ' + sid + ' trong ' + path)
        o = {'x': float(x), 'z': float(z), 'y': float(y)}
        if int(f) & 3: o['f'] = int(f) & 3
        st[sid] = o
    new = json.dumps(st, ensure_ascii=False, separators=(',', ':'))
    open(path, 'w', encoding='utf-8').write(s[:m.start(1)] + new + s[m.end(1):])
    for sid in st: print(sid, st[sid])

if __name__ == '__main__':
    main(sys.argv[1], json.loads(sys.argv[2]))
