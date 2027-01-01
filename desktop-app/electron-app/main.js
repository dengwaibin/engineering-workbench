const { app, BrowserWindow, Menu, shell, dialog, ipcMain, WebContentsView } = require('electron');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const http = require('http');

const RES = app.isPackaged ? process.resourcesPath : path.dirname(__dirname);
const WEB = path.join(RES, 'web');
const BACKEND = path.join(RES, 'backend', 'server.py');
const WORKBENCH = [process.env.ENG_WORKBENCH, path.join(RES, 'data'),
  'E:\\DeepSeek工作区\\engineering-workbench'].find(p => p && fs.existsSync(path.join(p, 'zy-doc'))) || path.join(RES, 'data');
let child = null;
let mainWindow = null;
let dockView = null;
let dockUrl = '';
let dockAttached = false;
let dockRect = null;
let dockMode = 'side';
const PORT = 18766;

function startBackend() {
  const py = process.env.ENG_PYTHON || 'python';
  child = spawn(py, ['-X', 'utf8', BACKEND, String(PORT)], {
    cwd: path.dirname(BACKEND),
    env: { ...process.env, ENG_WORKBENCH: WORKBENCH, PYTHONIOENCODING: 'utf-8' },
    windowsHide: true,
    stdio: ['ignore', 'pipe', 'pipe']
  });
  child.stderr.on('data', d => process.stderr.write('[backend] ' + d));
  child.on('exit', (code) => { if (!app.isPackaged) console.log('[backend] exit', code); });
}

function waitReady(tries) {
  return new Promise((resolve) => {
    let n = 0;
    const tick = () => {
      const req = http.get({ host: '127.0.0.1', port: PORT, path: '/api/health', timeout: 1000 }, res => {
        res.resume(); resolve(true);
      });
      req.on('error', () => { if (++n >= tries) resolve(false); else setTimeout(tick, 300); });
      req.on('timeout', () => { req.destroy(); if (++n >= tries) resolve(false); else setTimeout(tick, 300); });
    };
    tick();
  });
}

function isWebUrl(url) {
  return /^https?:\/\//i.test(String(url || ''));
}

function defaultDockBounds() {
  if (!mainWindow) return { x: 0, y: 0, width: 0, height: 0 };
  const [cw, ch] = mainWindow.getContentSize();
  const width = Math.max(560, Math.min(Math.max(360, cw - 360), Math.round(cw * 0.52)));
  return { x: Math.max(0, cw - width), y: 0, width, height: ch };
}

// 将页面右侧面板（#rsideBody）传来的 CSS 像素矩形换算为主窗口内容区坐标并夹紧
function normalizeRect(rect) {
  if (!mainWindow || !rect || rect.visible === false) return null;
  const [cw, ch] = mainWindow.getContentSize();
  let x = Math.round(Number(rect.x) || 0);
  let y = Math.round(Number(rect.y) || 0);
  let w = Math.round(Number(rect.width) || 0);
  let h = Math.round(Number(rect.height) || 0);
  if (w <= 0 || h <= 0) return null;
  x = Math.max(0, Math.min(cw, x));
  y = Math.max(0, Math.min(ch, y));
  w = Math.min(w, cw - x);
  h = Math.min(h, ch - y);
  if (w <= 0 || h <= 0) return null;
  return { x, y, width: w, height: h };
}

function applyDockRect(rect) {
  if (!dockView || !mainWindow || mainWindow.isDestroyed()) return;
  const norm = normalizeRect(rect);
  if (!norm) {
    if (dockAttached) {
      try { mainWindow.contentView.removeChildView(dockView); } catch (_) {}
      dockAttached = false;
    }
    return;
  }
  if (!dockAttached) {
    try { mainWindow.contentView.addChildView(dockView); } catch (_) {}
    dockAttached = true;
  }
  try { dockView.setBounds(norm); } catch (_) {}
}

function layoutDock() {
  if (!dockView) return;
  if (dockRect) applyDockRect(dockRect);
  else if (dockAttached) {
    try { dockView.setBounds(defaultDockBounds()); } catch (_) {}
  }
}

function closeDockWeb() {
  dockRect = null;
  if (dockView) {
    const v = dockView;
    dockView = null; dockUrl = ''; dockAttached = false; dockMode = 'side';
    try { mainWindow.contentView.removeChildView(v); } catch (_) {}
    try { v.webContents.close(); } catch (_) {}
  }
  if (mainWindow && !mainWindow.isDestroyed()) {
    try { mainWindow.webContents.send('eng-dock-web-state', { open: false }); } catch (_) {}
  }
}

