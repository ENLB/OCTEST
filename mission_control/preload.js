const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('openclaw', {
  listMissions: () => ipcRenderer.invoke('list-missions'),
  runMission: (id) => ipcRenderer.invoke('run-mission', id),
  getMode: () => ipcRenderer.invoke('get-mode'),
  setMode: (mode, phrase) => ipcRenderer.invoke('set-mode', mode, phrase),
  tickScheduler: () => ipcRenderer.invoke('tick-scheduler')
  login: (username, password) => ipcRenderer.invoke('auth:login', username, password),
  llmHealthcheck: () => ipcRenderer.invoke('llm:healthcheck'),
  preflight: () => ipcRenderer.invoke('runtime:preflight'),
  dashboardSummary: () => ipcRenderer.invoke('runtime:summary'),
  listMissions: () => ipcRenderer.invoke('missions:list'),
  runMission: (token, id, executionPhrase) => ipcRenderer.invoke('missions:run', token, id, executionPhrase),
  getMode: () => ipcRenderer.invoke('mode:get'),
  setMode: (token, mode, phrase) => ipcRenderer.invoke('mode:set', token, mode, phrase),
  tickScheduler: (token, executionPhrase) => ipcRenderer.invoke('scheduler:tick', token, executionPhrase),
  listApprovals: (token, status) => ipcRenderer.invoke('approvals:list', token, status),
  decideApproval: (token, requestId, decision, reason) => ipcRenderer.invoke('approvals:decide', token, requestId, decision, reason),
  draftMessage: (token, channel, recipient, message) => ipcRenderer.invoke('message:draft', token, channel, recipient, message),
  sendMessage: (token, channel, recipient, message, chairmanApproved, executionPhrase) => ipcRenderer.invoke('message:send', token, channel, recipient, message, chairmanApproved, executionPhrase)
});
