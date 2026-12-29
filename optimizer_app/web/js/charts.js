// Small SVG charts. Each one redraws itself to the width it gets.
import { h, hideTip, showTip } from './dom.js';

export const METHOD_COLOR = { random: 'var(--random)', bayes: 'var(--bayes)', mip: 'var(--mip)', ppo: 'var(--ppo)' };
const SHAPE = {
  random: (x, y, r) => h('circle', { cx: x, cy: y, r }),
  bayes: (x, y, r) => h('rect', { x: x - r, y: y - r, width: 2 * r, height: 2 * r }),
  mip: (x, y, r) => h('polygon', { points: `${x},${y - r * 1.2} ${x + r * 1.15},${y + r} ${x - r * 1.15},${y + r}` }),
  ppo: (x, y, r) => h('polygon', { points: `${x},${y - r * 1.3} ${x + r * 1.3},${y} ${x},${y + r * 1.3} ${x - r * 1.3},${y}` }),
};

export function marker(method, size = 14) {
  const shape = SHAPE[method](size / 2, size / 2, size / 2 - 2);
  shape.setAttribute('fill', METHOD_COLOR[method]);
  return h('svg', { width: size, height: size, 'aria-hidden': 'true' }, shape);
}

function responsive(height, label, draw) {
  const box = h('div', { class: 'chart', style: { height: `${height}px` } });
  let last = 0;
  new ResizeObserver(() => {
    if (box.clientWidth === last || !box.clientWidth) return;
    last = box.clientWidth;
    box.replaceChildren(h('svg', { width: last, height, role: 'img', 'aria-label': label }, draw(last, height)));
  }).observe(box);
  return box;
}

export function ticks(low, high, count) {
  const raw = (high - low) / count;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= raw * 0.999);
  const values = [];
  for (let v = Math.ceil(low / step - 1e-9) * step; v <= high + step * 1e-6; v += step) values.push(v);
  return values;
}

/** Axes with recessive grid lines. Returns the nodes and the two scales. */
function frame(w, height, { x, y, xTicks, yTicks, xText, yText, xLabel, yLabel, left = 52, right = 16, top = 24, bottom = 44, xScale = (v) => v }) {
  const [x0, x1] = x.map(xScale);
  const sx = (v) => left + (xScale(v) - x0) / (x1 - x0) * (w - left - right);
  const sy = (v) => height - bottom - (v - y[0]) / (y[1] - y[0]) * (height - top - bottom);
  const nodes = [
    ...yTicks.map((v) => [h('line', { x1: left, x2: w - right, y1: sy(v), y2: sy(v), stroke: 'var(--edge)' }),
      h('text', { x: left - 8, y: sy(v) + 5, 'text-anchor': 'end' }, yText(v))]),
    h('line', { x1: left, x2: w - right, y1: height - bottom, y2: height - bottom, stroke: 'var(--rule)' }),
    ...xTicks.map((v) => h('text', { x: sx(v), y: height - bottom + 18, 'text-anchor': 'middle' }, xText(v))),
    xLabel && h('text', { x: w - right, y: height - 6, 'text-anchor': 'end' }, xLabel),
    yLabel && h('text', { x: 0, y: 12 }, yLabel),
  ];
  return { nodes, sx, sy, left, right, top, bottom };
}

/** Invisible layer: the point nearest to the pointer answers, so small dots are easy to hit. */
function nearest(w, height, points, onpick) {
  const ring = h('circle', { r: 9, fill: 'none', stroke: 'var(--ink)', 'stroke-width': 2, visibility: 'hidden', 'pointer-events': 'none' });
  const find = (event) => {
    const box = event.currentTarget.getBoundingClientRect();
    const px = event.clientX - box.left, py = event.clientY - box.top;
    let best = null, distance = 28 ** 2;
    for (const p of points) {
      const d = (p.cx - px) ** 2 + (p.cy - py) ** 2;
      if (d < distance) { best = p; distance = d; }
    }
    return best;
  };
  const layer = h('rect', {
    x: 0, y: 0, width: w, height, fill: 'transparent',
    onpointermove: (event) => {
      const p = find(event);
      ring.setAttribute('visibility', p ? 'visible' : 'hidden');
      layer.style.cursor = p && onpick ? 'pointer' : 'default';
      if (!p) return hideTip();
      ring.setAttribute('cx', p.cx); ring.setAttribute('cy', p.cy);
      showTip(event, p.title, p.text);
    },
    onpointerleave: () => { ring.setAttribute('visibility', 'hidden'); hideTip(); },
    onclick: (event) => { const p = find(event); if (p && onpick) { hideTip(); onpick(p); } },
  });
  return [ring, layer];
}

