import { h } from '../dom.js';
import { label, rule98, score } from '../model.js';
import { table } from '../parts.js';

export function tablesView(app) {
  const { t, state } = app;
  const sheet = SHEETS[state.table](app);
  const { key, direction } = state.sort;
  const rows = [...sheet.rows];
  if (key !== null) rows.sort((a, b) => direction * compare(a.values[key], b.values[key]));
  return [
    h('div', { class: 'head' }, h('div', {}, h('h1', {}, t('tTitle')), h('p', {}, t('tSub'))),
      h('button', { class: 'btn', id: 'export', onclick: () => download(sheet, rows) }, t('tExport'))),
    h('section', { class: 'card stack' },
      h('nav', { class: 'tabs', 'aria-label': t('tTitle') }, t('tbTabs').map((name, i) => h('button', { id: `sheet${i}`, 'aria-current': i === state.table ? 'page' : null, onclick: () => app.set({ table: i, sort: { key: null, direction: 1 } }) }, name))),
      h('p', { class: 'mute' }, `${t('tbNotes')[state.table]} ${t('rows', { n: rows.length })}`),
      table({ id: 'sheet', columns: sheet.columns, sort: state.sort, rows: rows.map((r) => ({ class: r.class, onclick: r.onclick, cells: r.values.map((v, i) => sheet.columns[i].text(v)) })),
        onsort: (i) => app.set({ sort: { key: i, direction: key === i ? -direction : 1 } }) })),
  ];
}

const compare = (a, b) => (a === b ? 0 : a === null ? 1 : b === null ? -1 : a > b ? 1 : -1);
const words = (name) => ({ label: name, text: (v) => (v === null ? '—' : String(v)) });

function SETTINGS(app) {
  const { t, data } = app;
  const verdict = rule98(data.tested);
  const n = (name, digits) => ({ label: name, right: true, text: (v) => t.number(v, digits) });
  return { file: 'measured_settings.csv', columns: [words(t('setting')), n(t('pph'), 2), n(t('wip'), 1), n(t('score'), 4), words(t('front')), words(t('rule98'))],
    rows: data.tested.map((r) => ({ class: verdict(r) === 'pick' ? 'pickrow' : '', onclick: () => { app.choose(r.setting); app.set({ tab: 0 }); }, values: [label(r.setting), r.pph, r.wip, score(data.info.objective, r.pph, r.wip), r.front ? t('yes') : t('no'), t(verdict(r))] })) };
}

function RUNS(app) {
  const { t, state, data } = app;
  const n = (name, digits) => ({ label: name, right: true, text: (v) => t.number(v, digits) });
  return { file: 'runs.csv', columns: [words(t('setting')), n(t('seed'), 0), n(t('pph'), 2), n(t('wip'), 1), n(t('score'), 4)],
    rows: data.setting.runs.map(([seed, pph, wip]) => ({ values: [label(state.setting), seed, pph, wip, score(data.info.objective, pph, wip)] })) };
}

function SEARCHES(app) {
  const { t, data } = app;
  const n = (name, digits) => ({ label: name, right: true, text: (v) => t.number(v, digits) });
  return { file: 'searches.csv', columns: [words(t('started')), words(t('eMethod')), words(t('eSource')), n(t('xRuns'), 0), words(t('setting')), n(t('pph'), 2), n(t('wip'), 1), n(t('score'), 4)],
    rows: data.searches.map((s) => ({ onclick: () => { app.open(s.id); app.set({ tab: 2 }); }, values: [s.started.replace('T', ' '), t('methods')[s.request.method], s.result.measured ? t('measured') : t('estShort'), s.result.runs_used, s.result.recommended ? label(s.result.recommended) : null, s.result.test?.pph ?? null, s.result.test?.wip ?? null, s.result.test?.score ?? null] })) };
}

function METHODS(app) {
  const { t, data } = app;
  const n = (name, digits) => ({ label: name, right: true, text: (v) => t.number(v, digits) });
  return { file: 'method_comparison.csv', columns: [n(t('xRuns'), 0), words(t('eMethod')), n(t('score'), 4), n(t('low'), 4), n(t('high'), 4), n(t('vsRandom'), 4), n('p', 3)],
    rows: data.benchmark.curve.map((p) => ({ values: [p.runs, t('methods')[p.method], p.mean, p.low, p.high, p.gain, p.p] })) };
}

const SHEETS = [SETTINGS, RUNS, SEARCHES, METHODS];

function download(sheet, rows) {
  const cell = (v) => (v === null ? '' : `"${String(v).replaceAll('"', '""')}"`);
  const text = [sheet.columns.map((c) => cell(c.label)), ...rows.map((r) => r.values.map(cell))].map((r) => r.join(',')).join('\r\n');
  const link = h('a', { href: URL.createObjectURL(new Blob(['\ufeff', text], { type: 'text/csv' })), download: sheet.file });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
