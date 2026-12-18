const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('feelgaze', {
  onState: (callback) => ipcRenderer.on('state', (_event, state) => callback(state)),
});
