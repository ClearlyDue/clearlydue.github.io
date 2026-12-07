// End-to-end smoke test of the desktop app: node smoke.test.js (Linux CI with xvfb, from source)
// or CD_APP_EXEC=/Applications/ClearlyDue.app/Contents/MacOS/ClearlyDue node smoke.test.js (the packaged app, macOS CI)
const { _electron: electron } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path');
let ok = 0, fail = 0;
const check = (name, cond, detail) => { if (cond) ok++; else { fail++; console.log('FAIL', name, detail || ''); } };
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'cd-smoke-'));
const USER = fs.mkdtempSync(path.join(os.tmpdir(), 'cd-user-'));
const EXEC = process.env.CD_APP_EXEC || '';
const PLATFORM = { darwin: 'mac', win32: 'windows', linux: 'linux' }[process.platform];
const launch = () => EXEC
  ? electron.launch({ executablePath: EXEC, args: ['--user-data-dir=' + USER], env: { ...process.env, CD_TEST_DIR: TMP }, timeout: 60000 })
  : electron.launch({ args: [path.join(__dirname, 'main.js'), '--user-data-dir=' + USER, '--no-sandbox'], env: { ...process.env, CD_TEST_DIR: TMP } });
const read = f => { try { return fs.readFileSync(path.join(TMP, f), 'utf8'); } catch (e) { return ''; } };

(async () => {
  let app = await launch();
  let w = await app.firstWindow();
  const errs = []; w.on('pageerror', e => errs.push(String(e)));
  await w.waitForSelector('#su-name', { timeout: 20000 });
  check('opens on sign-up', w.url().startsWith('app://clearlydue/app/'), w.url());
  check('bridge available', await w.evaluate(() => window.ClearlyDueNative && window.ClearlyDueNative.platform) === PLATFORM, PLATFORM);
  check('native class', await w.evaluate(() => document.documentElement.classList.contains('native')));
  check('font served', (await w.evaluate(() => fetch('/assets/poppins-700.woff').then(r => r.status))) === 200);
  await w.click('a[href*="privacy"]');
  await w.waitForTimeout(400);
  check('privacy opens on the website', read('opened.txt').includes('https://clearlydue.com/privacy/'), read('opened.txt'));
  check('app stays on sign-up', w.url().includes('#signup'), w.url());
  await w.fill('#su-name', 'Ana Gil'); await w.fill('#su-email', 'ana@example.com'); await w.check('#su-terms'); await w.click('#su-btn');
  await w.waitForSelector('[data-act="sample"]');
  await w.click('[data-act="sample"]'); await w.waitForTimeout(300);
  check('sample students', await w.locator('.rows .row').count() === 4);
  await w.click('.rows [data-act^="receipt:"] >> nth=0'); await w.waitForTimeout(300);
  check('no share button on desktop', !(await w.isVisible('[data-act^="sharepdf:"]')));
  await w.click('[data-act^="pdf:"]'); await w.waitForTimeout(600);
  const pdf = fs.readdirSync(TMP).find(f => f.endsWith('.pdf'));
  check('PDF receipt saved', !!pdf && fs.readFileSync(path.join(TMP, pdf)).subarray(0, 5).toString() === '%PDF-', String(pdf));
  await w.click('[data-act="print"]'); await w.waitForTimeout(300);
  check('print requested', read('printed.txt').includes('print'));
  await w.keyboard.press('Escape');
  await w.evaluate(() => { location.hash = '#app/invite'; }); await w.waitForTimeout(400);
  await w.click('[data-act="invshare:wa"]'); await w.waitForTimeout(300);
  check('invite opens WhatsApp', /https:\/\/wa\.me\/\?text=.*ref%3D[A-Z2-9]{6}/.test(read('opened.txt')), read('opened.txt'));
  await w.keyboard.press('Escape');
  await w.evaluate(() => { location.hash = '#app/settings'; }); await w.waitForTimeout(400);
  await w.click('[data-act="backup"]'); await w.waitForTimeout(500);
  const bk = fs.readdirSync(TMP).find(f => f.endsWith('.json'));
  check('backup saved', !!bk && JSON.parse(fs.readFileSync(path.join(TMP, bk), 'utf8')).acct.name === 'Ana Gil', String(bk));
  await w.screenshot({ path: path.join(__dirname, 'smoke-desktop.png') });
  check('no page errors', errs.length === 0, errs.join(' | '));
  await app.close();
  app = await launch(); w = await app.firstWindow();
  await w.waitForSelector('.rows .row', { timeout: 20000 });
  check('data kept after restart', await w.locator('.rows .row').count() === 4);
  await app.close();
  console.log(`desktop smoke (${EXEC ? 'packaged app' : 'source'}, ${process.platform} ${process.arch}): ${ok} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
