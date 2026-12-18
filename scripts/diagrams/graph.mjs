// Box-and-line diagrams (class, control, state, component, use case, method map): boxes are placed by hand,
// lines are orthogonal. It reports lines that run through a box, so a bad layout is noticed, not shipped.
import { C, T, R, L, circle, poly, end, actor, doc, label, tw, wrap } from './kit.mjs';

const LH = 19;
function measure(n) {
  if (n.type === 'class') {
    const rows = [...(n.attrs ?? []), ...(n.ops ?? [])];
    n.w ??= Math.max(170, tw(n.name, 14, true) + 30, n.stereo ? tw(`«${n.stereo}»`, 11.5) + 30 : 0, ...rows.map((r) => tw(r, 12.5) + 22));
    n.head = n.stereo ? 42 : 30;
    n.h = n.head + (n.attrs?.length ? n.attrs.length * LH + 10 : 0) + (n.ops?.length ? n.ops.length * LH + 10 : 0) + (rows.length ? 0 : 8);
  } else if (n.type === 'state' || n.type === 'box') {
    n.w ??= 200; n.rows = (n.lines ?? []).flatMap((s) => wrap(s, 12, n.w - 20));
    n.h ??= (n.stereo ? 18 : 0) + 30 + n.rows.length * 16 + (n.rows.length ? 8 : 4);
  } else if (n.type === 'init') { n.w = n.h = 18; } else if (n.type === 'final') { n.w = n.h = 24; } else if (n.type === 'usecase') {
    n.w ??= 290; n.h ??= 50;
  } else if (n.type === 'actor') { n.w = 60; n.h = 70; }
}

function draw(n) {
  const { x, y, w, h } = n;
  if (n.type === 'class') {
    let s = R(x, y, w, h) + R(x, y, w, n.head, { fill: n.fill ?? C.head });
    if (n.stereo) s += T(x + w / 2, y + 16, `«${n.stereo}»`, { fs: 11.5, anchor: 'middle', fill: C.muted, max: w - 10 });
    s += T(x + w / 2, y + n.head - 10, n.name, { fs: 14, bold: true, anchor: 'middle', max: w - 10 });
    let yy = y + n.head;
    for (const [i, group] of [n.attrs ?? [], n.ops ?? []].entries()) {
      if (!group.length) continue;
      if (i === 1 && n.attrs?.length) s += L([[x, yy], [x + w, yy]], { stroke: C.border });
      group.forEach((r, k) => { s += T(x + 10, yy + 17 + k * LH, r, { fs: 12.5, max: w - 14 }); });
      yy += group.length * LH + 10;
    }
    return s;
  }
  if (n.type === 'state' || n.type === 'box') {
    let s = R(x, y, w, h, { rx: n.type === 'state' ? 12 : n.rx ?? 2, fill: n.fill ?? C.white, dash: n.dash });
    let yy = y + 20;
    if (n.stereo) { s += T(x + w / 2, y + 16, `«${n.stereo}»`, { fs: 11, anchor: 'middle', fill: C.muted }); yy += 18; }
    s += T(x + w / 2, yy, n.name, { fs: 13.5, bold: true, anchor: 'middle', max: w - 12 });
    n.rows.forEach((r, k) => { s += T(x + w / 2, yy + 18 + k * 16, r, { fs: 12, anchor: 'middle', fill: C.muted, max: w - 10 }); });
    return s;
  }
  if (n.type === 'init') return circle(x + 9, y + 9, 9, { fill: C.border });
  if (n.type === 'final') return circle(x + 12, y + 12, 12) + circle(x + 12, y + 12, 7, { fill: C.border });
  if (n.type === 'usecase') {
    const rows = wrap(n.name, 13, w - 50, true);
    return `<ellipse cx="${x + w / 2}" cy="${y + h / 2}" rx="${w / 2}" ry="${h / 2}" fill="#fff" stroke="${C.accent}" stroke-width="1.3"/>` +
      rows.map((r, k) => T(x + w / 2, y + h / 2 + 4 + (k - (rows.length - 1) / 2) * 16, r, { fs: 13, bold: true, anchor: 'middle', max: w - 24 })).join('');
  }
  if (n.type === 'actor') return actor(x + w / 2, y, n.name);
  return '';
}

const anchorOf = (n, side, p = 0.5) => n.type === 'actor' && side === 'r' ? [n.x + n.w / 2 + 16, n.y + n.h * p] : ({ r: [n.x + n.w, n.y + n.h * p], l: [n.x, n.y + n.h * p], t: [n.x + n.w * p, n.y], b: [n.x + n.w * p, n.y + n.h] })[side];

