"""Writes sitemap.xml: the full site (/) and the pilot page (/pilot/), one address per language with hreflang alternates.
Run after adding or removing a language: python3 scripts/make_sitemap.py <lastmod YYYY-MM-DD>"""
import glob, os, sys
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
langs = ['en', 'es'] + sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(here, 'i18n', '*.json')))
HREF = {'zh-Hans': 'zh-CN', 'zh-Hant': 'zh-TW', 'fil': 'tl'}
lastmod = sys.argv[1] if len(sys.argv) > 1 else '2026-11-28'
out = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for page in ['https://clearlydue.com/', 'https://clearlydue.com/pilot/']:
    url = lambda c: page if c == 'en' else f'{page}?lang={c}'
    alts = ''.join(f'\n    <xhtml:link rel="alternate" hreflang="{HREF.get(c, c)}" href="{url(c)}"/>' for c in langs) + f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{page}"/>'
    for c in langs:
        out.append(f'  <url>\n    <loc>{url(c)}</loc>\n    <lastmod>{lastmod}</lastmod>{alts}\n  </url>')
out.append('</urlset>')
open(os.path.join(here, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print(len(langs) * 2, 'addresses')
