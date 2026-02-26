/**
 * Agentic Infra — GitHub Pages main script
 * Handles: i18n, theme toggle, scroll animations, dynamic rendering
 */

let i18nData = {};
let currentLang = 'en';

/* ── Bootstrap ── */
document.addEventListener('DOMContentLoaded', async () => {
  const savedLang = localStorage.getItem('lang') || 'en';
  const savedTheme = localStorage.getItem('theme') || 'dark';

  applyTheme(savedTheme);
  await loadLang(savedLang);
  initScrollAnimations();
});

/* ── Theme ── */
function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  const btn = document.getElementById('themeBtn');
  if (btn) btn.textContent = theme === 'dark' ? '🌙' : '☀️';
}

function toggleTheme() {
  const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  applyTheme(next);
  localStorage.setItem('theme', next);
}

/* ── i18n ── */
async function loadLang(lang) {
  try {
    const res = await fetch(`i18n/${lang}.json`);
    if (!res.ok) throw new Error(res.statusText);
    i18nData = await res.json();
    currentLang = lang;
    document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
    const langBtn = document.querySelector('.lang-btn');
    if (langBtn) langBtn.textContent = lang === 'en' ? 'EN' : '中文';
    localStorage.setItem('lang', lang);
    render();
  } catch (e) {
    console.error('Failed to load language file:', e);
  }
}

function toggleLang() {
  loadLang(currentLang === 'en' ? 'zh' : 'en');
}

function t(path) {
  return path.split('.').reduce((o, k) => o && o[k], i18nData) || path;
}

/* ── Dynamic Rendering ── */
function render() {
  renderNav();
  renderHero();
  renderFeatures();
  renderArchitecture();
  renderAgents();
  renderMCP();
  renderSkills();
  renderWorkflows();
  renderTech();
  renderCTA();
  renderDeveloper();
  initScrollAnimations();
}

function renderNav() {
  document.getElementById('navFeatures').textContent = t('nav.features');
  document.getElementById('navArch').textContent = t('nav.architecture');
  document.getElementById('navAgents').textContent = t('nav.agents');
  document.getElementById('navMcp').textContent = t('nav.mcp');
  document.getElementById('navSkills').textContent = t('nav.skills');
  document.getElementById('navDev').textContent = t('nav.developer');
}

function renderHero() {
  const $ = id => document.getElementById(id);
  $('heroBadge').textContent = t('hero.badge');
  $('heroTitle1').textContent = t('hero.title_1');
  $('heroTitle2').textContent = t('hero.title_2');
  $('heroSub').textContent = t('hero.subtitle');
  $('heroCta1').textContent = t('hero.cta_primary');
  $('heroCta2').textContent = t('hero.cta_secondary');
  $('statTools').textContent = t('hero.stat_tools');
  $('statServers').textContent = t('hero.stat_servers');
  $('statAgents').textContent = t('hero.stat_agents');
  $('statSkills').textContent = t('hero.stat_skills');
}

function renderFeatures() {
  document.getElementById('featLabel').textContent = t('features.label');
  document.getElementById('featTitle').textContent = t('features.title');
  document.getElementById('featDesc').textContent = t('features.desc');

  const items = t('features.items');
  const grid = document.getElementById('featGrid');
  grid.innerHTML = items.map((f, i) => `
    <div class="feature-card f${i + 1} anim${i > 0 ? ' d' + i : ''}">
      <div class="icon">${f.icon}</div>
      <h3>${f.title}</h3>
      <p>${f.desc}</p>
    </div>
  `).join('');
}

function renderArchitecture() {
  document.getElementById('archLabel').textContent = t('architecture.label');
  document.getElementById('archTitle').textContent = t('architecture.title');
  document.getElementById('archDesc').textContent = t('architecture.desc');
}

function renderAgents() {
  document.getElementById('agentLabel').textContent = t('agents.label');
  document.getElementById('agentTitle').textContent = t('agents.title');
  document.getElementById('agentDesc').textContent = t('agents.desc');

  const items = t('agents.items');
  const grid = document.getElementById('agentGrid');
  grid.innerHTML = items.map((a, i) => `
    <div class="agent-card anim${i > 0 ? ' d' + i : ''}">
      <div class="avatar" style="background:${a.color}12;color:${a.color}">${a.emoji}</div>
      <div class="info">
        <h4>${a.name}</h4>
        <span class="model">${a.model}</span>
        <p>${a.desc}</p>
        <div class="tools">${a.tools.map(t => `<span>${t}</span>`).join('')}</div>
      </div>
    </div>
  `).join('');
}

