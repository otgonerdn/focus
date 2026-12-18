"""Seller work plan and finance reports: weekly tasks and habits, budgets, cash-flow and the annual report.

Everything here is scoped to one store, so a seller only ever reads and changes their own shop's data.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import (
    DAY_NAMES, Expense, ExpenseBudget, ExpenseCategory, Habit, HabitCheck, Income, Task, WeekPlan,
)
from .services import ServiceError, month_bounds

MONTHS_MN = ['1-р сар', '2-р сар', '3-р сар', '4-р сар', '5-р сар', '6-р сар', '7-р сар', '8-р сар', '9-р сар', '10-р сар', '11-р сар', '12-р сар']
MAX_TASKS_PER_DAY = 30
MAX_HABITS = 12


# ---------------------------------------------------------------- weeks


def monday_of(d: date) -> date:
    return d - timedelta(days=d.weekday())


def parse_week(raw: str | None) -> date:
    """A week from ?week=YYYY-MM-DD (any day of it); anything unreadable means the current week."""
    try:
        return monday_of(date.fromisoformat(raw or ''))
    except ValueError:
        return monday_of(timezone.localdate())


def get_plan(store, week_start: date) -> WeekPlan:
    plan, _ = WeekPlan.objects.get_or_create(store=store, week_start=monday_of(week_start))
    return plan


def _editable(plan: WeekPlan) -> None:
    if plan.archived:
        raise ServiceError('Архивлагдсан долоо хоногийг засах боломжгүй.')


@dataclass
class DayColumn:
    index: int
    name: str
    date: date
    is_today: bool
    tasks: list
    done: int

    @property
    def total(self) -> int:
        return len(self.tasks)

    @property
    def left(self) -> int:
        return self.total - self.done

    @property
    def percent(self) -> int:
        return round(self.done / self.total * 100) if self.total else 0


def day_columns(plan: WeekPlan) -> list[DayColumn]:
    today = timezone.localdate()
    by_day: dict[int, list] = {i: [] for i in range(7)}
    for t in plan.tasks.all():
        by_day[t.day].append(t)
    return [
        DayColumn(i, DAY_NAMES[i], plan.week_start + timedelta(days=i), plan.week_start + timedelta(days=i) == today,
                  by_day[i], sum(1 for t in by_day[i] if t.done))
        for i in range(7)
    ]


def progress(plan: WeekPlan) -> dict:
    agg = plan.tasks.aggregate(total=Count('id'), done=Count('id', filter=Q(done=True)))
    total, done = agg['total'], agg['done']
    return {'done': done, 'total': total, 'left': total - done, 'percent': round(done / total * 100) if total else 0}


@transaction.atomic
def add_task(plan: WeekPlan, day: int, text: str) -> Task:
    _editable(plan)
    text = (text or '').strip()
    if not text:
        raise ServiceError('Ажлын тайлбараа бичнэ үү.')
    if not 0 <= day <= 6:
        raise ServiceError('Гараг буруу байна.')
    count = plan.tasks.filter(day=day).count()
    if count >= MAX_TASKS_PER_DAY:
        raise ServiceError(f'Нэг өдөрт {MAX_TASKS_PER_DAY}-аас олон ажил нэмэхгүй.')
    return Task.objects.create(plan=plan, day=day, text=text[:200], position=count)


def toggle_task(plan: WeekPlan, task_id: int) -> Task:
    _editable(plan)
    task = plan.tasks.filter(pk=task_id).first()
    if task is None:
        raise ServiceError('Ажил олдсонгүй.')
    task.done = not task.done
    task.save(update_fields=['done'])
    return task


def delete_task(plan: WeekPlan, task_id: int) -> None:
    _editable(plan)
    deleted, _ = plan.tasks.filter(pk=task_id).delete()
    if not deleted:
        raise ServiceError('Ажил олдсонгүй.')


def save_notes(plan: WeekPlan, focus: str, reward: str, mantra: str) -> WeekPlan:
    _editable(plan)
    plan.focus, plan.reward, plan.mantra = focus.strip()[:200], reward.strip()[:200], mantra.strip()[:200]
    plan.save(update_fields=['focus', 'reward', 'mantra'])
    return plan


def uncheck_all(plan: WeekPlan) -> int:
    _editable(plan)
    return plan.tasks.filter(done=True).update(done=False)


# ---------------------------------------------------------------- habits


def habit_grid(store, week_start: date) -> list[dict]:
    habits = list(store.habits.all())
    checked = {(c.habit_id, c.day) for c in HabitCheck.objects.filter(habit__in=habits, week_start=week_start)}
    rows = []
    for h in habits:
        cells = [(h.pk, i) in checked for i in range(7)]
        rows.append({'habit': h, 'cells': list(enumerate(cells)), 'done': sum(cells), 'percent': round(sum(cells) / 7 * 100)})
    return rows


def habit_rate(store, week_start: date) -> int:
    habits = store.habits.count()
    if not habits:
        return 0
    done = HabitCheck.objects.filter(habit__store=store, week_start=week_start).count()
    return round(done / (habits * 7) * 100)


def add_habit(store, text: str) -> Habit:
    text = (text or '').strip()
    if not text:
        raise ServiceError('Дадлын нэрээ бичнэ үү.')
    if store.habits.count() >= MAX_HABITS:
        raise ServiceError(f'{MAX_HABITS}-аас олон дадал нэмэхгүй.')
    return Habit.objects.create(store=store, text=text[:80], position=store.habits.count())


def delete_habit(store, habit_id: int) -> None:
    deleted, _ = store.habits.filter(pk=habit_id).delete()
    if not deleted:
        raise ServiceError('Дадал олдсонгүй.')


def toggle_habit(store, habit_id: int, week_start: date, day: int) -> bool:
    """True when the cell is now checked. Archived weeks are frozen like their tasks."""
    habit = store.habits.filter(pk=habit_id).first()
    if habit is None or not 0 <= day <= 6:
        raise ServiceError('Дадал олдсонгүй.')
    week_start = monday_of(week_start)
    if WeekPlan.objects.filter(store=store, week_start=week_start, archived_at__isnull=False).exists():
        raise ServiceError('Архивлагдсан долоо хоногийг засах боломжгүй.')
    obj, created = HabitCheck.objects.get_or_create(habit=habit, week_start=week_start, day=day)
    if not created:
        obj.delete()
    return created


@transaction.atomic
def archive_week(plan: WeekPlan) -> WeekPlan:
    """Freezes the week with a snapshot of how much was done and returns the next week to work in."""
    _editable(plan)
    p = progress(plan)
    plan.done_count, plan.total_count = p['done'], p['total']
    plan.habit_rate = habit_rate(plan.store, plan.week_start)
    plan.archived_at = timezone.now()
    plan.save(update_fields=['done_count', 'total_count', 'habit_rate', 'archived_at'])
    return get_plan(plan.store, plan.week_start + timedelta(days=7))


# ---------------------------------------------------------------- finance: cash-flow, budgets, annual report


def _month_key(d) -> str:
    return f'{d.year:04d}-{d.month:02d}'


def monthly_totals(store, start: date, end: date) -> dict[str, dict]:
    """period 'YYYY-MM' -> income, commission, expense for start <= date < end (months without rows are absent)."""
    out: dict[str, dict] = {}
    inc = (
        Income.objects.filter(store=store, date__gte=start, date__lt=end).annotate(m=TruncMonth('date')).values('m')
        .annotate(income=Sum('amount'), commission=Sum('commission'))
    )
    for r in inc:
        out.setdefault(_month_key(r['m']), {})['income'] = r['income'] or 0
        out[_month_key(r['m'])]['commission'] = r['commission'] or 0
    exp = Expense.objects.filter(store=store, date__gte=start, date__lt=end).annotate(m=TruncMonth('date')).values('m').annotate(expense=Sum('amount'))
    for r in exp:
        out.setdefault(_month_key(r['m']), {})['expense'] = r['expense'] or 0
    return out


def _row(period: str, label: str, data: dict) -> dict:
    income, commission, expense = data.get('income', 0), data.get('commission', 0), data.get('expense', 0)
    net = income - commission - expense
    return {
        'period': period, 'label': label, 'income': income, 'commission': commission, 'expense': expense,
        'net': net, 'margin': round(net / income * 100) if income else 0,
    }


def cashflow_series(store, end_period: str, months: int = 6) -> list[dict]:
    """The `months` months up to and including end_period, oldest first, each with income / expense / net."""
    start_of_end, _ = month_bounds(end_period)
    y, m = start_of_end.year, start_of_end.month
    periods = []
    for _ in range(months):
        periods.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    periods.reverse()
    first = date(periods[0][0], periods[0][1], 1)
    totals = monthly_totals(store, first, month_bounds(end_period)[1])
    rows = [_row(f'{py:04d}-{pm:02d}', MONTHS_MN[pm - 1], totals.get(f'{py:04d}-{pm:02d}', {})) for py, pm in periods]
    peak = max([r['income'] for r in rows] + [r['expense'] for r in rows] + [1])
    for r in rows:
        r['income_h'], r['expense_h'] = round(r['income'] / peak * 100), round(r['expense'] / peak * 100)
    return rows


def annual_report(store, year: int) -> dict:
    totals = monthly_totals(store, date(year, 1, 1), date(year + 1, 1, 1))
    rows = [_row(f'{year:04d}-{i + 1:02d}', MONTHS_MN[i], totals.get(f'{year:04d}-{i + 1:02d}', {})) for i in range(12)]
    income = sum(r['income'] for r in rows)
    commission = sum(r['commission'] for r in rows)
    expense = sum(r['expense'] for r in rows)
    net = income - commission - expense
    peak = max([abs(r['net']) for r in rows] + [1])
    for r in rows:
        r['bar'] = round(abs(r['net']) / peak * 100)
    best = max(rows, key=lambda r: r['net']) if any(r['income'] or r['expense'] for r in rows) else None
    return {
        'year': year, 'rows': rows, 'income': income, 'commission': commission, 'expense': expense, 'net': net,
        'cost': commission + expense,
        'margin': round(net / income * 100) if income else 0, 'best': best,
    }


def budget_status(store, period: str) -> list[dict]:
    """Every expense category with what was spent in the month, the limit if one is set, and how far along it is."""
    start, end = month_bounds(period)
    spent = {r['category']: r['t'] for r in Expense.objects.filter(store=store, date__gte=start, date__lt=end).values('category').annotate(t=Sum('amount'))}
    limits = {b.category: b.monthly_limit for b in ExpenseBudget.objects.filter(store=store)}
    rows = []
    for value, label in ExpenseCategory.choices:
        s, limit = spent.get(value, 0), limits.get(value)
        pct = round(s / limit * 100) if limit else None
        rows.append({'category': value, 'label': label, 'spent': s, 'limit': limit, 'percent': pct, 'excess': max(0, s - limit) if limit else 0, 'bar': min(100, pct) if pct is not None else 0, 'over': bool(limit and s > limit)})
    return rows


def set_budget(store, category: str, limit: int) -> None:
    """limit 0 removes the budget."""
    if category not in ExpenseCategory.values:
        raise ServiceError('Зарлагын төрөл буруу байна.')
    if limit < 0:
        raise ServiceError('Төсөв сөрөг байж болохгүй.')
    if limit == 0:
        ExpenseBudget.objects.filter(store=store, category=category).delete()
    else:
        ExpenseBudget.objects.update_or_create(store=store, category=category, defaults={'monthly_limit': limit})


# ---------------------------------------------------------------- dashboard (the numbers of Bizflow's home screen)


def net_until(store, before: date) -> int:
    """income - commission - expense of everything dated strictly before `before` (the cash balance on that day)."""
    inc = Income.objects.filter(store=store, date__lt=before).aggregate(a=Sum('amount'), c=Sum('commission'))
    exp = Expense.objects.filter(store=store, date__lt=before).aggregate(a=Sum('amount'))
    return (inc['a'] or 0) - (inc['c'] or 0) - (exp['a'] or 0)


def previous_period(period: str) -> str:
    start, _ = month_bounds(period)
    y, m = (start.year, start.month - 1) if start.month > 1 else (start.year - 1, 12)
    return f'{y:04d}-{m:02d}'


def dashboard_stats(store, today: date | None = None) -> dict:
    """The four tiles: earning (month), cash balance, goods sales (last 7 days) and net profit (month), with trends."""
    from datetime import datetime, time

    from .charts import pct_change
    from .models import LIVE_STATUSES, SubOrder
    from .services import finance_summary

    today = today or timezone.localdate()
    period = f'{today.year:04d}-{today.month:02d}'
    month = finance_summary(store, period)
    prev = finance_summary(store, previous_period(period))
    month_start = date(today.year, today.month, 1)
    balance = net_until(store, today + timedelta(days=1))
    balance_at_month_start = net_until(store, month_start)

    def window(start_day: date, end_day: date) -> int:
        tz = timezone.get_current_timezone()
        lo = timezone.make_aware(datetime.combine(start_day, time.min), tz)
        hi = timezone.make_aware(datetime.combine(end_day, time.min), tz)
        return SubOrder.objects.filter(
            store=store, order__payment_status__in=LIVE_STATUSES, order__created_at__gte=lo, order__created_at__lt=hi,
        ).aggregate(t=Sum('sub_total'))['t'] or 0

    week = window(today - timedelta(days=6), today + timedelta(days=1))
    prev_week = window(today - timedelta(days=13), today - timedelta(days=6))
    margin = round(month['net_profit'] / month['income'] * 100) if month['income'] else None
    return {
        'period': period, 'earning': month['income'], 'earning_trend': pct_change(month['income'], prev['income']),
        'balance': balance, 'balance_trend': pct_change(balance, balance_at_month_start),
        'week': week, 'week_trend': pct_change(week, prev_week),
        'net': month['net_profit'], 'margin': margin, 'month_expense': month['expense'] + month['commission'],
        'month_income': month['income'], 'month_expense_only': month['expense'], 'commission': month['commission'],
    }


QUARTERS = ['1-р улирал', '2-р улирал', '3-р улирал', '4-р улирал']


def overview_rows(store, mode: str = 'monthly', year: int | None = None) -> list[dict]:
    """Income and expense per month (or per quarter) of the year: the bars of the dashboard 'Overview'."""
    year = year or timezone.localdate().year
    rows = annual_report(store, year)['rows']
    base = [{'label': r['label'].replace('-р сар', ''), 'income': r['income'], 'expense': r['expense'] + r['commission']} for r in rows]
    if mode != 'quarterly':
        return base
    return [
        {'label': QUARTERS[q], 'income': sum(r['income'] for r in base[q * 3:q * 3 + 3]), 'expense': sum(r['expense'] for r in base[q * 3:q * 3 + 3])}
        for q in range(4)
    ]


def product_sales(store, range_key: str = '30d', query: str = '', today: date | None = None) -> list[dict]:
    """Every product of the shop with how many were sold and for how much in the range (paid orders only)."""
    from datetime import datetime, time

    from .models import LIVE_STATUSES, OrderItem

    today = today or timezone.localdate()
    items = OrderItem.objects.filter(sub_order__store=store, sub_order__order__payment_status__in=LIVE_STATUSES, product__isnull=False)
    tz = timezone.get_current_timezone()
    if range_key == '30d':
        items = items.filter(sub_order__order__created_at__gte=timezone.make_aware(datetime.combine(today - timedelta(days=29), time.min), tz))
    elif range_key == 'month':
        items = items.filter(sub_order__order__created_at__gte=timezone.make_aware(datetime.combine(date(today.year, today.month, 1), time.min), tz))
    sold = {}
    for it in items.values('product_id', 'quantity', 'unit_price'):
        s = sold.setdefault(it['product_id'], [0, 0])
        s[0] += it['quantity']
        s[1] += it['quantity'] * it['unit_price']
    q = (query or '').strip().lower()
    rows = []
    for p in store.products.select_related('category'):
        if q and q not in p.name.lower():
            continue
        qty, amount = sold.get(p.pk, (0, 0))
        rows.append({'product': p, 'qty': qty, 'amount': amount})
    rows.sort(key=lambda r: (-r['amount'], -r['qty'], r['product'].name))
    return rows