export function renderGraph(spec, warn) {
  const nodes = spec.nodes;
  nodes.forEach(measure);
  const N = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const solid = nodes.filter((n) => !['pkg', 'text'].includes(n.type));
  let under = '', lines = '', boxes = '', over = '';
  for (const p of nodes.filter((n) => n.type === 'pkg')) {
    under += R(p.x, p.y, p.w, p.h, { fill: p.fill ?? C.soft, stroke: p.stroke ?? '#A9B8D0', rx: 4 });
    under += T(p.x + 14, p.y + 22, p.name, { fs: 13.5, bold: true, fill: C.border });
  }
  for (const a of solid) {
    for (const b of solid) {
      if (a.id < b.id && a.x < b.x + b.w - 1 && b.x < a.x + a.w - 1 && a.y < b.y + b.h - 1 && b.y < a.y + a.h - 1) warn(`boxes overlap: ${a.id} / ${b.id}`);
    }
  }
  for (const e of spec.edges ?? []) {
    const a = N[e.a], b = N[e.b];
    if (!a || !b) { warn(`edge to a missing box: ${e.a} -> ${e.b}`); continue; }
    const dx = b.x + b.w / 2 - (a.x + a.w / 2), dy = b.y + b.h / 2 - (a.y + a.h / 2);
    const as = e.as ?? (Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'r' : 'l') : dy > 0 ? 'b' : 't');
    const bs = e.bs ?? (Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'l' : 'r') : dy > 0 ? 't' : 'b');
    let p = anchorOf(a, as, e.ap), q = anchorOf(b, bs, e.bp);
    // a level or upright pair stays straight: move the free end onto the other's line
    if (!e.via && 'lr'.includes(as) && 'lr'.includes(bs) && e.bp === undefined && p[1] > b.y + 4 && p[1] < b.y + b.h - 4) q = [q[0], p[1]];
    if (!e.via && 'tb'.includes(as) && 'tb'.includes(bs) && e.bp === undefined && p[0] > b.x + 4 && p[0] < b.x + b.w - 4) q = [p[0], q[1]];
    let pts = [p];
    if (e.straight) {       // use case associations are drawn as one straight line
      p = anchorOf(a, as, e.ap); q = anchorOf(b, bs, e.bp); pts = [p];
    } else if (e.via) {
      for (const [vx, vy] of e.via) { const last = pts[pts.length - 1]; pts.push([vx ?? last[0], vy ?? last[1]]); }
    } else if ('lr'.includes(as) && 'lr'.includes(bs)) {
      if (Math.abs(p[1] - q[1]) > 1) { const mx = e.mid ?? (p[0] + q[0]) / 2; pts.push([mx, p[1]], [mx, q[1]]); }
    } else if ('tb'.includes(as) && 'tb'.includes(bs)) {
      if (Math.abs(p[0] - q[0]) > 1) { const my = e.mid ?? (p[1] + q[1]) / 2; pts.push([p[0], my], [q[0], my]); }
    } else pts.push('tb'.includes(as) ? [p[0], q[1]] : [q[0], p[1]]);
    pts.push(q);
    for (let i = 0; i < pts.length - 1; i++) {
      const [x1, y1] = pts[i], [x2, y2] = pts[i + 1];
      if (!e.straight && Math.abs(x1 - x2) > 1 && Math.abs(y1 - y2) > 1) warn(`slanted segment ${e.a} -> ${e.b}`);
      for (const n of solid) {
        if (n === a || n === b) continue;
        if (Math.max(x1, x2) > n.x + 2 && Math.min(x1, x2) < n.x + n.w - 2 && Math.max(y1, y2) > n.y + 2 && Math.min(y1, y2) < n.y + n.h - 2) warn(`line ${e.a} -> ${e.b} runs through ${n.id}`);
      }
    }
    lines += L(pts, { dash: e.dash ? '6 4' : undefined });
    over += (e.head ? end(e.head, pts[pts.length - 2], pts[pts.length - 1]) : '') + (e.tail ? end(e.tail, pts[1], pts[0]) : '');
    const near = (pt, next, s, off) => {
      const flat = Math.abs(pt[1] - next[1]) < 1, dir = flat ? Math.sign(next[0] - pt[0]) : Math.sign(next[1] - pt[1]);
      return flat ? label(pt[0] + dir * off, pt[1] - 8, s, { anchor: dir > 0 ? 'start' : 'end', fs: 11.5, bold: true, fill: C.ink })
        : label(pt[0] + 9, pt[1] + dir * off + 4, s, { anchor: 'start', fs: 11.5, bold: true, fill: C.ink });
    };
    if (e.ca) over += near(pts[0], pts[1], e.ca, e.tail ? 24 : 8);
    if (e.cb) over += near(pts[pts.length - 1], pts[pts.length - 2], e.cb, e.head ? 24 : 8);
    if (e.label) {
      if (e.at) over += label(e.at[0], e.at[1], e.label, { anchor: e.at[2] ?? 'middle' });
      else {
        let best = 0, len = -1;
        for (let i = 0; i < pts.length - 1; i++) { const l = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]); if (l > len) { len = l; best = i; } }
        const [s, t] = [pts[best], pts[best + 1]];
        const flat = Math.abs(s[1] - t[1]) < 1;
        over += flat ? label((s[0] + t[0]) / 2, s[1] - 8, e.label) : label(s[0] + 8, (s[1] + t[1]) / 2 + 4, e.label, { anchor: 'start' });
      }
    }
  }
  for (const n of solid) boxes += draw(n);
  for (const t of nodes.filter((n) => n.type === 'text')) over += T(t.x, t.y, t.text, { fs: t.fs ?? 12, italic: t.italic, fill: t.fill ?? C.muted, bold: t.bold });
  const W = spec.w ?? Math.max(...nodes.filter((n) => n.w).map((n) => n.x + n.w)) + 40;
  const H = spec.h ?? Math.max(...nodes.filter((n) => n.h).map((n) => n.y + n.h)) + 40;
  return doc(W, H, spec.kind, spec.title, under + lines + boxes + over);
}
export { poly };
