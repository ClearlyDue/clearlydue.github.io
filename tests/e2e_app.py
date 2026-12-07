"""End-to-end test of the ClearlyDue web app (all screens, both layouts, web and installed-app modes).
Usage: python3 e2e_app.py BASE_URL [--chrome PATH]. Exits 1 on any failure; prints every problem found."""
import json, re, sys, os, time
from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://localhost:8765'
CHROME = sys.argv[sys.argv.index('--chrome') + 1] if '--chrome' in sys.argv else None
PROBLEMS = []
def bad(where, what): PROBLEMS.append(f'{where}: {what}'); print('  ✗', where, '-', what)
def ok(what): print('  ✓', what)

STUB = """
window.__opened = []; window.__printed = 0; window.__clip = [];
window.open = (u) => { window.__opened.push(String(u)); return { opener: null }; };
window.print = () => { window.__printed++; };
try { Object.defineProperty(navigator, 'clipboard', { value: { writeText: t => { window.__clip.push(t); return Promise.resolve(); } }, configurable: true }); } catch (e) {}
"""
NATIVE = """
window.__saved = []; window.__nopen = []; window.__nprint = 0;
window.ClearlyDueNative = { platform: 'mac', save: (n, m, b) => { window.__saved.push({ n, m, len: b.length, head: atob(b.slice(0, 12)) }); return Promise.resolve(true); },
  print: () => { window.__nprint++; return Promise.resolve(true); }, open: u => { window.__nopen.push(u); return Promise.resolve(true); } };
"""

def checks(pg, where, mobile):
    info = pg.evaluate("""() => {
      const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); const d = e.closest('details'); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !(d && !d.open && !e.closest('summary')); };
      const over = document.documentElement.scrollWidth - window.innerWidth;
      const wide = [...document.querySelectorAll('#app-root *')].filter(e => vis(e) && e.getBoundingClientRect().right > window.innerWidth + 2 && !e.closest('.tbl-wrap')).slice(0, 4).map(e => e.tagName + '.' + String(e.className).slice(0, 25));
      const noname = [...document.querySelectorAll('#app-root button, #app-root a')].filter(e => vis(e) && !(e.innerText || '').trim() && !e.getAttribute('aria-label') && !e.querySelector('[aria-label]')).map(e => e.outerHTML.slice(0, 90));
      const nolabel = [...document.querySelectorAll('#app-root input:not([type=hidden]), #app-root select, #app-root textarea')].filter(e => vis(e) && !e.getAttribute('aria-label') && !(e.id && document.querySelector('label[for="' + e.id + '"]')) && !e.closest('label')).map(e => e.outerHTML.slice(0, 80));
      const cut = [...document.querySelectorAll('#app-root .btn, #app-root .chip, #app-root h1, #app-root .kpi-v')].filter(e => vis(e) && e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflow !== 'visible').map(e => (e.innerText || '').slice(0, 30));
      const ids = (() => { const c = {}; document.querySelectorAll('[id]').forEach(e => c[e.id] = (c[e.id] || 0) + 1); return Object.keys(c).filter(k => c[k] > 1); })();
      const tiny = [...document.querySelectorAll('#app-root button, #app-root a.btn, #app-root .app-bottom a')].filter(e => vis(e)).filter(e => { const r = e.getBoundingClientRect(); return r.height < 24 || r.width < 24; }).map(e => (e.innerText || e.getAttribute('aria-label') || '').slice(0, 20));
      const raw = (document.querySelector('#app-root') || document.body).innerText.match(/\\b[a-z]+\\.[a-z0-9]+\\.[a-zA-Z0-9.]+\\b|\\{[a-z]+\\}|undefined|NaN|\\[object/g);
      return { over, wide, noname, nolabel, cut, ids, tiny, raw };
    }""")
    if info['over'] > 1: bad(where, f'page scrolls sideways by {info["over"]}px: {info["wide"]}')
    if info['noname']: bad(where, f'buttons/links without a name: {info["noname"][:2]}')
    if info['nolabel']: bad(where, f'fields without a label: {info["nolabel"][:2]}')
    if info['cut']: bad(where, f'text cut off: {info["cut"][:3]}')
    if info['ids']: bad(where, f'duplicate ids: {info["ids"]}')
    if mobile and info['tiny']: bad(where, f'touch targets smaller than 24px: {info["tiny"][:3]}')
    if info['raw']: bad(where, f'untranslated keys or bad values on screen: {sorted(set(info["raw"]))[:5]}')

