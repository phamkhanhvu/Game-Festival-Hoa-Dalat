#!/usr/bin/env python3
"""Sinh luật Realtime Database của game (database.rules.json).

Luật đang dùng nằm trong Firebase console (dự án quay-hang-da-lat, Realtime Database, thẻ Rules); tệp này là bản sao để sửa và thử trước khi dán lên.
Chỉ nhánh booths được sinh bằng mã vì biểu thức dài; các nhánh khác chép nguyên văn trong OTHER.

    python3 tools/firebase/build_rules.py            # ghi tools/firebase/database.rules.json
    node tools/firebase/test_rules.js                # thử luật (cần: npm install targaryen trong tools/firebase)

Thuê gian theo tháng và đấu giá (25.12.2026), khớp với index.html (LEASE_MS, AUCT_MS, LEASE_LEGACY, BID_STEP):
  s      lúc bắt đầu kỳ thuê (giờ máy chủ). Bản ghi cũ không có s coi như bắt đầu lúc LEGACY (0 giờ 26.12.2026 giờ Việt Nam).
  hết hạn thuê = s + 30 ngày; hết giờ đấu giá = s + 31 ngày.
Người chơi thường chỉ được ghi một trong năm kiểu sau (quản trị viên ghi tự do như trước):
  RENT    thuê gian trống, hoặc gian đã qua giờ đấu giá mà không ai trả giá: uid là mình, s = giờ máy chủ (bản game cũ không gửi s cũng được), giá từ 100.000 xu.
  EDIT    người thuê sửa tên thương hiệu, màu, đồ trang trí: không đổi được uid, giá, s và giá đang đấu.
  BID     trong 24 giờ đấu giá: chỉ thêm/sửa bid, bid.uid là mình, bid.t = giờ máy chủ, giá từ 100.000 xu và cao hơn giá đang dẫn ít nhất 5%.
  SETTLE  sau giờ đấu giá, có người trả giá: ai cũng ghi được, nhưng chỉ đúng kết quả: người trả cao nhất thành người thuê, s = lúc hết giờ đấu giá.
  CLEAR   sau giờ đấu giá, không ai trả giá: ai cũng xoá được bản ghi (gian trở lại trống).
Không có kiểu nào cho đổi người thuê giữa kỳ (cách "giành gian" trả gấp rưỡi của luật cũ đã bỏ).
Giá gốc từng hạng gian do game kiểm; luật chỉ chặn mức sàn 100.000 xu vì xu nằm ở máy người chơi, luật không kiểm được số xu thật.
"""
import json, os

ADMIN_UID = 'BxZe70Khqxfweh2BL7GVQACrTfT2'
LEGACY = 1798218000000          # Date.UTC(2026, 11, 25, 17, 0, 0)
LEASE = 30 * 86400000
AUCT = 86400000
FLOOR = 100000

ADMIN = f"(auth.uid === '{ADMIN_UID}' || root.child('admins').child(auth.uid).val() === true)"
NOBAN = "!root.child('bans').child(auth.uid).exists()"
S = f"(data.child('s').exists() ? data.child('s').val() : {LEGACY})"
END = f"({S} + {LEASE})"
CLOSE = f"({S} + {LEASE + AUCT})"
keep = lambda f: f"newData.child('{f}').val() === data.child('{f}').val()"
keeps = lambda fs: ' && '.join(keep(f) for f in fs)

RENT = (f"(newData.exists() && newData.child('uid').val() === auth.uid && {NOBAN} && (!data.exists() || (now >= {CLOSE} && !data.child('bid').exists()))"
        f" && (!newData.child('s').exists() || newData.child('s').val() === now) && newData.child('price').val() >= {FLOOR} && !newData.child('bid').exists())")
EDIT = (f"(data.exists() && newData.exists() && data.child('uid').val() === auth.uid && {NOBAN} && "
        + keeps(['uid', 'price', 's', 'bid/uid', 'bid/amt', 'bid/name', 'bid/brand', 'bid/color', 'bid/t']) + ")")
BID = (f"(data.exists() && newData.exists() && now >= {END} && now < {CLOSE} && {NOBAN} && " + keeps(['uid', 'owner', 'brand', 'color', 'price', 's', 't', 'dc', 'mod'])
       + f" && newData.child('bid/uid').val() === auth.uid && newData.child('bid/t').val() === now && newData.child('bid/amt').val() >= {FLOOR}"
         " && newData.child('bid/amt').val() >= (data.child('bid/amt').exists() ? data.child('bid/amt').val() * 1.05 : 0))")
