/**
 * app.js — MailMind AI Frontend
 * Fetches email data from the FastAPI backend and renders the dashboard.
 */

const API_BASE = 'http://localhost:8000';

const CATEGORY_EMOJIS = {
  internship:     '🎓',
  job:            '💼',
  interview:      '🎯',
  placement:      '🏢',
  deadline:       '⏰',
  coding_contest: '💻',
  college_update: '🏫',
  spam:           '🗑️',
  promotion:      '📢',
  irrelevant:     '❌',
};

let currentFilter = 'all';
let importantOnly = false;
let allEmails = [];

// ─── Init ───────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  init();
});

async function init() {
  await Promise.all([loadStats(), loadEmails(), loadStatus(), loadPollStats()]);
  // Auto-refresh every 30 seconds
  setInterval(() => {
    loadEmails();
    loadStats();
    loadPollStats();
  }, 30_000);
  // Status check every 60 seconds
  setInterval(loadStatus, 60_000);
}

// ─── API Helpers ────────────────────────────────────────
async function apiFetch(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

async function apiPost(path) {
  const res = await fetch(`${API_BASE}${path}`, { method: 'POST' });
  if (!res.ok) throw new Error(`API error ${res.status}`);
  return res.json();
}

// ─── Load Stats ─────────────────────────────────────────
async function loadStats() {
  try {
    const stats = await apiFetch('/stats');
    const by_cat = stats.by_category || {};

    animateNumber('statTotalNum', stats.total || 0);
    animateNumber('statImportantNum', stats.important || 0);
    animateNumber('statInternshipNum', (by_cat.internship || 0) + (by_cat.placement || 0));
    animateNumber('statJobNum', (by_cat.job || 0) + (by_cat.interview || 0));
    animateNumber('statContestNum', by_cat.coding_contest || 0);

    const filtered = (by_cat.spam || 0) + (by_cat.promotion || 0) + (by_cat.irrelevant || 0);
    animateNumber('statFilteredNum', filtered);
  } catch (e) {
    console.warn('Stats load failed:', e);
  }
}

// ─── Load Emails ────────────────────────────────────────
async function loadEmails() {
  showSkeleton(true);
  try {
    const params = new URLSearchParams({ limit: 100 });
    if (currentFilter !== 'all') params.set('category', currentFilter);
    if (importantOnly) params.set('important_only', 'true');

    const data = await apiFetch(`/emails?${params}`);
    allEmails = data.emails || [];
    renderEmails(allEmails);
  } catch (e) {
    console.error('Email load failed:', e);
    showToast('Failed to load emails. Is the backend running?', 'error');
    showSkeleton(false);
    showEmpty(true);
  }
}

// ─── Render Emails ──────────────────────────────────────
function renderEmails(emails) {
  showSkeleton(false);
  const list = document.getElementById('emailList');
  const empty = document.getElementById('emptyState');

  if (!emails || emails.length === 0) {
    list.style.display = 'none';
    empty.style.display = 'flex';
    empty.style.flexDirection = 'column';
    empty.style.alignItems = 'center';
    return;
  }

  empty.style.display = 'none';
  list.style.display = 'flex';
  list.innerHTML = emails.map((email, i) => buildEmailCard(email, i)).join('');
}

function buildEmailCard(email, index) {
  const emoji = CATEGORY_EMOJIS[email.category] || '📧';
  const catClass = `cat-${email.category}`;
  const badgeClass = `badge-${email.category}`;
  const catLabel = email.category.replace(/_/g, ' ');
  const time = formatTime(email.received_at);
  const importantClass = email.is_important ? 'important' : '';
  const notifiedBadge = email.notified
    ? '<span class="notified-badge">✅ Sent to Telegram</span>'
    : '';

  return `
    <div class="email-card ${importantClass}"
         style="animation-delay: ${index * 40}ms"
         onclick="openModal(${email.id})"
         id="email-${email.id}">
      <div class="email-cat-icon ${catClass}">${emoji}</div>
      <div class="email-body">
        <div class="email-meta">
          <span class="email-sender">${escHtml(email.sender || email.sender_email)}</span>
          <span class="badge ${badgeClass}">${catLabel}</span>
          <span class="email-time">${time}</span>
        </div>
        <div class="email-subject">${escHtml(email.subject || '(No subject)')}</div>
        <div class="email-summary">${escHtml(email.summary || email.raw_snippet || '')}</div>
      </div>
      ${notifiedBadge}
    </div>`;
}

// ─── Load Status ────────────────────────────────────────
async function loadStatus() {
  try {
    const status = await apiFetch('/status');
    const dot = document.getElementById('statusDot');
    dot.className = 'status-dot ' + (status.overall === 'healthy' ? 'healthy' : 'degraded');
    dot.title = `Gmail: ${status.services.gmail} | Gemini: ${status.services.gemini} | Telegram: ${status.services.telegram}`;
  } catch (e) {
    const dot = document.getElementById('statusDot');
    dot.className = 'status-dot error';
    dot.title = 'Backend unreachable';
  }
}

// ─── Load Poll Stats ────────────────────────────────────
async function loadPollStats() {
  try {
    const stats = await apiFetch('/poll-stats');
    const indicator = document.getElementById('pollIndicator');
    const text = document.getElementById('pollText');

    indicator.className = 'poll-indicator ' + (stats.status || 'idle');

    if (stats.last_run) {
      const ago = timeAgo(stats.last_run);
      const processed = stats.emails_processed || 0;
      const notified = stats.emails_notified || 0;
      text.textContent = `Last sync ${ago} — ${processed} emails processed, ${notified} notifications sent`;
    } else {
      text.textContent = 'No sync yet. Click "Sync Now" to start.';
    }

    if (stats.error) {
      text.textContent += ` ⚠️ ${stats.error}`;
    }
  } catch (e) {
    document.getElementById('pollText').textContent = 'Could not reach backend.';
  }
}

// ─── Trigger Poll ───────────────────────────────────────
async function triggerPoll() {
  const btn = document.getElementById('triggerBtn');
  btn.classList.add('loading');
  btn.disabled = true;
  showToast('Syncing your inbox...', 'info');

  try {
    const result = await apiPost('/trigger');
    const { emails_fetched, emails_processed, emails_notified } = result.result || {};
    showToast(
      `✅ Sync complete! Fetched ${emails_fetched}, processed ${emails_processed}, notified ${emails_notified}`,
      'success'
    );
    await Promise.all([loadEmails(), loadStats(), loadPollStats()]);
  } catch (e) {
    showToast('Sync failed. Check if backend is running.', 'error');
  } finally {
    btn.classList.remove('loading');
    btn.disabled = false;
  }
}

// ─── Filter Emails ──────────────────────────────────────
function filterEmails(category) {
  currentFilter = category;

  // Update nav buttons
  document.querySelectorAll('.nav-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.filter === category);
  });

  loadEmails();
}

