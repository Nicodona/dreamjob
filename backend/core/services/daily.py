"""The practice of each day: one interview question, one French lesson, one
skill lesson from his stack, and the next steps on the applications. A message goes out in the morning with the
plan and in the evening if something is still open."""
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from ..models import Application, ApplicationEvent, DailyPlan, FollowUp, Job, Profile
from . import french, interview, notify, review, skills, weekly

NO_REPLY_AFTER_DAYS = 30


def close_silent(profile):
    """An application with no answer for a month is closed as 'no reply' and reviewed."""
    cutoff = timezone.now() - timedelta(days=NO_REPLY_AFTER_DAYS)
    closed = 0
    for application in Application.objects.filter(stage=Application.APPLIED, applied_at__lt=cutoff):
        application.stage = Application.NO_REPLY
        application.outcome_reason = 'no_reply'
        application.closed_at = timezone.now()
        application.save(update_fields=['stage', 'outcome_reason', 'closed_at'])
        application.followups.filter(state=FollowUp.DUE).update(state=FollowUp.SKIPPED)
        ApplicationEvent.objects.create(application=application, kind='closed', text='No reply after 30 days. Closed.')
        review.review_application(application, profile)
        closed += 1
    return closed


def tasks_for(day):
    """What to do about the applications today, most pressing first."""
    tasks = []
    for followup in FollowUp.objects.filter(state=FollowUp.DUE, due_on__lte=day).select_related('application')[:6]:
        a = followup.application
        if a.stage in (Application.REJECTED, Application.WITHDRAWN, Application.NO_REPLY, Application.OFFER):
            continue
        verb = {'thanks': 'Send a thank you note to', 'check': 'Check your account at'}.get(followup.kind, 'Follow up with')
        tasks.append({'key': f'followup-{followup.id}', 'kind': 'followup', 'ref': a.id,
                      'text': f'{verb} {a.company or a.title} ({a.title}). The message is written.'})
    due = Application.objects.filter(stage__in=Application.OPEN, due_date__lte=day).order_by('due_date')[:4]
    for a in due:
        late = (day - a.due_date).days if a.due_date else 0
        tasks.append({'key': f'apply-{a.id}', 'kind': 'apply', 'ref': a.id,
                      'text': f'Apply: {a.title} at {a.company}.' + (f' Planned {late} day{"s" if late != 1 else ""} ago.' if late > 0 else ' Everything is ready.')})
    upcoming = Application.objects.filter(stage__in=Application.OPEN, due_date__gt=day).order_by('due_date').first()
    if not due and upcoming:
        tasks.append({'key': f'prepare-{upcoming.id}', 'kind': 'prepare', 'ref': upcoming.id,
                      'text': f'Read the pack for {upcoming.title} at {upcoming.company} (planned for {upcoming.due_date:%A}).'})
    if not Application.objects.filter(stage__in=Application.OPEN).exists():
        waiting = Job.objects.filter(state__in=(Job.NEW, Job.SAVED)).exclude(region=Job.REGION_NO).count()
        if waiting:
            tasks.append({'key': 'choose', 'kind': 'choose', 'ref': None,
                          'text': f'Choose your next job: {waiting} are waiting on your list.'})
    for a in Application.objects.filter(stage__in=(Application.INTERVIEW, Application.ASSESSMENT))[:3]:
        word = 'interview' if a.stage == Application.INTERVIEW else 'test'
        tasks.append({'key': f'prep-{a.id}', 'kind': 'interview', 'ref': a.id,
                      'text': f'Prepare for your {word} with {a.company or a.title}: practise their questions.'})
    return tasks


def plan_for(day=None):
    """Today's plan, made on first use and kept for the day."""
    day = day or timezone.localdate()
    plan, created = DailyPlan.objects.get_or_create(day=day)
    if created or not plan.question_id or (not plan.skill_id and not plan.skill_done):
        plan.question = plan.question or interview.next_question(day)
        plan.lesson = plan.lesson or french.next_lesson()
        plan.skill = plan.skill or skills.next_lesson()
        plan.save()
    done = {t['key'] for t in plan.tasks if t.get('done')}
    plan.tasks = [{**task, 'done': task['key'] in done} for task in tasks_for(day)]
    plan.save(update_fields=['tasks'])
    return plan


def streak(day=None):
    """Days in a row, up to yesterday or today, with the question or a lesson done."""
    day = day or timezone.localdate()
    done_days = set()
    for field in ('question_done', 'lesson_done', 'skill_done'):
        done_days |= set(DailyPlan.objects.filter(day__lte=day, **{field: True}).values_list('day', flat=True))
    count, cursor = 0, day if day in done_days else day - timedelta(days=1)
    while cursor in done_days:
        count += 1
        cursor -= timedelta(days=1)
    return count