SETTLE = (f"(data.exists() && newData.exists() && now >= {CLOSE} && data.child('bid/uid').exists()"
          " && newData.child('uid').val() === data.child('bid/uid').val() && newData.child('owner').val() === data.child('bid/name').val()"
          " && newData.child('brand').val() === data.child('bid/brand').val() && newData.child('color').val() === data.child('bid/color').val()"
          f" && newData.child('price').val() === data.child('bid/amt').val() && newData.child('s').val() === {CLOSE}"
          " && !newData.child('bid').exists() && !newData.child('dc').exists() && !newData.child('mod').exists())")
CLEAR = f"(data.exists() && !newData.exists() && now >= {CLOSE} && !data.child('bid/uid').exists())"

strv = lambda n: {".validate": f"newData.isString() && newData.val().length <= {n}"}
BOOTHS = {
    ".read": True,
    "$season": {
        "$id": {
            ".write": f"auth != null && ({ADMIN} || ($id.beginsWith('p') && ({RENT} || {EDIT} || {BID} || {SETTLE} || {CLEAR})))",
            ".validate": "newData.hasChildren(['uid','brand','price']) && newData.child('brand').isString() && newData.child('brand').val().length <= 24",
            "uid": strv(128), "owner": strv(16), "color": strv(9),
            "price": {".validate": "newData.isNumber() && newData.val() >= 0"},
            "s": {".validate": "newData.isNumber()"},
            "bid": {
                ".validate": "newData.hasChildren(['uid','name','brand','color','amt','t'])",
                "uid": strv(128), "name": strv(16), "brand": strv(24), "color": strv(9),
                "amt": {".validate": "newData.isNumber()"}, "t": {".validate": "newData.isNumber()"},
                "$other": {".validate": False},
            },
        }
    },
}

A = f"auth != null && (auth.uid === '{ADMIN_UID}' || root.child('admins').child(auth.uid).val() === true)"
CNT = "newData.isNumber() && newData.val() > (data.exists() ? data.val() : 0) && newData.val() <= (data.exists() ? data.val() : 0) + 50"
DAY = "$day.matches(/^20[0-9][0-9]-[0-1][0-9]-[0-3][0-9]$/)"
RULES = {"rules": {
    "presence": {".read": "auth != null", "$uid": {".write": "auth != null && auth.uid === $uid"}},
    "booths": BOOTHS,
    "stats": {".read": f"auth != null && auth.uid === '{ADMIN_UID}'",
              "$day": {".validate": DAY,
                       "$plat": {".validate": "$plat === 'web' || $plat === 'ios' || $plat === 'android'",
                                 "$ev": {".validate": "$ev.matches(/^[a-z_]{1,24}$/)",
                                         "$item": {".write": True, ".validate": "$item.length <= 80 && " + CNT}}}}},
    "payouts": {"$uid": {".read": "auth != null && auth.uid === $uid", "$pid": {".write": "auth != null && (auth.uid === $uid || !data.exists())"}}},
    "reports": {".read": A, ".write": A,
                "$ev": {"$booth": {"$uid": {
                    ".write": "auth != null && auth.uid === $uid && !data.exists() && newData.exists()",
                    ".validate": "newData.hasChildren(['t','why'])",
                    "t": {".validate": "newData.val() === now"},
                    "why": strv(40), "brand": strv(24), "owner": strv(16), "ouid": strv(128), "dc": strv(80), "by": strv(16),
                    "$other": {".validate": False}}}}},
    "pviews": {"$deal": {".read": "auth != null", ".validate": "$deal.length <= 80",
                         "$day": {".validate": DAY, "$ev": {".write": True, ".validate": "($ev === 'deal_view' || $ev === 'deal_use') && " + CNT}}}},
    "bans": {".read": A, "$uid": {".read": "auth != null && auth.uid === $uid", ".write": A, ".validate": "newData.hasChildren(['t','why'])"}},
    "modlog": {".read": A, "$id": {".write": A + " && !data.exists()", ".validate": "newData.hasChildren(['t','act','by'])"}},
    "admins": {"$uid": {".read": "auth != null && auth.uid === $uid"}},
}}

if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database.rules.json')
    open(out, 'w', encoding='utf-8').write(json.dumps(RULES, indent=2, ensure_ascii=False) + '\n')
    print('ghi', out, len(json.dumps(RULES, indent=2)), 'ký tự; luật ghi booths dài', len(BOOTHS['$season']['$id']['.write']))
