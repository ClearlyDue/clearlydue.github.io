"""Opens every page of the site on a computer and on a phone and reports JavaScript errors, missing files,
broken internal links, sideways scrolling, images without alt text, duplicate ids and unnamed links or buttons.
Usage: python3 tests/pages.py BASE_URL [--chrome PATH]. Exits 1 on any problem."""
import os, re, sys, urllib.parse
from playwright.sync_api import sync_playwright
BASE = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://localhost:8765'
CHROME = sys.argv[sys.argv.index('--chrome') + 1] if '--chrome' in sys.argv else None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sm = open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read()
urls = sorted(set(u.replace('https://clearlydue.com', BASE) for u in re.findall(r'<loc>(.*?)</loc>', sm)) | {BASE + p for p in ['/app/', '/404.html', '/pilot/']})
problems = []
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'], **({'executable_path': CHROME} if CHROME else {}))
    for vw in [(1280, 800), (390, 844)]:
        ctx = b.new_context(viewport={'width': vw[0], 'height': vw[1]})
        ctx.route(re.compile(r'^https?://(?!localhost|127\.0\.0\.1).*'), lambda r: r.abort())
        for u in urls:
            pg = ctx.new_page(); errs = []; bad = []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'ERR_FAILED' not in m.text and 'Failed to load resource' not in m.text else None)
            pg.on('pageerror', lambda e: errs.append('JS error: ' + str(e)))
            pg.on('response', lambda r: bad.append(f'{r.status} {r.url}') if r.url.startswith(BASE) and r.status >= 400 and not r.url.endswith('/404.html') else None)
            pg.goto(u, wait_until='load', timeout=30000); pg.wait_for_timeout(300)
            info = pg.evaluate("""() => {
              const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && e.getAttribute('tabindex') !== '-1'; };
              const c = {}; document.querySelectorAll('[id]').forEach(e => c[e.id] = (c[e.id] || 0) + 1);
              return { over: document.documentElement.scrollWidth - window.innerWidth,
                noalt: [...document.images].filter(i => !i.hasAttribute('alt')).map(i => i.src).slice(0, 3),
                ids: Object.keys(c).filter(k => c[k] > 1),
                noname: [...document.querySelectorAll('a,button')].filter(e => vis(e) && !(e.innerText || '').trim() && !e.getAttribute('aria-label') && !e.title && !e.querySelector('[aria-label],img[alt]:not([alt=""])')).slice(0, 3).map(e => e.outerHTML.slice(0, 80)),
                links: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => h.startsWith('/') || h.startsWith('https://clearlydue.com')) }; }""")
            w = f'{vw[0]}px {u.replace(BASE, "") or "/"}'
            if info['over'] > 1: problems.append(f'{w}: scrolls sideways by {info["over"]}px')
            for k in ('noalt', 'ids', 'noname'):
                if info[k]: problems.append(f'{w}: {k} {info[k]}')
            for e in errs: problems.append(f'{w}: {e}')
            for x in bad: problems.append(f'{w}: {x}')
            if vw[0] == 1280:
                for h in set(info['links']):
                    path = urllib.parse.urlparse(h.replace('https://clearlydue.com', '')).path
                    fp = os.path.join(ROOT, path.lstrip('/')) + ('index.html' if path.endswith('/') else '')
                    if not os.path.exists(fp): problems.append(f'{w}: broken link {h}')
            pg.close()
        ctx.close()
    b.close()
print(f'{len(urls)} pages × 2 screen sizes: {len(problems)} problem(s)')
for x in problems: print(' -', x)
sys.exit(1 if problems else 0)
