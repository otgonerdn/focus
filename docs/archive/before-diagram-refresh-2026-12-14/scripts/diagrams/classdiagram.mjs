// Hand-laid-out UML class diagram -> SVG. Boxes sit on a (col, row) grid; edges are straight or routed by small functions.
import { PALETTE, wrap, arrowHead } from './swimlane.mjs';
const FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif";
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const HEAD = { admin: '#8B5CF6', seller: '#FB923C', guest: '#94A3B8', customer: '#3B82F6', catalog: '#14B8A6', order: '#6366F1', review: '#EAB308' };
const INK = { admin: '#6D28D9', seller: '#C2410C', guest: '#334155', customer: '#1D4ED8', catalog: '#0F766E', order: '#4338CA', review: '#A16207' };

export function renderClass(spec) {
  const { title, classes, edges } = spec;
  const BW = 214, GX = 100, GY = 64, PADX = 36, TOP = 64, LH = 19;
  const boxes = {};
  for (const c of classes) {
    const attrs = c.attrs ?? [], meths = c.methods ?? [];
    const h = 44 + (attrs.length ? attrs.length * LH + 12 : 8) + (meths.length ? meths.length * LH + 12 : 0);
    boxes[c.id] = { ...c, w: BW, h, attrs, meths };
  }
  const cols = Math.max(...classes.map((c) => c.col)) + 1, rows = Math.max(...classes.map((c) => c.row)) + 1;
  const rowH = Array.from({ length: rows }, (_, r) => Math.max(0, ...classes.filter((c) => c.row === r).map((c) => boxes[c.id].h)));
  const rowY = []; let y = TOP; for (let r = 0; r < rows; r++) { rowY.push(y); y += rowH[r] + GY; }
  for (const b of Object.values(boxes)) { b.x = PADX + b.col * (BW + GX); b.y = rowY[b.row] + (rowH[b.row] - b.h) / 2; b.cx = b.x + BW / 2; b.cy = b.y + b.h / 2; }
  const W = PADX * 2 + cols * BW + (cols - 1) * GX, chanY = y - GY + 38, H = chanY + 56;
  const anchor = (b, side, off = 0) => side === 'r' ? [b.x + b.w, b.cy + off] : side === 'l' ? [b.x, b.cy + off] : side === 't' ? [b.cx + off, b.y] : [b.cx + off, b.y + b.h];

  const o = [];
  o.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="${FONT}" font-size="13">`);
  o.push(`<rect width="${W}" height="${H}" fill="#fff"/>`);
  if (title) o.push(`<text x="${PADX}" y="34" font-size="18" font-weight="700" fill="#0F172A">${esc(title)}</text>`);

  const labels = [];
  for (const e of edges) {
    const a = boxes[e.from], b = boxes[e.to]; let pts;
    if (e.route) pts = e.route(a, b, { anchor, chanY, W });
    else if (a.col === b.col) pts = a.row < b.row ? [anchor(a, 'b'), anchor(b, 't')] : [anchor(a, 't'), anchor(b, 'b')];
    else pts = a.col < b.col ? [anchor(a, 'r'), anchor(b, 'l')] : [anchor(a, 'l'), anchor(b, 'r')];
    const last = pts[pts.length - 1], prev = pts[pts.length - 2];
    const dx = last[0] - prev[0], dy = last[1] - prev[1], dl = Math.hypot(dx, dy) || 1, ux = dx / dl, uy = dy / dl;
    if (e.kind === 'inherit') {
      const bx = last[0] - ux * 14, by = last[1] - uy * 14; const body = pts.slice(0, -1).concat([[bx, by]]);
      o.push(`<polyline points="${body.map((p) => p.join(',')).join(' ')}" fill="none" stroke="#334155" stroke-width="1.5" stroke-linejoin="round"/>`);
      o.push(`<polygon points="${last[0]},${last[1]} ${(bx - uy * 7).toFixed(1)},${(by + ux * 7).toFixed(1)} ${(bx + uy * 7).toFixed(1)},${(by - ux * 7).toFixed(1)}" fill="#fff" stroke="#334155" stroke-width="1.5" stroke-linejoin="round"/>`);
    } else {
      o.push(`<polyline points="${pts.map((p) => p.join(',')).join(' ')}" fill="none" stroke="#334155" stroke-width="1.5" stroke-linejoin="round" ${e.kind === 'dep' ? 'stroke-dasharray="6 4"' : ''}/>`);
      const bx = last[0] - ux * 10, by = last[1] - uy * 10;
      o.push(`<polyline points="${(bx - uy * 5.5).toFixed(1)},${(by + ux * 5.5).toFixed(1)} ${last[0]},${last[1]} ${(bx + uy * 5.5).toFixed(1)},${(by - ux * 5.5).toFixed(1)}" fill="none" stroke="#334155" stroke-width="1.5" stroke-linejoin="round"/>`);
    }
    const s0 = pts[0], s1 = pts[1], t1 = pts[pts.length - 2], t0 = pts[pts.length - 1];
    const dirv = (p, q) => { const dx = q[0] - p[0], dy = q[1] - p[1]; return Math.abs(dx) > Math.abs(dy) ? [Math.sign(dx), 0] : [0, Math.sign(dy)]; };
    if (e.m1) { const d = dirv(s0, s1); labels.push({ t: e.m1, x: s0[0] + d[0] * 12 + (d[0] ? 0 : 11), y: s0[1] + d[1] * 14 + (d[1] ? 0 : -8), a: 'middle', sm: true }); }
    if (e.m2) { const d = dirv(t1, t0); labels.push({ t: e.m2, x: t0[0] - d[0] * 15 + (d[0] ? 0 : 12), y: t0[1] - d[1] * 18 + (d[1] ? 0 : -8), a: 'middle', sm: true }); }
    if (e.label) {
      let k = e.seg ?? 0, bestLen = -1; if (e.seg === undefined) pts.slice(0, -1).forEach((p, i) => { const l = Math.abs(pts[i + 1][0] - p[0]) + Math.abs(pts[i + 1][1] - p[1]); if (l > bestLen) { bestLen = l; k = i; } });
      const p = pts[k], q = pts[k + 1]; const vertical = Math.abs(p[0] - q[0]) < 1;
      labels.push({ t: e.label, x: (p[0] + q[0]) / 2 + (e.lx ?? 0) + (vertical ? 8 : 0), y: (p[1] + q[1]) / 2 + (e.ly ?? 0) + (vertical ? 4 : -7), a: vertical ? 'start' : 'middle', it: true });
    }
  }
  for (const b of Object.values(boxes)) {
    const g = b.group; const hy = b.y;
    o.push(`<rect x="${b.x + 2}" y="${b.y + 3}" width="${b.w}" height="${b.h}" rx="9" fill="#0F172A" opacity=".06"/>`);
    o.push(`<rect x="${b.x}" y="${b.y}" width="${b.w}" height="${b.h}" rx="9" fill="#fff" stroke="${HEAD[g]}" stroke-width="1.6"/>`);
    o.push(`<path d="M${b.x} ${hy + 44} V${hy + 9} a9 9 0 0 1 9 -9 H${b.x + b.w - 9} a9 9 0 0 1 9 9 V${hy + 44} z" fill="${HEAD[g]}"/>`);
    o.push(`<text x="${b.cx}" y="${hy + 20}" text-anchor="middle" font-size="15" font-weight="700" fill="#fff">${esc(b.id)}</text>`);
    o.push(`<text x="${b.cx}" y="${hy + 36}" text-anchor="middle" font-size="10.5" fill="#fff" fill-opacity=".92">${esc(b.sub)}</text>`);
    let yy = hy + 44;
    if (b.attrs.length) { yy += 6; for (const t of b.attrs) { yy += LH; o.push(`<text x="${b.x + 14}" y="${yy - 5}" fill="#0F172A">${esc(t)}</text>`); } yy += 6; } else yy += 8;
    if (b.meths.length) {
      o.push(`<line x1="${b.x}" x2="${b.x + b.w}" y1="${yy}" y2="${yy}" stroke="${HEAD[g]}" stroke-opacity=".6"/>`); yy += 6;
      for (const [m, uc] of b.meths) { yy += LH; o.push(`<text x="${b.x + 14}" y="${yy - 5}" fill="#0F172A">+ ${esc(m)}</text><text x="${b.x + b.w - 12}" y="${yy - 5}" text-anchor="end" font-size="11" font-weight="700" fill="${INK[g]}">${esc(uc)}</text>`); }
    }
  }
  for (const l of labels) {
    const w = l.t.length * (l.sm ? 6.6 : 6.9) + 8; const x0 = l.a === 'start' ? l.x - 3 : l.x - w / 2;
    o.push(`<rect x="${x0}" y="${l.y - 11}" width="${w}" height="15" rx="3" fill="#fff" fill-opacity="${l.sm ? 0.85 : 0.95}"/><text x="${l.a === 'start' ? l.x + 1 : l.x}" y="${l.y}" text-anchor="${l.a}" font-size="${l.sm ? 11.5 : 12}" ${l.it ? 'font-style="italic"' : 'font-weight="700"'} fill="${l.sm ? '#0F172A' : '#475569'}">${esc(l.t)}</text>`);
  }
  // legend
  o.push(`<text x="${W - PADX}" y="${H - 24}" text-anchor="end" font-size="11.5" fill="#64748B">UC — use case · ER — ER диаграмын entity · хоосон гурвалжин — удамшил · тасархай сум — хандана</text>`);
  o.push('</svg>');
  return o.join('\n');
}