// 右侧面板内嵌原生网页：用 Electron WebContentsView 承载顶层网页（不是 iframe），
// 使用独立持久化会话，腾讯文档可直接扫码登录并在线编辑；
// 位置由页面右侧预览面板 #rsideBody 的实时坐标决定，随面板拖动调宽/窗口缩放同步贴合。
function openDockWeb(url, rect, mode) {
  if (!mainWindow || mainWindow.isDestroyed() || !isWebUrl(url)) return { ok: false };
  if (rect) dockRect = rect;
  dockMode = mode === 'main' ? 'main' : 'side';
  if (dockView) {
    const changed = dockUrl !== url;
    dockUrl = url;
    applyDockRect(dockRect || null);
    if (changed) { try { dockView.webContents.loadURL(url); } catch (_) {} }
    try { dockView.webContents.focus(); } catch (_) {}
    mainWindow.webContents.send('eng-dock-web-state', { open: true, url });
    return { ok: true, reused: true };
  }
  const view = new WebContentsView({
    webPreferences: {
      partition: 'persist:eng-dock-web',
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      spellcheck: false
    }
  });
  dockView = view;
  dockAttached = false;
  dockUrl = url;
  applyDockRect(dockRect || null);
  if (!dockAttached && !dockRect && !normalizeRect(dockRect)) {
    // 未传面板坐标时兜底停靠右侧
    applyDockRect(defaultDockBounds());
  }
  view.webContents.setWindowOpenHandler(({ url: target }) => {
    // 登录跳转/新窗口链接都在内嵌网页内继续打开，避免弹出系统浏览器
    if (isWebUrl(target)) {
      try { view.webContents.loadURL(target); } catch (_) {}
    }
    return { action: 'deny' };
  });
  view.webContents.on('before-input-event', (event, input) => {
    if (dockMode !== 'main' && input.type === 'keyDown' && input.key === 'Escape') {
      closeDockWeb();
    }
  });
  view.webContents.on('did-navigate', (_e, navUrl) => { dockUrl = navUrl; });
  view.webContents.loadURL(url);
  mainWindow.webContents.send('eng-dock-web-state', { open: true, url });
  return { ok: true };
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440, height: 900, minWidth: 1024, minHeight: 700,
    title: '工程应用桌面端',
    icon: path.join(WEB, 'icon.ico'),
    autoHideMenuBar: true,
    backgroundColor: '#f5f7fa',
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      spellcheck: false,
      preload: path.join(__dirname, 'preload.js')
    }
  });
  Menu.setApplicationMenu(null);
  mainWindow.loadURL('http://127.0.0.1:' + PORT + '/');
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('http://127.0.0.1:' + PORT)) return { action: 'allow' };
    shell.openExternal(url); return { action: 'deny' };
  });
  mainWindow.on('resize', layoutDock);
  mainWindow.on('maximize', () => setTimeout(layoutDock, 50));
  mainWindow.on('unmaximize', () => setTimeout(layoutDock, 50));
  mainWindow.on('closed', () => { closeDockWeb(); mainWindow = null; });
}

ipcMain.handle('eng-dock-web-status', () => ({ open: !!dockView, url: dockUrl }));
ipcMain.on('eng-dock-web-open', (_e, payload) => {
  const url = typeof payload === 'string' ? payload : (payload && payload.url);
  const rect = payload && typeof payload === 'object' ? payload.rect : null;
  const mode = payload && typeof payload === 'object' ? payload.mode : 'side';
  openDockWeb(url, rect, mode);
});
ipcMain.on('eng-dock-web-bounds', (_e, rect) => {
  if (!dockView) return;
  dockRect = rect || null;
  if (!rect || rect.visible === false) {
    applyDockRect(null);
    return;
  }
  applyDockRect(rect);
});
ipcMain.on('eng-dock-web-close', () => { closeDockWeb(); });

ipcMain.handle('open-output-dir', async () => {
  const dir = path.join(WORKBENCH, 'output');
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  shell.showItemInFolder(dir);
  return dir;
});

app.whenReady().then(async () => {
  startBackend();
  const ok = await waitReady(40);
  if (!ok) dialog.showErrorBox('后端启动失败', '本地资料/方案引擎未能在 127.0.0.1:' + PORT + ' 启动。');
  createWindow();
});

app.on('window-all-closed', () => { app.quit(); });
app.on('before-quit', () => { closeDockWeb(); if (child && !child.killed) child.kill(); });
