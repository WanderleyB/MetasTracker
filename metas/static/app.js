/* ── State ──────────────────────────────────────────────────── */
const today = new Date();
const state = {
  year: today.getFullYear(),
  month: today.getMonth() + 1,
  goals: [],
  selectedId: null,
};

const MONTHS = [
  '', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
  'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
];

const todayStr = today.toISOString().split('T')[0];

/* ── API helpers ────────────────────────────────────────────── */
async function api(method, path, body) {
  const opts = { method, headers: {} };
  if (body) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(path, opts);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

/* ── Load & Render ──────────────────────────────────────────── */
async function loadGoals() {
  state.goals = await api('GET', `/api/goals?year=${state.year}&month=${state.month}`);

  // Keep selection valid
  if (state.goals.length > 0) {
    const still = state.goals.find(g => g.id === state.selectedId);
    if (!still) state.selectedId = state.goals[0].id;
  } else {
    state.selectedId = null;
  }

  renderSidebar();
  renderMain();
}

function renderSidebar() {
  document.getElementById('month-label').textContent = `${MONTHS[state.month]} ${state.year}`;

  const list = document.getElementById('goals-list');
  if (state.goals.length === 0) {
    list.innerHTML = '<div class="empty-sidebar">Nenhuma meta neste mês.<br>Clique em <strong>+ Nova Meta</strong>.</div>';
    return;
  }

  list.innerHTML = state.goals.map(g => {
    const rate = g.completion_rate;
    const color = rate >= 80 ? 'var(--green)' : rate >= 50 ? 'var(--yellow)' : 'var(--red)';
    const isActive = g.id === state.selectedId;
    const streakHtml = g.streak > 1
      ? `<div class="streak-badge">🔥 ${g.streak} dias</div>`
      : '';

    return `
      <div class="goal-card ${isActive ? 'active' : ''}" onclick="selectGoal(${g.id})">
        <div class="goal-card-name" title="${g.name}">${g.name}</div>
        <div class="goal-card-sub">${g.target_label} ${g.frequency}</div>
        <div class="progress-bar-wrap">
          <div class="progress-bar-fill" style="width:${rate}%;background:${color}"></div>
        </div>
        <div class="progress-info">
          <span class="progress-pct" style="color:${color}">${Math.round(rate)}%</span>
          <span class="progress-days">${g.completed_days}/${g.total_days} dias</span>
        </div>
        ${streakHtml}
      </div>`;
  }).join('');
}

function renderMain() {
  const panel = document.getElementById('main-panel');

  if (!state.selectedId || state.goals.length === 0) {
    panel.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">📋</div>
        <p>Nenhuma meta cadastrada para este período.</p>
        <button class="btn-primary" onclick="openModal()">+ Nova Meta</button>
      </div>`;
    return;
  }

  const goal = state.goals.find(g => g.id === state.selectedId);
  if (!goal) return;

  const rate = goal.completion_rate;
  const rateClass = rate >= 80 ? 'green' : rate >= 50 ? 'yellow' : 'red';
  const streakChip = goal.streak > 1
    ? `<div class="stat-chip streak">🔥 ${goal.streak} dias seguidos</div>`
    : '';

  panel.innerHTML = `
    <div class="cal-header">
      <div>
        <div class="cal-title">${goal.name}</div>
        <div class="cal-subtitle">${goal.target_label} · ${goal.frequency} · ${MONTHS[goal.month]} ${goal.year}</div>
        <div class="cal-stats">
          <div class="stat-chip ${rateClass}">${Math.round(rate)}% concluído</div>
          <div class="stat-chip ${rateClass}">${goal.completed_days} de ${goal.total_days} dias</div>
          ${streakChip}
        </div>
      </div>
      <button class="btn-danger" onclick="deleteGoal(${goal.id})">🗑 Remover meta</button>
    </div>

    <div class="weekdays">
      ${['Seg','Ter','Qua','Qui','Sex','Sáb','Dom']
          .map(d => `<div class="weekday-label">${d}</div>`).join('')}
    </div>
    <div class="calendar-grid" id="cal-grid"></div>`;

  buildCalendarGrid(goal);
}

function buildCalendarGrid(goal) {
  const grid = document.getElementById('cal-grid');
  const firstDay = new Date(goal.year, goal.month - 1, 1);
  const daysInMonth = new Date(goal.year, goal.month, 0).getDate();

  // Monday-first: Sun=0 becomes index 6
  let startDow = (firstDay.getDay() + 6) % 7;

  let html = '';

  // Empty cells
  for (let i = 0; i < startDow; i++) {
    html += '<div class="day-cell empty"></div>';
  }

  for (let day = 1; day <= daysInMonth; day++) {
    const mm = String(goal.month).padStart(2, '0');
    const dd = String(day).padStart(2, '0');
    const dateStr = `${goal.year}-${mm}-${dd}`;

    const done = goal.check_ins[dateStr] === true;
    const isFuture = dateStr > todayStr;
    const isToday = dateStr === todayStr;

    let cls = 'day-cell';
    if (isFuture) {
      cls += ' future';
    } else {
      cls += done ? ' done' : ' missed';
      cls += ' clickable';
    }
    if (isToday) cls += ' today';

    const click = isFuture ? '' : `onclick="toggleCheckin(${goal.id},'${dateStr}')"`;
    const title = `title="${dateStr}${isToday ? ' (hoje)' : ''}"`;
    html += `<div class="${cls}" ${click} ${title}>${day}</div>`;
  }

  grid.innerHTML = html;
}

/* ── Actions ────────────────────────────────────────────────── */
function selectGoal(id) {
  state.selectedId = id;
  renderSidebar();
  renderMain();
}

async function toggleCheckin(goalId, dateStr) {
  try {
    await api('POST', '/api/checkin', { goal_id: goalId, date: dateStr });
    await loadGoals();
    const goal = state.goals.find(g => g.id === goalId);
    const done = goal?.check_ins?.[dateStr];
    showToast(done ? '✓ Check-in registrado!' : '✗ Check-in removido', done ? 'success' : 'warning');
  } catch (e) {
    showToast('Erro ao registrar check-in', 'error');
  }
}

async function deleteGoal(goalId) {
  const goal = state.goals.find(g => g.id === goalId);
  if (!goal) return;
  if (!confirm(`Remover a meta "${goal.name}"?\nTodos os check-ins serão apagados.`)) return;
  await api('DELETE', `/api/goals/${goalId}`);
  state.selectedId = null;
  await loadGoals();
  showToast('Meta removida.', 'warning');
}

/* ── Month navigation ───────────────────────────────────────── */
document.getElementById('btn-prev').addEventListener('click', () => {
  if (state.month === 1) { state.month = 12; state.year--; }
  else state.month--;
  loadGoals();
});

document.getElementById('btn-next').addEventListener('click', () => {
  if (state.month === 12) { state.month = 1; state.year++; }
  else state.month++;
  loadGoals();
});

/* ── Modal: Nova Meta ───────────────────────────────────────── */
function openModal() {
  // Pre-fill month/year selects with current state
  document.getElementById('inp-year').value = state.year;
  document.getElementById('sel-month').value = state.month;
  document.getElementById('form-error').textContent = '';
  document.getElementById('modal-form').reset();
  // Re-set after reset
  document.getElementById('inp-year').value = state.year;
  document.getElementById('sel-month').value = state.month;

  const overlay = document.getElementById('modal-overlay');
  overlay.classList.add('open');
  document.getElementById('inp-name').focus();
}

function closeModal() {
  document.getElementById('modal-overlay').classList.remove('open');
}

// Populate month select
(function populateMonthSelect() {
  const sel = document.getElementById('sel-month');
  MONTHS.slice(1).forEach((name, i) => {
    const opt = document.createElement('option');
    opt.value = i + 1;
    opt.textContent = name;
    sel.appendChild(opt);
  });
})();

document.getElementById('btn-open-modal').addEventListener('click', openModal);
document.getElementById('btn-close-modal').addEventListener('click', closeModal);
document.getElementById('btn-cancel').addEventListener('click', closeModal);

document.getElementById('modal-overlay').addEventListener('click', e => {
  if (e.target === e.currentTarget) closeModal();
});

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeModal();
});

document.getElementById('modal-form').addEventListener('submit', async e => {
  e.preventDefault();
  const errEl = document.getElementById('form-error');
  errEl.textContent = '';

  const name = document.getElementById('inp-name').value.trim();
  const desc = document.getElementById('inp-desc').value.trim();
  const valueStr = document.getElementById('inp-value').value.trim();
  const unit = document.getElementById('sel-unit').value;
  const month = parseInt(document.getElementById('sel-month').value, 10);
  const year = parseInt(document.getElementById('inp-year').value, 10);

  if (!name) { errEl.textContent = 'Nome é obrigatório.'; return; }
  const value = parseFloat(valueStr.replace(',', '.'));
  if (!valueStr || isNaN(value) || value <= 0) {
    errEl.textContent = 'Informe uma quantidade válida.';
    return;
  }

  try {
    const created = await api('POST', '/api/goals', { name, description: desc, target_value: value, unit, year, month });
    state.year = year;
    state.month = month;
    state.selectedId = created.id;
    closeModal();
    await loadGoals();
    showToast(`Meta "${created.name}" criada!`, 'success');
  } catch {
    errEl.textContent = 'Erro ao criar meta. Tente novamente.';
  }
});

/* ── Toast ──────────────────────────────────────────────────── */
let toastTimer = null;
function showToast(msg, type = 'success') {
  const toast = document.getElementById('toast');
  toast.textContent = msg;
  toast.className = `toast ${type} show`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 3000);
}

/* ── Init ───────────────────────────────────────────────────── */
loadGoals();
