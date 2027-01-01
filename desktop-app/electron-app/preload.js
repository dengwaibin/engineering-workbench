const { contextBridge, ipcRenderer } = require('electron');

// Electron 桌面端提供的“原生网页内嵌”能力：
// 主进程用 WebContentsView 承载顶层网页（不是 iframe，可正常登录腾讯文档），
// 位置由页面传入的矩形决定（右侧预览栏或方案台账主区域）。
contextBridge.exposeInMainWorld('engNativeDock', {
  available: true,
  open: (url, rect, opts) => ipcRenderer.send('eng-dock-web-open', { url: String(url || ''), rect: rect || null, mode: (opts && opts.mode) || 'side' }),
  setBounds: (rect) => ipcRenderer.send('eng-dock-web-bounds', rect || null),
  close: () => ipcRenderer.send('eng-dock-web-close'),
  isOpen: () => ipcRenderer.invoke('eng-dock-web-status')
});

window.addEventListener('DOMContentLoaded', () => {
  ipcRenderer.on('eng-dock-web-state', (_evt, st) => {
    try {
      if (!st || !st.open) document.dispatchEvent(new CustomEvent('eng-native-dock-closed'));
    } catch (_) {}
  });
  window.addEventListener('beforeunload', () => {
    try { ipcRenderer.send('eng-dock-web-bounds', null); ipcRenderer.send('eng-dock-web-close'); } catch (_) {}
  });
});
