// Draws the two views of the data model (spec-er.mjs). It reports lines that cross or run through a shape,
// and shapes that overlap, so a tangled layout is noticed rather than shipped.
import { C, T, R, L, circle, poly, end, doc, label, tw } from './kit.mjs';
import { DOMAINS } from './spec-er.mjs';

// ---------------------------------------------------------------- layout check
function check(segs, shapes, warn) {
  const inside = (s, b) => Math.max(s.x1, s.x2) > b.x + 2 && Math.min(s.x1, s.x2) < b.x + b.w - 2 && Math.max(s.y1, s.y2) > b.y + 2 && Math.min(s.y1, s.y2) < b.y + b.h - 2;
  for (const s of segs) {
    if (Math.abs(s.x1 - s.x2) > 1 && Math.abs(s.y1 - s.y2) > 1) warn(`slanted line: ${s.of}`);
    for (const b of shapes) if (b.of !== s.of && inside(s, b)) warn(`line ${s.of} runs through ${b.name}`);
  }
  for (let i = 0; i < segs.length; i++) {
    for (let j = i + 1; j < segs.length; j++) {
      const a = segs[i], b = segs[j];
      if (a.of === b.of) continue;
      const flatA = Math.abs(a.y1 - a.y2) < 1, flatB = Math.abs(b.y1 - b.y2) < 1;
      const lo = (s, k) => Math.min(s[`${k}1`], s[`${k}2`]), hi = (s, k) => Math.max(s[`${k}1`], s[`${k}2`]);
      if (flatA === flatB) {
        const k = flatA ? 'x' : 'y', o = flatA ? 'y' : 'x';
        if (Math.abs(a[`${o}1`] - b[`${o}1`]) < 6 && Math.min(hi(a, k), hi(b, k)) - Math.max(lo(a, k), lo(b, k)) > 2) warn(`lines lie on each other: ${a.of} / ${b.of}`);
      } else {
        const h = flatA ? a : b, v = flatA ? b : a;
        if (v.x1 > lo(h, 'x') + 1 && v.x1 < hi(h, 'x') - 1 && h.y1 > lo(v, 'y') + 1 && h.y1 < hi(v, 'y') - 1) warn(`lines cross: ${a.of} / ${b.of}`);
      }
    }
  }
  for (let i = 0; i < shapes.length; i++) {
    for (let j = i + 1; j < shapes.length; j++) {
      const a = shapes[i], b = shapes[j];
      if (a.x < b.x + b.w - 1 && b.x < a.x + a.w - 1 && a.y < b.y + b.h - 1 && b.y < a.y + a.h - 1) warn(`shapes overlap: ${a.name} / ${b.name}`);
    }
  }
}
const segments = (pts, of) => pts.slice(1).map((q, i) => ({ x1: pts[i][0], y1: pts[i][1], x2: q[0], y2: q[1], of }));
const swatches = (x, y) => {
  let s = '';
  for (const d of Object.values(DOMAINS)) {
    s += R(x, y - 11, 14, 14, { fill: d.color, stroke: d.color, rx: 3 }) + T(x + 21, y, d.name, { fs: 12.5, fill: C.muted });
    x += tw(d.name, 12.5) + 52;
  }
  return [s, x];
};

// ---------------------------------------------------------------- physical: crow's foot
const TW = 310, GAP = 96, X0 = 96, HEAD = 46, ROW = 22;

