// Pieces that several views share.
import { h } from './dom.js';

export const legendItem = (mark, text) => h('li', {}, mark, text);
export const dot = (color, extra = {}) => h('span', { class: 'dot', style: { background: color, ...extra } });
export const ring = (color, dashed) => h('span', { class: 'dot', style: { width: '14px', height: '14px', border: `2px ${dashed ? 'dashed' : 'solid'} ${color}` } });

export function stepper(app, { id, value, onchange, step = 1, min, max, name, disabled }) {
  const { t } = app;
  const button = (sign, delta, word) => h('button', { class: 'step', id: `${id}${sign}`, type: 'button', disabled: disabled || value + delta < min || value + delta > max, 'aria-label': `${name} ${t(word)}`, onclick: () => onchange(value + delta) }, sign);
  return { down: button('−', -step, 'dec'), up: button('+', step, 'inc') };
}

/** A card whose chart can fill the screen. body(height) gets the chart height. */
export function chartCard(app, { id, title, legend, body, note, height = 340, style }) {
  const { t, state } = app;
  const full = state.full === id;
  return h('section', { class: `card${full ? ' full' : ''}`, style, 'aria-label': title },
    h('div', { class: 'cardhead' }, h('h2', {}, title),
      h('button', { class: 'btn small', id: `full-${id}`, onclick: () => app.set({ full: full ? null : id }) }, full ? t('close') : t('full'))),
    legend && h('ul', { class: 'legend' }, legend),
    body(full ? Math.max(320, innerHeight - 260) : height),
    note && h('p', { class: 'mute', style: { marginTop: '10px' } }, note));
}

export function table({ id, columns, rows, sort, onsort }) {
  return h('div', { class: 'tablewrap', id, 'data-scroll': '' }, h('table', {},
    h('thead', {}, h('tr', {}, columns.map((c, i) => h('th', { class: c.right ? 'r' : null, 'aria-sort': sort?.key === i ? (sort.direction > 0 ? 'ascending' : 'descending') : null },
      onsort ? h('button', { id: `${id}-c${i}`, onclick: () => onsort(i) }, c.label, sort?.key === i ? (sort.direction > 0 ? ' ↑' : ' ↓') : '') : h('span', {}, c.label))))),
    h('tbody', {}, rows.map((r) => h('tr', { class: [r.class, r.onclick && 'click'].filter(Boolean).join(' '), onclick: r.onclick },
      r.cells.map((cell, i) => h('td', { class: columns[i].right ? 'r' : null }, cell)))))));
}

export function jobBar(app, job) {
  const { t } = app;
  if (job.status !== 'running') return null;
  return h('div', { class: 'card stack', role: 'status' },
    h('div', { class: 'cardhead' }, h('strong', {}, job.stopping ? t('stopping') : t('phases')[job.phase]),
      h('div', { class: 'row' }, h('span', { class: 'cn' }, t('ofRuns', { a: job.runs.length, b: job.total })),
        h('button', { class: 'btn small', id: 'stop', disabled: job.stopping, onclick: app.stop }, t('stop')))),
    h('progress', { max: job.total, value: job.runs.length, 'aria-label': t('phases')[job.phase] }));
}

export function jobError(app, job) {
  if (job.status === 'stopped') return h('p', { class: 'note warn' }, app.t('eStopped'));
  return job.status === 'failed' ? h('p', { class: 'note bad', role: 'alert' }, app.t.error(job.error)) : null;
}
