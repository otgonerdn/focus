"""Data for the seller center charts, drawn like the charts of Bizflow.

Pure functions: they turn numbers into the geometry the templates draw (SVG paths, dash lengths, bar heights),
so the shapes can be tested without rendering anything.
"""
from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal

# Bizflow's chart palette
VIOLET_A, VIOLET_B = '#5aa2ff', '#2b7fff'
SLATE_A, SLATE_B = '#94a3b8', '#64748b'
TRACK = '#e8f1ff'
INCOME_LINE, EXPENSE_LINE = '#1a66f0', '#94a3b8'


def _half_up(value, places: str = '1') -> Decimal:
    """Round like JavaScript's toFixed / Math.round: halves go up (Python's round() sends them to even)."""
    return Decimal(str(value)).quantize(Decimal(places), rounding=ROUND_HALF_UP)


def compact_plain(n: float) -> str:
    """389000 -> '389k', 1250000 -> '1.3M': Bizflow's short numbers without the tugrik sign (axis labels)."""
    sign = '-' if n < 0 else ''
    a = abs(n)
    if a >= 1_000_000:
        v = _half_up(a / 1_000_000, '1' if a >= 10_000_000 else '0.1')
        text = f'{v:f}'
        return f"{sign}{text[:-2] if text.endswith('.0') else text}M"
    if a >= 10_000:
        return f'{sign}{int(_half_up(a / 1000, "1"))}k'
    return f'{sign}{int(_half_up(a, "1")):,}'


def compact(n: float) -> str:
    """The numbers on Bizflow's tiles: ₮389k, ₮1.3M, ₮9,500 (the sign goes in front of the tugrik sign)."""
    text = compact_plain(n)
    return f'-₮{text[1:]}' if text.startswith('-') else f'₮{text}'


def pct_change(current: float, previous: float):
    """Percent change against the previous period; None when there is nothing to compare with."""
    if not previous:
        return None
    return round((current - previous) / abs(previous) * 100)


def donut(a: float, b: float, radius: int = 78) -> dict:
    """Dash lengths of the two-segment donut: first value violet, second pink, a small gap when both exist."""
    c = 2 * math.pi * radius
    total = a + b
    gap = 10 if total > 0 and a > 0 and b > 0 else 0
    a_len = max(0.0, a / total * c - gap) if total else 0.0
    b_len = max(0.0, b / total * c - gap) if total else 0.0
    return {
        'circumference': round(c, 2), 'a_len': round(a_len, 2), 'b_len': round(b_len, 2),
        'a_offset': round(-gap / 2, 2), 'b_offset': round(-(a_len + gap * 1.5), 2), 'radius': radius,
    }


def _monotone_tangents(xs: list[float], ys: list[float]) -> list[float]:
    """Fritsch-Carlson slopes, the interpolation of d3's curveMonotoneX (what Bizflow's 'monotone' area uses)."""
    n = len(xs)
    if n < 2:
        return [0.0] * n
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            t = 3 / math.sqrt(s)
            m[i], m[i + 1] = t * a * d[i], t * b * d[i]
    return m


def smooth_path(points: list[tuple[float, float]]) -> str:
    """SVG path through the points as a smooth curve that never overshoots them."""
    if not points:
        return ''
    if len(points) == 1:
        x, y = points[0]
        return f'M{x:.1f},{y:.1f}'
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    m = _monotone_tangents(xs, ys)
    out = [f'M{xs[0]:.1f},{ys[0]:.1f}']
    for i in range(len(points) - 1):
        dx = (xs[i + 1] - xs[i]) / 3
        out.append(f'C{xs[i] + dx:.1f},{ys[i] + m[i] * dx:.1f} {xs[i + 1] - dx:.1f},{ys[i + 1] - m[i + 1] * dx:.1f} {xs[i + 1]:.1f},{ys[i + 1]:.1f}')
    return ' '.join(out)


def _nice_ceiling(v: float) -> float:
    if v <= 0:
        return 1
    exp = 10 ** math.floor(math.log10(v))
    for step in (1, 2, 2.5, 5, 10):
        if v <= step * exp:
            return step * exp
    return 10 * exp


def area_chart(rows: list[dict], width: int = 640, height: int = 220) -> dict:
    """Two overlapping areas (income violet, expense pink) over the months in `rows`.

    Each row needs label, income, expense. Returns the paths, y-axis grid and the points with tooltips.
    """
    left, right, top, bottom = 38, 26, 10, 24
    plot_w, plot_h = width - left - right, height - top - bottom
    peak = _nice_ceiling(max([r['income'] for r in rows] + [r['expense'] for r in rows] + [0]))
    n = len(rows)

    def xy(i: int, v: float) -> tuple[float, float]:
        x = left + (plot_w * i / (n - 1) if n > 1 else plot_w / 2)
        return x, top + plot_h - (v / peak * plot_h if peak else 0)

    inc = [xy(i, r['income']) for i, r in enumerate(rows)]
    exp = [xy(i, r['expense']) for i, r in enumerate(rows)]
    base = top + plot_h

    def area(points):
        if not points:
            return ''
        return f"{smooth_path(points)} L{points[-1][0]:.1f},{base} L{points[0][0]:.1f},{base} Z"

    grid = [{'y': round(top + plot_h - plot_h * k / 4, 1), 'label': compact_plain(peak * k / 4)} for k in range(5)]
    return {
        'width': width, 'height': height, 'left': left, 'right': width - right, 'base': base,
        'income_line': smooth_path(inc), 'income_area': area(inc),
        'expense_line': smooth_path(exp), 'expense_area': area(exp),
        'grid': grid,
        'points': [
            {'x': round(inc[i][0], 1), 'label': r['label'], 'income': r['income'], 'expense': r['expense'],
             'yi': round(inc[i][1], 1), 'ye': round(exp[i][1], 1)}
            for i, r in enumerate(rows)
        ],
        'has_data': any(r['income'] or r['expense'] for r in rows),
    }


def bar_series(rows: list[dict]) -> dict:
    """Grouped income/expense bars like the dashboard 'Overview', with the peak month marked.

    Heights are percent of the tallest bar (at least 4% so a small value stays visible).
    """
    scale = max([r['income'] for r in rows] + [r['expense'] for r in rows] + [0])
    out = []
    for r in rows:
        hi = max(4, round(r['income'] / scale * 100)) if r['income'] > 0 and scale else 0
        he = max(4, round(r['expense'] / scale * 100)) if r['expense'] > 0 and scale else 0
        out.append({**r, 'hi': hi, 'he': he, 'top': max(hi, he), 'income_c': compact(r['income']), 'expense_c': compact(r['expense']), 'peak': False})
    peak_idx = max(range(len(out)), key=lambda i: out[i]['income'], default=None) if scale else None
    peak_pct = None
    if peak_idx is not None and out[peak_idx]['income'] > 0:
        out[peak_idx]['peak'] = True
        if peak_idx > 0:
            peak_pct = pct_change(out[peak_idx]['income'], out[peak_idx - 1]['income'])
    return {'bars': out, 'scale': scale, 'peak_idx': peak_idx, 'peak_pct': peak_pct}
