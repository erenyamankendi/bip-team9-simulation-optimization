// Holds the state, talks to the server and draws the current tab.
import { get, post } from './api.js';
import { h, hideTip, mount } from './dom.js';
import { LANGS, translator } from './i18n.js';
import { experimentsView } from './views/experiments.js';
import { lineView } from './views/line.js';
import { measureView } from './views/measure.js';
import { tablesView } from './views/tables.js';

const VIEWS = [lineView, measureView, experimentsView, tablesView];
const POLL_MS = 400;

const app = {
  state: {
    lang: localStorage.getItem('lang') || 'en', tab: 0, full: null, readme: false, error: null, advanced: false,
    setting: [25, 14, 24, 24, 24], measure: { first: 21, reps: 10, fresh: false }, table: 0, sort: { key: null, direction: 1 },
    search: { source: 'recorded', method: 'mip', budget: 512, repeat: 1, output_weight: 0.7, parameters: {} },
  },
  data: { info: null, tested: [], benchmark: null, setting: null, base: null, searches: [], job: null, opened: null },

  set(part) {
    Object.assign(app.state, part);
    if ('tab' in part) { app.state.full = null; app.state.error = null; scrollTo(0, 0); }
    draw();
  },

  async choose(setting) {
    app.state.setting = setting;
    const answer = await get(`/api/setting?s=${setting.join(',')}`);
    if (app.state.setting !== setting) return; // a newer choice is already on its way
    app.data.setting = answer;
    draw();
  },

  startSearch() {
    const s = app.state.search;
    const own = s.source === 'recorded' ? {} : { output_weight: s.output_weight, parameters: s.parameters[s.method] || {} };
    return start('/api/search', { source: s.source, method: s.method, budget: s.budget, repeat: s.repeat, ...own });
  },

  startMeasurement() {
    const { first, reps, fresh } = app.state.measure;
    return start('/api/measure', { source: 'live', setting: app.state.setting, first_seed: first, replications: reps, fresh });
  },

  async stop() {
    await post('/api/stop');
    app.data.job.stopping = true;
    draw();
  },

  async open(id) {
    app.data.opened = await get(`/api/search?id=${id}`);
    draw();
  },
};

let starting = false;
async function start(path, body) {
  if (starting) return; // a double click must not ask twice
  starting = true;
  app.state.error = null;
  try {
    app.data.job = await post(path, body);
    app.data.opened = null;
    follow();
  } catch (error) {
    app.state.error = error;
  }
  starting = false;
  draw();
}

let timer = null;
function follow() {
  clearTimeout(timer);
  timer = setTimeout(poll, POLL_MS);
}

async function poll() {
  const { job } = app.data;
  try {
    const next = await get(`/api/job?since=${job.runs.length}`);
    app.data.job = { ...next, runs: next.id === job.id ? [...job.runs, ...next.runs] : next.runs };
  } catch (error) {
    app.data.job = { ...job, status: 'failed', error };
    return draw();
  }
  if (app.data.job.status === 'running') follow();
  else await refresh();
  draw();
}

async function refresh() {
  const { data, state } = app;
  [data.info, data.tested, data.searches, data.setting] = await Promise.all([get('/api/info'), get('/api/tested'), get('/api/searches'), get(`/api/setting?s=${state.setting.join(',')}`)]);
}

function draw() {
  const { state, data } = app;
  const t = app.t = translator(state.lang);
  document.documentElement.lang = state.lang;
  hideTip();
  const live = !data.info.sources.find((s) => s.id === 'live').problem;
  mount(document.getElementById('app'), h('div', {},
    h('header', {}, h('div', { class: 'brand' }, 'Team 9'),
      h('nav', { class: 'tabs', 'aria-label': t('sections') }, t('tabs').map((name, i) => h('button', { id: `tab${i}`, 'aria-current': i === state.tab ? 'page' : null, onclick: () => app.set({ tab: i }) }, name))),
      h('div', { class: 'grow' }), h('span', { class: `pill ${live ? 'good' : 'warn'}`, id: 'mode' }, live ? t('connected') : t('offline')),
      h('div', { class: 'seg', role: 'group', 'aria-label': t('language') }, LANGS.map(([code, short, name]) => h('button', { id: `lang-${code}`, lang: code, title: name, 'aria-pressed': String(code === state.lang), onclick: () => { localStorage.setItem('lang', code); app.set({ lang: code }); } }, short)))),
    h('main', {}, VIEWS[state.tab](app))));
}

addEventListener('keydown', (event) => { if (event.key === 'Escape' && app.state.full) app.set({ full: null }); });

async function boot() {
  const { data, state } = app;
  data.benchmark = await get('/api/benchmark');
  await refresh();
  data.base = await get(`/api/setting?s=${data.info.baseline.join(',')}`);
  if (!data.info.sources.find((s) => s.id === 'live').problem) state.search.source = 'live';
  data.job = await get('/api/job');
  if (data.job?.status === 'running') follow();
  draw();
}

boot().catch((error) => { document.getElementById('app').textContent = translator(app.state.lang).error(error); });