function toggleImportantOnly() {
  importantOnly = document.getElementById('importantOnly').checked;
  loadEmails();
}

// ─── Modal ──────────────────────────────────────────────
async function openModal(emailId) {
  try {
    const email = await apiFetch(`/emails/${emailId}`);
    const overlay = document.getElementById('modalOverlay');
    const body = document.getElementById('modalBody');

    const emoji = CATEGORY_EMOJIS[email.category] || '📧';
    const catLabel = email.category.replace(/_/g, ' ');
    const time = formatTime(email.received_at);

    let detailsHtml = '';
    // We don't store key_details in DB currently — show snippet fallback
    if (email.raw_snippet) {
      detailsHtml = `
        <p class="modal-section-label">Original Snippet</p>
        <div class="modal-summary" style="font-size:12px; color:var(--text-muted);">
          ${escHtml(email.raw_snippet)}
        </div>`;
    }

    body.innerHTML = `
      <div class="modal-header">
        <div class="modal-cat-icon cat-${email.category}">${emoji}</div>
        <div class="modal-title-area">
          <div class="modal-category">${catLabel} ${email.is_important ? '⭐' : ''}</div>
          <div class="modal-subject">${escHtml(email.subject || '(No subject)')}</div>
          <div class="modal-from">From: ${escHtml(email.sender || '')} &lt;${escHtml(email.sender_email || '')}&gt;</div>
        </div>
      </div>

      <div style="font-size:12px; color:var(--text-muted); margin-bottom:16px; font-family:var(--font-mono);">
        Received: ${time} · Processed: ${formatTime(email.processed_at)}
        ${email.notified ? ' · <span style="color:var(--emerald)">✅ Telegram sent</span>' : ''}
      </div>

      <p class="modal-section-label">AI Summary</p>
      <div class="modal-summary">${escHtml(email.summary || 'No summary available.')}</div>

      ${detailsHtml}
    `;

    overlay.classList.add('open');
  } catch (e) {
    showToast('Could not load email details.', 'error');
  }
}

function closeModal() {
  document.getElementById('modalOverlay').classList.remove('open');
}

// ─── Toast ──────────────────────────────────────────────
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  const icons = { success: '✅', error: '❌', info: 'ℹ️' };
  toast.innerHTML = `<span>${icons[type] || ''}</span><span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3500);
}

// ─── Helpers ────────────────────────────────────────────
function showSkeleton(show) {
  document.getElementById('skeletonList').style.display = show ? 'flex' : 'none';
  if (show) {
    document.getElementById('emailList').style.display = 'none';
    document.getElementById('emptyState').style.display = 'none';
  }
}

function showEmpty(show) {
  document.getElementById('emptyState').style.display = show ? 'block' : 'none';
}

function escHtml(str) {
  if (!str) return '';
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (isNaN(d)) return '—';
  const now = new Date();
  const diffMs = now - d;
  const diffDays = Math.floor(diffMs / 86_400_000);

  if (diffDays === 0) {
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } else if (diffDays === 1) {
    return 'Yesterday';
  } else if (diffDays < 7) {
    return `${diffDays}d ago`;
  } else {
    return d.toLocaleDateString([], { month: 'short', day: 'numeric' });
  }
}

function timeAgo(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  const diffMs = Date.now() - d;
  const diffMin = Math.floor(diffMs / 60_000);
  if (diffMin < 1) return 'just now';
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffH = Math.floor(diffMin / 60);
  if (diffH < 24) return `${diffH}h ago`;
  return `${Math.floor(diffH / 24)}d ago`;
}

function animateNumber(id, target) {
  const el = document.getElementById(id);
  if (!el) return;
  const start = parseInt(el.textContent) || 0;
  if (start === target) return;
  const diff = target - start;
  const duration = 600;
  const step = 16;
  const steps = duration / step;
  let current = start;
  const timer = setInterval(() => {
    current += diff / steps;
    el.textContent = Math.round(current);
    if ((diff > 0 && current >= target) || (diff < 0 && current <= target)) {
      el.textContent = target;
      clearInterval(timer);
    }
  }, step);
}
