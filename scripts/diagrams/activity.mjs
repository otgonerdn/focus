// UML activity diagram with upright partitions (swimlanes); flow runs top to bottom, so it fits a report page.
// Nodes: start, end, stop (flow final), act, dec (decision/merge), obj (object node with its state), note.
import { C, T, R, L, circle, poly, end, doc, label, wrap } from './kit.mjs';

const GAP = 22, HEAD = 38, TOP = 56;

export function renderActivity(spec, warn) {
  const lanes = [];
  let x = 24;
  for (const [id, name, w] of spec.lanes) { lanes.push({ id, name, x, w }); x += w; }
  const laneOf = Object.fromEntries(lanes.map((l) => [l.id, l]));
  const nodes = spec.nodes.map(([id, lane, row, type, text = '', o = {}]) => ({ id, lane, row, type, text, ...o }));
  for (const n of nodes) {
    if (n.type === 'act') { n.w ??= Math.min(230, laneOf[n.lane].w - 46); n.rows = wrap(n.text, 16, n.w - 18); n.h = Math.max(44, n.rows.length * 19 + (n.uc ? 33 : 18)); }
    else if (n.type === 'obj') { n.w ??= 180; n.rows = wrap(n.text, 15.5, n.w - 12, true); n.h = Math.max(46, n.rows.length * 19 + (n.state ? 30 : 18)); }
    else if (n.type === 'dec') { n.w = 30; n.h = 30; } else if (n.type === 'note') { n.w ??= 170; n.rows = wrap(n.text, 11.5, n.w - 18); n.h = n.rows.length * 15 + 14; }
    else if (n.type === 'conn') { n.w = n.h = 34; } else { n.w = 24; n.h = 24; }
  }
  const last = Math.max(...nodes.map((n) => n.row));
  const rowY = [];
  let y = TOP + HEAD + 22;
  for (let r = 0; r <= last; r++) {
    const h = Math.max(20, ...nodes.filter((n) => n.row === r && n.type !== 'note').map((n) => n.h));
    rowY[r] = y + h / 2; y += h + GAP;
  }
  const H = y + 8, W = x + 24;
  const N = {};
  for (const n of nodes) { n.cx = laneOf[n.lane].x + laneOf[n.lane].w / 2 + (n.dx ?? 0); n.cy = rowY[n.row]; N[n.id] = n; }
  const side = (n, s) => ({ t: [n.cx, n.cy - n.h / 2], b: [n.cx, n.cy + n.h / 2], l: [n.cx - n.w / 2, n.cy], r: [n.cx + n.w / 2, n.cy] })[s];

  let under = '', lines = '', boxes = '', over = '';
  lanes.forEach((l, i) => {
    under += R(l.x, TOP, l.w, H - TOP - 20, { fill: i % 2 ? '#FFFFFF' : C.soft, stroke: '#A9B8D0' });
    under += R(l.x, TOP, l.w, HEAD, { fill: C.head, stroke: '#A9B8D0' }) + T(l.x + l.w / 2, TOP + 25, l.name, { fs: 17, bold: true, anchor: 'middle', fill: C.border });
  });
  for (const [from, to, o = {}] of spec.edges) {
    const a = N[from], b = N[to];
    if (!a || !b) { warn(`edge to a missing node: ${from} -> ${to}`); continue; }
    const same = Math.abs(a.cx - b.cx) < 1;
    const os = o.out ?? (a.type === 'dec' && !same ? (b.cx > a.cx ? 'r' : 'l') : b.row === a.row ? (b.cx > a.cx ? 'r' : 'l') : 'b');
    const is = o.in ?? (b.row === a.row ? (b.cx > a.cx ? 'l' : 'r') : 't');
    const p = side(a, os), q = side(b, is);
    let pts;
    if (o.via !== undefined) {            // a side channel at x = via (used for loops back and long skips)
      const cx = typeof o.via === 'number' ? o.via : laneOf[o.via[0]].x + o.via[1];
      pts = [p, [cx, p[1]], [cx, q[1]], q];
    } else if (os === 'b' && is === 't') pts = same ? [p, q] : [p, [p[0], q[1] - (o.drop ?? 15)], [q[0], q[1] - (o.drop ?? 15)], q];
    else if ((os === 'r' || os === 'l') && is === 't') pts = [p, [q[0], p[1]], q];
    else if (os === 'b') pts = [p, [p[0], q[1]], q];
    else pts = Math.abs(p[1] - q[1]) < 1 ? [p, q] : [p, [(p[0] + q[0]) / 2, p[1]], [(p[0] + q[0]) / 2, q[1]], q];
    for (let i = 0; i < pts.length - 1; i++) {
      const [x1, y1] = pts[i], [x2, y2] = pts[i + 1];
      for (const n of nodes) {
        if (n === a || n === b) continue;
        if (Math.max(x1, x2) > n.cx - n.w / 2 + 2 && Math.min(x1, x2) < n.cx + n.w / 2 - 2 && Math.max(y1, y2) > n.cy - n.h / 2 + 2 && Math.min(y1, y2) < n.cy + n.h / 2 - 2) warn(`flow ${from} -> ${to} runs through ${n.id}`);
      }
    }
    lines += L(pts, { dash: o.dash ? '6 4' : undefined });
    over += end('arrow', pts[pts.length - 2], pts[pts.length - 1]);
    if (o.g) {
      const g = `[${o.g}]`;
      const [s, t] = [pts[0], pts[1]];
      if (o.gq) over += label(q[0] - 7, q[1] - 7, g, { anchor: 'end', fs: 14.5 });
      else if (o.gat) over += label(s[0] + o.gat[0], s[1] + o.gat[1], g, { anchor: o.gat[2] ?? 'middle', fs: 14.5 });
      else if (Math.abs(s[1] - t[1]) < 1) over += label(s[0] + Math.sign(t[0] - s[0]) * 8, s[1] - 7, g, { anchor: t[0] > s[0] ? 'start' : 'end', fs: 14.5 });
      else over += label(s[0] + 8, s[1] + 17, g, { anchor: 'start', fs: 14.5 });
    }
  }
  for (const n of nodes) {
    const x0 = n.cx - n.w / 2, y0 = n.cy - n.h / 2;
    if (n.type === 'start') boxes += circle(n.cx, n.cy, 11, { fill: C.border });
    else if (n.type === 'end') boxes += circle(n.cx, n.cy, 12) + circle(n.cx, n.cy, 7, { fill: C.border });
    else if (n.type === 'stop') boxes += circle(n.cx, n.cy, 11) + L([[n.cx - 7, n.cy - 7], [n.cx + 7, n.cy + 7]]) + L([[n.cx + 7, n.cy - 7], [n.cx - 7, n.cy + 7]]);
    else if (n.type === 'dec') boxes += poly([[n.cx, y0], [n.cx + 15, n.cy], [n.cx, y0 + 30], [n.cx - 15, n.cy]], { fill: '#fff' });
    else if (n.type === 'conn') boxes += circle(n.cx, n.cy, 17, { fill: C.head }) + T(n.cx, n.cy + 6, n.text, { fs: 17, bold: true, anchor: 'middle' });
    else if (n.type === 'note') {
      boxes += poly([[x0, y0], [x0 + n.w - 10, y0], [x0 + n.w, y0 + 10], [x0 + n.w, y0 + n.h], [x0, y0 + n.h]], { fill: '#F1F5F9', stroke: '#94A3B8' });
      n.rows.forEach((r, k) => { boxes += T(x0 + 9, y0 + 18 + k * 15, r, { fs: 11.5, fill: C.muted, max: n.w - 12 }); });
    } else if (n.type === 'obj') {
      boxes += R(x0, y0, n.w, n.h, { fill: C.tealSoft, stroke: C.teal });
      const top = y0 + (n.state ? 20 : n.h / 2 - (n.rows.length - 1) * 9.5 + 5);
      n.rows.forEach((r, k) => { boxes += T(n.cx, top + k * 19, r, { fs: 15.5, bold: true, anchor: 'middle', max: n.w - 8 }); });
      if (n.state) boxes += T(n.cx, top + n.rows.length * 19, `[${n.state}]`, { fs: 14.5, anchor: 'middle', fill: C.teal, max: n.w - 8 });
    } else {
      boxes += R(x0, y0, n.w, n.h, { rx: 12, fill: '#fff' });
      if (n.uc) boxes += T(n.cx, y0 + 17, n.uc, { fs: 13, bold: true, anchor: 'middle', fill: C.accent });
      const top = n.cy - (n.rows.length - 1) * 9.5 + 5 + (n.uc ? 8 : 0);
      n.rows.forEach((r, k) => { boxes += T(n.cx, top + k * 19, r, { fs: 16, anchor: 'middle', max: n.w - 10 }); });
    }
  }
  return doc(W, H, 'act', spec.title, under + lines + boxes + over);
}
