import { h } from '../dom.js';
import { label, same, score, summary } from '../model.js';
import { jobBar, jobError, stepper, table } from '../parts.js';

export function measureView(app) {
  const { t, state, data } = app;
  const { info } = data;
  const live = info.sources.find((s) => s.id === 'live');
  const { first, reps } = state.measure;
  const change = (part) => app.set({ measure: { ...state.measure, ...part } });
  const job = data.job?.kind === 'measure' && same(data.job.request.setting, state.setting) ? data.job : null;
  const busy = data.job?.status === 'running';

  const seeds = Array.from({ length: reps }, (_, i) => first + i);
  const known = new Map(data.setting.runs.map((r) => [r[0], r]));
  job?.runs.forEach((r) => known.set(r[5], [r[5], r[6], r[7]]));
  const rows = seeds.filter((s) => known.has(s)).map((s) => known.get(s));
  const scoreOf = (r) => score(info.objective, r[1], r[2]);
  const stats = [[t('pph'), rows.map((r) => r[1]), 2], [t('wip'), rows.map((r) => r[2]), 1], [t('score'), rows.map(scoreOf), 4]];

  const number = (name, value, min, max, key) => {
    const s = stepper(app, { id: `m-${key}`, value, min, max, name, onchange: (v) => change({ [key]: v }) });
    return h('div', { class: 'field' }, h('span', {}, name), h('div', { class: 'stepper' }, s.down, h('output', {}, value), s.up));
  };
  const picks = [...data.benchmark.reported];
  return [
    h('div', { class: 'head' }, h('div', {}, h('h1', {}, t('mTitle')), h('p', {}, t('mSub'))),
      h('button', { class: 'btn main', id: 'start-measure', disabled: Boolean(live.problem) || busy, onclick: app.startMeasurement }, t('mStart'))),
    live.problem && h('p', { class: 'note warn' }, `${t('mNoLive')} ${t.error({ code: live.problem })}`),
    state.error && h('p', { class: 'note bad', role: 'alert' }, t.error(state.error)),
    data.job?.kind === 'measure' && jobBar(app, data.job),
    job && jobError(app, job),
    job?.status === 'done' && h('p', { class: 'note' }, t('mDone', { n: job.result.new_runs, r: job.result.reused_runs }),
      job.request.fresh && job.result.recorded_before > 0 && ` ${t('mSame', { a: job.result.equal_to_record, b: job.result.recorded_before })}`),
    h('div', { class: 'cols' },
      h('section', { class: 'card stack', style: { flex: '1 1 320px' } }, h('h2', {}, t('mSetup')),
        h('div', { class: 'field' }, h('span', {}, t('setting')), h('div', { class: 'cardhead' }, h('span', { class: 'cn', style: { fontSize: '30px', fontWeight: 600 } }, label(state.setting)), h('button', { class: 'btn small', id: 'edit-line', onclick: () => app.set({ tab: 0 }) }, t('mEdit'))), h('span', { class: 'mute' }, t('settingOrder'))),
        h('div', { class: 'field' }, h('span', {}, t('mPick')), h('div', { class: 'row', style: { gap: '6px' } }, picks.map((p, i) => h('button', { class: 'btn small cn', id: `pick${i}`, title: p.label, 'aria-pressed': String(same(p.setting, state.setting)), onclick: () => app.choose(p.setting) }, label(p.setting))))),
        h('div', { class: 'row', style: { gap: '32px' } }, number(t('mFirst'), first, 1, 999, 'first'), number(t('mReps'), reps, 1, info.max_replications, 'reps')),
        h('p', { class: 'mute' }, t('mSeeds', { a: info.test_seeds[0], b: info.test_seeds.at(-1) })),
        !live.problem && h('label', { class: 'row' }, h('input', { type: 'checkbox', id: 'fresh', checked: state.measure.fresh, onchange: (e) => change({ fresh: e.target.checked }) }), t('mFresh')),
        h('p', { class: 'mute' }, `${t('mModel')}. .Models.Model_Step_opt, ${info.shown_model}`)),
      h('section', { class: 'stack', style: { flex: '3 1 620px' } },
        h('div', { class: 'card' }, h('div', { class: 'cells cn' }, seeds.map((s) => h('span', { class: known.has(s) ? 'on' : null, title: known.has(s) ? t('measured') : t('mTodo') }, s))),
          h('ul', { class: 'legend' }, h('li', {}, h('span', { style: { width: '12px', height: '12px', borderRadius: '2px', background: 'var(--good)' } }), t('measured')), h('li', {}, h('span', { style: { width: '12px', height: '12px', borderRadius: '2px', border: '1px dashed #5E7690' } }), t('mTodo')))),
        h('div', { class: 'tiles' }, stats.map(([name, values, digits]) => {
          const s = summary(values);
          return h('div', { class: 'card tile' }, h('span', { class: 'mute' }, name), h('div', { class: 'v' }, t.number(s.mean, digits), h('span', { style: { fontSize: '18px', color: 'var(--mute)' } }, ` ± ${t.number(s.sd, digits)}`)), h('p', { class: 'mute' }, `${t('mCI')}: ${Number.isFinite(s.low) ? `${t.number(s.low, digits)} – ${t.number(s.high, digits)}` : '—'}`));
        })),
        h('div', { class: 'card' }, h('h2', { style: { marginBottom: '10px' } }, t('mTable')),
          rows.length ? table({ id: 'm-table', columns: [{ label: t('seed') }, { label: t('pph'), right: true }, { label: t('wip'), right: true }, { label: t('score'), right: true }],
            rows: rows.map((r) => ({ cells: [r[0], t.number(r[1], 2), t.number(r[2], 1), t.number(scoreOf(r), 4)] })) }) : h('p', { class: 'note' }, t('mEmpty')),
          h('p', { class: 'mute', style: { marginTop: '12px' } }, `${t('score')} = ${t('scoreFormula')}`)))),
  ];
}
