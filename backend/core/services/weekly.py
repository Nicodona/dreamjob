"""The Tuesday search. It reads every feed, judges each job against the
resume, keeps the week's short lists, chooses the few to apply to first,
prepares their application packs with a day for each, and tells the owner.
It runs every week until the owner says in the app that he has a job."""
import logging
from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from ..models import Application, ApplicationEvent, Job, Profile, WeeklyRun
from . import matching, notify, packs, platforms, review, sources

logger = logging.getLogger(__name__)

# The days after Tuesday on which the week's applications are planned, one a
# day with Sunday free: Wed, Thu, Fri, Sat, Mon.
PLAN_DAYS = (1, 2, 3, 4, 6, 6, 6)


def week_start(day=None):
    """The Tuesday that opens the job week `day` is in."""
    day = day or timezone.localdate()
    return day - timedelta(days=(day.weekday() - 1) % 7)


def sent_this_week(day=None):
    start = week_start(day)
    return Application.objects.filter(applied_at__date__gte=start, applied_at__date__lt=start + timedelta(days=7)).count()


def progress(profile, day=None):
    total = Application.objects.filter(stage__in=Application.SENT).count()
    return {'week_sent': sent_this_week(day), 'week_goal': profile.weekly_goal,
            'total_sent': total, 'total_goal': profile.total_goal,
            'week_start': week_start(day).isoformat()}


def start_application(job, profile, due=None, use_ai=True, why='You chose this job.'):
    """Open an application for a job, with its pack ready."""
    existing = job.applications.exclude(stage=Application.WITHDRAWN).first()
    if existing:
        return existing
    application = Application.objects.create(job=job, title=job.title, company=job.company, url=job.url,
                                             track=job.track, due_date=due)
    ApplicationEvent.objects.create(application=application, kind='created', text=why)
    by = packs.build_pack(application, profile, use_ai=use_ai)
    ApplicationEvent.objects.create(
        application=application, kind='pack',
        text='Resume, cover letter and form answers prepared' + (' by Claude.' if by == 'ai' else ' from your resume.'))
    job.state = Job.STARTED
    job.save(update_fields=['state'])
    return application


def _plan_dates(start, count, taken):
    """`count` days in the week of `start` (a Tuesday), skipping days already used."""
    days, used = [], Counter(taken)
    for offset in PLAN_DAYS:
        day = start + timedelta(days=offset)
        if day < timezone.localdate():
            day = timezone.localdate()
        if used[day] == 0 or offset == 6:
            days.append(day)
            used[day] += 1
        if len(days) >= count:
            break
    while len(days) < count:
        days.append(start + timedelta(days=6))
    return days


def clear_untouched():
    """Take back the week's choices the owner has not started on (no step
    ticked, documents not reviewed, nothing sent), so the week can be chosen
    again. Anything he touched stays."""
    cleared = 0
    for application in Application.objects.filter(stage=Application.TO_APPLY, job__isnull=False).exclude(job__source='mine'):
        touched = any(step.get('done') for step in application.checklist) or application.pack.get('reviewed_at') or application.notes
        if touched:
            continue
        job = application.job
        application.delete()
        job.state, job.picked = Job.NEW, False
        job.save(update_fields=['state', 'picked'])
        cleared += 1
    return cleared


