"""gen_nq.py: đọc 150_Nhiem_vu.csv (bảng nhiệm vụ của chủ dự án), kiểm tra rồi in ra khối dữ liệu NQ_L, NQ_Q cho index.html.
Chạy: python3 gen_nq.py > nq_data.js   (đổi thưởng, số lượng: sửa trong CSV rồi chạy lại)"""
import csv, json, os, re
H = os.path.dirname(os.path.abspath(__file__)); R = list(csv.DictReader(open(H + '/150_Nhiem_vu.csv', encoding='utf-8-sig')))
TIER = ['Dễ', 'Vừa', 'Khó', 'Rất khó', 'Huyền thoại']
IC = '''🍓 🍓 🍯 🧺 ❤️|🟤 🛍️ ☕ 🏺 🌟|🌿 🌸 🎀 🌹 🌺|🥖 🧈 🥐 🧇 🥮|🥤 🥛 🌰 🍼 🥫|⚪ 🍶 🧀 🥣 ❄️|🍃 🌼 🍵 ☕ 🏺|🎫 🔔 🎩 🚨 🕰️|📍 🧵 🏮 🧭 🗺️|🔺 🎻 🔧 🎼 🎸|🕯️ 💡 🏮 ⭐ 🔮|🌸 🌷 🎋 💐 🌱|✉️ 📮 🖼️ 🔴 📜|🥕 🥬 🌰 🥗 🌈|🏺 🟨 🥄 🍯 🐝|🍀 🌵 🍵 🧪 💚|📎 🎞️ 🖼️ 🔍 📷|🔔 🎗️ 🧺 🌻 🏅|🧥 ⛱️ 👢 ☂️ 🌂|🧶 🧤 🧣 👒 👕|🧱 🥣 🍽️ 🏺 ⚱️|🎟️ 🔌 🎤 🔦 🏆|🎈 🔵 💗 🐻 🌟|⭕ 🛶 🦺 🚩 🦢|🌰 🌲 ➡️ 🔭 🔶|🍂 🐛 🥚 🦋 🦋|🍅 🎐 🧺 🛍️ 🎁|🃏 📐 🕶️ 🔭 ☄️|✏️ 🗺️ 📓 🖋️ 📕|🌽 🍠 ♨️ 🔥 🍳'''.split('|')
assert len(R) == 150 and len(IC) == 30
L = []; Q = []; cols = list(R[0])
for i in range(30):
    rows = [R[t * 30 + i] for t in range(5)]; ti = rows[0]['Tên'].split(' · ')[0]
    for t, r in enumerate(rows): assert r['Mã'] == 'DL%03d' % (t * 30 + i + 1) and r['Độ khó'] == TIER[t] and r['Tên'].split(' · ')[0] == ti and r['Lời NPC'] == rows[0]['Lời NPC'], r
    L.append([ti, rows[0]['Lời NPC'], [r['Tên'].split(' · ')[1] for r in rows], IC[i].split(' ')]); assert len(L[-1][3]) == 5
for k, r in enumerate(R):
    i, t = k % 30, k // 30; need = []
    for p in r['Cần tìm'].split(', '): n, nm = re.match(r'(\d+) (.+)', p).groups(); need.append([int(n), L[i][2].index(nm)])
    assert sum(n for n, _ in need) == int(r['Tổng'])
    want = '' if t < 3 else 'Huy hiệu ' + L[i][0] if t == 3 else 'Kỷ vật · ' + L[i][2][4]; assert (r['Vật phẩm thưởng'] or '') == want, r
    Q.append([need, int(r['Số khu']), int(r['Xu']), int(r['Kim cương'])])
j = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
print('/* sinh bằng tools/nhiem-vu/gen_nq.py từ 150_Nhiem_vu.csv, không sửa tay. NQ_L: 30 chuyện [tên, lời NPC, 5 món theo độ khó, 5 hình]; NQ_Q[độ khó * 30 + chuyện]: [[[số lượng, món]…], số khu, xu, kim cương] */')
print('const NQ_L = [\n ' + ',\n '.join(map(j, L)) + '];'); print('const NQ_Q = ' + j(Q) + ';')
