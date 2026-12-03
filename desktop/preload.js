// Bridge between the ClearlyDue web app and the desktop app. Only these four functions are exposed.
const { contextBridge, ipcRenderer } = require('electron');
const platform = process.platform === 'darwin' ? 'mac' : process.platform === 'win32' ? 'windows' : 'linux';
contextBridge.exposeInMainWorld('ClearlyDueNative', {
  platform,
  save: (name, mime, base64) => ipcRenderer.invoke('cd:save', name, mime, base64),
  print: () => ipcRenderer.invoke('cd:print'),
  open: (url) => ipcRenderer.invoke('cd:open', url)
});