def run(trigger='schedule', readers=None, use_ai=True, send=True, replan=False):
    profile = Profile.objects.select_related('user').first()
    if not profile:
        return {'ok': False, 'why': 'No owner yet. Run manage.py setup_owner first.'}
    if not profile.search_active:
        return {'ok': False, 'why': 'The search is stopped: the owner has a job.'}
    start = week_start()
    cleared = clear_untouched() if replan else 0
    week = WeeklyRun.objects.create(week_start=start, trigger=trigger)

    found, report = sources.read_all(readers)
    found += platforms.as_jobs()

    # One advert once, even when two feeds carry it.
    unique, seen = [], set()
    for job in found:
        key = (job['source'], job['external_id'])
        twin = (job['title'].lower().strip(), job['company'].lower().strip())
        if key in seen or (twin[1] and twin in seen) or not job['title'] or not job['url']:
            continue
        seen.update({key, twin})
        unique.append(job)

    # Jobs the owner already dealt with are not offered again.
    known = {(j.source, j.external_id): j for j in Job.objects.all()}
    done_with = {key for key, j in known.items() if j.state in (Job.SKIPPED, Job.STARTED)}
    fresh = [j for j in unique if (j['source'], j['external_id']) not in done_with]
    # Adverts older than six weeks are usually closed.
    limit = timezone.now() - timedelta(days=settings.KEEP_JOBS_DAYS)
    fresh = [j for j in fresh if not j.get('posted_at') or j['posted_at'] >= limit]

    judged = [(job, matching.judge(job, profile.learned)) for job in fresh]
    open_now = Application.objects.filter(stage__in=Application.OPEN).count()
    behind = max(0, profile.weekly_goal - sent_this_week())
    want = max(0, min(profile.weekly_goal, behind) - open_now) if open_now else profile.weekly_goal
    chosen = matching.choose_week(judged, want=want)

    Job.objects.filter(picked=True).update(picked=False)
    saved, new_count = [], 0
    for job, verdict, picked in chosen:
        fields = {**{k: job[k] for k in ('url', 'title', 'company', 'location', 'remote', 'description', 'tags',
                                         'salary_text', 'salary_usd', 'posted_at', 'visa_help')},
                  **verdict, 'is_platform': bool(job.get('is_platform')), 'run': week,
                  'last_seen': timezone.now(), 'picked': picked}
        row, created = Job.objects.update_or_create(source=job['source'], external_id=job['external_id'], defaults=fields)
        new_count += int(created)
        saved.append(row)

    # Forget old adverts nobody touched.
    Job.objects.filter(state=Job.NEW, is_platform=False, last_seen__lt=limit, applications__isnull=True).delete()

    # The week's plan: an application with its pack and its day for each first choice.
    picked_rows = sorted((j for j in saved if j.picked), key=lambda j: -j.rank)   # the best one first in the week
    taken = list(Application.objects.filter(stage__in=Application.OPEN, due_date__gte=start).values_list('due_date', flat=True))
    for job, due in zip(picked_rows, _plan_dates(start, len(picked_rows), taken)):
        start_application(job, profile, due=due, use_ai=use_ai, why="Chosen by this week's search.")

    by_track = Counter(j.track for j in saved)
    gaps = Counter(g for j in saved if j.track in (Job.FIT, Job.STRETCH, Job.HIGH_PAY) for g in j.gaps)
    week.sources = report
    week.counts = {'read': len(found), 'unique': len(unique), 'judged': len(judged), 'kept': len(saved),
                   'new': new_count, 'picked': len(picked_rows), 'by_track': dict(by_track), 'cleared': cleared}
    week.report = {'gaps': [{'skill': skill, 'jobs': count} for skill, count in gaps.most_common(5)],
                   'patterns': review.patterns()['lines'],
                   'feeds_down': [name for name, r in report.items() if not r['ok']]}
    week.finished_at = timezone.now()
    week.save()

    if send:
        _tell(profile, week, saved, picked_rows)
    return {'ok': True, 'run': week.id, **week.counts}


def _tell(profile, week, saved, picked):
    names = dict(Job.TRACKS)
    done = progress(profile)
    first = profile.full_name.split()[0]
    lines = [f'*DreamJob: your jobs for this week*', f'Good morning {first}. I read {week.counts["read"]} adverts and kept {len(saved)} for you.', '']
    blocks = [('', [f'Good morning {first}. I read {week.counts["read"]} adverts and kept {len(saved)} for you.'])]
    if picked:
        lines.append('*Your five for this week (best chance and best pay):*')
        rows = []
        for index, job in enumerate(picked, start=1):
            pay = f', {job.salary_text}' if job.salary_text else ''
            row = f'{index}. {job.title} at {job.company} ({matching.chance_label(job.rank)}{pay})'
            lines.append(row)
            rows.append(row)
        blocks.append(('Your five for this week', rows))
        lines.append('')
        lines.append('A resume, a cover letter and form answers are prepared for each. Review them in the app, then download.')
    count_line = ', '.join(f'{count} {names[track].lower()}' for track, count in week.counts['by_track'].items())
    lines += ['', f'On the list: {count_line}.']
    blocks.append(('On the list', [count_line + '.']))
    if week.report['gaps']:
        gap_line = 'Skills adverts asked for that your resume does not show: ' + ', '.join(g['skill'] for g in week.report['gaps']) + '.'
        lines.append(gap_line)
        blocks.append(('To learn next', [gap_line]))
    goal = f'Goal: {done["week_goal"]} applications this week. Sent so far in total: {done["total_sent"]} of {done["total_goal"]}.'
    lines += ['', goal, f'{settings.PUBLIC_BASE_URL}/jobs']
    blocks.append(('Your goal', [goal]))
    notify.tell(profile, 'weekly', 'Your jobs for this week', lines, blocks, ('Open my jobs', f'{settings.PUBLIC_BASE_URL}/jobs'))


def swap_pick(job, profile):
    """The owner skipped one of the week's choices: plan the next best instead."""
    application = job.applications.filter(stage__in=Application.OPEN).first()
    due = application.due_date if application else None
    if application:
        application.stage = Application.WITHDRAWN
        application.closed_at = timezone.now()
        application.save(update_fields=['stage', 'closed_at'])
        ApplicationEvent.objects.create(application=application, kind='withdrawn', text='You skipped this job.')
    nxt = (Job.objects.filter(state=Job.NEW, picked=False).exclude(region=Job.REGION_NO)
           .filter(Q(run=job.run) | Q(is_platform=True)).order_by('-rank', '-score').first())
    if not nxt:
        return None
    nxt.picked = True
    nxt.save(update_fields=['picked'])
    return start_application(nxt, profile, due=due, why='Planned in place of a job you skipped.')
