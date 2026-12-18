from django.test import SimpleTestCase

from market import charts


class CompactTests(SimpleTestCase):
    """Same output as `compact` in Bizflow's lib/money.ts."""

    def test_short_numbers(self):
        self.assertEqual(charts.compact(0), '₮0')
        self.assertEqual(charts.compact(950), '₮950')
        self.assertEqual(charts.compact(9500), '₮9,500')           # under 10k the whole number is shown
        self.assertEqual(charts.compact(389000), '₮389k')
        self.assertEqual(charts.compact(350375), '₮350k')
        self.assertEqual(charts.compact(1250000), '₮1.3M')         # halves round up, like JavaScript
        self.assertEqual(charts.compact(2_000_000), '₮2M')
        self.assertEqual(charts.compact(12_400_000), '₮12M')
        self.assertEqual(charts.compact(-99625), '-₮100k')

    def test_plain_has_no_currency_sign(self):
        self.assertEqual(charts.compact_plain(389000), '389k')
        self.assertEqual(charts.compact_plain(-1_500_000), '-1.5M')


class PctChangeTests(SimpleTestCase):
    def test_trend(self):
        self.assertEqual(charts.pct_change(150, 100), 50)
        self.assertEqual(charts.pct_change(50, 100), -50)
        self.assertEqual(charts.pct_change(100, 100), 0)
        self.assertIsNone(charts.pct_change(100, 0))      # nothing to compare with
        self.assertEqual(charts.pct_change(-50, -100), 50)  # a smaller loss is an improvement


class DonutTests(SimpleTestCase):
    def test_segments_add_up_with_a_gap(self):
        d = charts.donut(75, 25)
        c = d['circumference']
        self.assertAlmostEqual(d['a_len'], 0.75 * c - 10, places=1)
        self.assertAlmostEqual(d['b_len'], 0.25 * c - 10, places=1)
        self.assertLess(d['a_len'] + d['b_len'], c)

    def test_single_segment_has_no_gap(self):
        d = charts.donut(100, 0)
        self.assertAlmostEqual(d['a_len'], d['circumference'], places=1)
        self.assertEqual(d['b_len'], 0)

    def test_empty(self):
        d = charts.donut(0, 0)
        self.assertEqual((d['a_len'], d['b_len']), (0, 0))


class AreaChartTests(SimpleTestCase):
    ROWS = [{'label': str(i), 'income': v, 'expense': v // 2} for i, v in enumerate([0, 100, 400, 250, 300, 0], 1)]

    def test_geometry(self):
        c = charts.area_chart(self.ROWS)
        self.assertTrue(c['has_data'])
        self.assertEqual(len(c['points']), 6)
        self.assertEqual(len(c['grid']), 5)
        self.assertTrue(c['income_line'].startswith('M'))
        self.assertTrue(c['income_area'].endswith('Z'))
        # the highest value sits highest on the chart (smallest y)
        ys = {p['label']: p['yi'] for p in c['points']}
        self.assertEqual(min(ys, key=ys.get), '3')
        # x grows to the right
        xs = [p['x'] for p in c['points']]
        self.assertEqual(xs, sorted(xs))

    def test_all_zero_has_no_data(self):
        self.assertFalse(charts.area_chart([{'label': 'a', 'income': 0, 'expense': 0}] * 3)['has_data'])

    def test_single_point_does_not_crash(self):
        c = charts.area_chart([{'label': 'a', 'income': 5, 'expense': 1}])
        self.assertEqual(len(c['points']), 1)

    def test_curve_never_overshoots_its_points(self):
        # monotone interpolation: between two equal points the curve stays flat instead of bulging
        path = charts.smooth_path([(0, 10), (10, 10), (20, 10), (30, 40)])
        ys = [float(n.split(',')[1]) for seg in path.replace('M', '').split('C') for n in seg.split() if ',' in n]
        self.assertTrue(all(y >= 10 - 1e-6 for y in ys))


class BarSeriesTests(SimpleTestCase):
    def test_peak_and_heights(self):
        rows = [{'label': a, 'income': i, 'expense': e} for a, i, e in (('1', 100, 20), ('2', 300, 100), ('3', 150, 0), ('4', 0, 0))]
        s = charts.bar_series(rows)
        self.assertEqual(s['peak_idx'], 1)
        self.assertEqual(s['peak_pct'], 200)                    # 300 vs 100
        self.assertTrue(s['bars'][1]['peak'])
        self.assertEqual(s['bars'][1]['hi'], 100)
        self.assertEqual(s['bars'][3]['hi'], 0)                 # an empty month has no bar
        self.assertGreaterEqual(s['bars'][0]['he'], 4)          # a small value stays visible

    def test_nothing_to_draw(self):
        s = charts.bar_series([{'label': 'a', 'income': 0, 'expense': 0}])
        self.assertEqual(s['scale'], 0)
        self.assertIsNone(s['peak_idx'])
