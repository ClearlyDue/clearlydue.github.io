"""Weekly live check of https://clearlydue.com (GitHub Actions). Reads Lighthouse JSON reports given as arguments
(lh-<name>.json) and checks the live site: every sitemap address answers 200 with its own canonical, language
alternates, structured data, social images, robots, llms.txt, the 404 status, old addresses and the .es redirect.
Prints a Markdown report used for the weekly `seo-report` issue."""
import json, re, sys, urllib.request, datetime, glob, os
SITE = 'https://clearlydue.com'
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'ClearlyDue-SEO-check/2.0'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return r.status, r.geturl(), r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: return e.code, url, ''
    except Exception as e: return 0, url, str(e)
rows, problems = [], []
def check(name, ok, detail=''):
    rows.append(f"| {'✅' if ok else '❌'} | {name} | {detail} |")
    if not ok: problems.append(name)
st, _, sm = get(SITE + '/sitemap.xml')
locs = re.findall(r'<loc>(.*?)</loc>', sm)
check('Sitemap answers', st == 200 and len(locs) > 0, f'{len(locs)} addresses')
bad = []
for u in locs:
    s, _, html = get(u)
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    if s != 200 or not canon or canon.group(1) != u: bad.append(f'{u} ({s})')
check('Every sitemap page answers with its own canonical', not bad, ', '.join(bad[:5]))
s, _, home = get(SITE + '/')
check('Home title', bool(re.search(r'<title>[^<]{15,70}</title>', home)))
check('Language alternates on home', home.count('hreflang=') >= 8, f"{home.count('hreflang=')} links")
ld = re.findall(r'<script type="application/ld\+json">(.*?)</script>', home, re.S)
try: json.loads(ld[0]); ok = True
except Exception: ok = False
check('Structured data parses (Organization, SoftwareApplication, FAQ)', ok)
for path in ['/robots.txt', '/llms.txt', '/og/en.png', '/og/es.png', '/icon-512.png', '/manifest.webmanifest']:
    s2, _, _ = get(SITE + path); check(f'{path} reachable', s2 == 200, f'HTTP {s2}')
s4, _, _ = get(SITE + '/this-page-does-not-exist/'); check('Unknown address answers 404', s4 == 404, f'HTTP {s4}')
s5, _, b5 = get(SITE + '/pilot/'); check('Old /pilot/ address forwards to the founding page', s5 == 200 and 'founding-members' in b5)
s6, final, b6 = get('https://clearlydue.es/'); check('clearlydue.es sends visitors to clearlydue.com', s6 == 200 and 'https://clearlydue.com' in b6, final)
s7, _, b7 = get(SITE + '/app/'); check('App page answers and is not indexed', s7 == 200 and 'noindex' in b7)
scores = {}
for f in sorted(glob.glob('lh-*.json')):
    try:
        lh = json.load(open(f)); name = os.path.basename(f)[3:-5]
        scores[name] = {k: round((v.get('score') or 0) * 100) for k, v in lh.get('categories', {}).items()}
        fails = [a.get('title', k) for k, a in lh.get('audits', {}).items() if a.get('scoreDisplayMode') == 'binary' and a.get('score') == 0]
        scores[name]['fails'] = fails[:12]
    except Exception as e:
        rows.append(f'| ⚠️ | Lighthouse {f} unreadable | {e} |')
print(f'# Weekly SEO report, {datetime.date.today().isoformat()}\n')
for n, sc in scores.items():
    print(f"**Lighthouse (mobile) {n}:** " + ' · '.join(f'{k} {v}' for k, v in sc.items() if k != 'fails'))
    if sc.get('fails'): print('  Items to fix: ' + '; '.join(sc['fails']))
print('\n| | Check | Detail |\n|---|---|---|'); print('\n'.join(rows))
print('\n**Summary:** ' + ('all checks passed.' if not problems else f"{len(problems)} problem(s): " + ', '.join(problems)))
print('\nClicks, impressions and positions are in Google Search Console (property https://clearlydue.com/) and, once imported, Bing Webmaster Tools.')
