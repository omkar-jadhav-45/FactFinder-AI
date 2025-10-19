const form = document.getElementById('research-form');
const statusDiv = document.getElementById('status');
const resultDiv = document.getElementById('result');
const chatDiv = document.getElementById('chat');
const messagesDiv = document.getElementById('messages');
const typingIndicator = document.getElementById('typing');

// In-memory history for the session; persisted to localStorage per session-id
let chatHistory = [];
const HISTORY_KEY_PREFIX = 'ff_history_';

function getSessionIdFromInput() {
  return (document.getElementById('session-id')?.value || '').trim();
}

function getHistoryStorageKey() {
  const sid = getSessionIdFromInput() || ensureSessionId();
  return HISTORY_KEY_PREFIX + sid;
}

function loadHistoryFromStorage() {
  try {
    const key = getHistoryStorageKey();
    const raw = localStorage.getItem(key);
    chatHistory = raw ? JSON.parse(raw) : [];
    if (!Array.isArray(chatHistory)) chatHistory = [];
  } catch (_) {
    chatHistory = [];
  }
}

function saveHistoryToStorage() {
  try {
    const key = getHistoryStorageKey();
    localStorage.setItem(key, JSON.stringify(chatHistory));
  } catch (_) {
    // ignore storage errors
  }
}

function clearHistoryStorage() {
  try {
    const key = getHistoryStorageKey();
    localStorage.removeItem(key);
  } catch (_) {}
}

function renderChatFromHistory() {
  if (!messagesDiv) return;
  messagesDiv.innerHTML = '';
  for (const m of chatHistory) {
    if (!m || typeof m.content !== 'string') continue;
    addMessageBubble(m.role === 'assistant' ? 'assistant' : 'user', m.content);
  }
}

// Ensure a persistent session ID in localStorage
function ensureSessionId() {
  let sid = localStorage.getItem('ff_session_id');
  if (!sid) {
    // Simple random session id
    sid = 'sess-' + Math.random().toString(36).slice(2, 10) + '-' + Date.now();
    localStorage.setItem('ff_session_id', sid);
  }
  return sid;
}

// Initialize the Session ID input on load
window.addEventListener('DOMContentLoaded', () => {
  const sessInput = document.getElementById('session-id');
  if (sessInput) {
    const sid = ensureSessionId();
    sessInput.value = sid;
  }
  // Load persisted history for current session and render
  loadHistoryFromStorage();
  renderChatFromHistory();
  // Load metadata logging status
  refreshMetaStatus();
  const toggle = document.getElementById('toggle-meta');
  if (toggle) {
    toggle.addEventListener('change', async (e) => {
      try {
        const isServedByBackend = window.location.port === '8000' || window.location.pathname.startsWith('/static/');
        const baseUrl = isServedByBackend ? '' : 'http://127.0.0.1:8000';
        await fetch(`${baseUrl}/settings/metadata`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ enabled: e.target.checked })
        });
        await refreshMetaStatus();
      } catch (err) {
        console.error('Failed to toggle metadata logging', err);
      }
    });
  }

  // History UI wiring
  const btnHistory = document.getElementById('btn-history');
  const btnClear = document.getElementById('btn-clear-chat');
  const btnCloseHistory = document.getElementById('btn-close-history');
  const panel = document.getElementById('history-panel');
  const list = document.getElementById('history-list');

  function renderHistoryList() {
    if (!list) return;
    list.innerHTML = '';
    if (!chatHistory.length) {
      const empty = document.createElement('div');
      empty.textContent = 'No messages yet.';
      empty.style.color = '#aaa';
      list.appendChild(empty);
      return;
    }
    chatHistory.forEach((m, i) => {
      const item = document.createElement('div');
      item.style.padding = '0.6rem 0.8rem';
      item.style.borderRadius = '8px';
      item.style.background = m.role === 'user' ? 'rgba(59,130,246,0.12)' : 'rgba(31,41,55,0.5)';
      item.style.color = '#e5e7eb';
      item.innerHTML = `<strong style="text-transform:capitalize;">${m.role}</strong>: ${
        (m.content || '').replace(/</g,'&lt;').replace(/>/g,'&gt;')
      }`;
      list.appendChild(item);
    });
  }

  if (btnHistory && panel) {
    btnHistory.addEventListener('click', () => {
      renderHistoryList();
      panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
      btnHistory.textContent = panel.style.display === 'none' ? '🕘 Show History' : '🕘 Hide History';
    });
  }

  if (btnCloseHistory && panel) {
    btnCloseHistory.addEventListener('click', () => {
      panel.style.display = 'none';
      const btn = document.getElementById('btn-history');
      if (btn) btn.textContent = '🕘 Show History';
    });
  }

  if (btnClear) {
    btnClear.addEventListener('click', () => {
      chatHistory = [];
      const msgs = document.getElementById('messages');
      if (msgs) msgs.innerHTML = '';
      if (list) list.innerHTML = '';
      const panel = document.getElementById('history-panel');
      if (panel) panel.style.display = 'none';
      const btn = document.getElementById('btn-history');
      if (btn) btn.textContent = '🕘 Show History';
      clearHistoryStorage();
    });
  }

  // When session-id changes, switch history context
  if (sessInput) {
    sessInput.addEventListener('change', () => {
      // Ensure a valid session id exists
      let val = (sessInput.value || '').trim();
      if (!val) {
        val = ensureSessionId();
        sessInput.value = val;
      }
      loadHistoryFromStorage();
      renderChatFromHistory();
      if (panel && panel.style.display !== 'none') {
        renderHistoryList();
      }
    });
  }
});

