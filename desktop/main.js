// ClearlyDue desktop app (macOS, Windows, Linux).
// Serves the bundled web app from app://clearlydue/app/ so data stays in this computer's local storage,
// and gives the page a small bridge (window.ClearlyDueNative) to save files, print and open links.
const { app, BrowserWindow, Menu, dialog, ipcMain, protocol, shell } = require('electron');
const fs = require('fs');
const path = require('path');

const SITE = 'https://clearlydue.com';
const WEB = path.join(__dirname, 'web');
const START = 'app://clearlydue/app/';
const TEST_DIR = process.env.CD_TEST_DIR || ''; // smoke tests: save files here and log links instead of opening them
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.svg': 'image/svg+xml', '.png': 'image/png',
  '.ico': 'image/x-icon', '.woff': 'font/woff', '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8'
};

protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);
app.setName('ClearlyDue');
if (process.platform === 'win32') app.setAppUserModelId('com.clearlydue.app');
if (!app.requestSingleInstanceLock()) { app.quit(); }

let win = null;

function isExternal(u) { return /^(https?:|mailto:|tel:|sms:|whatsapp:)/i.test(u); }
function openExternal(u) {
  if (!isExternal(u)) return;
  if (TEST_DIR) { fs.appendFileSync(path.join(TEST_DIR, 'opened.txt'), u + '\n'); return; }
  shell.openExternal(u);
}
// Pages of the website that are not part of the app (privacy, terms, home) open on clearlydue.com.
function route(u) {
  try {
    const x = new URL(u);
    if (x.protocol === 'app:') {
      if (x.pathname.startsWith('/app/') || x.pathname.startsWith('/assets/')) return 'inside';
      openExternal(SITE + x.pathname + x.search + x.hash); return 'handled';
    }
    openExternal(u); return 'handled';
  } catch (e) { return 'handled'; }
}

function createWindow() {
  win = new BrowserWindow({
    width: 1200, height: 820, minWidth: 360, minHeight: 560, show: false,
    title: 'ClearlyDue', backgroundColor: '#FBF8F3',
    icon: process.platform === 'linux' ? path.join(WEB, 'icon-512.png') : undefined,
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true, nodeIntegration: false, spellcheck: true }
  });
  win.once('ready-to-show', () => win.show());
  win.webContents.setWindowOpenHandler(({ url }) => { if (route(url) === 'inside') win.loadURL(url); return { action: 'deny' }; });
  win.webContents.on('will-navigate', (e, url) => { if (route(url) !== 'inside') e.preventDefault(); });
  win.loadURL(START);
}

ipcMain.handle('cd:save', async (e, name, mime, b64) => {
  const safe = String(name || 'ClearlyDue').replace(/[\\/:*?"<>|]+/g, '-').slice(0, 120);
  const data = Buffer.from(String(b64 || ''), 'base64');
  if (TEST_DIR) { fs.writeFileSync(path.join(TEST_DIR, safe), data); return true; }
  const ext = path.extname(safe).slice(1).toLowerCase();
  const filters = ext ? [{ name: ext.toUpperCase(), extensions: [ext] }] : [];
  const r = await dialog.showSaveDialog(BrowserWindow.fromWebContents(e.sender), { defaultPath: path.join(app.getPath('downloads'), safe), filters });
  if (r.canceled || !r.filePath) return false;
  fs.writeFileSync(r.filePath, data);
  return true;
});
ipcMain.handle('cd:print', (e) => new Promise(resolve => {
  if (TEST_DIR) { fs.appendFileSync(path.join(TEST_DIR, 'printed.txt'), 'print\n'); return resolve(true); }
  e.sender.print({ printBackground: true }, ok => resolve(ok));
}));
ipcMain.handle('cd:open', (e, url) => { openExternal(String(url || '')); return true; });

function buildMenu() {
  const mac = process.platform === 'darwin';
  const template = [
    ...(mac ? [{ role: 'appMenu' }] : []),
    { role: 'fileMenu' },
    { role: 'editMenu' },
    { label: 'View', submenu: [{ role: 'reload' }, { type: 'separator' }, { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' }, { type: 'separator' }, { role: 'togglefullscreen' }] },
    { role: 'windowMenu' },
    { role: 'help', submenu: [
      { label: 'clearlydue.com', click: () => openExternal(SITE) },
      { label: 'Privacy', click: () => openExternal(SITE + '/privacy/') },
      { label: 'Contact: hello@clearlydue.com', click: () => openExternal('mailto:hello@clearlydue.com') }
    ] }
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

app.whenReady().then(() => {
  protocol.handle('app', (req) => {
    try {
      const u = new URL(req.url);
      let p = decodeURIComponent(u.pathname);
      if (p.endsWith('/')) p += 'index.html';
      const file = path.normalize(path.join(WEB, p));
      if (!file.startsWith(WEB + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return new Response('Not found', { status: 404 });
      return new Response(fs.readFileSync(file), { headers: { 'content-type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream' } });
    } catch (e) { return new Response('Error', { status: 500 }); }
  });
  buildMenu();
  createWindow();
  app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
});
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
