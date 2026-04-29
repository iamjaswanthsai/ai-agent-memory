const API = '';
let currentSession = null;
let isProcessing = false;

const chatInput = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const chatMessages = document.getElementById('chatMessages');
const welcomeScreen = document.getElementById('welcomeScreen');
const traceContent = document.getElementById('traceContent');
const sessionList = document.getElementById('sessionList');
const memoryList = document.getElementById('memoryList');
const memCount = document.getElementById('memCount');
const sesCount = document.getElementById('sesCount');

document.addEventListener('DOMContentLoaded', () => {
    chatInput.addEventListener('input', () => {
        chatInput.style.height = 'auto';
        chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + 'px';
        sendBtn.disabled = !chatInput.value.trim() || isProcessing;
    });
    chatInput.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); if (!sendBtn.disabled) sendMessage(); } });
    sendBtn.addEventListener('click', sendMessage);
    document.getElementById('newSessionBtn').addEventListener('click', newSession);
    document.getElementById('memoryBtn').addEventListener('click', () => { document.getElementById('memoryOverlay').style.display = 'flex'; loadMemories(); });
    document.getElementById('closeMemory').addEventListener('click', () => document.getElementById('memoryOverlay').style.display = 'none');
    document.getElementById('clearMemoryBtn').addEventListener('click', async () => { if (confirm('Clear all memories?')) { await fetch(`${API}/api/memory`, {method:'DELETE'}); loadMemories(); } });
    document.getElementById('memorySearch').addEventListener('input', debounce(searchMemories, 300));
    loadSessions();
});

async function sendMessage() {
    const msg = chatInput.value.trim();
    if (!msg || isProcessing) return;
    if (welcomeScreen) welcomeScreen.style.display = 'none';
    appendMsg('user', msg);
    chatInput.value = ''; chatInput.style.height = 'auto';
    sendBtn.disabled = true; isProcessing = true;
    const typing = showTyping();
    traceContent.innerHTML = '<p class="empty-state">Thinking...</p>';
    try {
        const res = await fetch(`${API}/api/chat`, {
            method: 'POST', headers: {'Content-Type':'application/json'},
            body: JSON.stringify({ message: msg, session_id: currentSession || '' }),
        });
        if (!res.ok) { const e = await res.json(); throw new Error(e.detail || 'Failed'); }
        const data = await res.json();
        typing.remove();
        currentSession = data.session_id;
        appendMsg('assistant', data.answer, data.tools_used, data.facts_extracted);
        displayTrace(data.reasoning_steps);
        loadSessions();
    } catch (err) { typing.remove(); appendMsg('assistant', `⚠️ Error: ${err.message}`); }
    isProcessing = false;
    sendBtn.disabled = !chatInput.value.trim();
}

