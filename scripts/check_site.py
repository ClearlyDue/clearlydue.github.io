"""Quality gate for every publish (runs in GitHub Actions before search engines are notified, and locally).
Checks each page listed in sitemap.xml and every other HTML file: title and description length, one h1, lang,
canonical, hreflang reciprocity and x-default, JSON-LD, Open Graph image, internal links and images, noindex pages
kept out of the sitemap, robots.txt, llms.txt, manifest. Exit code 1 if anything fails.
Usage: python3 scripts/check_site.py [site_folder]"""
import json, os, re, sys, glob
from html.parser import HTMLParser
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SITE = 'https://clearlydue.com'
errors, warnings = [], []
def err(page, msg): errors.append(f'{page}: {msg}')
def warn(page, msg): warnings.append(f'{page}: {msg}')
class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.h1 = 0; self.links = []; self.imgs = []; self.alts = {}; self.canon = None; self.robots = ''; self.title = ''; self.desc = None; self._t = False; self.lang = None; self.og = None; self.ld = []; self._ld = False; self.ids = []; self._svg = False
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == 'html': self.lang = a.get('lang')
        if tag == 'h1': self.h1 += 1
        if tag == 'title' and not self.title: self._t = True
        if tag == 'svg': self._svg = True
        if tag == 'a' and a.get('href'): self.links.append(a['href'])
        if tag == 'img': self.imgs.append(a)
        if tag == 'link' and a.get('rel') == 'canonical': self.canon = a.get('href')
        if tag == 'link' and a.get('rel') == 'alternate' and a.get('hreflang'): self.alts[a['hreflang']] = a.get('href')
        if tag == 'meta' and a.get('name') == 'robots': self.robots = a.get('content', '')
        if tag == 'meta' and a.get('name') == 'description': self.desc = a.get('content', '')
        if tag == 'meta' and a.get('property') == 'og:image': self.og = a.get('content')
        if tag == 'script' and a.get('type') == 'application/ld+json': self._ld = True; self.ld.append('')
        if a.get('id'): self.ids.append(a['id'])
    def handle_endtag(self, tag):
        if tag == 'title': self._t = False
        if tag == 'svg': self._svg = False
        if tag == 'script': self._ld = False
    def handle_data(self, d):
        if self._t and not self._svg: self.title += d
        if self._ld: self.ld[-1] += d
def local(url):
    p = url.replace(SITE, '').split('#')[0].split('?')[0] or '/'
    f = os.path.join(ROOT, p.lstrip('/'))
    return os.path.join(f, 'index.html') if p.endswith('/') else f
sm = open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read() if os.path.exists(os.path.join(ROOT, 'sitemap.xml')) else ''
locs = re.findall(r'<loc>(.*?)</loc>', sm)
if not locs: err('sitemap.xml', 'missing or empty')
pages = {}
for f in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
    rel = '/' + os.path.relpath(f, ROOT).replace(os.sep, '/')
    if rel.startswith('/node_modules') or os.path.basename(f).startswith('google'): continue
    p = P(); p.feed(open(f, encoding='utf-8').read()); pages[rel] = p
titles = {}
for rel, p in pages.items():
    idx = 'noindex' not in p.robots and 'http-equiv' not in open(os.path.join(ROOT, rel.lstrip('/')), encoding='utf-8').read()[:600]
    url = SITE + rel.replace('index.html', '')
    if not p.lang: err(rel, 'no lang attribute')
    if not idx:
        if url in locs: err(rel, 'noindex page is listed in sitemap.xml')
        continue
    t = p.title.strip(); titles.setdefault(t, []).append(rel)
    if not (15 <= len(t) <= 70): warn(rel, f'title is {len(t)} characters (aim for 15–70)')
    if p.desc is None or not (70 <= len(p.desc) <= 170): warn(rel, f'meta description is {len(p.desc or "")} characters (aim for 70–170)')
    if p.h1 != 1: err(rel, f'{p.h1} h1 headings (need exactly 1)')
    if p.canon != url: err(rel, f'canonical {p.canon} should be {url}')
    if url not in locs: err(rel, 'indexable page missing from sitemap.xml')
    if 'x-default' not in p.alts: err(rel, 'no hreflang x-default')
    if p.alts.get(p.lang) != url: err(rel, f'hreflang for its own language ({p.lang}) does not point to itself')
    for hl, href in p.alts.items():
        if hl == 'x-default': continue
        q = pages.get(local(href).replace(ROOT, '').replace(os.sep, '/'))
        if not q: err(rel, f'hreflang {hl} -> {href} has no page'); continue
        if q.alts.get(p.lang) != url: err(rel, f'hreflang {hl} page does not link back')
    for s in p.ld:
        try: json.loads(s)
        except Exception as e: err(rel, f'JSON-LD does not parse: {e}')
    if not p.ld: warn(rel, 'no structured data')
    if not p.og or not os.path.exists(local(p.og)): err(rel, f'Open Graph image missing: {p.og}')
    for h in p.links:
        if h.startswith(('http', 'mailto:', 'tel:', '#', 'javascript:')): continue
        if not os.path.exists(local(SITE + h)): err(rel, f'broken internal link {h}')
    for im in p.imgs:
        if 'alt' not in im: err(rel, f'image without alt: {im.get("src")}')
    dup = [i for i in set(p.ids) if p.ids.count(i) > 1]
    if dup: err(rel, f'duplicate ids {dup[:5]}')
for t, rels in titles.items():
    if len(rels) > 1: err(rels[0], f'title "{t}" also used by {rels[1:]}')
for u in locs:
    if not os.path.exists(local(u)): err('sitemap.xml', f'{u} has no file')
rb = os.path.join(ROOT, 'robots.txt')
if not os.path.exists(rb) or 'Sitemap: https://clearlydue.com/sitemap.xml' not in open(rb).read(): err('robots.txt', 'missing or without the sitemap line')
if os.path.exists(os.path.join(ROOT, '.git')) and not [f for f in os.listdir(ROOT) if re.fullmatch(r'[0-9a-f]{32}\.txt', f)]: err('IndexNow', 'key file (32 hex characters .txt) missing')
if os.path.exists(os.path.join(ROOT, '.git')) and not os.path.exists(os.path.join(ROOT, 'googled157c10a789465ea.html')): err('Search Console', 'verification file googled157c10a789465ea.html missing')
for f in ['llms.txt', 'manifest.webmanifest', 'favicon.svg', 'icon-512.png', '404.html']:
    if not os.path.exists(os.path.join(ROOT, f)): err(f, 'missing')
print(f'Checked {len(pages)} HTML files, {len(locs)} sitemap addresses: {len(errors)} errors, {len(warnings)} warnings')
for e in errors: print('ERROR  ', e)
for w in warnings: print('warning', w)
sys.exit(1 if errors else 0)