function renderMCP() {
  document.getElementById('mcpLabel').textContent = t('mcp.label');
  document.getElementById('mcpTitle').textContent = t('mcp.title');
  document.getElementById('mcpDesc').textContent = t('mcp.desc');

  document.getElementById('thServer').textContent = t('mcp.th_server');
  document.getElementById('thPort').textContent = t('mcp.th_port');
  document.getElementById('thTools').textContent = t('mcp.th_tools');
  document.getElementById('thDescr').textContent = t('mcp.th_desc');

  const servers = t('mcp.servers');
  const tbody = document.getElementById('mcpBody');
  tbody.innerHTML = servers.map(s => `
    <tr>
      <td class="name">${s.name}</td>
      <td class="port">${s.port}</td>
      <td class="count">${s.count}</td>
      <td>${s.desc}</td>
    </tr>
  `).join('');
}

function renderSkills() {
  document.getElementById('skillLabel').textContent = t('skills.label');
  document.getElementById('skillTitle').textContent = t('skills.title');
  document.getElementById('skillDesc').textContent = t('skills.desc');
  document.getElementById('skillStep1').textContent = t('skills.step_1');
  document.getElementById('skillStep2').textContent = t('skills.step_2');
  document.getElementById('skillStep3').textContent = t('skills.step_3');
}

function renderWorkflows() {
  document.getElementById('wfLabel').textContent = t('workflows.label');
  document.getElementById('wfTitle').textContent = t('workflows.title');
  document.getElementById('wfDesc').textContent = t('workflows.desc');

  renderWfCard('wfBootstrap', t('workflows.bootstrap'));
  renderWfCard('wfK3s', t('workflows.k3s'));
}

function renderWfCard(containerId, wf) {
  const el = document.getElementById(containerId);
  const titleEl = el.querySelector('.wf-title');
  const stepsEl = el.querySelector('.wf-steps');

  titleEl.childNodes[0].textContent = wf.title + ' ';

  stepsEl.innerHTML = wf.steps.map((step, i) => {
    let html = `<div class="wf-step"><div class="node">${step}</div>`;
    if (wf.approvals[i]) html += '<div class="approval">⚠ approval</div>';
    html += '</div>';
    if (i < wf.steps.length - 1) html += '<span class="wf-arrow">→</span>';
    return html;
  }).join('');
}

function renderTech() {
  document.getElementById('techLabel').textContent = t('tech.label');
  document.getElementById('techTitle').textContent = t('tech.title');
  document.getElementById('techDesc').textContent = t('tech.desc');

  const items = t('tech.items');
  const grid = document.getElementById('techGrid');
  grid.innerHTML = items.map(i =>
    `<div class="tech-item"><span class="layer">${i.layer}</span><span class="tech">${i.tech}</span></div>`
  ).join('');
}

function renderCTA() {
  document.getElementById('ctaTitle').textContent = t('cta.title');
  document.getElementById('ctaDesc').textContent = t('cta.desc');
  document.getElementById('ctaBtn1').textContent = t('cta.btn_primary');
  document.getElementById('ctaBtn2').textContent = t('cta.btn_secondary');
}

function renderDeveloper() {
  const dev = i18nData.developer;
  if (!dev) return;

  document.getElementById('devLabel').textContent = dev.label;
  document.getElementById('devTitle').textContent = dev.title;

  const card = document.getElementById('devCard');
  card.innerHTML = `
    <div class="dev-avatar">👨‍💻</div>
    <div class="dev-name">${dev.name}</div>
    <div class="dev-role">${dev.role}</div>
    <p class="dev-bio">${dev.bio}</p>
    <div class="dev-highlights">
      ${dev.highlights.map(h => `<span class="tag">${h.icon} ${h.text}</span>`).join('')}
    </div>
    <div class="dev-links">
      <a href="mailto:${dev.email}">✉️ ${dev.email}</a>
      <a href="${dev.github}" target="_blank">
        <svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.477 2 2 6.477 2 12c0 4.42 2.865 8.166 6.839 9.489.5.092.682-.217.682-.482 0-.237-.008-.866-.013-1.7-2.782.604-3.369-1.341-3.369-1.341-.454-1.155-1.11-1.462-1.11-1.462-.908-.62.069-.608.069-.608 1.003.07 1.531 1.03 1.531 1.03.892 1.529 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.11-4.555-4.943 0-1.091.39-1.984 1.029-2.683-.103-.253-.446-1.27.098-2.647 0 0 .84-.269 2.75 1.025A9.578 9.578 0 0112 6.836c.85.004 1.705.115 2.504.337 1.909-1.294 2.747-1.025 2.747-1.025.546 1.377.203 2.394.1 2.647.64.699 1.028 1.592 1.028 2.683 0 3.842-2.339 4.687-4.566 4.935.359.309.678.919.678 1.852 0 1.336-.012 2.415-.012 2.743 0 .267.18.578.688.48C19.138 20.163 22 16.418 22 12c0-5.523-4.477-10-10-10z"/></svg>
        GitHub
      </a>
    </div>
  `;
}

/* ── Scroll Animations ── */
function initScrollAnimations() {
  const observer = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.style.animationPlayState = 'running';
        observer.unobserve(e.target);
      }
    });
  }, { threshold: 0.12 });

  document.querySelectorAll('.anim').forEach(el => {
    el.style.animationPlayState = 'paused';
    observer.observe(el);
  });
}
