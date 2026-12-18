from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from market import planner
from market.models import Expense, ExpenseBudget, Habit, HabitCheck, Income, Task, WeekPlan
from market.services import ServiceError

from .factories import PASSWORD, make_customer, make_store


class WeekTests(TestCase):
    def setUp(self):
        self.store = make_store()
        self.week = date(2026, 10, 12)  # a Monday

    def test_monday_of_and_parse(self):
        self.assertEqual(planner.monday_of(date(2026, 10, 18)), self.week)   # Sunday of the same week
        self.assertEqual(planner.parse_week('2026-10-14'), self.week)
        self.assertEqual(planner.parse_week('garbage'), planner.monday_of(timezone.localdate()))
        self.assertEqual(planner.parse_week(None), planner.monday_of(timezone.localdate()))

    def test_one_plan_per_week(self):
        a = planner.get_plan(self.store, date(2026, 10, 14))
        b = planner.get_plan(self.store, date(2026, 10, 16))
        self.assertEqual(a.pk, b.pk)
        self.assertEqual(a.week_start, self.week)

    def test_add_toggle_delete_and_progress(self):
        plan = planner.get_plan(self.store, self.week)
        t1 = planner.add_task(plan, 0, '  Бараа баглах ')
        planner.add_task(plan, 0, 'Захиалга шалгах')
        planner.add_task(plan, 3, 'Нийлүүлэгчтэй уулзах')
        self.assertEqual(t1.text, 'Бараа баглах')
        planner.toggle_task(plan, t1.pk)
        self.assertEqual(planner.progress(plan), {'done': 1, 'total': 3, 'left': 2, 'percent': 33})
        cols = planner.day_columns(plan)
        self.assertEqual((cols[0].done, cols[0].total, cols[3].total), (1, 2, 1))
        planner.toggle_task(plan, t1.pk)
        self.assertEqual(planner.progress(plan)['done'], 0)
        planner.delete_task(plan, t1.pk)
        self.assertEqual(planner.progress(plan)['total'], 2)

    def test_task_validation(self):
        plan = planner.get_plan(self.store, self.week)
        for day, text in ((0, '   '), (7, 'x'), (-1, 'x')):
            with self.assertRaises(ServiceError):
                planner.add_task(plan, day, text)
        for i in range(planner.MAX_TASKS_PER_DAY):
            planner.add_task(plan, 1, f't{i}')
        with self.assertRaises(ServiceError):
            planner.add_task(plan, 1, 'one too many')

    def test_empty_week_has_zero_percent(self):
        self.assertEqual(planner.progress(planner.get_plan(self.store, self.week))['percent'], 0)

    def test_archive_snapshots_and_freezes(self):
        plan = planner.get_plan(self.store, self.week)
        t = planner.add_task(plan, 0, 'a')
        planner.add_task(plan, 1, 'b')
        planner.toggle_task(plan, t.pk)
        habit = planner.add_habit(self.store, 'Хариулах')
        planner.toggle_habit(self.store, habit.pk, self.week, 0)
        nxt = planner.archive_week(plan)
        plan.refresh_from_db()
        self.assertTrue(plan.archived)
        self.assertEqual((plan.done_count, plan.total_count, plan.percent), (1, 2, 50))
        self.assertEqual(plan.habit_rate, round(1 / 7 * 100))
        self.assertEqual(nxt.week_start, self.week + timedelta(days=7))
        self.assertFalse(nxt.archived)
        for action in (lambda: planner.add_task(plan, 0, 'x'), lambda: planner.toggle_task(plan, t.pk),
                       lambda: planner.delete_task(plan, t.pk), lambda: planner.save_notes(plan, 'a', 'b', 'c'),
                       lambda: planner.uncheck_all(plan), lambda: planner.archive_week(plan),
                       lambda: planner.toggle_habit(self.store, habit.pk, self.week, 1)):
            with self.assertRaises(ServiceError):
                action()

    def test_notes_and_uncheck(self):
        plan = planner.get_plan(self.store, self.week)
        t = planner.add_task(plan, 0, 'a')
        planner.toggle_task(plan, t.pk)
        planner.save_notes(plan, ' Зорилго ', 'Шагнал', 'Уриа')
        plan.refresh_from_db()
        self.assertEqual((plan.focus, plan.reward, plan.mantra), ('Зорилго', 'Шагнал', 'Уриа'))
        self.assertEqual(planner.uncheck_all(plan), 1)


