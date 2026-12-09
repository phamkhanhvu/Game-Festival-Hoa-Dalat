# shot.py <ảnh ra> '<query>' [W H] : chụp trang xem.html bằng Chromium + swiftshader.
# Cần một máy chủ tĩnh ở cổng 8794 phục vụ thư mục có xem.html, nv.js, nv.bin; three.min.js lấy từ bản lưu cục bộ (g1r.LIB).
import asyncio, sys, json
sys.path.insert(0, '/home/claude/quang-truong-d5')
from playwright.async_api import async_playwright
import g1r
out, q = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 1400; Hh = int(sys.argv[4]) if len(sys.argv) > 4 else 620
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await (await b.new_context(viewport={'width':W, 'height':Hh}, device_scale_factor=1)).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)[:600])); pg.on('console', lambda m: errs.append('CONSOLE ' + m.text[:400]) if m.type in ('error', 'warning') else None)
        async def cdn(route): await route.fulfill(path=g1r.LIB + 'three.min.js', content_type='application/javascript')
        await pg.route('https://cdnjs.cloudflare.com/**', cdn)
        await pg.goto('http://127.0.0.1:8794/xem.html?' + q)
        await pg.wait_for_function("document.body.dataset.ready==='1' || !!document.body.dataset.error", timeout=120000)
        await pg.wait_for_timeout(1500)
        print(await pg.evaluate("() => document.body.dataset.error || JSON.stringify([window.__nv.info().triangles, window.__nv.info().calls, window.__nv.codes])"))
        await pg.screenshot(path=out); print('errors', errs[:6]); await b.close()
asyncio.run(main())