function physical(spec, warn) {
  const tables = Object.entries(spec.tables).map(([name, t]) => ({ name, ...t }));
  for (const t of tables) t.h = HEAD + t.cols.length * ROW + (t.more ? 20 : 0) + (t.unique ? 22 : 0);
  const tops = [];
  let y = 72;
  for (let r = 0; r < 4; r++) { tops.push(y); y += Math.max(...tables.filter((t) => t.row === r).map((t) => t.h)) + 92; }
  const g = { x: (c) => X0 + c * (TW + GAP), gap: (c) => X0 + c * (TW + GAP) + TW + GAP / 2, above: (r) => tops[r] - 46, L0: 34, L1: 66 };
  g.R = g.x(3) + TW + 46;
  const N = {};
  for (const t of tables) { t.x = g.x(t.col); t.y = tops[t.row]; t.w = TW; N[t.name] = t; }

  const anchor = ([name, side, at]) => {
    const t = N[name];
    if (side === 't' || side === 'b') return [t.x + t.w * at, side === 't' ? t.y : t.y + t.h];
    if (at === 'head') return [side === 'l' ? t.x : t.x + t.w, t.y + HEAD / 2];
    const i = t.cols.findIndex((c) => c.name === at);
    if (i < 0) warn(`${name} has no column ${at}`);
    return [side === 'l' ? t.x : t.x + t.w, t.y + HEAD + i * ROW + ROW / 2];
  };

  let lines = '', ends = '', boxes = '';
  const segs = [];
  for (const e of spec.links) {
    const p = anchor(e.a), q = anchor(e.b), name = `${e.a[0]} → ${e.b[0]}`;
    let pts;
    if (e.via) pts = [p, ...e.via(g, p, q), q];
    else if ('lr'.includes(e.a[1])) { const mx = e.mid ? e.mid(g) : (p[0] + q[0]) / 2; pts = Math.abs(p[1] - q[1]) < 1 ? [p, q] : [p, [mx, p[1]], [mx, q[1]], q]; } else pts = [p, q];
    segs.push(...segments(pts, name));
    lines += L(pts, { sw: 1.3 });
    ends += end(e.ea, pts[1], pts[0]) + end(e.eb, pts[pts.length - 2], pts[pts.length - 1]);
  }

  for (const t of tables) {
    const { x, y: ty, w, h } = t, color = DOMAINS[t.domain].color;
    boxes += `<rect x="${x}" y="${ty}" width="${w}" height="${h}" rx="6" fill="#fff"/>` +
      `<path d="M${x} ${ty + HEAD}V${ty + 6}q0 -6 6 -6H${x + w - 6}q6 0 6 6V${ty + HEAD}Z" fill="${color}"/>` +
      T(x + w / 2, ty + 21, t.name, { fs: 14.5, bold: true, anchor: 'middle', fill: '#fff' }) +
      T(x + w / 2, ty + 37, t.db, { fs: 11, anchor: 'middle', fill: '#D9E4F5' });
    t.cols.forEach((c, i) => {
      const yy = ty + HEAD + i * ROW, pk = c.flags.includes('P');
      const keys = [pk && 'PK', c.flags.includes('F') && 'FK', c.flags.includes('U') && 'UQ'].filter(Boolean).join(' ');
      if (pk) boxes += `<rect x="${x + 1}" y="${yy}" width="${w - 2}" height="${ROW}" fill="#EEF3FB"/>`;
      if (i) boxes += L([[x, yy], [x + w, yy]], { stroke: '#E1E7F1', sw: 1 });
      if (keys) boxes += T(x + 9, yy + 15, keys, { fs: 9.5, bold: true, fill: pk ? C.ink : C.accent });
      boxes += T(x + 52, yy + 15, c.name, { fs: 12.5, bold: pk, max: 140 }) +
        T(x + w - 38, yy + 15, c.type, { fs: 11.5, anchor: 'end', fill: C.muted }) +
        (c.flags.includes('N') ? T(x + w - 9, yy + 15, 'null', { fs: 10.5, italic: true, anchor: 'end', fill: C.muted }) : '');
    });
    let yy = ty + HEAD + t.cols.length * ROW;
    if (t.more) { boxes += T(x + 52, yy + 13, `+ ${t.more} багана`, { fs: 11, italic: true, fill: C.muted }); yy += 20; }
    if (t.unique) boxes += L([[x, yy], [x + w, yy]], { stroke: color, sw: 1 }) + T(x + 9, yy + 15, `UQ (${t.unique})`, { fs: 11, bold: true, fill: C.accent, max: w - 14 });
    boxes += `<rect x="${x}" y="${ty}" width="${w}" height="${h}" rx="6" fill="none" stroke="${color}" stroke-width="1.3"/>`;
  }
  check(segs, tables.map((t) => ({ x: t.x, y: t.y, w: t.w, h: t.h, name: t.name })), warn);

  // legend
  const W = g.R + 36, ly = y - 34;
  let [legend, x] = swatches(X0, ly);
  const sample = (kind, text) => {
    const x1 = x + 34;
    legend += L([[x, ly - 4], [x1, ly - 4]], { sw: 1.3 }) + end(kind, [x, ly - 4], [x1, ly - 4]) + T(x1 + 9, ly, text, { fs: 12.5, fill: C.muted });
    x = x1 + tw(text, 12.5) + 34;
  };
  legend += L([[x, ly - 16], [x, ly + 8]], { stroke: '#C5D0E2' });
  x += 22;
  sample('one', 'яг нэг'); sample('zone', 'тэг эсвэл нэг'); sample('zmany', 'тэг эсвэл олон'); sample('omany', 'нэг буюу олон');
  legend += T(X0, ly + 28, 'PK анхдагч түлхүүр · FK гадаад түлхүүр · UQ давхцахгүй · null: хоосон байж болно · «+ n багана»: нэмэлт боломжийн болон Django-ийн дотоод багана', { fs: 12.5, fill: C.muted });
  return doc(W, ly + 56, 'erd', spec.title, lines + boxes + ends + legend);
}

// ---------------------------------------------------------------- conceptual: Chen
const CELL = 600, CX = 100, EW = 300, EH = 46, OW = 130, OH = 30, DW = 130, DH = 64;