class HabitTests(TestCase):
    def setUp(self):
        self.store = make_store()
        self.week = date(2026, 10, 12)

    def test_toggle_rate_and_grid(self):
        h = planner.add_habit(self.store, 'Багцлах')
        self.assertTrue(planner.toggle_habit(self.store, h.pk, self.week, 2))
        self.assertTrue(planner.toggle_habit(self.store, h.pk, self.week, 3))
        self.assertFalse(planner.toggle_habit(self.store, h.pk, self.week, 3))   # second click unchecks
        self.assertEqual(planner.habit_rate(self.store, self.week), round(1 / 7 * 100))
        row = planner.habit_grid(self.store, self.week)[0]
        self.assertEqual((row['done'], row['cells'][2], row['cells'][3]), (1, (2, True), (3, False)))
        # a different week starts unchecked
        self.assertEqual(planner.habit_grid(self.store, self.week + timedelta(days=7))[0]['done'], 0)

    def test_validation(self):
        with self.assertRaises(ServiceError):
            planner.add_habit(self.store, ' ')
        for i in range(planner.MAX_HABITS):
            planner.add_habit(self.store, f'h{i}')
        with self.assertRaises(ServiceError):
            planner.add_habit(self.store, 'too many')
        h = self.store.habits.first()
        with self.assertRaises(ServiceError):
            planner.toggle_habit(self.store, h.pk, self.week, 9)

    def test_another_stores_habit_is_untouchable(self):
        other = make_store('99110055', 'Other')
        h = planner.add_habit(other, 'secret')
        with self.assertRaises(ServiceError):
            planner.toggle_habit(self.store, h.pk, self.week, 0)
        with self.assertRaises(ServiceError):
            planner.delete_habit(self.store, h.pk)
        self.assertTrue(Habit.objects.filter(pk=h.pk).exists())

    def test_no_habits_means_zero_rate(self):
        self.assertEqual(planner.habit_rate(self.store, self.week), 0)


class FinanceReportTests(TestCase):
    def setUp(self):
        self.store = make_store()
        Income.objects.create(store=self.store, amount=100000, commission=2500, date=date(2026, 10, 5))
        Income.objects.create(store=self.store, amount=50000, commission=0, date=date(2026, 8, 20))
        Expense.objects.create(store=self.store, amount=30000, category='ads', date=date(2026, 10, 7))
        Expense.objects.create(store=self.store, amount=10000, category='goods', date=date(2026, 7, 1))
        other = make_store('99110055', 'Other')
        Income.objects.create(store=other, amount=999999, date=date(2026, 10, 5))

    def test_cashflow_is_six_months_oldest_first(self):
        rows = planner.cashflow_series(self.store, '2026-10', 6)
        self.assertEqual([r['period'] for r in rows], ['2026-05', '2026-06', '2026-07', '2026-08', '2026-09', '2026-10'])
        oct_ = rows[-1]
        self.assertEqual((oct_['income'], oct_['commission'], oct_['expense'], oct_['net']), (100000, 2500, 30000, 67500))
        self.assertEqual(oct_['margin'], 68)   # 67500 / 100000 -> 67.5 rounds to 68
        self.assertEqual(rows[3]['income'], 50000)
        self.assertEqual(rows[2]['expense'], 10000)
        self.assertEqual(rows[0]['income'], 0)
        self.assertEqual(max(r['income_h'] for r in rows), 100)   # the tallest bar fills the chart

    def test_cashflow_crosses_the_year_boundary(self):
        rows = planner.cashflow_series(self.store, '2026-02', 4)
        self.assertEqual([r['period'] for r in rows], ['2025-11', '2025-12', '2026-01', '2026-02'])

    def test_annual_report_totals(self):
        a = planner.annual_report(self.store, 2026)
        self.assertEqual(len(a['rows']), 12)
        self.assertEqual((a['income'], a['commission'], a['expense']), (150000, 2500, 40000))
        self.assertEqual(a['net'], 150000 - 2500 - 40000)
        self.assertEqual(a['cost'], 2500 + 40000)
        self.assertEqual(a['best']['period'], '2026-10')
        self.assertEqual(planner.annual_report(self.store, 2025)['net'], 0)
        self.assertIsNone(planner.annual_report(self.store, 2025)['best'])   # nothing happened that year

    def test_annual_report_never_mixes_stores(self):
        self.assertEqual(planner.annual_report(self.store, 2026)['income'], 150000)

    def test_budget_status_and_removal(self):
        planner.set_budget(self.store, 'ads', 20000)
        rows = {r['category']: r for r in planner.budget_status(self.store, '2026-10')}
        self.assertEqual((rows['ads']['spent'], rows['ads']['limit'], rows['ads']['percent']), (30000, 20000, 150))
        self.assertTrue(rows['ads']['over'])
        self.assertEqual(rows['ads']['excess'], 10000)
        self.assertEqual(rows['ads']['bar'], 100)              # the bar never overflows
        self.assertFalse(rows['goods']['over'])
        self.assertIsNone(rows['goods']['limit'])
        planner.set_budget(self.store, 'ads', 50000)
        self.assertFalse({r['category']: r for r in planner.budget_status(self.store, '2026-10')}['ads']['over'])
        planner.set_budget(self.store, 'ads', 0)
        self.assertFalse(ExpenseBudget.objects.filter(store=self.store).exists())

    def test_budget_validation(self):
        with self.assertRaises(ServiceError):
            planner.set_budget(self.store, 'nonsense', 100)
        with self.assertRaises(ServiceError):
            planner.set_budget(self.store, 'ads', -5)