async function refreshMetaStatus() {
  try {
  const loc = window.location;
  const isServedByBackend = loc.port === '8000' || loc.pathname.startsWith('/static/') || loc.hostname === '127.0.0.1' || loc.hostname === 'localhost';
  const baseUrl = isServedByBackend ? '' : 'http://127.0.0.1:8000';
    const resp = await fetch(`${baseUrl}/settings/metadata`);
    if (!resp.ok) throw new Error(await resp.text());
    const data = await resp.json();
    const badge = document.getElementById('meta-status');
    const toggle = document.getElementById('toggle-meta');
    const dsn = data.dsn_present ? 'PG configured' : 'PG not configured';
    const status = data.effective ? 'ON' : 'OFF';
    if (badge) badge.textContent = `Metadata logging: ${status} (${dsn})`;
    if (toggle) toggle.checked = !!data.effective;
  } catch (e) {
    const badge = document.getElementById('meta-status');
    if (badge) badge.textContent = 'Backend disconnected';
  }
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  statusDiv.textContent = 'Researching...';
  resultDiv.innerHTML = '';
  const query = document.getElementById('query').value;
  // Show typing and add user bubble
  typingIndicator.style.display = 'block';
  addMessageBubble('user', query);
  chatHistory.push({ role: 'user', content: query });
  saveHistoryToStorage();
  const use_llm = document.getElementById('use-llm').checked;
  const max_pages = parseInt(document.getElementById('max-pages').value, 10);
  const language = document.getElementById('language').value;
  const style = document.getElementById('style')?.value || 'balanced';
  const brand_voice = (document.getElementById('brand-voice')?.value || '').trim() || null;
  const user_id = (document.getElementById('user-id')?.value || '').trim() || null;
  let session_id = (document.getElementById('session-id')?.value || '').trim();
  if (!session_id) {
    session_id = ensureSessionId();
    const sessInput = document.getElementById('session-id');
    if (sessInput) sessInput.value = session_id;
  }
  try {
    // Auto-detect backend URL: use relative path if served from FastAPI, else use localhost:8000
  const loc = window.location;
  const isServedByBackend = loc.port === '8000' || loc.pathname.startsWith('/static/') || loc.hostname === '127.0.0.1' || loc.hostname === 'localhost';
  const baseUrl = isServedByBackend ? '' : 'http://127.0.0.1:8000';
    // Prefer streaming endpoint when use_llm is enabled
    if (use_llm) {
      const resp = await fetch(`${baseUrl}/research/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, use_llm, max_pages, language, style, brand_voice, user_id, session_id, history: chatHistory })
      });
      if (!resp.ok || !resp.body) {
        throw new Error(`Streaming failed with status ${resp.status}`);
      }
      // Create an assistant bubble we can append to
      const assistantText = { value: '' };
      const bubble = addMessageBubble('assistant', '');
      const reader = resp.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        // Parse SSE frames split by double newlines
        let idx;
        while ((idx = buffer.indexOf('\n\n')) !== -1) {
          const frame = buffer.slice(0, idx);
          buffer = buffer.slice(idx + 2);
          // Only handle data: lines
          const lines = frame.split('\n');
          for (const line of lines) {
            if (!line.startsWith('data: ')) continue;
            const payload = line.slice(6);
            if (payload === '[DONE]') {
              // Complete
              typingIndicator.style.display = 'none';
              statusDiv.textContent = 'Done.';
              chatHistory.push({ role: 'assistant', content: assistantText.value });
              break;
            }
            // Append token
            assistantText.value += payload;
            bubble.innerHTML = assistantText.value.replace(/\n/g, '<br>');
          }
        }
      }
      typingIndicator.style.display = 'none';
      statusDiv.textContent = 'Done.';
      if (!chatHistory.length || chatHistory[chatHistory.length - 1].role !== 'assistant') {
        chatHistory.push({ role: 'assistant', content: assistantText.value });
      }
      saveHistoryToStorage();
        // Fetch citations and steps in background (non-streaming, no LLM synthesis)
        try {
          const metaResp = await fetch(`${baseUrl}/research`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query, use_llm: false, max_pages, language, style, brand_voice, user_id, session_id, history: chatHistory })
          });
          if (metaResp.ok) {
            const meta = await metaResp.json();
            renderCitationsOnly(meta);
            renderSteps(meta);
          }
        } catch (_) {
          // Silent fail on metadata fetch; chat experience remains intact
        }
    } else {
      const resp = await fetch(`${baseUrl}/research`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, use_llm, max_pages, language, style, brand_voice, user_id, session_id, history: chatHistory })
      });
      if (!resp.ok) {
        const errorText = await resp.text();
        throw new Error(`Backend returned ${resp.status}: ${errorText}`);
      }
      const data = await resp.json();
      statusDiv.textContent = 'Done.';
      typingIndicator.style.display = 'none';
      if (data.answer) {
        addMessageBubble('assistant', data.answer);
        chatHistory.push({ role: 'assistant', content: data.answer });
        saveHistoryToStorage();
      }
      renderResult(data);
      renderSteps(data);
    }
  } catch (err) {
    statusDiv.textContent = '';
    resultDiv.innerHTML = '';
    
    // Better error display with actionable message
    const errorCard = document.createElement('div');
    errorCard.className = 'card';
    errorCard.style.marginTop = '2rem';
    errorCard.style.background = 'linear-gradient(135deg, rgba(255, 82, 82, 0.15), rgba(255, 107, 107, 0.1))';
    errorCard.style.borderLeft = '5px solid #ff5252';
    errorCard.style.padding = '1.5rem';
    
    const isNetworkError = err.message.includes('Failed to fetch') || err.message.includes('NetworkError');
    const errorMessage = isNetworkError 
      ? '⚠️ Cannot connect to backend server. Please start the backend:<br><br><code style="background: rgba(0,0,0,0.1); padding: 0.5rem; border-radius: 8px; display: block; margin: 0.5rem 0;">python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000</code><br>Then refresh this page.'
      : `⚠️ ${err.message}`;
    
    errorCard.innerHTML = `
      <div style="color:#d32f2f; font-size: 1.05rem; font-weight: 600;">
        ${errorMessage}
      </div>
    `;
    resultDiv.appendChild(errorCard);
  }
});

function renderResult(data) {
  if (!data) return;
  resultDiv.innerHTML = '';
  
  // Create card wrapper for result
  const resultCard = document.createElement('div');
  resultCard.className = 'card';
  resultCard.style.marginTop = '2rem';
  resultCard.style.animation = 'resultSlide 0.6s cubic-bezier(0.34, 1.56, 0.64, 1)';
  
  // Show error first if present
  if (data.error) {
    const errorSection = document.createElement('div');
    errorSection.style.background = 'linear-gradient(135deg, rgba(255, 82, 82, 0.15), rgba(255, 107, 107, 0.1))';
    errorSection.style.borderLeft = '5px solid #ff5252';
    errorSection.style.padding = '1.5rem';
    errorSection.style.borderRadius = '14px';
    errorSection.style.marginBottom = '1.5rem';
    errorSection.style.fontSize = '1.05rem';
    errorSection.style.fontWeight = '600';
    errorSection.innerHTML = `
      <div style="color:#d32f2f; display: flex; align-items: center; gap: 0.8rem;">
        <span style="font-size: 1.8rem;">⚠️</span>
        <span>${data.error}</span>
      </div>
    `;
    resultCard.appendChild(errorSection);
  }
  
  if (data.answer) {
    // Format the answer text with better paragraph handling
    const formattedAnswer = data.answer
      .split('\n\n')
      .map(para => `<p style="margin-bottom: 1rem;">${para.replace(/\n/g, '<br>')}</p>`)
      .join('');
    
    resultCard.innerHTML += `
      <div class="answer">
        <div style="font-size: 1.4rem; font-weight: 700; color: #667eea; margin-bottom: 1.2rem; display: flex; align-items: center; gap: 0.6rem;">
          <span>✨</span>
          <span>Research Summary</span>
        </div>
        ${formattedAnswer}
      </div>
    `;
  }
  
  if (data.citations && data.citations.length) {
    resultCard.innerHTML += '<h3>📚 Citations</h3>';
    data.citations.forEach((c, idx) => {
      setTimeout(() => {
        const citationEl = document.createElement('div');
        citationEl.className = 'citation';
        citationEl.style.animation = `resultSlide 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) ${idx * 0.1}s both`;
        
        const snippetHTML = c.snippet ? 
          `<div class="citation-snippet">📝 ${c.snippet}</div>` : '';
        
        citationEl.innerHTML = `
          <div style="display: flex; align-items: flex-start; gap: 0.8rem;">
            <span class="citation-number">${c.id}</span>
            <div style="flex: 1;">
              <span class="citation-title">${c.title}</span>
              <a class="citation-url" href="${c.url}" target="_blank">🔗 ${c.url}</a>
              ${snippetHTML}
            </div>
          </div>
        `;
        resultCard.appendChild(citationEl);
      }, idx * 100);
    });
  }
  
  resultDiv.appendChild(resultCard);
}

  function renderCitationsOnly(data) {
    if (!data || !Array.isArray(data.citations) || !data.citations.length) return;
    // Ensure result panel is visible
    resultDiv.style.display = 'block';
    // Create card wrapper for citations
    const resultCard = document.createElement('div');
    resultCard.className = 'card';
    resultCard.style.marginTop = '1.2rem';
    resultCard.style.animation = 'resultSlide 0.6s cubic-bezier(0.34, 1.56, 0.64, 1)';
    resultCard.innerHTML = '<h3>📚 Citations</h3>';
    data.citations.forEach((c, idx) => {
      const citationEl = document.createElement('div');
      citationEl.className = 'citation';
      citationEl.style.animation = `resultSlide 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) ${idx * 0.1}s both`;
      const snippetHTML = c.snippet ? `<div class="citation-snippet">📝 ${c.snippet}</div>` : '';
      citationEl.innerHTML = `
        <div style="display: flex; align-items: flex-start; gap: 0.8rem;">
          <span class="citation-number">${c.id}</span>
          <div style="flex: 1;">
            <span class="citation-title">${c.title}</span>
            <a class="citation-url" href="${c.url}" target="_blank">🔗 ${c.url}</a>
            ${snippetHTML}
          </div>
        </div>
      `;
      resultCard.appendChild(citationEl);
    });
    resultDiv.appendChild(resultCard);
  }

function addMessageBubble(who, text) {
  if (!messagesDiv) return;
  const wrap = document.createElement('div');
  wrap.className = `chat-bubble ${who}`;
  wrap.style.margin = '0.6rem 0';
  wrap.style.display = 'flex';
  wrap.style.alignItems = 'flex-start';
  if (who === 'user') {
    wrap.style.justifyContent = 'flex-end';
  }
  const bubble = document.createElement('div');
  bubble.style.maxWidth = '78%';
  bubble.style.padding = '0.8rem 1rem';
  bubble.style.borderRadius = '12px';
  bubble.style.boxShadow = '0 6px 18px rgba(0,0,0,0.4)';
  bubble.style.whiteSpace = 'pre-wrap';
  bubble.innerHTML = (text || '').replace(/\n/g, '<br>');
  if (who === 'assistant') {
    bubble.style.background = 'linear-gradient(90deg,#1f2937,#111827)';
    bubble.style.color = '#e6edf3';
    bubble.style.border = '1px solid rgba(255,255,255,0.03)';
  } else {
    bubble.style.background = 'linear-gradient(90deg,#3b82f6,#2563eb)';
    bubble.style.color = '#fff';
  }
  wrap.appendChild(bubble);
  messagesDiv.appendChild(wrap);
  // Scroll to bottom
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
  return bubble; // return bubble so streaming can update it
}

function renderSteps(data) {
  const stepsDiv = document.getElementById('steps');
  stepsDiv.innerHTML = '';
  
  if (Array.isArray(data.steps) && data.steps.length) {
    const stepsCard = document.createElement('div');
    stepsCard.className = 'card';
    stepsCard.style.marginTop = '2rem';
    stepsCard.style.animation = 'resultSlide 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) 0.2s both';
    
    stepsCard.innerHTML = '<h3>⚡ Research Steps</h3>';
    const ul = document.createElement('ul');
    
    data.steps.forEach((s, idx) => {
      setTimeout(() => {
        const li = document.createElement('li');
        li.style.animation = `resultSlide 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) ${idx * 0.1}s both`;
        const plan = s.plan ? 
          `<div style="color: #764ba2; font-size: 0.98rem; margin-top: 0.5rem; font-weight: 500;">💭 Strategy: ${s.plan}</div>` : '';
        li.innerHTML = `
          <strong>Step ${s.step}:</strong> 
          <span style="color: #4a4a4a; font-weight: 500;">${s.evidence_count} pieces of evidence collected</span>
          ${plan}
        `;
        ul.appendChild(li);
      }, idx * 100);
    });
    
    stepsCard.appendChild(ul);
    stepsDiv.appendChild(stepsCard);
  }
}