def morning(send=True):
    profile = Profile.objects.first()
    if not profile:
        return {'ok': False, 'why': 'No owner yet.'}
    if not profile.search_active:
        return {'ok': False, 'why': 'The search is stopped: the owner has a job.'}
    close_silent(profile)
    day = timezone.localdate()
    plan = plan_for(day)
    if plan.morning_sent:
        return {'ok': True, 'already': True}
    done = weekly.progress(profile, day)
    first = profile.full_name.split()[0]
    lines = [f'*DreamJob: {day:%A %d %B}*', f'Good morning {first}. Your practice today:', '']
    blocks = []
    if plan.tasks:
        job_lines = [f'- {t["text"]}' for t in plan.tasks[:4]]
        lines += ['*Applications*'] + job_lines + ['']
        blocks.append(('Applications', [t['text'] for t in plan.tasks[:4]]))
    if plan.question:
        lines += ['*Interview question*', plan.question.text, '']
        blocks.append(('Interview question', [plan.question.text]))
    if plan.lesson:
        first_phrase = (plan.lesson.content.get('phrases') or [{}])[0]
        lesson_line = f'Lesson {plan.lesson.number}: {plan.lesson.title}.'
        sample = f'{first_phrase.get("fr", "")} = {first_phrase.get("en", "")}'
        lines += ['*French*', lesson_line, sample, '']
        blocks.append(('French', [lesson_line, sample]))
    if plan.skill:
        track = skills.tracks().get(plan.skill.track, {}).get('name', plan.skill.track)
        skill_line = f'{track}, lesson {plan.skill.number}: {plan.skill.title}.'
        lines += ['*Your stack*', skill_line, '']
        blocks.append(('Your stack', [skill_line, plan.skill.goal]))
    score = f'This week: {done["week_sent"]} of {done["week_goal"]} applications sent. In total: {done["total_sent"]} of {done["total_goal"]}.'
    days = streak(day - timedelta(days=1))
    if days >= 2:
        score += f' {days} days in a row.'
    lines += [score, settings.PUBLIC_BASE_URL]
    blocks.append(('Where you stand', [score]))
    if send:
        notify.tell(profile, 'morning', f'Your practice for {day:%A}', lines, blocks, ('Start my practice', settings.PUBLIC_BASE_URL))
    plan.morning_sent = timezone.now()
    plan.save(update_fields=['morning_sent'])
    return {'ok': True, 'tasks': len(plan.tasks)}


def evening(send=True):
    """A short reminder, only when something of today is still open."""
    profile = Profile.objects.first()
    if not profile or not profile.search_active:
        return {'ok': False}
    day = timezone.localdate()
    plan = plan_for(day)
    if plan.evening_sent:
        return {'ok': True, 'already': True}
    open_tasks = [t for t in plan.tasks if not t.get('done') and t['kind'] in ('apply', 'followup')]
    left = []
    if open_tasks:
        left.append(f'{len(open_tasks)} application step{"s" if len(open_tasks) != 1 else ""}: {open_tasks[0]["text"]}')
    if not plan.question_done and plan.question:
        left.append('the interview question (3 minutes)')
    if not plan.lesson_done and plan.lesson:
        left.append('the French lesson (5 minutes)')
    if not plan.skill_done and plan.skill:
        track = skills.tracks().get(plan.skill.track, {}).get('name', plan.skill.track)
        left.append(f'the {track} lesson (5 minutes)')
    sent = False
    if left:
        done = weekly.progress(profile, day)
        first = profile.full_name.split()[0]
        behind = done['week_goal'] - done['week_sent']
        days_left = 6 - (day - weekly.week_start(day)).days
        lines = [f'*DreamJob: before you sleep*', f'{first}, still open today:'] + [f'- {item}' for item in left]
        if behind > 0:
            lines.append(f'{behind} application{"s" if behind != 1 else ""} to send in the next {max(days_left, 0) + 1} day{"s" if days_left else ""} to reach your week.')
        lines.append(settings.PUBLIC_BASE_URL)
        if send:
            notify.tell(profile, 'evening', 'Still open today', lines, None, ('Open DreamJob', settings.PUBLIC_BASE_URL))
        sent = True
    plan.evening_sent = timezone.now()
    plan.save(update_fields=['evening_sent'])
    return {'ok': True, 'reminded': sent, 'left': len(left)}
