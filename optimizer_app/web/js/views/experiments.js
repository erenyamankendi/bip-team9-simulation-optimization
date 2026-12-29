import { benchmarkChart, marker, traceChart } from '../charts.js';
import { h } from '../dom.js';
import { label, score, trace } from '../model.js';
import { chartCard, dot, jobBar, jobError, legendItem, stepper, table } from '../parts.js';

export function experimentsView(app) {
  const { t, state, data } = app;
  const running = data.job?.kind === 'search' && data.job.status === 'running' ? data.job : null;
  const shown = running || data.opened || (data.job?.kind === 'search' ? data.job : null);
  return [
    h('div', { class: 'head' }, h('div', {}, h('h1', {}, t('eTitle')), h('p', {}, t('eSub')))),
    h('div', { class: 'cols' }, form(app),
      h('div', { class: 'stack', style: { flex: '3 1 620px' } },
        state.error && h('p', { class: 'note bad', role: 'alert' }, t.error(state.error)),
        shown ? result(app, shown) : h('p', { class: 'note' }, t('eNone')),
        history(app, shown))),
    benchmark(app),
  ];
}

function form(app) {
  const { t, state, data } = app;
  const { info } = data;
  const s = state.search;
  const change = (part) => app.set({ search: { ...s, ...part } });
  const busy = data.job?.status === 'running';
  const locked = s.source === 'recorded';
  const source = info.sources.find((x) => x.id === s.source);
  const method = info.methods.find((m) => m.id === s.method);
  const key = s.source[0].toUpperCase() + s.source.slice(1);
  const repeat = stepper(app, { id: 'repeat', value: s.repeat, min: 1, max: locked ? info.recorded_repeats : info.max_repeats, name: t('eRepeat'), disabled: busy, onchange: (v) => change({ repeat: v }) });
  const weight = Math.round((locked ? info.objective.output_weight : s.output_weight) * 100);
  const chooseSource = (id) => change({ source: id, repeat: id === 'recorded' ? Math.min(s.repeat, info.recorded_repeats) : s.repeat });
  return h('form', { class: 'card stack', style: { flex: '2 1 380px', gap: '20px' }, onsubmit: (e) => { e.preventDefault(); app.startSearch(); } },
    h('div', { class: 'field' }, h('span', {}, t('eSource')),
      h('div', { class: 'seg', role: 'group', 'aria-label': t('eSource') }, info.sources.map((x) => h('button', { type: 'button', id: `src-${x.id}`, disabled: busy || Boolean(x.problem), title: x.problem ? t.error({ code: x.problem }) : null, 'aria-pressed': String(x.id === s.source), onclick: () => chooseSource(x.id) }, t(`src${x.id[0].toUpperCase()}${x.id.slice(1)}`)))),
      h('p', { class: `mute${s.source === 'estimate' ? ' warn' : ''}`, style: s.source === 'estimate' ? { color: 'var(--warn)' } : {} }, t(`src${key}Note`))),
    h('div', { class: 'field' }, h('span', {}, t('eMethod')),
      h('div', { class: 'methods' }, info.methods.map((m) => h('button', { type: 'button', class: 'pick', id: `method-${m.id}`, disabled: busy || m.missing.length > 0, 'aria-pressed': String(m.id === s.method), onclick: () => change({ method: m.id }) },
        h('strong', {}, marker(m.id), t('methods')[m.id]), h('span', {}, m.missing.length ? t('missing', { v: m.missing.join(', ') }) : t('methodNote')[m.id]))))),
    h('div', { class: 'field' }, h('span', {}, t('eBudget')),
      h('div', { class: 'seg', role: 'group', 'aria-label': t('eBudget') }, info.budgets.map((b) => h('button', { type: 'button', id: `budget-${b}`, disabled: busy, 'aria-pressed': String(b === s.budget), onclick: () => change({ budget: b }) }, b)))),
    h('div', { class: 'field' }, h('span', {}, t('eRepeat')), h('div', { class: 'stepper' }, repeat.down, h('output', {}, s.repeat), repeat.up)),
    h('label', { class: 'field' }, h('span', { id: 'weight-text' }, t('eWeight', { a: weight, b: 100 - weight })),
      h('input', { type: 'range', id: 'weight', min: '0', max: '100', step: '5', value: String(weight), disabled: busy || locked,
        oninput: (e) => { document.getElementById('weight-text').textContent = t('eWeight', { a: e.target.value, b: 100 - e.target.value }); },
        onchange: (e) => change({ output_weight: Number(e.target.value) / 100 }) })),
    h('details', { open: state.advanced, ontoggle: (e) => { state.advanced = e.target.open; } }, h('summary', {}, t('eAdvanced')),
      h('div', { class: 'row', style: { gap: '14px', marginTop: '12px' } }, method.parameters.map((p) => h('label', { class: 'field' }, h('span', {}, t('params')[p.name]),
        h('input', { type: 'number', id: `p-${p.name}`, min: String(p.low), max: String(p.high), step: p.is_integer ? '1' : 'any', required: true, disabled: busy || locked,
          value: String(locked ? p.default : s.parameters[method.id]?.[p.name] ?? p.default),
          onchange: (e) => e.target.value !== '' && change({ parameters: { ...s.parameters, [method.id]: { ...s.parameters[method.id], [p.name]: Number(e.target.value) } } }) }))))),
    locked && h('p', { class: 'mute' }, t('eLocked')),
    h('button', { class: 'btn main', id: 'start-search', disabled: busy || Boolean(source.problem) || method.missing.length > 0 }, t('eStart')));
}