const pad = (values, share = 0.06) => {
  const low = Math.min(...values), high = Math.max(...values), room = (high - low || 1) * share;
  return [low - room, high + room];
};

/** items: {setting, pph, wip, front}; marks: {setting, pph, wip, label, estimate} */
export function paretoChart({ items, marks, height, t, onpick }) {
  return responsive(height, t('cPareto', { n: items.length }), (w, hh) => {
    const all = [...items, ...marks];
    const x = pad(all.map((p) => p.wip)), y = pad(all.map((p) => p.pph));
    const f = frame(w, hh, { x, y, xTicks: ticks(...x, w / 90), yTicks: ticks(...y, 6), xText: (v) => t.number(v, 0), yText: (v) => t.number(v, 0), xLabel: t('wip'), yLabel: t('pph') });
    const front = items.filter((p) => p.front);
    const at = (p) => ({ ...p, cx: f.sx(p.wip), cy: f.sy(p.pph), title: `(${p.setting.join(', ')})`, text: `${t.number(p.pph, 2)} ${t('pph')}\n${t.number(p.wip, 1)} ${t('wip')}\n${p.estimate ? t('estimated') : t('measured')}` });
    return [f.nodes,
      items.filter((p) => !p.front).map((p) => h('circle', { cx: f.sx(p.wip), cy: f.sy(p.pph), r: 4, fill: '#7D93AB', stroke: 'var(--card)' })),
      h('path', { d: front.map((p, i) => (i ? `H${f.sx(p.wip)}V${f.sy(p.pph)}` : `M${f.sx(p.wip)},${f.sy(p.pph)}`)).join(''), fill: 'none', stroke: 'var(--accent)', 'stroke-width': 2 }),
      front.map((p) => h('circle', { cx: f.sx(p.wip), cy: f.sy(p.pph), r: 4.5, fill: 'var(--accent)', stroke: 'var(--card)', 'stroke-width': 1.5 })),
      marks.map((m) => {
        const cx = f.sx(m.wip), cy = f.sy(m.pph), flip = cx > w * 0.75;
        return [h('circle', { cx, cy, r: 11, fill: 'none', stroke: m.estimate ? 'var(--warn)' : 'var(--ink)', 'stroke-width': 2, 'stroke-dasharray': m.estimate ? '4 3' : null }),
          h('text', { class: 'strong', x: cx + (flip ? -16 : 16), y: cy + 22, 'text-anchor': flip ? 'end' : 'start' }, m.label)];
      }),
      nearest(w, hh, all.map(at), onpick && ((p) => onpick(p.setting)))];
  });
}

/** One decision: predicted score over its levels. */
export function effectChart({ name, points, current, range, t }) {
  return responsive(170, name, (w, hh) => {
    const x = [points[0][0], points.at(-1)[0]];
    const f = frame(w, hh, { x, y: range, xTicks: [x[0], (x[0] + x[1]) / 2, x[1]], yTicks: ticks(...range, 3), xText: (v) => t.number(v, 0), yText: (v) => t.number(v, 2), left: 40, right: 12, top: 12, bottom: 26 });
    const now = points.find((p) => p[0] === current);
    return [f.nodes,
      h('polyline', { points: points.map((p) => `${f.sx(p[0])},${f.sy(p[1])}`).join(' '), fill: 'none', stroke: 'var(--warn)', 'stroke-width': 2, 'stroke-dasharray': '6 4' }),
      h('circle', { cx: f.sx(now[0]), cy: f.sy(now[1]), r: 6, fill: 'var(--warn)', stroke: 'var(--card)', 'stroke-width': 2 }),
      nearest(w, hh, points.map((p) => ({ cx: f.sx(p[0]), cy: f.sy(p[1]), title: `${name} = ${p[0]}`, text: `${t('score')} ${t.number(p[1], 4)}\n${t('estShort')}` })))];
  });
}

/** Dots per seed for up to two settings. series: {label, color, values: {seed: pph}} */
export function seedChart({ seeds, series, height, t }) {
  return responsive(height, t('cSeeds'), (w, hh) => {
    const y = pad(series.flatMap((s) => Object.values(s.values)), 0.12);
    const f = frame(w, hh, { x: [seeds[0] - 0.5, seeds.at(-1) + 0.5], y, xTicks: seeds, yTicks: ticks(...y, 4), xText: String, yText: (v) => t.number(v, 0), xLabel: t('seed'), yLabel: t('pph') });
    const points = series.flatMap((s) => seeds.filter((n) => n in s.values).map((n) => ({ cx: f.sx(n), cy: f.sy(s.values[n]), color: s.color, title: `${t.number(s.values[n], 2)} ${t('pph')}`, text: `${s.label}\n${t('seed')} ${n}` })));
    return [f.nodes, points.map((p) => h('circle', { cx: p.cx, cy: p.cy, r: 6, fill: p.color, stroke: 'var(--card)', 'stroke-width': 2 })), nearest(w, hh, points)];
  });
}

