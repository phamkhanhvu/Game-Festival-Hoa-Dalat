#!/usr/bin/env python3
# sankhau.py <world.js vào> <world.js ra>
# Đặt sân khấu Festival cho bản đồ Quảng trường Lâm Viên (20.12.2026).
# Chỉ sửa số liệu trong world.js; hình sân khấu dựng lúc chạy trong index.html (hàm festStage).
#  - stage: tâm (117, -60), sàn 26 x 9 m, fest = 1 (không xoay)
#  - audience: 14 khán giả, hai hàng trước bục tròn
#  - hai cột đèn và một tem nằm trong chân sân khấu mới được dời ra ngoài
# Chạy lại nhiều lần cho cùng kết quả. Sau khi chạy: python3 tools/build_v.py
import sys, json, base64, struct

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
a, b = s.index('{'), s.rindex('}') + 1
j = json.loads(s[a:b])
nx, nz, x0, z0, st = j['nx'], j['nz'], j['x0'], j['z0'], j['step']
H = base64.b64decode(j['h'])

def hat(x, z):
    i, k = int(round((x - x0) / st)), int(round((z - z0) / st))
    v = struct.unpack_from('<h', H, (k * nx + i) * 2)[0]
    assert v != -32768, (x, z)
    return round(v / 100, 2)

SX, SZ = 117.0, -60.0
j['stage'] = {'x': SX, 'z': SZ, 'y': 0.84, 'w': 26, 'd': 9, 'fest': 1}

aud = [(104.5 + i * 25 / 7, -49.5) for i in range(8)] + [(107.0 + i * 4, -47.0) for i in range(6)]
j['audience'] = [{'x': round(x, 2), 'z': z, 'y': hat(x, z)} for x, z in aud]

# chân sân khấu mới (toạ độ bản đồ): sàn + giàn giáo, bậc, bục tròn, tháp hoa
def in_stage(x, z):
    lx, lz = x - SX, z - SZ
    if abs(lx) <= 13.6 and -5.9 <= lz <= 5.8: return True
    if abs(lx) <= 20.6 and -6.0 <= lz <= -4.0: return True
    if lx * lx + (lz - 3.2) ** 2 <= 5.8 ** 2: return True
    return False

moved = []
LAMPS = [(95.5, -55.5), (138.5, -55.5)]
k = 0
for l in j['lamps']:
    if in_stage(l['x'], l['z']):
        x, z = LAMPS[k]; k += 1
        moved.append(('lamp', l['x'], l['z'], x, z)); l['x'], l['z'], l['y'] = x, z, hat(x, z)
for i, t in enumerate(j['stamps']):
    if in_stage(t['x'], t['z']):
        x, z = 100.5, -63.2   # sau lưng gian Kim Cương bên trái, trước giàn giáo
        moved.append(('stamp %d' % i, t['x'], t['z'], x, z)); t['x'], t['z'], t['y'] = x, z, hat(x, z)

for key in ('lamps', 'stamps', 'pots', 'trees', 'utrees'):
    for q in j.get(key, []):
        assert not in_stage(q['x'], q['z']), (key, q)

open(dst, 'w', encoding='utf-8').write(s[:a] + json.dumps(j, ensure_ascii=False, separators=(',', ':')) + s[b:])
print('stage', j['stage']); print('audience', len(j['audience'])); print('moved', moved)
