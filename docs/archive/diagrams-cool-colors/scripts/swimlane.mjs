// Swimlane activity diagram -> SVG string. Lanes are horizontal bands (one per actor), steps sit in a
// (lane, col[, sub]) cell, and edges are routed as orthogonal polylines. No browser needed.
export const PALETTE = {
  guest:    { fill: '#F1F5F9', stroke: '#94A3B8', ink: '#334155' },
  customer: { fill: '#DBEAFE', stroke: '#3B82F6', ink: '#1D4ED8' },
  seller:   { fill: '#CFFAFE', stroke: '#0891B2', ink: '#155E75' },
  admin:    { fill: '#EDE9FE', stroke: '#8B5CF6', ink: '#6D28D9' },
  system:   { fill: '#D1FAE5', stroke: '#059669', ink: '#065F46' },
};
const FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif";
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const CW = 0.57; // average glyph width / font size for Cyrillic
// Arrow head as a plain polygon (Figma's SVG import ignores <marker>).
export function arrowHead(p, q, len = 9, half = 4.6, fill = '#475569') {
  const dx = q[0] - p[0], dy = q[1] - p[1], d = Math.hypot(dx, dy) || 1, ux = dx / d, uy = dy / d;
  const bx = q[0] - ux * len, by = q[1] - uy * len;
  return `<polygon points="${q[0]},${q[1]} ${(bx - uy * half).toFixed(1)},${(by + ux * half).toFixed(1)} ${(bx + uy * half).toFixed(1)},${(by - ux * half).toFixed(1)}" fill="${fill}"/>`;
}
export function wrap(text, fs, maxW) {
  const words = text.split(/\s+/); const lines = []; let cur = '';
  for (const w of words) {
    const t = cur ? cur + ' ' + w : w;
    if (t.length * fs * CW > maxW && cur) { lines.push(cur); cur = w; } else cur = t;
  }
  if (cur) lines.push(cur);
  return lines;
}