function chen(spec, warn) {
  const g = { x: (c) => CX + c * CELL, y: (r) => 138 + r * 300, L0: 42, L1: 94 };
  g.above = (r) => g.y(r) - (r ? 42 : 48);
  g.R = g.x(3) + 530;
  const ents = Object.fromEntries(Object.entries(spec.entities).map(([name, e]) => [name, { name, ...e, x: g.x(e.col) + 40, y: g.y(e.row) }]));
  const shapes = Object.values(ents).map((e) => ({ x: e.x, y: e.y, w: EW, h: EH, name: e.name }));

  let trunks = '', lines = '', nodes = '', marks = '';
  // attributes: two tidy columns hung on a stem under their object
  for (const e of Object.values(ents)) {
    const color = DOMAINS[e.domain].color, stem = g.x(e.col) + 300;
    e.attrs.forEach((a, i) => {
      const cx = stem + (i % 2 ? 80 : -80), cy = e.y + EH + 30 + Math.floor(i / 2) * 40;
      trunks += L([[stem, e.y + EH], [stem, cy], [cx, cy]], { stroke: '#94A3B8', sw: 1.1 });
      nodes += `<ellipse cx="${cx}" cy="${cy}" rx="${OW / 2}" ry="${OH / 2}" fill="#fff" stroke="${color}" stroke-width="1.2"/>` +
        T(cx, cy + 4, a, { fs: 12, anchor: 'middle', bold: a === 'id', underline: a === 'id', max: OW - 12 });
      shapes.push({ x: cx - OW / 2, y: cy - OH / 2, w: OW, h: OH, name: `${e.name}.${a}` });
    });
    nodes += R(e.x, e.y, EW, EH, { fill: color, stroke: color, rx: 5 }) + T(e.x + EW / 2, e.y + 29, e.name, { fs: 15, bold: true, anchor: 'middle', fill: '#fff' });
  }

  const anchor = ([name, side, at]) => {
    const e = ents[name];
    if (side === 't' || side === 'b') return [g.x(e.col) + at, side === 't' ? e.y : e.y + EH];
    return [side === 'l' ? e.x : e.x + EW, e.y + at];
  };
  const segs = [];
  for (const r of spec.relations) {
    const p = anchor(r.a), q = anchor(r.b), name = `${r.label} (${r.a[0]}–${r.b[0]})`;
    const pts = [p, ...(r.via ? r.via(g, p, q) : []), q];
    const [dx, dy] = r.d(g, p, q);
    segs.push(...segments(pts, name));
    lines += L(pts, { sw: 1.3 });
    marks += poly([[dx, dy - DH / 2], [dx + DW / 2, dy], [dx, dy + DH / 2], [dx - DW / 2, dy]], { fill: C.tealSoft, stroke: C.teal, sw: 1.5 }) +
      T(dx, dy + 4.5, r.label, { fs: 12.5, bold: true, anchor: 'middle', max: DW - 26 });
    shapes.push({ x: dx - DW / 2, y: dy - DH / 2, w: DW, h: DH, name: `diamond ${name}`, of: name });
    // the numbers sit beside the line, just outside the box they count
    for (const [[x, y], [nx, ny], n] of [[p, pts[1], r.ca], [q, pts[pts.length - 2], r.cb]]) {
      const flat = Math.abs(y - ny) < 1;
      marks += flat ? T(x + Math.sign(nx - x) * 11, y - 5, n, { fs: 13, bold: true, anchor: 'middle' })
        : T(x + 11, y + Math.sign(ny - y) * 14 + 4, n, { fs: 13, bold: true, anchor: 'middle' });
    }
  }
  check(segs, shapes, warn);

  const ly = g.y(3) + 270;
  let [legend, x] = swatches(CX + 40, ly);
  legend += L([[x, ly - 16], [x, ly + 8]], { stroke: '#C5D0E2' });
  x += 24;
  legend += R(x, ly - 12, 30, 17, { rx: 3, fill: C.border }) + label(x + 38, ly, 'объект', { fs: 12.5, anchor: 'start' });
  x += 112;
  legend += poly([[x + 15, ly - 14], [x + 34, ly - 4], [x + 15, ly + 6], [x - 4, ly - 4]], { fill: C.tealSoft, stroke: C.teal }) + T(x + 42, ly, 'холбоос', { fs: 12.5, fill: C.muted });
  x += 130;
  legend += `<ellipse cx="${x + 17}" cy="${ly - 4}" rx="20" ry="10" fill="#fff" stroke="${C.border}"/>` + T(x + 45, ly, 'атрибут (доогуур зураастай нь түлхүүр)', { fs: 12.5, fill: C.muted });
  x += tw('атрибут (доогуур зураастай нь түлхүүр)', 12.5) + 76;
  legend += T(x, ly, '1 / N  холбоосын чанар', { fs: 12.5, fill: C.muted });
  return doc(g.R + 100, ly + 38, 'erd', spec.title, lines + trunks + nodes + marks + legend);
}

export const renderEr = (spec, warn) => (spec.kind === 'chen' ? chen : physical)(spec, warn);