class PlanViewTests(TestCase):
    def setUp(self):
        self.store = make_store('88001234', 'Nova')
        self.other = make_store('88009999', 'Other')
        self.client.login(username='88001234', password=PASSWORD)
        self.monday = planner.monday_of(timezone.localdate())

    def test_pages_open(self):
        for name in ('market:seller_plan', 'market:seller_archive', 'market:seller_finance'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        for tab in ('overview', 'costs', 'annual'):
            self.assertEqual(self.client.get(reverse('market:seller_finance'), {'tab': tab}).status_code, 200, tab)
        self.assertEqual(self.client.get(reverse('market:seller_finance'), {'tab': 'annual', 'year': 'abc'}).status_code, 200)
        self.assertEqual(self.client.get(reverse('market:seller_plan'), {'week': 'not-a-date'}).status_code, 200)

    def test_customers_and_guests_cannot_reach_the_plan(self):
        self.client.logout()
        r = self.client.get(reverse('market:seller_plan'))
        self.assertIn('/login/', r['Location'])
        make_customer('99887766')
        self.client.login(username='99887766', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('market:seller_plan')).status_code, 302)
        self.assertEqual(self.client.post(reverse('market:seller_task_add'), {'day': 0, 'text': 'x'}).status_code, 302)
        self.assertFalse(Task.objects.exists())

    def test_task_flow(self):
        self.client.post(reverse('market:seller_task_add'), {'day': 2, 'text': 'Нэхэмжлэх явуулах', 'week': self.monday.isoformat()})
        task = Task.objects.get()
        self.assertEqual((task.day, task.text, task.plan.store), (2, 'Нэхэмжлэх явуулах', self.store))
        self.assertContains(self.client.get(reverse('market:seller_plan')), 'Нэхэмжлэх явуулах')
        self.client.post(reverse('market:seller_task_toggle', args=[task.pk]))
        task.refresh_from_db()
        self.assertTrue(task.done)
        self.client.post(reverse('market:seller_task_delete', args=[task.pk]))
        self.assertFalse(Task.objects.exists())

    def test_invalid_task_posts_do_not_crash(self):
        r = self.client.post(reverse('market:seller_task_add'), {'day': 'abc', 'text': 'x'})
        self.assertEqual(r.status_code, 302)
        r = self.client.post(reverse('market:seller_task_add'), {'day': '1', 'text': ''})
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Task.objects.exists())

    def test_cannot_touch_another_shops_tasks_or_habits(self):
        theirs = planner.get_plan(self.other, self.monday)
        task = planner.add_task(theirs, 0, 'secret')
        habit = planner.add_habit(self.other, 'secret habit')
        self.assertEqual(self.client.post(reverse('market:seller_task_toggle', args=[task.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('market:seller_task_delete', args=[task.pk])).status_code, 404)
        self.client.post(reverse('market:seller_habit_toggle', args=[habit.pk]), {'day': 0, 'week': self.monday.isoformat()})
        self.client.post(reverse('market:seller_habit_delete', args=[habit.pk]), {'week': self.monday.isoformat()})
        task.refresh_from_db()
        self.assertFalse(task.done)
        self.assertTrue(Habit.objects.filter(pk=habit.pk).exists())
        self.assertFalse(HabitCheck.objects.exists())

    def test_archive_flow_and_isolation(self):
        self.client.post(reverse('market:seller_task_add'), {'day': 0, 'text': 'a', 'week': self.monday.isoformat()})
        r = self.client.post(reverse('market:seller_plan_archive'), {'week': self.monday.isoformat()})
        self.assertIn((self.monday + timedelta(days=7)).isoformat(), r['Location'])
        plan = WeekPlan.objects.get(store=self.store, week_start=self.monday)
        self.assertTrue(plan.archived)
        self.assertContains(self.client.get(reverse('market:seller_archive')), self.monday.strftime('%Y.%m.%d'))
        # the archived week can no longer be changed, even by a hand-made request
        self.client.post(reverse('market:seller_task_add'), {'day': 1, 'text': 'late', 'week': self.monday.isoformat()})
        self.assertEqual(plan.tasks.count(), 1)
        # another shop cannot delete it
        other_plan = planner.get_plan(self.other, self.monday - timedelta(days=7))
        planner.archive_week(other_plan)
        self.assertEqual(self.client.post(reverse('market:seller_archive_delete', args=[other_plan.pk])).status_code, 404)
        self.client.post(reverse('market:seller_archive_delete', args=[plan.pk]))
        self.assertFalse(WeekPlan.objects.filter(pk=plan.pk).exists())

    def test_notes_are_saved(self):
        self.client.post(reverse('market:seller_plan_notes'), {'focus': 'Борлуулалт', 'reward': 'Кино', 'mantra': 'Тууштай', 'week': self.monday.isoformat()})
        plan = WeekPlan.objects.get(store=self.store, week_start=self.monday)
        self.assertEqual((plan.focus, plan.reward, plan.mantra), ('Борлуулалт', 'Кино', 'Тууштай'))

    def test_budget_post_and_bad_values(self):
        self.client.post(reverse('market:seller_budget_set'), {'category': 'ads', 'limit': '90000', 'period': '2026-10'})
        self.assertEqual(ExpenseBudget.objects.get().monthly_limit, 90000)
        self.client.post(reverse('market:seller_budget_set'), {'category': 'ads', 'limit': 'abc'})
        self.client.post(reverse('market:seller_budget_set'), {'category': 'bogus', 'limit': '5'})
        self.assertEqual(ExpenseBudget.objects.get().monthly_limit, 90000)
        self.client.post(reverse('market:seller_budget_set'), {'category': 'ads', 'limit': '0'})
        self.assertFalse(ExpenseBudget.objects.exists())

    def test_over_budget_is_flagged_on_the_page(self):
        today = timezone.localdate()
        Expense.objects.create(store=self.store, amount=50000, category='ads', date=today)
        planner.set_budget(self.store, 'ads', 10000)
        r = self.client.get(reverse('market:seller_finance'), {'tab': 'costs', 'period': today.strftime('%Y-%m')})
        self.assertContains(r, 'Төсвөөс хэтэрсэн')

    def test_finance_delete_does_not_redirect_off_site(self):
        exp = Expense.objects.create(store=self.store, amount=1000)
        r = self.client.post(reverse('market:seller_finance_delete', args=['expense', exp.pk]), {'next': 'https://evil.example/'})
        self.assertNotIn('evil.example', r['Location'])


class BizflowChartPageTests(TestCase):
    """The pages that draw charts must render with real numbers, not only when they are empty."""

    def setUp(self):
        self.store = make_store('88001234', 'Nova')
        self.client.login(username='88001234', password=PASSWORD)
        today = timezone.localdate()
        self.period = today.strftime('%Y-%m')
        Income.objects.create(store=self.store, amount=200000, commission=5000, date=today)
        Income.objects.create(store=self.store, amount=100000, commission=0, date=today.replace(day=1) - timedelta(days=3))
        Expense.objects.create(store=self.store, amount=60000, category='ads', date=today)
        planner.set_budget(self.store, 'ads', 50000)

    def test_dashboard_with_data(self):
        r = self.client.get(reverse('market:seller'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, '200k')            # earning tile
        self.assertContains(r, 'Сарын харьцаа')   # donut card
        self.assertEqual(self.client.get(reverse('market:seller'), {'mode': 'quarterly', 'range': 'all', 'q': 'x'}).status_code, 200)
        self.assertEqual(self.client.get(reverse('market:seller'), {'mode': 'bogus', 'range': 'bogus'}).status_code, 200)

    def test_overview_tab_draws_the_area_chart(self):
        r = self.client.get(reverse('market:seller_finance'), {'tab': 'overview', 'period': self.period})
        self.assertContains(r, 'id="incomeFill"')
        self.assertContains(r, 'Гол ангилал')
        self.assertContains(r, 'Төсвөөс хэтэрсэн')   # the 60k ads spend is over the 50k budget

    def test_costs_and_annual_with_data(self):
        self.assertContains(self.client.get(reverse('market:seller_finance'), {'tab': 'costs', 'period': self.period}), 'Сарын харьцаа')
        self.assertContains(self.client.get(reverse('market:seller_finance'), {'tab': 'annual'}), 'Сар бүрийн тайлан')

    def test_plan_and_archive_with_tasks_and_habits(self):
        self.client.post(reverse('market:seller_task_add'), {'day': 0, 'text': 'Нэг', 'week': planner.monday_of(timezone.localdate()).isoformat()})
        self.client.post(reverse('market:seller_habit_add'), {'text': 'Багцлах'})
        r = self.client.get(reverse('market:seller_plan'))
        self.assertContains(r, 'Нийт гүйцэтгэл')
        self.assertContains(r, 'Багцлах')
        self.client.post(reverse('market:seller_plan_archive'), {'week': planner.monday_of(timezone.localdate()).isoformat()})
        r = self.client.get(reverse('market:seller_archive'))
        self.assertContains(r, 'Багцлах')
        self.assertContains(r, 'Нэг')


class HelpAndProfileTests(TestCase):
    def setUp(self):
        self.store = make_store('88001234', 'Nova')

    def test_help_is_public(self):
        r = self.client.get(reverse('market:help'))
        self.assertContains(r, 'Хэрхэн захиалах вэ?')
        self.assertContains(r, 'Платформын шимтгэл')

    def test_help_inside_the_seller_center(self):
        self.client.login(username='88001234', password=PASSWORD)
        r = self.client.get(reverse('market:help'), {'from': 'seller'})
        self.assertContains(r, 'Самбар')                   # the seller sidebar is around it
        self.assertContains(r, 'Хэрхэн захиалах вэ?')

    def test_help_from_seller_is_ignored_for_other_people(self):
        r = self.client.get(reverse('market:help'), {'from': 'seller'})
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'aria-label="Борлуулагчийн төв"')   # a guest gets the shop layout, not the seller sidebar

    def test_profile_needs_a_seller(self):
        self.assertEqual(self.client.get(reverse('market:seller_profile')).status_code, 302)
        make_customer('99887766')
        self.client.login(username='99887766', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('market:seller_profile')).status_code, 302)

    def test_profile_name_change(self):
        self.client.login(username='88001234', password=PASSWORD)
        self.assertEqual(self.client.get(reverse('market:seller_profile')).status_code, 200)
        self.client.post(reverse('market:seller_profile'), {'kind': 'info', 'full_name': 'Шинэ Нэр'})
        seller = self.store.seller
        seller.refresh_from_db()
        self.assertEqual(seller.full_name, 'Шинэ Нэр')
        seller.user.refresh_from_db()
        self.assertEqual(seller.user.first_name, 'Шинэ Нэр')

    def test_password_change_keeps_the_session(self):
        self.client.login(username='88001234', password=PASSWORD)
        r = self.client.post(reverse('market:seller_profile'), {
            'kind': 'password', 'old_password': PASSWORD, 'new_password1': 'brand-new-pass-9', 'new_password2': 'brand-new-pass-9',
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse('market:seller_profile')).status_code, 200)   # still signed in
        self.client.logout()
        self.assertTrue(self.client.login(username='88001234', password='brand-new-pass-9'))

    def test_wrong_old_password_is_rejected(self):
        self.client.login(username='88001234', password=PASSWORD)
        self.client.post(reverse('market:seller_profile'), {
            'kind': 'password', 'old_password': 'wrong', 'new_password1': 'brand-new-pass-9', 'new_password2': 'brand-new-pass-9',
        })
        self.client.logout()
        self.assertTrue(self.client.login(username='88001234', password=PASSWORD))

    def test_info_form_does_not_touch_the_password(self):
        self.client.login(username='88001234', password=PASSWORD)
        self.client.post(reverse('market:seller_profile'), {'kind': 'info', 'full_name': 'X', 'old_password': PASSWORD, 'new_password1': 'zzzzzzzz1', 'new_password2': 'zzzzzzzz1'})
        self.client.logout()
        self.assertTrue(self.client.login(username='88001234', password=PASSWORD))