export function renderSwimlane(spec) {
  const { title, lanes, nodes, edges } = spec;
  const colW = spec.colW ?? 200, nodeW = spec.nodeW ?? 168, fs = spec.fs ?? 13;
  const LABEL_W = 44, PAD_L = 24, TOP = title ? 56 : 20, LANE_PAD = 26, SUBGAP = 40;
  const N = Object.fromEntries(nodes.map((n) => [n.id, n]));
  // node sizes
  for (const n of nodes) {
    n.sub = n.sub ?? 0;
    if (n.kind === 'start' || n.kind.startsWith('end')) { n.lines = [n.text]; n.w = Math.max(84, n.text.length * fs * CW + 28); n.h = 32; continue; }
    if (n.kind === 'decision') {
      n.lines = wrap(n.text, fs, (spec.decW ?? 190) * 0.56); n.w = spec.decW ?? 190; n.h = Math.max(92, n.lines.length * (fs + 3) + 52); continue;
    }
    n.lines = wrap(n.text, fs, nodeW - 24);
    n.w = nodeW; n.h = Math.max(46, (n.uc ? 16 : 0) + n.lines.length * (fs + 3) + 18);
  }
  // lane geometry
  let y = TOP; const L = {};
  for (const lane of lanes) {
    const ns = nodes.filter((n) => n.lane === lane.id);
    const subs = Math.max(0, ...ns.map((n) => n.sub)) + 1;
    const hs = []; for (let s = 0; s < subs; s++) hs.push(Math.max(46, ...ns.filter((n) => n.sub === s).map((n) => n.h)));
    const h = LANE_PAD * 2 + hs.reduce((a, b) => a + b, 0) + SUBGAP * (subs - 1);
    L[lane.id] = { ...lane, y, h, hs, subs }; y += h;
  }
  const colMax = Math.max(...nodes.map((n) => n.col));
  const W = PAD_L + LABEL_W + (colMax + 1) * colW + 40, H = y + 24;
  const colX = (c) => PAD_L + LABEL_W + c * colW + colW / 2;
  for (const n of nodes) {
    const l = L[n.lane]; let top = l.y + LANE_PAD; for (let s = 0; s < n.sub; s++) top += l.hs[s] + SUBGAP;
    n.cx = colX(n.col) + (n.dx ?? 0); n.cy = top + l.hs[n.sub] / 2;
  }
  const side = (n, d) => d === 'r' ? [n.cx + n.w / 2, n.cy] : d === 'l' ? [n.cx - n.w / 2, n.cy] : d === 't' ? [n.cx, n.cy - n.h / 2] : [n.cx, n.cy + n.h / 2];

  const out = [];
  out.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="${FONT}" font-size="${fs}">`);
  out.push(`<rect width="${W}" height="${H}" fill="#fff"/>`);
  if (title) out.push(`<text x="${PAD_L}" y="32" font-size="18" font-weight="700" fill="#0F172A">${esc(title)}</text>`);
  // lanes
  for (const l of Object.values(L)) {
    const p = PALETTE[l.color];
    out.push(`<rect x="${PAD_L}" y="${l.y}" width="${W - PAD_L - 16}" height="${l.h}" fill="${p.fill}" fill-opacity="0.45" stroke="${p.stroke}"/>`);
    out.push(`<rect x="${PAD_L}" y="${l.y}" width="${LABEL_W}" height="${l.h}" fill="${p.fill}" stroke="${p.stroke}"/>`);
    out.push(`<text transform="translate(${PAD_L + LABEL_W / 2 + 5} ${l.y + l.h / 2}) rotate(-90)" text-anchor="middle" font-size="14" font-weight="700" fill="${p.ink}">${esc(l.name)}</text>`);
  }
  // edges (under nodes)
  const chanUse = {};
  const labels = [];
  for (const e of edges) {
    const s = N[e.from], t = N[e.to];
    let o = e.out, i = e.in; let pts;
    const back = t.col < s.col;
    if (!back) {
      if (t.col === s.col) { o ??= t.cy > s.cy ? 'b' : 't'; i ??= t.cy > s.cy ? 't' : 'b'; }
      else { o ??= 'r'; i ??= 'l'; }
    }
    if (back) {
      o ??= 'b';
      const tl = L[t.lane], sl = L[s.lane];
      let chy, ti;
      if (tl.y < sl.y) { chy = tl.y + tl.h - 9 - 8 * (chanUse[t.lane + 'b'] = (chanUse[t.lane + 'b'] ?? -1) + 1); ti = 'b'; }
      else if (tl.y > sl.y) { chy = tl.y + 9 + 8 * (chanUse[t.lane + 't'] = (chanUse[t.lane + 't'] ?? -1) + 1); ti = 't'; }
      else { chy = tl.y + 9 + 8 * (chanUse[t.lane + 't'] = (chanUse[t.lane + 't'] ?? -1) + 1); ti = 't'; o = 't'; }
      const [tx, ty] = side(t, ti); const [sx, sy] = side(s, o);
      pts = o === 'l' ? [[sx, sy], [sx - 22, sy], [sx - 22, chy], [tx, chy], [tx, ty]] : [[sx, sy], [sx, chy], [tx, chy], [tx, ty]];
    } else {
      const [sx, sy] = side(s, o); const [tx, ty] = side(t, i);
      if (i === 'l' && o === 'r') { if (Math.abs(sy - ty) < 1) pts = [[sx, sy], [tx, ty]]; else { const xm = e.xm ?? tx - (spec.xmGap ?? 18); pts = [[sx, sy], [xm, sy], [xm, ty], [tx, ty]]; } }
      else if (o === 'r' && i === 't') pts = [[sx, sy], [tx, sy], [tx, ty]];
      else if (i === 'l') pts = [[sx, sy], [sx, ty], [tx, ty]];
      else if (Math.abs(sx - tx) < 1) pts = [[sx, sy], [tx, ty]];
      else { const ym = (sy + ty) / 2; pts = [[sx, sy], [sx, ym], [tx, ym], [tx, ty]]; }
    }
    out.push(`<polyline points="${pts.map((p) => p.join(',')).join(' ')}" fill="none" stroke="#475569" stroke-width="1.5" stroke-linejoin="round" ${e.dash ? 'stroke-dasharray="5 4"' : ''}/>`);
    out.push(arrowHead(pts[pts.length - 2], pts[pts.length - 1]));
    if (e.label) {
      const k = e.lseg ?? 0; const a = pts[k], b = pts[k + 1]; const vertical = Math.abs(a[0] - b[0]) < 1;
      const len = Math.abs(vertical ? b[1] - a[1] : b[0] - a[0]);
      if (vertical) labels.push({ text: e.label, x: a[0] + 7, y: a[1] + (b[1] > a[1] ? 20 : -8) + (e.ly ?? 0), anchor: 'start' });
      else {
        const lw = e.label.length * 7 + 8; const dir = b[0] > a[0] ? 1 : -1;
        const x = len > lw + 40 ? a[0] + dir * (lw / 2 + 8) : (a[0] + b[0]) / 2;
        labels.push({ text: e.label, x: x + (e.lx ?? 0), y: a[1] - 9 + (e.ly ?? 0), anchor: 'middle' });
      }
    }
  }
  // nodes
  for (const n of nodes) {
    const p = PALETTE[n.color ?? L[n.lane].color]; const x = n.cx - n.w / 2, yy = n.cy - n.h / 2;
    const lh = fs + 3; let ty0 = n.cy - ((n.lines.length - 1) * lh) / 2 + fs * 0.35;
    const txt = (fill, weight = 400) => n.lines.map((ln, k) => `<text x="${n.cx}" y="${ty0 + k * lh + (n.uc ? 8 : 0)}" text-anchor="middle" fill="${fill}" font-weight="${weight}">${esc(ln)}</text>`).join('');
    if (n.kind === 'start') out.push(`<rect x="${x}" y="${yy}" width="${n.w}" height="${n.h}" rx="16" fill="#1E293B"/>${txt('#fff', 600)}`);
    else if (n.kind === 'end') out.push(`<rect x="${x}" y="${yy}" width="${n.w}" height="${n.h}" rx="16" fill="#D1FAE5" stroke="#059669" stroke-width="2"/>${txt('#064E3B', 600)}`);
    else if (n.kind === 'end-warn') out.push(`<rect x="${x}" y="${yy}" width="${n.w}" height="${n.h}" rx="16" fill="#E2E8F0" stroke="#475569" stroke-width="2"/>${txt('#1E293B', 600)}`);
    else if (n.kind === 'decision') out.push(`<polygon points="${n.cx},${yy} ${n.cx + n.w / 2},${n.cy} ${n.cx},${yy + n.h} ${n.cx - n.w / 2},${n.cy}" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.5"/>${txt('#075985', 600)}`);
    else {
      const err = n.kind === 'err';
      out.push(`<rect x="${x}" y="${yy}" width="${n.w}" height="${n.h}" rx="9" fill="${err ? '#EEF2FF' : '#fff'}" stroke="${err ? '#1E3A8A' : p.stroke}" stroke-width="1.5"${err ? ' stroke-dasharray="6 3"' : ''}/>`);
      if (n.uc) out.push(`<text x="${n.cx}" y="${yy + 15}" text-anchor="middle" font-size="11" font-weight="700" fill="${p.ink}" letter-spacing=".04em">${esc(n.uc)}</text>`);
      out.push(txt(err ? '#1E3A8A' : '#0F172A', n.uc ? 600 : 400));
    }
  }
  // edge labels on top
  for (const lb of labels) {
    const w = lb.text.length * 7 + 8; const x0 = lb.anchor === 'start' ? lb.x - 3 : lb.x - w / 2;
    out.push(`<rect x="${x0}" y="${lb.y - 12}" width="${w}" height="17" rx="4" fill="#fff" fill-opacity=".92"/><text x="${lb.anchor === 'start' ? lb.x + 1 : lb.x}" y="${lb.y}" text-anchor="${lb.anchor}" font-size="12" font-weight="600" fill="#334155">${esc(lb.text)}</text>`);
  }
  out.push('</svg>');
  return out.join('\n');
}
