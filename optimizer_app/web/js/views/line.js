import { effectChart, paretoChart, seedChart } from '../charts.js';
import { h } from '../dom.js';
import { label, LABELS, NAMES, readmeScore, same, score } from '../model.js';
import { chartCard, dot, legendItem, ring, stepper } from '../parts.js';

const STATE_COLORS = ['#3DDC97', '#FFD166', '#FF8A3D', '#FF5C7A', '#5E7690'];
// One saved Plant Simulation run of the base setting: working, setup, blocked, failed, waiting (%).
const STATES = [['M4', '60 s', [39.9, 8.0, 15.8, 10.7, 25.6]], ['M5', '70 s', [46.5, 8.0, 8.5, 8.0, 29.0]], ['M6', '80 s', [53.1, 8.0, 0, 8.9, 30.0]]];

export function lineView(app) {
  const { t, state, data } = app;
  const { setting } = state;
  const now = data.setting;
  const measured = now.measured;
  const shown = measured || now.predicted;
  return [
    h('div', { class: 'head' },
      h('div', {},
        h('div', { class: 'title' }, h('h1', {}, t('lineTitle')),
          h('span', { class: `pill ${measured ? (measured.on_test_seeds ? 'good' : 'warn') : 'warn est'}` }, h('span', { class: 'cn', style: { color: 'var(--ink)' } }, label(setting)),
            measured ? (measured.on_test_seeds ? `${t('measured')}, ${t('runsN', { n: measured.runs })}` : t('fewRuns', { n: measured.runs })) : t('estimated'))),
        h('p', {}, t('lineSub'))),
      h('div', { class: 'row' },
        h('button', { class: 'btn', id: 'reset', onclick: () => app.choose(data.info.baseline) }, t('reset')),
        h('button', { class: 'btn main', id: 'go-measure', onclick: () => app.set({ tab: 1, full: null }) }, t('goMeasure')))),
    schematic(app, shown, !measured),
    tiles(app, measured, now.predicted),
    paretoRow(app, shown, !measured),
    effects(app),
    h('div', { class: 'cols' }, seeds(app), states(app)),
  ];
}

function decision(app, index) {
  const { state, data } = app;
  const levels = data.info.space[index];
  const step = levels[1] - levels[0];
  const value = state.setting[index];
  const { down, up } = stepper(app, { id: `s${index}`, value, step, min: levels[0], max: levels.at(-1), name: LABELS[index],
    
    // Counted from the newest value, so fast clicks add up while an answer is still on its way.
    onchange: (v) => app.choose(app.state.setting.with(index, Math.min(levels.at(-1), Math.max(levels[0], app.state.setting[index] + v - value)))) });
  return { value, down, up, share: 100 * value / levels.at(-1) };
}

function buffer(app, index) {
  const d = decision(app, index);
  return h('div', { class: 'buf' }, h('span', { class: 'mute cn' }, LABELS[index]),
    h('div', { class: 'tank' }, h('i', { style: { height: `${d.share}%` } })), h('b', {}, d.value), h('div', { class: 'row', style: { gap: '4px' } }, d.down, d.up));
}

