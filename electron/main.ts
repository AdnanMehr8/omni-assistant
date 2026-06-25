// OMNI-ASSISTANT Electron main process.
// Wraps the web frontend in a BrowserWindow; spawns the Python daemon as a
// child process; exposes daemon + OpenClaw status to the renderer over IPC.

import { app, BrowserWindow, ipcMain, shell, Notification, Tray, Menu, dialog } from 'electron';
import { spawn, ChildProcessWithoutNullStreams } from 'node:child_process';
import path from 'node:path';
import http from 'node:http';
import { GatewayClient } from './openclaw/gateway';

// Electron's App type is an alias, not an interface, so module augmentation
// doesn't work. We cast `app` to `any` where we need runtime properties.

const DAEMON_HOST = process.env.OMNI_DAEMON_HOST || '127.0.0.1';
const DAEMON_PORT = parseInt(process.env.OMNI_PORT || '8000', 10);
const DAEMON_URL  = process.env.OMNI_DAEMON_URL || `http://${DAEMON_HOST}:${DAEMON_PORT}`;
const DEV_URL     = process.env.OMNI_DEV_URL  || 'http://localhost:5173';
const DIST_DIR    = path.join(__dirname, '..', '..', 'app', 'renderer', 'dist');

let mainWindow: BrowserWindow | null = null;
let tray: Tray | null = null;
let daemonProc: ChildProcessWithoutNullStreams | null = null;
let daemonSpawnedByUs = false;

// Bundled backend path (PyInstaller output) — check this before falling back
// to `python -m omni`.
const BUNDLED_BACKEND_DIR = path.join(__dirname, '..', '..', 'dist', 'omni-backend');
const BUNDLED_BACKEND_EXE = process.platform === 'win32'
  ? path.join(BUNDLED_BACKEND_DIR, 'omni-backend.exe')
  : path.join(BUNDLED_BACKEND_DIR, 'omni-backend');

function getBackendCommand(): { command: string; args: string[]; cwd: string } | null {
  // Prefer the PyInstaller-bundled executable.
  if (require('node:fs').existsSync(BUNDLED_BACKEND_EXE)) {
    return {
      command: BUNDLED_BACKEND_EXE,
      args: ['daemon', '--host', DAEMON_HOST, '--port', String(DAEMON_PORT)],
      cwd: BUNDLED_BACKEND_DIR,
    };
  }
  // Fallback: use python from PATH. __dirname is electron/dist/, so go up 2
  // levels to reach the project root.
  const python = process.env.OMNI_PYTHON || 'python';
  const cwd = path.join(__dirname, '..', '..');
  if (require('node:fs').existsSync(path.join(cwd, 'src', 'omni', '__main__.py'))) {
    return { command: python, args: ['-m', 'omni', 'daemon', '--host', DAEMON_HOST, '--port', String(DAEMON_PORT)], cwd };
  }
  return null;
}

// OpenClaw gateway client (connects to OpenClaw Gateway on port 18789)
const openclaw = new GatewayClient();

// ----------------------------------------------------------------------------
// Single-instance lock
// ----------------------------------------------------------------------------
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
}

// ----------------------------------------------------------------------------
// Daemon lifecycle
// ----------------------------------------------------------------------------
function daemonUp(): Promise<boolean> {
  return new Promise((resolve) => {
    const req = http.get(`${DAEMON_URL}/health`, { timeout: 800 }, (res) => {
      resolve(res.statusCode === 200);
    });
    req.on('error', () => resolve(false));
    req.on('timeout', () => { req.destroy(); resolve(false); });
  });
}

async function startDaemon() {
  if (await daemonUp()) return;

  const backend = getBackendCommand();
  if (!backend) {
    console.error('[daemon] No backend found (bundled exe or source). Start the daemon manually.');
    return;
  }

  try {
    daemonProc = spawn(backend.command, backend.args, {
      cwd: backend.cwd,
      env: { ...process.env, OMNI_LIVE: process.env.OMNI_LIVE || '0' },
    });
    daemonSpawnedByUs = true;
    daemonProc.stdout.on('data', (d) => process.stdout.write(`[daemon] ${d}`));
    daemonProc.stderr.on('data', (d) => process.stderr.write(`[daemon.err] ${d}`));
    daemonProc.on('exit', (code) => {
      console.log(`[daemon] exited ${code}`);
      daemonProc = null;
    });
  } catch (e) {
    console.error('failed to spawn daemon:', e);
  }
}

async function stopDaemon() {
  if (daemonSpawnedByUs && daemonProc) {
    try { daemonProc.kill('SIGTERM'); } catch {}
    await new Promise<void>((res) => {
      const t = setTimeout(() => { try { daemonProc?.kill('SIGKILL'); } catch {}; res(); }, 2000);
      daemonProc!.on('exit', () => { clearTimeout(t); res(); });
    });
  }
}

// ----------------------------------------------------------------------------
// IPC bridge (preload → main → daemon)
// ----------------------------------------------------------------------------

// Daemon health
ipcMain.handle('daemon:status', async () => ({
  url: DAEMON_URL,
  up: await daemonUp(),
  spawned_by_us: daemonSpawnedByUs,
}));

