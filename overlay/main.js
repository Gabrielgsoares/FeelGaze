// Aviso na tela do FeelGaze.
// Uma janela transparente, do tamanho da tela, que não recebe cliques
// (os cliques "atravessam" ela). O Python manda o estado por stdin,
// uma linha de JSON por vez, e esta janela desenha o aviso e o anel do clique.

const { app, BrowserWindow, screen } = require('electron');
const path = require('path');
const readline = require('readline');

let win = null;

function createWindow() {
  const { bounds } = screen.getPrimaryDisplay();
  win = new BrowserWindow({
    x: bounds.x,
    y: bounds.y,
    width: bounds.width,
    height: bounds.height,
    frame: false,
    transparent: true,
    hasShadow: false,
    resizable: false,
    movable: false,
    focusable: false,
    skipTaskbar: true,
    enableLargerThanScreen: true,
    ...(process.platform === 'darwin' ? { type: 'panel' } : {}),
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  win.setAlwaysOnTop(true, 'screen-saver');
  win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  win.setIgnoreMouseEvents(true);
  win.loadFile('index.html');
}

function listenToPython() {
  const rl = readline.createInterface({ input: process.stdin });
  rl.on('line', (line) => {
    let state;
    try {
      state = JSON.parse(line);
    } catch {
      return;
    }
    if (win && !win.isDestroyed()) win.webContents.send('state', state);
  });
  // Quando o Python fecha, o stdin fecha também: fechamos o aviso junto.
  rl.on('close', () => app.quit());
}

if (process.platform === 'darwin' && app.dock) app.dock.hide();

app.whenReady().then(() => {
  createWindow();
  listenToPython();
});

app.on('window-all-closed', () => app.quit());