/** runs: [{n, score, label}], answers: [[n, score]], end: {score, label} | null */
export function traceChart({ runs, answers, end, baseline, budget, height, t }) {
  return responsive(height, t('cTrace'), (w, hh) => {
    const x = [0, budget];
    const y = pad([...runs.map((r) => r.score), ...answers.map((a) => a[1]), ...(end ? [end] : []), ...(baseline ? [baseline] : [])]);
    const f = frame(w, hh, { x, y, xTicks: [0, 0.25, 0.5, 0.75, 1].map((v) => v * budget), yTicks: ticks(...y, 5), xText: (v) => t.number(v, 0), yText: (v) => t.number(v, 2), xLabel: t('xRuns'), yLabel: t('score'), right: 70 });
    const last = runs.length ? runs.at(-1).n : 0;
    const step = answers.map((a, i) => (i ? `H${f.sx(a[0])}V${f.sy(a[1])}` : `M${f.sx(a[0])},${f.sy(a[1])}`)).join('') + (answers.length ? `H${f.sx(last)}` : '');
    const rule = (value, label, color, dy) => value !== null && value !== undefined && [
      h('line', { x1: f.left, x2: w - f.right, y1: f.sy(value), y2: f.sy(value), stroke: color, 'stroke-width': 1.5, 'stroke-dasharray': '2 4' }),
      h('text', { class: 'strong', x: w - f.right + 6, y: f.sy(value) + dy }, label)];
    return [f.nodes,
      runs.map((r) => h('circle', { cx: f.sx(r.n), cy: f.sy(r.score), r: budget > 300 ? 2.5 : 3.5, fill: '#7D93AB', opacity: 0.75 })),
      rule(baseline, t('base'), '#7D93AB', 5), rule(end, t.number(end, 4), 'var(--good)', 5),
      step && h('path', { d: step, fill: 'none', stroke: 'var(--accent)', 'stroke-width': 2.5, 'stroke-linejoin': 'round' }),
      nearest(w, hh, runs.map((r) => ({ cx: f.sx(r.n), cy: f.sy(r.score), title: `${t('score')} ${t.number(r.score, 4)}`, text: `${r.label}\n${t('xRuns')}: ${r.n}` })))];
  });
}

/** The committed method comparison, on a log axis, cut below so that the close methods can be told apart. */
export function benchmarkChart({ curve, names, height, t }) {
  return responsive(height, t('cBench'), (w, hh) => {
    const floor = 0.568, y = [floor, 0.586];
    const budgets = [...new Set(curve.map((p) => p.runs))];
    const f = frame(w, hh, { x: [budgets[0] * 0.8, budgets.at(-1) * 1.15], y, xTicks: budgets, yTicks: ticks(...y, 5), xText: (v) => t.number(v, 0), yText: (v) => t.number(v, 3), xLabel: t('xRuns'), yLabel: t('score'), xScale: Math.log2 });
    const hits = [];
    const lines = Object.keys(names).map((method, index) => {
      const shown = curve.filter((p) => p.method === method && p.mean >= floor);
      const place = shown.map((p) => ({ ...p, cx: f.sx(p.runs) + (index - 1.5) * 9, cy: f.sy(p.mean) }));
      hits.push(...place.map((p) => ({ cx: p.cx, cy: p.cy, title: `${t('score')} ${t.number(p.mean, 4)}`, text: `${names[method]}\n${t('xRuns')}: ${p.runs}\n${t('mCI')}: ${t.number(p.low, 4)} – ${t.number(p.high, 4)}` })));
      return h('g', { fill: METHOD_COLOR[method], stroke: METHOD_COLOR[method] },
        h('polyline', { points: place.map((p) => `${p.cx},${p.cy}`).join(' '), fill: 'none', 'stroke-width': 2 }),
        place.map((p) => [h('line', { x1: p.cx, x2: p.cx, y1: f.sy(Math.max(p.low, floor)), y2: f.sy(p.high), 'stroke-width': 1.5 }), SHAPE[method](p.cx, p.cy, 5)]));
    });
    return [f.nodes, lines, nearest(w, hh, hits)];
  });
}
