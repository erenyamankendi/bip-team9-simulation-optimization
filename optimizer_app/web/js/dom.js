// Builds DOM nodes. Text always goes in as text nodes, never as HTML.
const SVG = 'http://www.w3.org/2000/svg';
const SVG_TAGS = new Set(['svg', 'g', 'path', 'line', 'circle', 'rect', 'text', 'polyline', 'polygon']);

export function h(tag, props = {}, ...children) {
  const svg = SVG_TAGS.has(tag);
  const node = svg ? document.createElementNS(SVG, tag) : document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else if (key === 'style') Object.assign(node.style, value);
    else if (key === 'class') node.setAttribute('class', value);
    else if (!svg && key in node && typeof value !== 'string') node[key] = value;
    else node.setAttribute(key, value === true ? '' : value);
  }
  node.append(...children.flat(3).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

const tip = () => document.getElementById('tip');

export function showTip(event, title, text = '') {
  const box = tip();
  box.replaceChildren(h('strong', {}, title), text);
  box.hidden = false;
  const { width, height } = box.getBoundingClientRect();
  const x = event.clientX ?? event.target.getBoundingClientRect().right;
  const y = event.clientY ?? event.target.getBoundingClientRect().top;
  box.style.left = `${Math.max(8, Math.min(x + 16, innerWidth - width - 8))}px`;
  box.style.top = `${y + 20 + height > innerHeight ? y - height - 12 : y + 20}px`;
}

export function hideTip() { tip().hidden = true; }

/** Replaces the page and keeps focus and scroll positions: controls and scroll areas carry an id. */
export function mount(root, tree) {
  const focused = document.activeElement?.id;
  const scrolls = [...root.querySelectorAll('[data-scroll]')].map((n) => [n.id, n.scrollLeft, n.scrollTop]);
  root.replaceChildren(tree);
  for (const [id, left, top] of scrolls) {
    const node = document.getElementById(id);
    if (node) { node.scrollLeft = left; node.scrollTop = top; }
  }
  if (focused) document.getElementById(focused)?.focus({ preventScroll: true });
}
