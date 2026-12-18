"""Seller work plan: the week board, habits and the archive of finished weeks."""
from datetime import timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import planner
from .decorators import seller_required, extras_only
from .models import DAY_NAMES, WeekPlan
from .services import ServiceError
from .views_seller import _render


def _store(request):
    return request.user.seller.store


def _week_url(week_start) -> str:
    return f"{reverse('market:seller_plan')}?week={week_start.isoformat()}"


def _week_of(request):
    return planner.parse_week(request.POST.get('week') or request.GET.get('week'))


def _run(request, action, *args):
    """Runs one planner action and turns a broken rule into a message instead of an error page."""
    try:
        return action(*args)
    except ServiceError as e:
        messages.error(request, str(e))
        return None


@extras_only
@seller_required
def plan(request):
    store = _store(request)
    week = planner.parse_week(request.GET.get('week'))
    current = planner.get_plan(store, week)
    columns = planner.day_columns(current)
    peak = max([c.total for c in columns] + [1])
    bars = [{'name': c.name, 'done_h': round(c.done / peak * 100), 'left_h': round(c.left / peak * 100), 'done': c.done, 'left': c.left} for c in columns]
    return _render(request, 'market/seller/plan.html', {
        'store': store, 'plan': current, 'columns': columns, 'bars': bars, 'progress': planner.progress(current),
        'habits': planner.habit_grid(store, current.week_start), 'day_names': DAY_NAMES,
        'week_end': current.week_start + timedelta(days=6),
        'prev_week': current.week_start - timedelta(days=7), 'next_week': current.week_start + timedelta(days=7),
        'this_week': planner.monday_of(planner.parse_week(None)), 'habit_rate': planner.habit_rate(store, current.week_start),
    })


@extras_only
@seller_required
@require_POST
def task_add(request):
    week = _week_of(request)
    current = planner.get_plan(_store(request), week)
    try:
        day = int(request.POST.get('day', ''))
    except ValueError:
        day = -1
    _run(request, planner.add_task, current, day, request.POST.get('text', ''))
    return redirect(_week_url(week))


@extras_only
@seller_required
@require_POST
def task_toggle(request, pk):
    task = get_object_or_404(planner.Task, pk=pk, plan__store=_store(request))
    _run(request, planner.toggle_task, task.plan, task.pk)
    return redirect(_week_url(task.plan.week_start))


@extras_only
@seller_required
@require_POST
def task_delete(request, pk):
    task = get_object_or_404(planner.Task, pk=pk, plan__store=_store(request))
    week = task.plan.week_start
    _run(request, planner.delete_task, task.plan, task.pk)
    return redirect(_week_url(week))


@extras_only
@seller_required
@require_POST
def plan_notes(request):
    week = _week_of(request)
    current = planner.get_plan(_store(request), week)
    if _run(request, planner.save_notes, current, request.POST.get('focus', ''), request.POST.get('reward', ''), request.POST.get('mantra', '')):
        messages.success(request, 'Өөрчлөлт хадгалагдлаа.')
    return redirect(_week_url(week))


@extras_only
@seller_required
@require_POST
def plan_uncheck(request):
    week = _week_of(request)
    current = planner.get_plan(_store(request), week)
    if _run(request, planner.uncheck_all, current) is not None:
        messages.success(request, 'Бүх ажлын тэмдэглэгээг арилгалаа.')
    return redirect(_week_url(week))


@extras_only
@seller_required
@require_POST
def plan_archive(request):
    """Save the week and start the next one."""
    week = _week_of(request)
    current = planner.get_plan(_store(request), week)
    nxt = _run(request, planner.archive_week, current)
    if nxt is not None:
        messages.success(request, 'Долоо хоног архивлагдлаа. Шинэ долоо хоног эхэллээ.')
        return redirect(_week_url(nxt.week_start))
    return redirect(_week_url(week))


@extras_only
@seller_required
@require_POST
def habit_add(request):
    week = _week_of(request)
    _run(request, planner.add_habit, _store(request), request.POST.get('text', ''))
    return redirect(_week_url(week))


@extras_only
@seller_required
@require_POST
def habit_delete(request, pk):
    week = _week_of(request)
    _run(request, planner.delete_habit, _store(request), pk)
    return redirect(_week_url(week))


@extras_only
@seller_required
@require_POST
def habit_toggle(request, pk):
    week = _week_of(request)
    try:
        day = int(request.POST.get('day', ''))
    except ValueError:
        day = -1
    _run(request, planner.toggle_habit, _store(request), pk, week, day)
    return redirect(_week_url(week))


@extras_only
@seller_required
def archive(request):
    store = _store(request)
    qs = WeekPlan.objects.filter(store=store, archived_at__isnull=False).prefetch_related('tasks')
    page = Paginator(qs, 12).get_page(request.GET.get('page'))
    weeks = [
        {'plan': w, 'end': w.week_start + timedelta(days=6), 'columns': planner.day_columns(w), 'habits': planner.habit_grid(store, w.week_start)}
        for w in page.object_list
    ]
    return _render(request, 'market/seller/archive.html', {
        'store': store, 'page': page, 'weeks': weeks, 'total_weeks': qs.count(),
    })


@extras_only
@seller_required
@require_POST
def archive_delete(request, pk):
    get_object_or_404(WeekPlan, pk=pk, store=_store(request), archived_at__isnull=False).delete()
    messages.success(request, 'Архиваас устгалаа.')
    return redirect('market:seller_archive')