// Native workspace picker — returns the chosen path or null.
ipcMain.handle('dialog:openWorkspace', async () => {
  if (!mainWindow) return null;
  const out = await dialog.showOpenDialog(mainWindow, {
    title: 'Open OMNI workspace folder',
    properties: ['openDirectory'],
  });
  return out.canceled || !out.filePaths.length ? null : out.filePaths[0];
});

// Forward agent approvals + exec kill from the renderer to the daemon.
ipcMain.handle('agent:approval:decide', async (_e, approval_id: string, allow: boolean, opts: any = {}) => {
  const body = JSON.stringify({
    approval_id, allow,
    remember: !!opts.remember, reason: opts.reason,
  });
  return new Promise((resolve, reject) => {
    const req = http.request(`${DAEMON_URL}/v1/agent/approval/decide`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) },
    }, (res) => {
      let buf = '';
      res.on('data', (d) => buf += d);
      res.on('end', () => { try { resolve(JSON.parse(buf)); } catch (e) { reject(e); } });
    });
    req.on('error', reject); req.write(body); req.end();
  });
});

ipcMain.handle('agent:exec:kill', async (_e, exec_id: string) => {
  const body = JSON.stringify({ exec_id });
  return new Promise((resolve, reject) => {
    const req = http.request(`${DAEMON_URL}/v1/agent/exec/kill`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) },
    }, (res) => {
      let buf = '';
      res.on('data', (d) => buf += d);
      res.on('end', () => { try { resolve(JSON.parse(buf)); } catch (e) { reject(e); } });
    });
    req.on('error', reject); req.write(body); req.end();
  });
});

// JSON-RPC proxy: renderer calls any method via OMNI.jsonrpc.call(method, params)
ipcMain.handle('jsonrpc:call', async (_e, method, params) => {
  const body = JSON.stringify({ jsonrpc: '2.0', id: 1, method, params: params || {} });
  return new Promise((resolve, reject) => {
    const req = http.request(`${DAEMON_URL}/rpc`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) },
    }, (res) => {
      let buf = '';
      res.on('data', (d) => buf += d);
      res.on('end', () => {
        try { resolve(JSON.parse(buf)); }
        catch (e) { reject(new Error('bad rpc response: ' + buf.slice(0, 200))); }
      });
    });
    req.on('error', reject);
    req.write(body); req.end();
  });
});

// Open external links in the system browser, not inside the app.
ipcMain.handle('shell:openExternal', async (_e, url) => {
  await shell.openExternal(url);
  return true;
});

// Native notifications
ipcMain.handle('notify', async (_e, title, body) => {
  if (Notification.isSupported()) {
    new Notification({ title, body }).show();
    return true;
  }
  return false;
});

// Autostart on login
ipcMain.handle('autostart:get', async () => {
  return app.getLoginItemSettings().openAtLogin;
});

ipcMain.handle('autostart:set', async (_e, enable: boolean) => {
  app.setLoginItemSettings({ openAtLogin: enable });
  return enable;
});

// ── OpenClaw IPC bridge ─────────────────────────────────────────────────

ipcMain.handle('openclaw:status', async () => {
  return { connected: openclaw.connected };
});

ipcMain.handle('openclaw:channels', async () => {
  try {
    return await openclaw.listChannels();
  } catch {
    return [];
  }
});

ipcMain.handle('openclaw:agents', async () => {
  try {
    return await openclaw.listAgents();
  } catch {
    return [];
  }
});

ipcMain.handle('openclaw:send', async (_e, channelId: string, content: string) => {
  try {
    return await openclaw.sendMessage(channelId, content);
  } catch (err: any) {
    return { error: err.message };
  }
});

ipcMain.handle('openclaw:connect', async () => {
  openclaw.connect();
  return { connected: true };
});

ipcMain.handle('openclaw:disconnect', async () => {
  openclaw.disconnect();
  return { connected: false };
});

// ----------------------------------------------------------------------------
// Window
// ----------------------------------------------------------------------------
async function createWindow() {
  await startDaemon();

  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 900,
    minHeight: 600,
    title: 'OMNI-ASSISTANT',
    backgroundColor: '#0e1116',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  // Load the Vite dev server if available, else the built dist.
  try {
    if (await daemonUp()) {
      try {
        await mainWindow.loadURL(DEV_URL);
        return;
      } catch {
        // Vite not running — fall through to dist or error page.
      }
    }
    // Try the built frontend.
    const distIndex = path.join(DIST_DIR, 'index.html');
    if (require('node:fs').existsSync(distIndex)) {
      await mainWindow.loadFile(distIndex);
      return;
    }
  } catch (e) {
    console.warn('[electron] load error:', e);
  }

  // Fallback: show a friendly error page asking the user to start the daemon
  // or the dev frontend.
  await mainWindow.loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(
    '<style>body{background:#0e1116;color:#c9d1d9;font-family:-apple-system,system-ui,sans-serif;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;margin:0;text-align:center;gap:8px}' +
    'h1{color:#58a6ff;font-size:28px}' +
    'code{background:#1f262e;padding:2px 8px;border-radius:4px;font-size:13px}' +
    '.muted{color:#8b949e;font-size:13px}' +
    '</style>' +
    '<h1>⚡ OMNI</h1>' +
    '<p>Could not reach the daemon at ' + DAEMON_URL + '.</p>' +
    '<p class="muted">Start it with <code>omni daemon</code> in a separate terminal.</p>' +
    '<p class="muted">Or run <code>cd app/renderer && npm run dev</code> for the browser UI.</p>'
  ));

  // Hide-on-close: minimize to tray instead of quitting.
  mainWindow.on('close', (e) => {
    if (!(app as any).isQuiting) {
      e.preventDefault();
      mainWindow?.hide();
    }
  });

  // Open external links in the system browser.
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: 'deny' };
  });
}

