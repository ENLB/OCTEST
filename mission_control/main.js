const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const { spawnSync } = require('child_process');

function createWindow() {
  const win = new BrowserWindow({
    width: 1000,
    height: 700,
    width: 1200,
    height: 800,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });
  win.loadFile('index.html');
}

function runBridge(args) {
  const bridgePath = path.join(__dirname, '..', 'runtime', 'mc_bridge.py');
  const out = spawnSync('python', [bridgePath, ...args], { encoding: 'utf-8' });
  if (out.error) return { status: 'error', message: out.error.message };
  try {
    return JSON.parse(out.stdout || '{}');
  } catch (e) {
    return { status: 'error', message: 'Invalid JSON from bridge', raw: out.stdout, err: e.message };
  }
}

ipcMain.handle('list-missions', () => runBridge(['list_missions']));
ipcMain.handle('run-mission', (_e, missionId) => runBridge(['run_mission', missionId]));
ipcMain.handle('get-mode', () => runBridge(['get_mode']));
ipcMain.handle('set-mode', (_e, mode, phrase) => runBridge(['set_mode', mode, phrase || '']));

app.whenReady().then(createWindow);

ipcMain.handle('tick-scheduler', () => runBridge(['tick_scheduler']));
ipcMain.handle('auth:login', (_e, username, password) => runBridge(['login', username, password]));
ipcMain.handle('llm:healthcheck', () => runBridge(['llm_healthcheck']));
ipcMain.handle('runtime:preflight', () => runBridge(['preflight']));
ipcMain.handle('runtime:summary', () => runBridge(['dashboard_summary']));
ipcMain.handle('missions:list', () => runBridge(['list_missions']));
ipcMain.handle('missions:run', (_e, token, missionId, executionPhrase) => runBridge(['run_mission', token, missionId, executionPhrase || '']));
ipcMain.handle('mode:get', () => runBridge(['get_mode']));
ipcMain.handle('mode:set', (_e, token, mode, phrase) => runBridge(['set_mode', token, mode, phrase || '']));
ipcMain.handle('scheduler:tick', (_e, token, executionPhrase) => runBridge(['tick_scheduler', token, executionPhrase || '']));
ipcMain.handle('approvals:list', (_e, token, status) => runBridge(['list_approvals', token, status || '']));
ipcMain.handle('approvals:decide', (_e, token, requestId, decision, reason) => runBridge(['decide_approval', token, requestId, decision, reason || '']));
ipcMain.handle('message:draft', (_e, token, channel, recipient, message) => runBridge(['draft_message', token, channel, recipient, message]));
ipcMain.handle('message:send', (_e, token, channel, recipient, message, chairmanApproved, executionPhrase) => runBridge(['send_message', token, channel, recipient, message, String(!!chairmanApproved), executionPhrase || '']));

app.whenReady().then(createWindow);