function result(app, job) {
  const { t, data } = app;
  const { objective, test_seeds: seeds } = data.info;
  const { request, result: r } = job;
  const estimate = request.source === 'estimate';
  const { runs, answers } = trace(job, objective);
  const latest = r ? r.recommended : job.recommendations.at(-1)?.[1];
  const fact = (name, value, detail) => h('div', {}, h('dt', {}, name), h('dd', {}, value), detail && h('span', { class: 'mute' }, detail));
  const tag = h('span', { class: `pill ${estimate ? 'warn est' : 'good'}` }, estimate ? t('estimated') : t('measured'));
  const facts = r?.test && [
    fact(t('pph'), t.number(r.test.pph, 2), t('vsBase', { v: t.number(r.baseline.pph, 2) })),
    fact(t('wip'), t.number(r.test.wip, 1), t('vsBase', { v: t.number(r.baseline.wip, 1) })),
    fact(t('score'), t.number(r.test.score, 4), t('vsBase', { v: t.number(r.baseline.score, 4) })),
    fact(t('fGain'), t.signed(r.gain.mean, 4), `${t('mCI')}: ${t.number(r.gain.low, 4)} – ${t.number(r.gain.high, 4)}`),
    fact(t('fUsed'), `${r.runs_used} / ${request.budget}`), !estimate && fact(t('fNew'), r.new_runs)];
  return [
    jobBar(app, job), jobError(app, job),
    h('section', { class: 'card stack' },
      h('div', { class: 'cardhead' }, h('div', { class: 'row' }, marker(request.method, 16), h('h2', {}, t('methods')[request.method])), tag),
      h('div', { class: 'cardhead' },
        h('div', {}, h('span', { class: 'mute' }, t('found')), h('div', { class: 'cn', style: { fontSize: '40px', fontWeight: 600, color: 'var(--accent)', lineHeight: 1.1 } }, latest ? label(latest) : '—')),
        job.status === 'done' && latest && h('button', { class: 'btn', id: 'use-answer', onclick: () => { app.choose(latest); app.set({ tab: 0 }); } }, t('load'))),
      facts && [h('span', { class: 'mute' }, `${t('testedOn', { a: seeds[0], b: seeds.at(-1) })}, ${estimate ? t('estShort') : t('measured')}`), h('dl', { class: 'facts' }, facts)],
      r && !r.recommended && h('p', { class: 'note warn' }, t('noAnswer'))),
    runs.length > 0 && chartCard(app, {
      id: 'trace', title: `${t('cTrace')}${estimate ? ` (${t('estShort')})` : ''}`, height: 320, note: t('traceNote'),
      legend: [legendItem(dot('#7D93AB'), t('lgRun')), answers.length > 0 && legendItem(h('span', { style: { width: '18px', height: '3px', background: 'var(--accent)' } }), t('lgAnswer')), r?.test && legendItem(h('span', { style: { width: '18px', borderTop: '2px dotted var(--good)' } }), t('lgTest'))],
      body: (height) => traceChart({ runs, answers, end: r?.test?.score, baseline: r?.baseline?.score, budget: request.budget, height, t }),
    }),
  ];
}

function history(app, shown) {
  const { t, data } = app;
  if (!data.searches.length) return null;
  return h('section', { class: 'card' }, h('h2', { style: { marginBottom: '10px' } }, t('history')), table({
    id: 'history', columns: [{ label: t('started') }, { label: t('eMethod') }, { label: t('eSource') }, { label: t('xRuns'), right: true }, { label: t('setting') }, { label: t('score'), right: true }],
    rows: data.searches.slice(0, 12).map((s) => ({ class: shown?.id === s.id ? 'hit' : '', onclick: () => app.open(s.id), cells: searchCells(t, s) })) }));
}

export function searchCells(t, s) {
  const source = s.request.source;
  return [h('button', { class: 'btn small', id: `open-${s.id}`, style: { border: 0, padding: 0, minHeight: 0, textDecoration: 'underline' } }, s.started.replace('T', ' ')), t('methods')[s.request.method], t(`src${source[0].toUpperCase()}${source.slice(1)}`), s.result.runs_used, s.result.recommended ? label(s.result.recommended) : '—', t.number(s.result.test?.score, 4)];
}

function benchmark(app) {
  const { t, data } = app;
  const names = t('methods');
  return chartCard(app, { id: 'bench', title: t('cBench'), height: 340, note: t('benchNote'), legend: Object.keys(names).map((m) => legendItem(marker(m), names[m])),
    body: (height) => benchmarkChart({ curve: data.benchmark.curve, names, height, t }) });
}