// ----------------------------------------------------------------------------
// Tray + menu
// ----------------------------------------------------------------------------
function setupTray() {
  // For v0.1 we use a tiny inline SVG icon (no asset file).
  // A real icon file should replace this in production builds.
  try {
    tray = new Tray(path.join(__dirname, '..', 'assets', 'tray.png'));
  } catch {
    return; // no icon file shipped; skip tray setup silently
  }
  const menu = Menu.buildFromTemplate([
    { label: 'Show OMNI', click: () => mainWindow?.show() },
    { label: 'Quick chat…', click: () => { mainWindow?.show(); mainWindow?.webContents.send('tray:quickChat'); } },
    { type: 'separator' },
    { label: 'Open daemon URL', click: () => shell.openExternal(DAEMON_URL) },
    { label: 'Quit', click: () => { (app as any).isQuiting = true; app.quit(); } },
  ]);
  tray.setToolTip('OMNI-ASSISTANT');
  tray.setContextMenu(menu);
}

function setupMenu() {
  const isMac = process.platform === 'darwin';
  const tmpl: Electron.MenuItemConstructorOptions[] = [
    ...(isMac ? [{ role: 'appMenu' as const }] : []),
    { label: 'File', submenu: [isMac ? { role: 'close' } : { label: 'Quit', accelerator: 'CmdOrCtrl+Q', click: () => { (app as any).isQuiting = true; app.quit(); } }] },
    { label: 'Edit', submenu: [{ role: 'undo' }, { role: 'redo' }, { type: 'separator' }, { role: 'cut' }, { role: 'copy' }, { role: 'paste' }] },
    { label: 'View', submenu: [
        { role: 'reload' },
        { role: 'forceReload' },
        { role: 'toggleDevTools' },
        { type: 'separator' },
        { label: 'Command Palette (Ctrl+Shift+P)', click: () => mainWindow?.webContents.send('deeplink', 'omni-assistant://command-palette') },
        { label: 'Toggle Sidebar (Ctrl+B)',          click: () => mainWindow?.webContents.send('deeplink', 'omni-assistant://toggle-sidebar') },
        { label: 'Toggle Terminal (Ctrl+`)',         click: () => mainWindow?.webContents.send('deeplink', 'omni-assistant://toggle-terminal') },
        { type: 'separator' },
        { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' },
    ] },
    { label: 'Window', submenu: [{ role: 'minimize' }, { role: 'close' }] },
    { label: 'Help', submenu: [
        { label: 'OMNI GitHub', click: () => shell.openExternal('https://example.com/omni') },
        { label: 'OMNI Agent runtime docs', click: () => shell.openExternal('https://example.com/omni/agent') },
    ] },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(tmpl));
}

// ----------------------------------------------------------------------------
// App lifecycle
// ----------------------------------------------------------------------------
app.whenReady().then(async () => {
  setupMenu();
  await createWindow();
  setupTray();

  // Start OpenClaw gateway client (best-effort — silently fails if OpenClaw
  // gateway isn't running on the local machine).
  openclaw.connect();
  openclaw.on('message', (msg) => {
    mainWindow?.webContents.send('openclaw:message', msg);
  });
  openclaw.on('channels', (channels) => {
    mainWindow?.webContents.send('openclaw:channels', channels);
  });
  openclaw.on('agents', (agents) => {
    mainWindow?.webContents.send('openclaw:agents', agents);
  });
  openclaw.on('connected', () => {
    mainWindow?.webContents.send('openclaw:status', { connected: true });
  });
  openclaw.on('disconnected', () => {
    mainWindow?.webContents.send('openclaw:status', { connected: false });
  });

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
    else mainWindow?.show();
  });
});

app.on('window-all-closed', () => {
  // Keep app alive on macOS (standard) and Linux/Windows (we use the tray).
  if (process.platform === 'darwin') return;
});

app.on('before-quit', async (e) => {
  if (daemonProc && daemonSpawnedByUs) {
    e.preventDefault();
    await stopDaemon();
    (app as any).isQuiting = true;
    app.quit();
  }
});

// Deep links (omni-assistant://chat/<encoded>)
app.on('open-url', (event, url) => {
  event.preventDefault();
  mainWindow?.show();
  mainWindow?.webContents.send('deeplink', url);
});
app.setAsDefaultProtocolClient('omni-assistant');
