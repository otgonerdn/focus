// Shared look of every Focus diagram: one cool palette, one typeface, UML 2 frames, plain SVG (no network needed).
export const C = {
  ink: '#0F172A', muted: '#526079', line: '#3B4A63', border: '#1E3A5F', head: '#E6EEF9', soft: '#F6F8FC',
  accent: '#1D4ED8', accentSoft: '#DCE8FD', teal: '#0E6978', tealSoft: '#DDF1F3', white: '#FFFFFF',
};
export const FONT = 'Helvetica, Arial, sans-serif';

// glyph widths at 100px, measured in the browser by draw_diagrams.mjs before anything is laid out
const M = { r: {}, b: {} };
export const setMetrics = (r, b) => { M.r = r; M.b = b; };
export function tw(s, fs, bold = false) {
  const t = bold ? M.b : M.r;
  let w = 0;
  for (const ch of String(s)) w += t[ch] ?? 60;
  return (w * fs) / 100;
}
export function wrap(s, fs, maxW, bold = false) {
  const out = [];
  for (const para of String(s).split('\n')) {
    let cur = '';
    for (const w of para.split(' ')) {
      const t = cur ? `${cur} ${w}` : w;
      if (cur && tw(t, fs, bold) > maxW) { out.push(cur); cur = w; } else cur = t;
    }
    out.push(cur);
  }
  return out;
}
export const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
export const f = (n) => Math.round(n * 10) / 10;

export function T(x, y, s, o = {}) {
  const { fs = 13, bold = false, italic = false, anchor = 'start', fill = C.ink, max, underline = false } = o;
  return `<text x="${f(x)}" y="${f(y)}" font-size="${fs}"${bold ? ' font-weight="700"' : ''}${italic ? ' font-style="italic"' : ''}` +
    `${anchor !== 'start' ? ` text-anchor="${anchor}"` : ''}${underline ? ' text-decoration="underline"' : ''} fill="${fill}"${max ? ` data-max="${Math.ceil(max)}"` : ''}>${esc(s)}</text>`;
}
// a text with a white plate behind it, for labels that sit on a line
export function label(x, y, s, o = {}) {
  const { fs = 12, anchor = 'middle' } = o;
  const rows = String(s).split('\n');
  const w = Math.max(...rows.map((r) => tw(r, fs, o.bold))) + 6;
  const x0 = anchor === 'middle' ? x - w / 2 : anchor === 'end' ? x - w + 3 : x - 3;
  const lh = fs + 3;
  return `<rect x="${f(x0)}" y="${f(y - fs)}" width="${f(w)}" height="${f(rows.length * lh + 1)}" fill="#fff" fill-opacity="0.94"/>` +
    rows.map((r, i) => T(x, y + i * lh, r, { fs, anchor, fill: C.muted, ...o })).join('');
}
export const R = (x, y, w, h, o = {}) =>
  `<rect x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}" rx="${o.rx ?? 0}" fill="${o.fill ?? C.white}" stroke="${o.stroke ?? C.border}" stroke-width="${o.sw ?? 1.2}"${o.dash ? ` stroke-dasharray="${o.dash}"` : ''}/>`;
export const L = (pts, o = {}) =>
  `<polyline points="${pts.map((p) => `${f(p[0])},${f(p[1])}`).join(' ')}" fill="${o.fill ?? 'none'}" stroke="${o.stroke ?? C.line}" stroke-width="${o.sw ?? 1.2}" stroke-linejoin="round"${o.dash ? ` stroke-dasharray="${o.dash}"` : ''}/>`;
export const circle = (x, y, r, o = {}) => `<circle cx="${f(x)}" cy="${f(y)}" r="${r}" fill="${o.fill ?? C.white}" stroke="${o.stroke ?? C.border}" stroke-width="${o.sw ?? 1.2}"/>`;
export const poly = (pts, o = {}) =>
  `<polygon points="${pts.map((p) => `${f(p[0])},${f(p[1])}`).join(' ')}" fill="${o.fill ?? C.white}" stroke="${o.stroke ?? C.border}" stroke-width="${o.sw ?? 1.2}" stroke-linejoin="round"/>`;

// line ends, drawn at q for a line arriving from p (plain shapes: Figma ignores SVG <marker>)
export function end(kind, p, q) {
  const d = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
  const u = [(q[0] - p[0]) / d, (q[1] - p[1]) / d], n = [-u[1], u[0]];
  const at = (a, b) => [q[0] - u[0] * a + n[0] * b, q[1] - u[1] * a + n[1] * b];
  const bar = (a) => L([at(a, 7), at(a, -7)]);
  const ring = (a) => circle(...at(a, 0), 4.5);
  const crow = () => L([at(0, 7), at(12, 0), at(0, -7)]);
  switch (kind) {
    case 'arrow': return L([at(10, 5), q, at(10, -5)]);
    case 'solid': return poly([q, at(10, 5), at(10, -5)], { fill: C.line, stroke: C.line });
    case 'tri': return poly([q, at(13, 8), at(13, -8)]);
    case 'dia': return poly([q, at(9, 6), at(18, 0), at(9, -6)], { fill: C.border });
    case 'odia': return poly([q, at(9, 6), at(18, 0), at(9, -6)]);
    case 'one': return bar(8) + bar(13);
    case 'zone': return bar(8) + ring(17);
    case 'many': return crow();
    case 'omany': return crow() + bar(16);
    case 'zmany': return crow() + ring(18);
    default: return '';
  }
}

// a stick figure whose head top is at y
export function actor(x, y, name, o = {}) {
  const s = o.stroke ?? C.border;
  return circle(x, y + 8, 8, { stroke: s }) + L([[x, y + 16], [x, y + 36]], { stroke: s }) + L([[x - 13, y + 23], [x + 13, y + 23]], { stroke: s }) +
    L([[x - 11, y + 50], [x, y + 36], [x + 11, y + 50]], { stroke: s }) + T(x, y + 66, name, { fs: 13, bold: true, anchor: 'middle' });
}

// the UML 2 diagram frame with its name tab
export function doc(W, H, kind, title, body) {
  const tab = tw(kind, 14, true) + tw(title, 14) + 46;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${f(W)} ${f(H)}" width="${Math.ceil(W)}" height="${Math.ceil(H)}" font-family="${FONT}">` +
    `<rect width="100%" height="100%" fill="#fff"/>` +
    R(10, 10, W - 20, H - 20, { fill: 'none', stroke: C.border, sw: 1.3 }) +
    poly([[10, 10], [10 + tab, 10], [10 + tab, 30], [tab - 2, 42], [10, 42]], { fill: C.head }) +
    T(22, 31, kind, { fs: 14, bold: true, fill: C.border }) + T(22 + tw(kind, 14, true) + 10, 31, title, { fs: 14 }) +
    body + '</svg>';
}
