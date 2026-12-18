// UML sequence diagram. Participants: [id, kind, name] with kind actor | boundary | control | service | entity | framework.
// Items: ['m', from, to, text] call · ['r', from, to, text] reply · ['s', who, text] self call · ['div', text]
//        ['alt', [cond, items], [cond, items]…] · ['opt'|'loop'|'critical', cond, items]
import { C, T, R, L, end, actor, doc, label, tw } from './kit.mjs';

const FS = 15, TOP = 62, HEAD = 68;

const walk = (items, visit) => {
  for (const it of items) {
    if (it[0] === 'alt') it.slice(1).forEach(([, sub]) => walk(sub, visit));
    else if (['opt', 'loop', 'critical'].includes(it[0])) walk(it[2], visit);
    else visit(it);
  }
};

export function renderSequence(spec, warn) {
  const P = spec.ps.map(([id, kind, name], i) => ({ id, kind, name, i, w: kind === 'actor' ? 100 : Math.max(110, tw(name, 15, true) + 22, tw(`«${kind}»`, 12.5) + 22) }));
  const by = Object.fromEntries(P.map((p) => [p.id, p]));
  const gaps = P.slice(1).map((p, i) => (P[i].w + p.w) / 2 + 16);
  const needs = [];
  let n = 0;
  walk(spec.items, (it) => {
    if (it[0] === 'm' || it[0] === 'r') {
      const [a, b] = [by[it[1]], by[it[2]]];
      if (!a || !b) { warn(`unknown participant in: ${it[3]}`); return; }
      needs.push([Math.min(a.i, b.i), Math.max(a.i, b.i), tw(`${++n}: ${it[3]}`, FS) + 24]);
    } else if (it[0] === 's') { n++; const a = by[it[1]]; if (a.i < P.length - 1) needs.push([a.i, a.i + 1, tw(`${n}: ${it[2]}`, FS) + 52]); }
  });
  needs.sort((a, b) => a[1] - a[0] - (b[1] - b[0]));
  for (const [i, j, need] of needs) {
    const have = gaps.slice(i, j).reduce((s, g) => s + g, 0);
    if (have < need) for (let k = i; k < j; k++) gaps[k] += (need - have) / (j - i);
  }
  let x = 40 + P[0].w / 2;
  P.forEach((p, i) => { p.x = x; x += gaps[i] ?? 0; });

  const open = Object.fromEntries(P.map((p) => [p.id, null]));   // the running activation of each lifeline
  let frames = '', tags = '', msgs = '', bars = '', y = TOP + HEAD + 14, no = 0, right = P[P.length - 1].x + P[P.length - 1].w / 2;
  const bar = (p, y0, y1, depth) => { bars += R(p.x - 5 + depth * 5, y0, 10, Math.max(12, y1 - y0), { fill: C.accentSoft, stroke: C.accent, sw: 1 }); };

  const close = (p, till) => { const o = open[p.id]; if (o) { bar(p, o.start, till ?? o.last + 8, 0); open[p.id] = null; } };
  const touch = (p, at) => { if (open[p.id]) open[p.id].last = at; };
  const short = (kind) => kind === 'entity' || kind === 'database';

  // returns [left, right] of everything it drew, so the frames around it fit
  function run(items, depth) {
    let lo = Infinity, hi = -Infinity;
    const span = (a, b) => { lo = Math.min(lo, a); hi = Math.max(hi, b); };
    for (const it of items) {
      if (it[0] === 'm' || it[0] === 'r') {
        const [a, b] = [by[it[1]], by[it[2]]];
        const back = it[0] === 'r', dir = b.x > a.x ? 1 : -1;
        y += 31; no++;
        const text = `${no}: ${it[3]}`;
        const x1 = a.x + dir * (open[a.id] ? 5 : 0), x2 = b.x - dir * (open[b.id] || (!back && b.kind !== 'actor') ? 5 : 0);
        msgs += L([[x1, y], [x2, y]], { dash: back ? '6 4' : undefined }) + end(back ? 'arrow' : 'solid', [x1, y], [x2, y]);
        msgs += label((a.x + b.x) / 2, y - 6, text, { fs: FS, fill: back ? C.muted : C.ink });
        span(Math.min(a.x, b.x, (a.x + b.x) / 2 - tw(text, FS) / 2), Math.max(a.x, b.x, (a.x + b.x) / 2 + tw(text, FS) / 2));
        touch(a, y);
        if (back) { close(a, y); touch(b, y); }
        else if (short(b.kind)) bar(b, y - 2, y + 12, 0);
        else if (b.kind !== 'actor') { close(b); open[b.id] = { start: y, last: y }; }   // one activation per request
      } else if (it[0] === 's') {
        const a = by[it[1]]; y += 30; no++;
        const text = `${no}: ${it[2]}`;
        msgs += L([[a.x + 5, y], [a.x + 36, y], [a.x + 36, y + 16], [a.x + 9, y + 16]]) + end('solid', [a.x + 36, y + 16], [a.x + 9, y + 16]);
        msgs += label(a.x + 43, y + 12, text, { fs: FS, anchor: 'start', fill: C.ink });
        bar(a, y + 14, y + 28, open[a.id] ? 1 : 0);
        touch(a, y + 28);
        span(a.x, a.x + 43 + tw(text, FS)); y += 18;
      } else if (it[0] === 'div') {
        y += 36;
        const w = tw(it[1], 15, true) + 30;
        msgs += L([[24, y - 5], [right + 16, y - 5]], { stroke: '#A9B8D0', dash: '2 3' }) + R(40, y - 17, w, 25, { fill: C.head, rx: 4 }) + T(40 + w / 2, y + 1, it[1], { fs: 15, bold: true, anchor: 'middle' });
        y += 4; span(P[0].x, P[P.length - 1].x);
      } else {
        const kind = it[0];
        const parts = kind === 'alt' ? it.slice(1) : [[it[1], it[2]]];
        y += 20; const y0 = y; y += 8;
        const cuts = [];
        let a = Infinity, b = -Infinity;
        const before = { ...open };
        for (const p of P) if (before[p.id]) before[p.id] = { ...before[p.id] };
        parts.forEach(([cond, sub], k) => {
          if (k) {   // each branch of an alt starts from the activations that were running before it
            for (const p of P) if (open[p.id] && open[p.id].start !== before[p.id]?.start) close(p);
            for (const p of P) open[p.id] = before[p.id] ? { ...before[p.id] } : null;
            y += 16; cuts.push([y, cond]); y += 9;
          }
          const [l, r] = run(sub, depth + 1);
          a = Math.min(a, l); b = Math.max(b, r);
        });
        y += 18;
        const head = tw(kind, 14, true) + 22;
        const x0 = a - 18, x3 = Math.max(b + 18, x0 + head + tw(`[${parts[0][0]}]`, 14) + 24);
        frames += R(x0, y0, x3 - x0, y - y0, { fill: 'none', stroke: kind === 'critical' ? C.teal : C.muted, sw: 1.1 });
        tags += `<path d="M ${x0} ${y0} h ${head} v 10 l -8 8 h ${-(head - 8)} z" fill="${kind === 'critical' ? C.tealSoft : C.head}" stroke="${C.muted}" stroke-width="1"/>`;
        tags += T(x0 + 8, y0 + 14, kind, { fs: 14, bold: true });
        msgs += label(x0 + head + 8, y0 + 14, `[${parts[0][0]}]`, { anchor: 'start', fs: 14 });
        for (const [cy, cond] of cuts) { frames += L([[x0, cy], [x3, cy]], { stroke: C.muted, dash: '6 4' }); msgs += label(x0 + 10, cy + 16, `[${cond}]`, { anchor: 'start', fs: 14 }); }
        span(x0, x3); right = Math.max(right, x3);
      }
    }
    return [lo, hi];
  }
  const [, hi] = run(spec.items, 0);
  const bottom = y + 30;
  for (const p of P) close(p);

  let heads = '', life = '';
  for (const p of P) {
    if (p.kind === 'actor') { heads += actor(p.x, TOP - 4, p.name); life += L([[p.x, TOP + HEAD + 4], [p.x, bottom]], { stroke: '#8494AE', dash: '5 5' }); continue; }
    const fill = p.kind === 'entity' ? C.tealSoft : p.kind === 'boundary' ? '#FFFFFF' : C.head;
    heads += R(p.x - p.w / 2, TOP + 10, p.w, 46, { fill }) + T(p.x, TOP + 27, `«${p.kind}»`, { fs: 12.5, anchor: 'middle', fill: C.muted }) +
      T(p.x, TOP + 47, p.name, { fs: 15, bold: true, anchor: 'middle', max: p.w - 8 });
    life += L([[p.x, TOP + 56], [p.x, bottom]], { stroke: '#8494AE', dash: '5 5' });
  }
  const W = Math.max(right, hi, P[P.length - 1].x + P[P.length - 1].w / 2) + 40;
  return doc(W, bottom + 30, 'sd', spec.title, life + frames + bars + tags + msgs + heads);
}
