const modeEl = document.getElementById('mode');
const missionsEl = document.getElementById('missions');
const outputEl = document.getElementById('output');
const phraseEl = document.getElementById('phrase');
const sessionInfoEl = document.getElementById('sessionInfo');

let sessionToken = '';
let sessionRole = '';

function show(result) {
  outputEl.textContent = JSON.stringify(result, null, 2);
}

function requireSession() {
  if (!sessionToken) {
    show({ status: 'error', message: 'Please login first' });
    return false;
  }
  return true;
}

function requireValue(value, fieldName) {
  if (!value || !String(value).trim()) {
    show({ status: 'error', message: `${fieldName} is required.` });
    return false;
  }
  return true;
}

function promptExecutionPhrase() {
  return window.prompt('Enter Chairman execution phrase:') || '';
}

async function refreshMode() {
  const data = await window.openclaw.getMode();
  modeEl.textContent = data.mode || 'unknown';
}

async function loadMissions() {
  const data = await window.openclaw.listMissions();
  missionsEl.innerHTML = '';
  (data.missions || []).forEach((m) => {
    const btn = document.createElement('button');
    btn.textContent = `Run ${m.id} — ${m.description}`;
    btn.onclick = async () => {
      const result = await window.openclaw.runMission(m.id);
      outputEl.textContent = JSON.stringify(result, null, 2);
      refreshMode();
      if (!requireSession()) return;
      if (!window.confirm(`Run mission '${m.id}' now?`)) return;
      const executionPhrase = promptExecutionPhrase();
      if (!requireValue(executionPhrase, 'Execution phrase')) return;
      const result = await window.openclaw.runMission(sessionToken, m.id, executionPhrase);
      show(result);
      refreshMode();
      loadApprovals();
    };
    missionsEl.appendChild(btn);
  });
}

async function setMode(mode) {
  const phrase = phraseEl.value;
  const result = await window.openclaw.setMode(mode, phrase);
  outputEl.textContent = JSON.stringify(result, null, 2);
  refreshMode();
}

document.getElementById('toProd').onclick = () => setMode('production');
document.getElementById('toDev').onclick = () => setMode('developer');

refreshMode();
loadMissions();


document.getElementById('tickScheduler').onclick = async () => {
  const result = await window.openclaw.tickScheduler();
  outputEl.textContent = JSON.stringify(result, null, 2);
};
  if (!requireSession()) return;
  const phrase = phraseEl.value;
  if (mode === 'developer' && !requireValue(phrase, 'Chairman phrase')) return;
  const result = await window.openclaw.setMode(sessionToken, mode, phrase);
  show(result);
  refreshMode();
}

async function login() {
  const username = document.getElementById('username').value;
  const password = document.getElementById('password').value;
  if (!requireValue(username, 'Username') || !requireValue(password, 'Password')) return;

  const result = await window.openclaw.login(username, password);
  if (result.status === 'ok') {
    sessionToken = result.token;
    sessionRole = result.role;
    sessionInfoEl.textContent = `${result.username} (${result.role})`;
    loadApprovals();
  }
  show(result);
}

async function loadApprovals() {
  if (!sessionToken) return;
  const container = document.getElementById('approvals');
  const response = await window.openclaw.listApprovals(sessionToken, '');
  container.innerHTML = '';
  const requests = response.requests || [];
  requests.forEach((req) => {
    const wrapper = document.createElement('div');
    wrapper.style.borderBottom = '1px solid #333';
    wrapper.style.padding = '8px';
    wrapper.innerHTML = `<div><strong>${req.status}</strong> ${req.action_type}</div>
      <div style="font-size:12px">id: ${req.id}</div>`;

    if (req.status === 'pending' && sessionRole === 'chairman') {
      const approve = document.createElement('button');
      approve.textContent = 'Approve';
      approve.onclick = async () => {
        const reason = window.prompt('Approval reason:', 'Approved from Mission Control') || 'Approved from Mission Control';
        const result = await window.openclaw.decideApproval(sessionToken, req.id, 'approved', reason);
        show(result);
        loadApprovals();
      };
      const deny = document.createElement('button');
      deny.textContent = 'Deny';
      deny.onclick = async () => {
        const reason = window.prompt('Denial reason:', 'Denied from Mission Control') || 'Denied from Mission Control';
        const result = await window.openclaw.decideApproval(sessionToken, req.id, 'denied', reason);
        show(result);
        loadApprovals();
      };
      wrapper.appendChild(approve);
      wrapper.appendChild(deny);
    }
    container.appendChild(wrapper);
  });
}

async function draftMessage() {
  if (!requireSession()) return;
  const channel = document.getElementById('channel').value;
  const recipient = document.getElementById('recipient').value;
  const message = document.getElementById('messageText').value;
  if (!requireValue(recipient, 'Recipient') || !requireValue(message, 'Message')) return;

  show(await window.openclaw.draftMessage(sessionToken, channel, recipient, message));
}

async function sendMessage() {
  if (!requireSession()) return;
  const channel = document.getElementById('channel').value;
  const recipient = document.getElementById('recipient').value;
  const message = document.getElementById('messageText').value;
  if (!requireValue(recipient, 'Recipient') || !requireValue(message, 'Message')) return;

  if (!window.confirm(`Send ${channel} message to ${recipient}?`)) return;
  const executionPhrase = promptExecutionPhrase();
  if (!requireValue(executionPhrase, 'Execution phrase')) return;

  const chairmanApproved = sessionRole === 'chairman';
  const result = await window.openclaw.sendMessage(sessionToken, channel, recipient, message, chairmanApproved, executionPhrase);
  show(result);
  loadApprovals();
}

document.getElementById('loginBtn').onclick = login;
document.getElementById('toProd').onclick = () => setMode('production');
document.getElementById('toDev').onclick = () => setMode('developer');
document.getElementById('tickScheduler').onclick = async () => {
  if (!requireSession()) return;
  if (!window.confirm('Run scheduler tick now?')) return;
  const executionPhrase = promptExecutionPhrase();
  if (!requireValue(executionPhrase, 'Execution phrase')) return;
  show(await window.openclaw.tickScheduler(sessionToken, executionPhrase));
};
document.getElementById('refreshApprovals').onclick = loadApprovals;
document.getElementById('draftMessage').onclick = draftMessage;
document.getElementById('sendMessage').onclick = sendMessage;
document.getElementById('llmHealthcheck').onclick = async () => show(await window.openclaw.llmHealthcheck());
document.getElementById('runPreflight').onclick = async () => show(await window.openclaw.preflight());
document.getElementById('dashboardSummary').onclick = async () => show(await window.openclaw.dashboardSummary());

refreshMode();
loadMissions();