function appendMsg(role, content, tools=[], facts=[]) {
    const d = document.createElement('div');
    d.className = `message ${role}`;
    let extra = '';
    if (tools.length) extra += `<div class="msg-tools">${tools.map(t=>`<span class="tool-chip">🔧 ${t}</span>`).join('')}</div>`;
    if (facts.length) extra += `<div class="msg-facts">${facts.map(f=>`<span class="fact-chip">💾 ${f.fact}</span>`).join('')}</div>`;
    d.innerHTML = `<div class="msg-avatar">${role==='user'?'U':'🧠'}</div>
        <div class="msg-body"><div class="msg-bubble">${fmtMd(content)}</div>${extra}</div>`;
    chatMessages.appendChild(d);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showTyping() {
    const d = document.createElement('div');
    d.className = 'message assistant';
    d.innerHTML = `<div class="msg-avatar">🧠</div><div class="msg-body"><div class="msg-bubble"><div class="typing-indicator"><div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div></div></div></div>`;
    chatMessages.appendChild(d);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return d;
}

function displayTrace(steps) {
    if (!steps || !steps.length) { traceContent.innerHTML = '<p class="empty-state">No reasoning steps</p>'; return; }
    traceContent.innerHTML = '';
    steps.forEach(s => {
        const d = document.createElement('div');
        d.className = `trace-step ${s.type}`;
        let body = '';
        if (s.type === 'think') body = s.content;
        else if (s.type === 'act') body = `<code>${s.tool}</code>(${JSON.stringify(s.arguments).slice(0,100)})`;
        else if (s.type === 'observe') body = s.result;
        d.innerHTML = `<div class="step-type">${s.type}</div><div class="step-body">${esc(body)}</div>`;
        traceContent.appendChild(d);
    });
}

function newSession() {
    currentSession = null;
    chatMessages.innerHTML = '';
    if (welcomeScreen) { const w = document.getElementById('welcomeScreen'); if(w) w.style.display='flex'; }
    else { chatMessages.innerHTML = `<div class="welcome" id="welcomeScreen"><div class="welcome-icon">🧠</div><h2>New Session</h2><p>Start a new conversation. I'll remember everything from our past chats.</p></div>`; }
    traceContent.innerHTML = '<p class="empty-state">Reasoning steps will appear here.</p>';
    document.querySelectorAll('.session-item').forEach(s=>s.classList.remove('active'));
}

async function loadSessions() {
    try {
        const r = await fetch(`${API}/api/sessions`);
        const d = await r.json();
        sesCount.textContent = d.sessions.length;
        if (!d.sessions.length) { sessionList.innerHTML = '<p class="empty-state">No sessions</p>'; return; }
        sessionList.innerHTML = '';
        d.sessions.forEach(s => {
            const el = document.createElement('div');
            el.className = `session-item ${s.id===currentSession?'active':''}`;
            el.innerHTML = `<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1" title="${esc(s.title)}">${esc(s.title||'Untitled')}</span>
                <button class="del-btn" onclick="event.stopPropagation();deleteSession('${s.id}')">×</button>`;
            el.addEventListener('click', () => loadSession(s.id));
            sessionList.appendChild(el);
        });
        // Update memory count
        const mr = await fetch(`${API}/api/health`);
        const md = await mr.json();
        memCount.textContent = md.memories || 0;
    } catch(e) {}
}

async function loadSession(id) {
    currentSession = id;
    try {
        const r = await fetch(`${API}/api/sessions/${id}/messages`);
        const d = await r.json();
        chatMessages.innerHTML = '';
        d.messages.forEach(m => appendMsg(m.role === 'model' ? 'assistant' : m.role, m.content));
        document.querySelectorAll('.session-item').forEach(s=>s.classList.remove('active'));
        document.querySelectorAll('.session-item').forEach(s => { if(s.querySelector('button')?.onclick?.toString().includes(id)) s.classList.add('active'); });
        loadSessions();
    } catch(e) {}
}

async function deleteSession(id) {
    await fetch(`${API}/api/sessions/${id}`, {method:'DELETE'});
    if (currentSession === id) newSession();
    loadSessions();
}

async function loadMemories() {
    try {
        const r = await fetch(`${API}/api/memory`);
        const d = await r.json();
        memCount.textContent = d.total;
        if (!d.facts.length) { memoryList.innerHTML = '<p class="empty-state">No memories yet</p>'; return; }
        memoryList.innerHTML = '';
        d.facts.forEach(f => {
            const el = document.createElement('div');
            el.className = 'memory-item';
            el.innerHTML = `<div><div class="memory-fact">${esc(f.fact)}</div><div class="memory-cat">${f.metadata?.category||'general'}</div></div>
                <button class="del-btn" onclick="deleteMem('${f.id}')">×</button>`;
            memoryList.appendChild(el);
        });
    } catch(e) {}
}

async function searchMemories() {
    const q = document.getElementById('memorySearch').value.trim();
    if (!q) { loadMemories(); return; }
    try {
        const r = await fetch(`${API}/api/memory/search?q=${encodeURIComponent(q)}`);
        const d = await r.json();
        memoryList.innerHTML = '';
        d.results.forEach(f => {
            const el = document.createElement('div');
            el.className = 'memory-item';
            el.innerHTML = `<div><div class="memory-fact">${esc(f.fact)}</div><div class="memory-cat">${f.metadata?.category||'general'}</div></div>`;
            memoryList.appendChild(el);
        });
    } catch(e) {}
}

async function deleteMem(id) {
    await fetch(`${API}/api/memory/${id}`, {method:'DELETE'});
    loadMemories();
}

function esc(s) { const d=document.createElement('div'); d.textContent=s; return d.innerHTML; }
function fmtMd(t) { return t.replace(/\*\*(.*?)\*\*/g,'<strong>$1</strong>').replace(/`(.*?)`/g,'<code>$1</code>').replace(/\n\n/g,'</p><p>').replace(/\n/g,'<br>').replace(/^(.*)$/,'<p>$1</p>'); }
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
window.deleteSession = deleteSession;
window.deleteMem = deleteMem;