function schematic(app, shown, estimate) {
  const { t } = app;
  const wire = () => h('div', { class: 'wire' });
  const machine = (name, time, extra) => h('div', { class: `st${extra ? ' bottle' : ''}`, style: { width: '104px' } }, h('b', {}, name), h('span', {}, time), extra && h('em', {}, extra));
  const lot = decision(app, 0);
  const box = (border) => h('span', { style: { width: '14px', height: '14px', borderRadius: '2px', border } });
  const lane = (n) => h('div', { class: 'row', style: { gap: '8px', flexWrap: 'nowrap' } },
    h('span', { class: 'mute' }, `C3${n}`), h('div', { class: 'st', style: { padding: '6px 10px', width: '100px', display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' } }, h('b', {}, `M3${n}`), h('span', {}, '180 s')),
    h('div', { class: 'fix cn' }, `B3${n}`));
  const tail = STATES.flatMap(([name, time], i) => [wire(),
    h('div', { class: 'st', style: { width: '160px' } }, h('div', { class: 'cardhead' }, h('b', {}, name), h('span', {}, time)), h('span', {}, t('setupNote'))),
    i < 2 && [wire(), buffer(app, 3 + i)]]);
  return h('section', { class: 'card line', id: 'line', 'data-scroll': '', 'aria-label': t('frame') },
    h('div', { class: 'cardhead', style: { marginBottom: '18px' } }, h('h2', {}, t('frame')),
      h('ul', { class: 'legend', style: { margin: 0 } }, legendItem(box('1px solid var(--accent)'), t('lgDecision')), legendItem(box('1px dashed #5E7690'), t('lgFixed')), legendItem(box('2px solid var(--bottle)'), t('bottle')))),
    h('div', { class: 'flow' },
      h('div', { class: 'st', style: { width: '160px', borderColor: 'var(--accent)' } }, h('span', {}, t('source')),
        h('div', { class: 'row', style: { alignItems: 'baseline', gap: '8px' } }, h('span', { class: 'cn', style: { fontSize: '40px', fontWeight: 600, color: 'var(--ink)', lineHeight: 1.1 } }, lot.value), h('span', {}, t('perLot'))),
        h('div', { class: 'row', style: { gap: '6px', margin: '6px 0' } }, lot.down, lot.up),
        h('div', { class: 'row', style: { gap: '4px' } }, dot('#E5484D'), dot('#30A46C'), dot('#3E63DD'), h('span', {}, t('mix')))),
      wire(), machine('M1', '100 s'), wire(), buffer(app, 1), wire(), machine('M2', '110 s', t('bottle')), wire(), buffer(app, 2), wire(),
      h('div', { class: 'stack', style: { gap: '8px', borderLeft: '2px solid var(--rule)', paddingLeft: '12px' } }, [1, 2, 3].map(lane))),
    h('div', { style: { height: '26px', marginRight: '28px', borderRight: '2px solid var(--rule)' } }),
    h('div', { class: 'flow', style: { borderTop: '2px solid var(--rule)', paddingTop: '26px' } }, h('div', { class: 'fix cn', style: { width: '72px', padding: '10px 0', fontSize: '18px' } }, 'B4'), tail, wire(),
      h('div', { class: 'st', style: { width: '150px' } }, h('span', {}, t('output')), h('div', { class: 'cn', style: { fontSize: '36px', fontWeight: 600, lineHeight: 1.1 } }, (estimate ? '≈ ' : '') + app.t.number(shown.pph, 2)), h('span', {}, t('pph')))),
    h('p', { class: 'mute', style: { marginTop: '16px' } }, t('lineNote')));
}

function tiles(app, measured, predicted) {
  const { t, data } = app;
  const { objective, baseline } = data.info;
  const base = data.tested.find((r) => same(r.setting, baseline));
  const scoreError = Math.hypot(objective.output_weight * predicted.pph_error / objective.max_pph, objective.wip_weight * predicted.wip_error / objective.max_wip);
  const rows = [['pph', 2, (k) => k.pph, predicted.pph_error], ['wip', 1, (k) => k.wip, predicted.wip_error], ['score', 4, (k) => score(objective, k.pph, k.wip), scoreError]];
  return h('section', { class: 'tiles' }, rows.map(([key, digits, value, error]) => h('div', { class: `card tile${measured ? '' : ' est'}` },
    h('div', { class: 'cardhead' }, h('span', { class: 'mute' }, t(key)), h('span', { class: measured ? 'good mute' : 'warn mute', style: { color: measured ? 'var(--good)' : 'var(--warn)' } }, measured ? t('measured') : t('estShort'))),
    h('div', { class: 'v' }, (measured ? '' : '≈ ') + t.number(value(measured || predicted), digits)),
    h('p', { class: 'mute' }, measured ? t('modelSays', { v: t.number(value(predicted), digits), e: t.number(error, digits) }) : t('notInModel', { e: t.number(error, digits) })),
    base && h('p', { class: 'mute' }, t('vsBase', { v: t.number(value(base), digits) }), key === 'score' ? ` · ${t('scoreFormula')}` : ''))));
}

function paretoRow(app, shown, estimate) {
  const { t, state, data } = app;
  const { objective, test_seeds: seeds } = data.info;
  const value = (r) => (state.readme ? readmeScore(objective, r.setting, r.pph, r.wip) : score(objective, r.pph, r.wip));
  const ranked = data.tested.map((r) => ({ ...r, value: value(r) })).sort((a, b) => b.value - a.value);
  const best = ranked[0];
  // The course report has one recommendation per WIP definition.
  const reported = ranked.find((r) => same(r.setting, state.readme ? [30, 15, 25, 25, 25] : [25, 14, 24, 24, 24]));
  const chart = chartCard(app, {
    id: 'pareto', title: t('cPareto', { n: data.tested.length }), height: 400, style: { flex: '3 1 560px' },
    legend: [legendItem(dot('var(--accent)'), t('lgFront')), legendItem(dot('#7D93AB'), t('lgTested')), legendItem(ring(estimate ? 'var(--warn)' : 'var(--ink)', estimate), t(estimate ? 'lgCurrentEst' : 'lgCurrent'))],
    note: t('paretoNote', { a: seeds[0], b: seeds.at(-1) }),
    body: (height) => paretoChart({ items: data.tested, marks: [{ setting: state.setting, pph: shown.pph, wip: shown.wip, estimate, label: label(state.setting) }], height, t, onpick: app.choose }),
  });
  const toggle = (on, text) => h('button', { id: `def-${on}`, 'aria-pressed': String(state.readme === on), onclick: () => app.set({ readme: on }) }, text);
  return h('div', { class: 'cols' }, chart, best && h('aside', { class: 'stack', style: { flex: '2 1 340px' } },
    h('div', { class: 'card stack', style: { gap: '10px' } },
      h('div', { class: 'seg', role: 'group', 'aria-label': t('wipDef') }, toggle(false, 'WIP / 348'), toggle(true, t('wipR3'))),
      h('span', { class: 'mute' }, t('highest')),
      h('div', { class: 'cn', style: { fontSize: '34px', fontWeight: 600, color: 'var(--accent)', lineHeight: 1 } }, label(best.setting)),
      h('p', {}, t('recWhy', { n: ranked.length, p: t.number(best.pph, 2), w: t.number(best.wip, 1) })),
      reported && reported !== best && h('p', { class: 'mute' }, t('recNote', { s: label(reported.setting), d: t.number(best.value - reported.value, 4) })),
      h('button', { class: 'btn small', id: 'load-best', style: { alignSelf: 'flex-start' }, onclick: () => app.choose(best.setting) }, t('load'))),
    h('div', { class: 'card' }, h('h2', {}, t('rank')), h('ol', { class: 'rank' }, ranked.slice(0, 6).map((r, i) => h('li', {}, h('button', { id: `rank${i}`, onclick: () => app.choose(r.setting) }, h('span', { style: { color: 'var(--mute)' } }, i + 1), label(r.setting), h('b', {}, t.number(r.value, 4)))))))));
}

function effects(app) {
  const { t, state, data } = app;
  const { objective, prediction } = data.info;
  const series = NAMES.map((name) => data.setting.effects[name].map(([level, pph, wip]) => [level, score(objective, pph, wip)]));
  const all = series.flat().map((p) => p[1]);
  const room = (Math.max(...all) - Math.min(...all)) * 0.08;
  const range = [Math.min(...all) - room, Math.max(...all) + room];
  return h('section', { class: 'card' }, h('div', { class: 'cardhead' }, h('h2', {}, t('cEffects')), h('span', { class: 'pill warn est' }, t('estimated'))),
    h('div', { class: 'panels', style: { marginTop: '14px' } }, series.map((points, i) => h('div', {}, h('strong', { class: 'cn' }, `${LABELS[i]} = ${state.setting[i]}`), effectChart({ name: LABELS[i], points, current: state.setting[i], range, t })))),
    h('p', { class: 'mute', style: { marginTop: '10px' } }, t('effectsNote', { r: t.number(prediction.training_runs, 0), h: prediction.held_out })));
}

function seeds(app) {
  const { t, state, data } = app;
  const { baseline, test_seeds: seedList } = data.info;
  const pick = (runs) => Object.fromEntries(runs.filter((r) => seedList.includes(r[0])).map((r) => [r[0], r[1]]));
  const own = pick(data.setting.runs);
  const isBase = same(state.setting, baseline);
  const series = [{ label: `${t('base')} ${label(baseline)}`, color: '#7D93AB', values: pick(data.base.runs) }];
  const complete = Object.keys(own).length > 0;
  if (!isBase && complete) series.push({ label: label(state.setting), color: 'var(--accent)', values: own });
  return chartCard(app, { id: 'seeds', title: t('cSeeds'), height: 240, style: { flex: '1 1 480px' }, legend: series.map((s) => legendItem(dot(s.color), s.label)),
    note: isBase || complete ? null : t('seedsEmpty'), body: (height) => seedChart({ seeds: seedList, series, height, t }) });
}

function states(app) {
  const { t } = app;
  const names = t('stNames');
  return h('section', { class: 'card', style: { flex: '1 1 480px' } }, h('h2', {}, t('cStates')),
    h('ul', { class: 'legend' }, names.map((name, i) => legendItem(h('span', { style: { width: '12px', height: '12px', borderRadius: '2px', background: STATE_COLORS[i] } }), name))),
    h('div', { class: 'stack', style: { gap: '10px' } }, STATES.map(([name, , shares]) => h('div', { style: { display: 'grid', gridTemplateColumns: '40px 1fr', alignItems: 'center' } }, h('b', { class: 'cn' }, name),
      h('div', { class: 'bar' }, shares.map((share, i) => share > 0 && h('i', { title: `${names[i]} ${t.number(share, 1)} %`, style: { width: `${share}%`, background: STATE_COLORS[i] } }, share >= 7 ? `${t.number(share, 0)} %` : '')))))),
    h('p', { class: 'mute', style: { marginTop: '12px' } }, t('statesNote')));
}