def run(browser, lang, vw, native, tz):
    mobile = vw[0] < 700
    tag = f'[{lang} {vw[0]}px {"app" if native else "web"} {tz}]'
    print(tag)
    ctx = browser.new_context(viewport={'width': vw[0], 'height': vw[1]}, accept_downloads=True, timezone_id=tz, locale={'en': 'en-GB', 'es': 'es-ES', 'de': 'de-DE'}.get(lang, 'en-GB'))
    ctx.add_init_script(STUB + (NATIVE if native else ''))
    ctx.route(re.compile(r'^https?://(?!localhost|127\.0\.0\.1).*'), lambda r: r.abort())
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('JS error: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'ERR_FAILED' not in m.text and 'Failed to load resource' not in m.text else None)
    pg.goto(f'{BASE}/app/?lang={lang}', wait_until='load'); pg.wait_for_timeout(300)
    A = lambda sel: pg.locator(sel)
    def click(act, nth=0):
        if act == 'close': act = 'css:.sheet-x'
        loc = A(f'[data-act="{act}"]') if not act.startswith('css:') else A(act[4:])
        if loc.count() <= nth: bad(tag, f'no control {act}'); return False
        loc.nth(nth).click(); pg.wait_for_timeout(120); return True
    def actstart(prefix, nth=0):
        loc = A(f'[data-act^="{prefix}"]')
        if loc.count() <= nth: bad(tag, f'no control starting {prefix}'); return None
        a = loc.nth(nth).get_attribute('data-act'); loc.nth(nth).click(); pg.wait_for_timeout(120); return a
    # 1. sign-up
    if not pg.url.endswith('#signup'): bad(tag, f'first visit opens {pg.url}, expected #signup')
    checks(pg, tag + ' signup', mobile)
    click('signup')
    if A('.fld-err').count() < 3: bad(tag, 'empty sign-up shows fewer than 3 errors')
    A('#su-name').fill('Ana Torres'); A('#su-email').fill('ana.torres@gmail.com'); A('#su-terms').check()
    click('signup')
    if '#app' not in pg.url: bad(tag, 'sign-up did not open the board'); return
    checks(pg, tag + ' empty board', mobile)
    # 2. sample students
    click('sample'); checks(pg, tag + ' board with sample', mobile)
    rows = A('.rows .row').count()
    if rows < 3: bad(tag, f'sample board shows {rows} rows')
    else: ok(f'board with {rows} sample students')
    # 3. mark paid + receipt + pdf + print
    if actstart('paid:'):
        checks(pg, tag + ' paid sheet', mobile)
        A('#p-amount').fill('0'); click('css:[data-act^="savepaid:"]')
        if not A('.sheet .fld-err').count(): bad(tag, 'zero payment accepted')
        A('#p-amount').fill('45,50'); click('css:[data-act^="savepaid:"]')
        if not A('.sheet [data-act^="receipt:"]').count(): bad(tag, 'payment saved but no receipt button')
        else:
            A('.sheet [data-act^="receipt:"]').first.click(); pg.wait_for_timeout(150); checks(pg, tag + ' receipt', mobile)
            if '45' not in A('.receipt').inner_text(): bad(tag, 'receipt amount missing')
            if native:
                click('css:[data-act^="pdf:"]'); s = pg.evaluate('window.__saved')
                if not s or s[-1]['head'][:4] != '%PDF': bad(tag, f'native PDF save failed {s}')
                else: ok('PDF receipt saved through the app bridge')
            else:
                with pg.expect_download() as d: click('css:[data-act^="pdf:"]')
                path = d.value.path(); head = open(path, 'rb').read(5)
                if head[:4] != b'%PDF': bad(tag, 'downloaded receipt is not a PDF')
                else: ok(f'PDF receipt downloaded ({os.path.getsize(path)} bytes, {d.value.suggested_filename})')
            click('print'); pr = pg.evaluate('window.__nprint' if native else 'window.__printed')
            if not pr: bad(tag, 'print did not call the printer')
            click('css:[data-act^="copyreceipt:"]')
            click('close')
    # 4. reminder
    if actstart('remind:'):
        checks(pg, tag + ' reminder', mobile)
        txt = A('#r-text').input_value()
        if len(txt) < 30 or '{' in txt: bad(tag, f'reminder text looks wrong: {txt[:80]!r}')
        click('tone:firm'); t2 = A('#r-text').input_value()
        if t2 == txt: bad(tag, 'changing the tone did not change the text')
        A('#r-text').fill('Custom text 123'); click('send:copy')
        clip = pg.evaluate('window.__clip')
        if not clip or clip[-1] != 'Custom text 123': bad(tag, f'copy did not copy the edited text: {clip[-1:]}')
        click('close')
    # 5. remind-all queue
    if A('[data-act="queue"]').count():
        click('queue'); n = 0
        while A('.sheet').count() and n < 10:
            if A('[data-act="qnext"]').count(): click('qnext')
            else: click('close')
            n += 1
        if A('.sheet').count(): bad(tag, 'reminder queue does not end')
    # 6. add a student
    pg.goto(f'{BASE}/app/?lang={lang}#app/add'); pg.wait_for_timeout(200); checks(pg, tag + ' add student', mobile)
    click('css:#f-save')
    if A('.fld-err').count() < 2: bad(tag, 'empty student form accepted')
    A('#f-name').fill('Pau Serra'); A('#f-payer').fill('Marta Serra'); A('#f-phone').fill('612 345 678'); A('#f-email').fill('bad-email'); A('#f-amount').fill('80')
    click('css:#f-save')
    if not A('#f-email[aria-invalid="true"]').count(): bad(tag, 'invalid email accepted')
    A('#f-email').fill('marta@example.com'); click('css:#f-save'); pg.wait_for_timeout(200)
    if '#app/s/' not in pg.url: bad(tag, f'saving a student did not open the student page ({pg.url})')
    else:
        checks(pg, tag + ' student page', mobile)
        sid = pg.url.split('/')[-1]
        click('css:[data-act^="extra:"]'); A('#x-note').fill('Exam book'); A('#x-amount').fill('15'); click('css:[data-act^="saveextra:"]')
        if 'Exam book' not in A('#main').inner_text(): bad(tag, 'extra charge not listed')
        pz = A('[data-act^="pause:"]')
        if pz.count() > 2: pz.nth(2).click(); pg.wait_for_timeout(100)
        click('css:[data-act^="remind:"]')
        if A('.sheet').count():
            click('send:wa'); op = pg.evaluate('window.__nopen' if native else 'window.__opened')
            cc = pg.evaluate('CDApp.state.acct.cc')
            if not op or f'wa.me/{cc}612345678' not in op[-1]: bad(tag, f'WhatsApp link wrong: {op[-1:]}')
            else: ok('WhatsApp reminder opens wa.me with the full number')
            click('close') if A('.sheet').count() else None
        click('css:[data-act^="nav:#app/edit/"]'); A('#f-amount').fill('85'); click('css:#f-save'); pg.wait_for_timeout(150)
        click('css:[data-act^="archive:"]'); click('css:[data-act^="unarchive:"]')
    # 7. students list + search
    pg.goto(f'{BASE}/app/?lang={lang}#app/students'); pg.wait_for_timeout(150); checks(pg, tag + ' students', mobile)
    A('#q').fill('pau serra'); pg.wait_for_timeout(150)
    if A('.rows .row').count() != 1: bad(tag, f'search "pau serra" shows {A(".rows .row").count()} rows')
    if pg.evaluate('document.activeElement && document.activeElement.id') != 'q': bad(tag, 'search box loses focus while typing')
    A('#q').fill('')
    # 8. match statement
    pg.goto(f'{BASE}/app/?lang={lang}#app/match'); pg.wait_for_timeout(150); checks(pg, tag + ' match', mobile)
    today = pg.evaluate('CD.today()')
    d = today[8:10] + '/' + today[5:7] + '/' + today[:4]
    A('#m-text').fill(f'{d} BIZUM DE MARTA SERRA clases 85,00\n{d} RECIBO LUZ -45,10\n')
    click('matchrun'); pg.wait_for_timeout(150); checks(pg, tag + ' match results', mobile)
    if not A('.tbl tbody tr').count(): bad(tag, 'statement line not found')
    else:
        if not A('[data-act="matchsave"]').is_enabled(): bad(tag, 'clear match not pre-selected')
        else:
            click('matchsave')
            if not A('.tbl .dup, .chip-muted').count(): bad(tag, 'matched line not marked as already added')
            else: ok('statement matching adds the Bizum payment and marks it as added')
    # 9. summary + csv
    pg.goto(f'{BASE}/app/?lang={lang}#app/summary'); pg.wait_for_timeout(150); checks(pg, tag + ' summary', mobile)
    if not native:
        with pg.expect_download() as dl: click('css:[data-act^="csv:"]')
        csv = open(dl.value.path(), encoding='utf-8').read()
        if csv.count('\n') < 3: bad(tag, 'CSV export has fewer than 2 payments')
    click('year:-1'); click('year:1')
    # 10. settings
    pg.goto(f'{BASE}/app/?lang={lang}#app/settings'); pg.wait_for_timeout(150); checks(pg, tag + ' settings', mobile)
    A('#s-biz').fill('Clases Ana'); A('#s-pay').fill('Bizum 600 000 000')
    click('savesettings')
    if 'Clases Ana' not in json.dumps(pg.evaluate('CDApp.state.acct')): bad(tag, 'settings not saved')
    if not native:
        with pg.expect_download() as dl: click('backup')
        backup = dl.value.path()
        data = json.load(open(backup))
        if len(data.get('students', [])) < 4: bad(tag, 'backup is incomplete')
        else: ok('backup downloaded')
        A('#restore').set_input_files(backup); pg.wait_for_timeout(300)
        if not A('[data-act="confirm"]').count(): bad(tag, 'restore does not ask for confirmation')
        else: click('confirm')
    click('invite'); checks(pg, tag + ' invite', mobile)
    if not re.search(r'\?ref=[A-Z2-9]{6}', A('#inv-url').input_value()): bad(tag, 'invite link has no code')
    click('close')
    # 11. sign out / sign in
    pg.goto(f'{BASE}/app/?lang={lang}#app/settings'); pg.wait_for_timeout(150)
    click('signout'); pg.wait_for_timeout(150)
    if not pg.url.endswith('#login'): bad(tag, 'sign out does not open sign in')
    A('#li-email').fill('other@example.com'); click('login')
    if not A('.fld-err').count(): bad(tag, 'wrong email accepted at sign in')
    A('#li-email').fill('ANA.TORRES@gmail.com'); click('login'); pg.wait_for_timeout(150)
    if '#app' not in pg.url: bad(tag, 'sign in with the right email failed')
    # 12. signing up again with another email must not silently erase the data
    pg.goto(f'{BASE}/app/?lang={lang}#app/settings'); pg.wait_for_timeout(100); click('signout'); pg.wait_for_timeout(100)
    pg.goto(f'{BASE}/app/?lang={lang}#signup'); pg.wait_for_timeout(150)
    A('#su-name').fill('Someone Else'); A('#su-email').fill('typo@gmail.com'); A('#su-terms').check(); click('signup'); pg.wait_for_timeout(150)
    left = pg.evaluate('CDApp.state.students.length')
    if left < 4: bad(tag, f'signing up with another email erased the existing students without asking ({left} left)')
    else: ok('existing data protected when signing up with another email')
    # 13. mobile: every main screen reachable from the bottom bar
    if mobile:
        pg.goto(f'{BASE}/app/?lang={lang}#login'); pg.wait_for_timeout(100)
        if A('#li-email').count(): A('#li-email').fill('ana.torres@gmail.com'); click('login'); pg.wait_for_timeout(150)
        hrefs = pg.evaluate("[...document.querySelectorAll('.app-bottom a')].map(a => a.getAttribute('href'))")
        for h in ['#app', '#app/students', '#app/match', '#app/summary', '#app/settings']:
            if h not in hrefs: bad(tag, f'{h} cannot be reached from the bottom bar on a phone')
    for e in errs: bad(tag, e)
    ctx.close()

def unit(browser):
    print('[core checks]')
    import datetime as dt
    ctx = browser.new_context(timezone_id='America/New_York')
    ctx.clock.install(time=dt.datetime(2027, 1, 1, 3, 30, tzinfo=dt.timezone.utc))
    pg = ctx.new_page(); pg.goto(f'{BASE}/app/', wait_until='load')
    t = pg.evaluate('CD.today()')
    if t != '2026-12-31': bad('core', f'today() is {t} at 22:30 on 31 Dec in New York (expected 2026-12-31)')
    else: ok('today() follows the local date')
    r = pg.evaluate('''() => { const s = CD.blank(); s.students.push({ id: 'a', name: 'A', plan: { type: 'monthly', amount: 50, day: 1 }, start: '2026-10' });
      CD.ensureCharges(s, '2026-12');
      const p1 = CD.addPayment(s, 'a', 50, '2026-12-05', 'cash'); const p2 = CD.addPayment(s, 'a', 50, '2026-12-05', 'cash');
      const L = CD.ledger(s, 'a');
      return { c1: CD.coveredBy(s, p1.id).map(c => c.month), c2: CD.coveredBy(s, p2.id).map(c => c.month), left: L.charges.map(c => c.left) }; }''')
    if r['c1'] != ['2026-10'] or r['c2'] != ['2026-11']: bad('core', f'receipts of two same-day payments cover the wrong months: {r}')
    else: ok('same-day payments cover consecutive months on their receipts')
    csv = pg.evaluate('''() => { const s = CD.blank(); s.acct = { cur: 'EUR' }; s.students.push({ id: 'a', name: 'A' }); s.payments.push({ id: 'x', sid: 'a', amount: '40', date: '2026-12-01', method: 'cash' }); return CD.paymentsCSV(s, 2026) + JSON.stringify(CD.yearSummary(s, 2026)[11]); }''')
    if '40.00' not in csv or '"received":40' not in csv: bad('core', f'amounts stored as text break the CSV or the summary: {csv[-120:]}')
    else: ok('amounts stored as text are handled')
    ctx.close()

with sync_playwright() as p:
    kw = {'executable_path': CHROME} if CHROME else {}
    b = p.chromium.launch(args=['--no-sandbox'], **kw)
    unit(b)
    run(b, 'en', (1280, 860), False, 'Europe/Madrid')
    run(b, 'es', (390, 844), False, 'Europe/Madrid')
    run(b, 'de', (360, 740), False, 'America/New_York')
    run(b, 'en', (1100, 800), True, 'America/Los_Angeles')
    b.close()
print(f'\n{len(PROBLEMS)} problem(s)')
for x in PROBLEMS: print(' -', x)
sys.exit(1 if PROBLEMS else 0)
