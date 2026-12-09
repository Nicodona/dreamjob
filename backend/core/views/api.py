"""The API the phone app and the website use. One owner, token sign in."""
import re
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.core import signing
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from ..models import (AiCall, Application, ApplicationEvent, Assessment, DailyPlan, FollowUp, FrenchLesson,
                      InterviewQuestion, Job, Message, PracticeAnswer, Profile, SkillLesson, WeeklyRun)
from ..services import ai, daily, docs, french, interview, matching, notify, packs, review, skills, sources, weekly

TRACK_NAMES = dict(Job.TRACKS)
STAGE_NAMES = dict(Application.STAGES)


class SignInThrottle(AnonRateThrottle):
    scope = 'sign_in'


def bad(message, status=400, code='bad_request'):
    return Response({'code': code, 'message': message}, status=status)


def _profile(request):
    return request.user.profile


# ---------------------------------------------------------------- shapes

def profile_out(p):
    return {
        'full_name': p.full_name, 'headline': p.headline, 'email': p.email, 'phone': p.phone,
        'location': p.location, 'timezone_label': p.timezone_label, 'links': p.links, 'summary': p.summary,
        'skills': p.skills, 'experience': p.experience, 'education': p.education,
        'certifications': p.certifications, 'languages': p.languages, 'awards': p.awards,
        'extra_notes': p.extra_notes, 'target_roles': p.target_roles, 'min_salary_usd': p.min_salary_usd,
        'open_to_relocation': p.open_to_relocation, 'weekly_goal': p.weekly_goal, 'total_goal': p.total_goal,
        'whatsapp_on': p.whatsapp_on, 'email_on': p.email_on, 'search_active': p.search_active,
        'hired_at': p.hired_at, 'hired_note': p.hired_note, 'daily_minutes': p.daily_minutes,
        'learned': sorted(({'word': w, 'points': v} for w, v in (p.learned or {}).items()),
                          key=lambda r: -abs(r['points']))[:20],
        'ai_on': bool(settings.ANTHROPIC_API_KEY),
        'ai': ai.status(),
        'ai_calls_today': AiCall.objects.filter(at__date=timezone.localdate(), provider=AiCall.CLAUDE).count(),
        'local_calls_today': AiCall.objects.filter(at__date=timezone.localdate(), provider=AiCall.LOCAL).count(),
    }


def job_out(j, full=False):
    application = None
    if full or j.state == Job.STARTED:
        found = j.applications.exclude(stage=Application.WITHDRAWN).first()
        application = found.id if found else None
    data = {
        'id': j.id, 'title': j.title, 'company': j.company, 'location': j.location, 'remote': j.remote,
        'source': j.source, 'url': j.url, 'salary_text': j.salary_text, 'salary_usd': j.salary_usd,
        'posted_at': j.posted_at, 'score': j.score, 'track': j.track, 'track_name': TRACK_NAMES.get(j.track, j.track),
        'region': j.region, 'region_note': j.region_note, 'reasons': j.reasons, 'gaps': j.gaps,
        'picked': j.picked, 'state': j.state, 'is_platform': j.is_platform, 'visa_help': j.visa_help,
        'rank': j.rank, 'chance': matching.chance_label(j.rank),
        'application': application, 'tags': j.tags[:8],
    }
    if full:
        data['description'] = j.description
    return data


def file_links(application):
    signature = signing.dumps({'a': application.id}, salt='dreamjob-files')
    base = f'{settings.PUBLIC_BASE_URL}/api/files/{application.id}'
    links = {f'{kind}_{ext}': f'{base}/{kind}.{ext}?sig={signature}'
             for kind in ('resume', 'letter') for ext in ('pdf', 'docx')}
    links['answers_pdf'] = f'{base}/answers.pdf?sig={signature}'
    # The same PDFs shown in the browser instead of saved, to look before approving.
    links.update({f'{kind}_view': f'{base}/{kind}.pdf?view=1&sig={signature}' for kind in ('resume', 'letter')})
    return links


def followup_out(f):
    return {'id': f.id, 'kind': f.kind, 'due_on': f.due_on, 'subject': f.subject, 'body': f.body,
            'short_text': f.short_text, 'state': f.state, 'application': f.application_id}


def application_out(a, full=False):
    data = {
        'id': a.id, 'title': a.title, 'company': a.company, 'url': a.url, 'track': a.track,
        'track_name': TRACK_NAMES.get(a.track, a.track), 'stage': a.stage, 'stage_name': STAGE_NAMES[a.stage],
        'created_at': a.created_at, 'due_date': a.due_date, 'applied_at': a.applied_at, 'closed_at': a.closed_at,
        'pack_by': a.pack_by, 'outcome_reason': a.outcome_reason,
        'reviewed': bool(a.pack.get('reviewed_at')),
        'chance': matching.chance_label(a.job.rank) if a.job_id and a.job.rank else '',
        'steps_done': sum(1 for s in a.checklist if s.get('done')), 'steps': len(a.checklist),
        'next_followup': None, 'job': a.job_id,
    }
    nxt = next((f for f in a.followups.all() if f.state == FollowUp.DUE), None)
    if nxt:
        data['next_followup'] = {'id': nxt.id, 'due_on': nxt.due_on, 'kind': nxt.kind}
    if full:
        job = a.job
        data.update({
            'pack': a.pack, 'checklist': a.checklist, 'notes': a.notes, 'contact_name': a.contact_name,
            'contact_email': a.contact_email, 'review': a.review,
            'events': [{'at': e.at, 'kind': e.kind, 'text': e.text} for e in a.events.all()[:40]],
            'followups': [followup_out(f) for f in a.followups.all()],
            'questions': [question_out(q) for q in a.questions.all()[:12]],
            'assessments': [assessment_out(x) for x in a.assessments.all()],
            'files': file_links(a),
            'job_info': job_out(job, full=True) if job else None,
            'reasons': review.REASONS,
        })
    return data


def question_out(q, with_points=False):
    data = {'id': q.id, 'text': q.text, 'category': q.category, 'source': q.source, 'asked_by': q.asked_by,
            'tip': q.tip, 'rating': q.rating, 'times_asked': q.times_asked, 'coding': q.category == 'coding'}
    if with_points:
        data['good_answer'] = q.good_answer
        data['solution'] = q.solution
    return data


def answer_out(a):
    # The model solution of a coding task is shown once he has answered it.
    return {'id': a.id, 'question': question_out(a.question, with_points=a.question.category == 'coding'),
            'answer': a.answer, 'seconds': a.seconds,
            'score': a.score, 'feedback': a.feedback, 'feedback_by': a.feedback_by, 'created_at': a.created_at}


def assessment_out(x):
    return {'id': x.id, 'name': x.name, 'kind': x.kind, 'taken_on': x.taken_on, 'result': x.result,
            'asked': x.asked, 'went_well': x.went_well, 'was_hard': x.was_hard, 'lessons': x.lessons,
            'lessons_by': x.lessons_by, 'application': x.application_id}


def skill_out(l, full=False, names=None):
    names = names if names is not None else {k: t['name'] for k, t in skills.tracks().items()}
    data = {'track': l.track, 'track_name': names.get(l.track, l.track), 'number': l.number, 'level': l.level,
            'title': l.title, 'goal': l.goal, 'done': bool(l.done_at), 'quiz_score': l.quiz_score, 'tries': l.tries}
    if full:
        quiz = [{'q': item['q'], 'options': item['options']} for item in l.content.get('quiz', [])]
        data.update({'points': l.content.get('points', []), 'example': l.content.get('example') or {}, 'quiz': quiz})
    return data


def lesson_out(l, full=False):
    data = {'number': l.number, 'level': l.level, 'title': l.title, 'goal': l.goal,
            'done': bool(l.done_at), 'quiz_score': l.quiz_score, 'tries': l.tries}
    if full:
        quiz = [{'q': item['q'], 'options': item['options']} for item in l.content.get('quiz', [])]
        data.update({'phrases': l.content.get('phrases', []), 'rule': l.content.get('rule', ''), 'quiz': quiz})
    return data


# ---------------------------------------------------------------- sign in and profile

@api_view(['GET'])
@authentication_classes([])
@permission_classes([])
def health(_request):
    return Response({'ok': True})


@api_view(['POST'])
@authentication_classes([])
@permission_classes([])
@throttle_classes([SignInThrottle])
def sign_in(request):
    email = str(request.data.get('email', '')).strip().lower()
    password = str(request.data.get('password', ''))
    user = authenticate(request, username=email, password=password)
    if not user or not hasattr(user, 'profile'):
        return bad('The email or the password is not right.', 401, 'wrong_login')
    token, _ = Token.objects.get_or_create(user=user)
    return Response({'token': token.key, 'me': profile_out(user.profile)})


@api_view(['POST'])
def change_password(request):
    old, new = str(request.data.get('old', '')), str(request.data.get('new', ''))
    if not request.user.check_password(old):
        return bad('The current password is not right.', code='wrong_password')
    if len(new) < 8:
        return bad('The new password needs 8 characters or more.', code='short_password')
    request.user.set_password(new)
    request.user.save()
    Token.objects.filter(user=request.user).delete()
    token = Token.objects.create(user=request.user)
    return Response({'token': token.key})


EDITABLE = {'full_name': str, 'headline': str, 'phone': str, 'location': str, 'timezone_label': str, 'summary': str,
            'extra_notes': str, 'links': dict, 'skills': dict, 'experience': list, 'education': list,
            'certifications': list, 'languages': list, 'awards': list, 'target_roles': list,
            'min_salary_usd': int, 'weekly_goal': int, 'total_goal': int, 'open_to_relocation': bool,
            'whatsapp_on': bool, 'email_on': bool}


@api_view(['GET', 'PATCH'])
def me(request):
    profile = _profile(request)
    if request.method == 'PATCH':
        changed = []
        for field, kind in EDITABLE.items():
            if field not in request.data:
                continue
            value = request.data[field]
            if kind is int:
                try:
                    value = int(value)
                except (TypeError, ValueError):
                    return bad(f'{field} must be a number.')
            elif not isinstance(value, kind):
                return bad(f'{field} has the wrong shape.')
            setattr(profile, field, value)
            changed.append(field)
        profile.weekly_goal = max(1, min(14, profile.weekly_goal))
        profile.total_goal = max(profile.weekly_goal, min(200, profile.total_goal))
        if changed:
            profile.save()
    return Response({'me': profile_out(profile)})


@api_view(['POST'])
def hired(request):
    """The owner has a job: the weekly search and the daily messages stop."""
    profile = _profile(request)
    got = bool(request.data.get('hired', True))
    profile.search_active = not got
    profile.hired_at = timezone.now() if got else None
    profile.hired_note = str(request.data.get('note', ''))[:200] if got else ''
    profile.save()
    return Response({'me': profile_out(profile)})


# ---------------------------------------------------------------- today

def _timeline(day):
    start = weekly.week_start(day)
    days = []
    for offset in range(7):
        date = start + timedelta(days=offset)
        planned = Application.objects.filter(stage__in=Application.OPEN, due_date=date)
        sent = Application.objects.filter(applied_at__date=date)
        days.append({
            'date': date, 'name': date.strftime('%a'), 'today': date == day,
            'planned': [{'id': a.id, 'title': a.title, 'company': a.company} for a in planned],
            'sent': [{'id': a.id, 'title': a.title, 'company': a.company} for a in sent],
            'search': offset == 0,
        })
    return days


@api_view(['GET'])
def today(request):
    profile = _profile(request)
    day = timezone.localdate()
    plan = daily.plan_for(day)
    last = WeeklyRun.objects.filter(finished_at__isnull=False).first()
    answered = PracticeAnswer.objects.filter(question=plan.question, created_at__date=day).first() if plan.question else None
    return Response({
        'day': day, 'me': {'name': profile.full_name.split()[0], 'search_active': profile.search_active,
                           'hired_note': profile.hired_note, 'ai_on': bool(settings.ANTHROPIC_API_KEY),
                           'ai': ai.status()},
        'tasks': plan.tasks,
        'question': question_out(plan.question) if plan.question else None,
        'question_done': plan.question_done, 'answer': answer_out(answered) if answered else None,
        'lesson': lesson_out(plan.lesson) if plan.lesson else None, 'lesson_done': plan.lesson_done,
        'skill': skill_out(plan.skill) if plan.skill else None, 'skill_done': plan.skill_done,
        'progress': weekly.progress(profile, day), 'streak': daily.streak(day),
        'timeline': _timeline(day),
        'patterns': review.patterns()['lines'],
        'last_run': {'at': last.finished_at, 'counts': last.counts, 'report': last.report, 'sources': last.sources} if last else None,
        'next_search': (weekly.week_start(day) + timedelta(days=7)) if (last and last.week_start >= weekly.week_start(day)) else weekly.week_start(day),
    })


@api_view(['POST'])
def today_task(request):
    plan = daily.plan_for()
    key, done = request.data.get('key'), bool(request.data.get('done', True))
    for task in plan.tasks:
        if task['key'] == key:
            task['done'] = done
    plan.save(update_fields=['tasks'])
    return Response({'tasks': plan.tasks})


# ---------------------------------------------------------------- jobs

@api_view(['GET'])
def jobs(request):
    rows = Job.objects.exclude(state=Job.SKIPPED)
    show = request.query_params.get('show', 'open')
    if show == 'open':
        rows = rows.filter(state__in=(Job.NEW, Job.SAVED))
    elif show == 'saved':
        rows = rows.filter(state=Job.SAVED)
    track = request.query_params.get('track')
    counts = {t: rows.filter(track=t).count() for t, _ in Job.TRACKS}
    if track in TRACK_NAMES:
        rows = rows.filter(track=track)
    last = WeeklyRun.objects.filter(finished_at__isnull=False).first()
    return Response({
        'jobs': [job_out(j) for j in rows.order_by('-picked', '-rank', '-score', '-first_seen')[:120]],
        'boards': sources.BOARDS,
        # The week's five: the applications still to send, best chance first.
        'week': [dict(application_out(a), salary_text=a.job.salary_text if a.job_id else '')
                 for a in sorted(Application.objects.filter(stage__in=Application.OPEN).select_related('job')
                                 .prefetch_related('followups'),
                                 key=lambda a: (-(a.job.rank if a.job_id else 0), a.due_date or timezone.localdate()))],
        'counts': counts, 'tracks': [{'key': k, 'name': n} for k, n in Job.TRACKS],
        'last_run': {'at': last.finished_at, 'counts': last.counts, 'sources': last.sources} if last else None,
        'search_active': _profile(request).search_active,
    })


@api_view(['GET'])
def job_detail(request, pk):
    return Response({'job': job_out(get_object_or_404(Job, pk=pk), full=True)})


@api_view(['POST'])
def job_action(request, pk, action):
    job = get_object_or_404(Job, pk=pk)
    profile = _profile(request)
    application = None
    if action == 'save':
        job.state = Job.SAVED
        job.save(update_fields=['state'])
        profile.learned = matching.learn(profile.learned, job, 'saved')
    elif action == 'unsave':
        job.state = Job.NEW
        job.save(update_fields=['state'])
    elif action == 'skip':
        reason = str(request.data.get('reason', ''))[:40]
        was_picked = job.picked
        job.state, job.skip_reason, job.picked = Job.SKIPPED, reason, False
        job.save(update_fields=['state', 'skip_reason', 'picked'])
        profile.learned = matching.learn(profile.learned, job, reason if reason in matching.LESSONS else 'skipped')
        if was_picked or job.applications.filter(stage__in=Application.OPEN).exists():
            application = weekly.swap_pick(job, profile)
    elif action == 'start':
        due = timezone.localdate() + timedelta(days=1)
        application = weekly.start_application(job, profile, due=due)
        profile.learned = matching.learn(profile.learned, job, 'started')
    else:
        return bad('Unknown action.', 404)
    profile.save(update_fields=['learned'])
    return Response({'job': job_out(job, full=True),
                     'application': application_out(application) if application else None})


@api_view(['POST'])
def job_add(request):
    """A job the owner found himself (LinkedIn, a friend, a company site)."""
    title = str(request.data.get('title', '')).strip()[:250]
    url = str(request.data.get('url', '')).strip()[:600]
    if not title:
        return bad('Give the job title.')
    if url and not re.match(r'^https?://', url):
        url = 'https://' + url
    job = {'source': 'mine', 'external_id': f'{timezone.now():%Y%m%d%H%M%S%f}', 'url': url or settings.PUBLIC_BASE_URL,
           'title': title, 'company': str(request.data.get('company', '')).strip()[:200],
           'location': str(request.data.get('location', '')).strip()[:250] or 'Remote',
           'remote': bool(request.data.get('remote', True)), 'tags': [], 'salary_text': '', 'salary_usd': None,
           'description': str(request.data.get('description', ''))[:6000], 'posted_at': None, 'visa_help': False}
    profile = _profile(request)
    verdict = matching.judge(job, profile.learned)
    row = Job.objects.create(**job, **verdict)
    application = weekly.start_application(row, profile, due=timezone.localdate() + timedelta(days=1),
                                           why='You added this job yourself.')
    return Response({'job': job_out(row, full=True), 'application': application_out(application)}, status=201)


@api_view(['POST'])
def search_now(request):
    """Run the weekly search at once."""
    if not _profile(request).search_active:
        return bad('The search is stopped because you have a job. Turn it back on in Me.', code='search_stopped')
    running = WeeklyRun.objects.filter(finished_at__isnull=True, started_at__gte=timezone.now() - timedelta(minutes=10)).exists()
    if running:
        return bad('A search is already running. Give it a minute.', 409, 'search_running')
    recent = WeeklyRun.objects.filter(trigger='owner', started_at__gte=timezone.now() - timedelta(minutes=30)).exists()
    if recent:
        return bad('You searched less than 30 minutes ago. The feeds will not have new jobs yet.', 429, 'too_soon')
    result = weekly.run(trigger='owner', send=False, replan=bool(request.data.get('replan')))
    return Response(result)


# ---------------------------------------------------------------- applications

@api_view(['GET'])
def applications(request):
    rows = Application.objects.exclude(stage=Application.WITHDRAWN).prefetch_related('followups')
    profile = _profile(request)
    return Response({
        'applications': [application_out(a) for a in rows],
        'stages': [{'key': k, 'name': n} for k, n in Application.STAGES if k != Application.WITHDRAWN],
        'progress': weekly.progress(profile), 'patterns': review.patterns(),
        'followups': [dict(followup_out(f), title=f.application.title, company=f.application.company)
                      for f in FollowUp.objects.filter(state=FollowUp.DUE, due_on__lte=timezone.localdate() + timedelta(days=7))
                      .exclude(application__stage__in=Application.CLOSED).select_related('application')[:20]],
    })


@api_view(['GET', 'PATCH'])
def application_detail(request, pk):
    a = get_object_or_404(Application, pk=pk)
    if request.method == 'PATCH':
        data = request.data
        for field in ('notes', 'contact_name', 'contact_email'):
            if field in data:
                setattr(a, field, str(data[field])[: 5000 if field == 'notes' else 200])
        if 'due_date' in data:
            a.due_date = data['due_date'] or None
        if isinstance(data.get('pack'), dict):
            sent = data['pack']
            changes = {k: v for k, v in sent.items() if k in ('headline', 'summary', 'cover_letter', 'answers', 'email')
                       and isinstance(v, (list, dict) if k in ('answers', 'email') else str)}
            if isinstance(sent.get('skills_first'), list):
                changes['skills_first'] = [str(s).strip()[:60] for s in sent['skills_first'] if str(s).strip()][:20]
            if isinstance(sent.get('experience'), list):
                # Only the lines under each job may change: employers, titles and dates stay the profile's.
                kept = []
                for old, new in zip(a.pack.get('experience', []), sent['experience']):
                    lines = new.get('bullets') if isinstance(new, dict) else None
                    kept.append({**old, 'bullets': [str(b).strip()[:600] for b in lines if str(b).strip()][:8]}
                                if isinstance(lines, list) else old)
                changes['experience'] = kept + a.pack.get('experience', [])[len(kept):]
            if 'reviewed' in sent:
                changes['reviewed_at'] = timezone.now().isoformat() if sent['reviewed'] else ''
                if sent['reviewed']:
                    for step in a.checklist:
                        if step.get('key') in ('review', 'approve'):
                            step['done'] = True
                    if a.stage == Application.TO_APPLY:
                        a.stage = Application.PREPARING
                    ApplicationEvent.objects.create(application=a, kind='reviewed', text='You reviewed the documents and marked them ready.')
            a.pack = {**a.pack, **changes}
        if isinstance(data.get('checklist'), list):
            a.checklist = data['checklist'][:12]
            if a.stage == Application.TO_APPLY and any(s.get('done') for s in a.checklist):
                a.stage = Application.PREPARING
        try:
            a.save()
        except Exception:  # a date that is not a date
            return bad('That date is not valid.')
    return Response({'application': application_out(a, full=True)})


@api_view(['POST'])
def application_stage(request, pk):
    """Move an application along: applied, test, interview, offer, not chosen..."""
    a = get_object_or_404(Application, pk=pk)
    profile = _profile(request)
    stage = request.data.get('stage')
    if stage not in STAGE_NAMES:
        return bad('Unknown stage.')
    reason = str(request.data.get('reason', ''))[:200]
    now = timezone.now()
    previous = a.stage
    a.stage = stage
    if stage in Application.SENT and not a.applied_at:
        a.applied_at = now
        for step in a.checklist:
            step['done'] = True
    if stage in Application.CLOSED:
        a.closed_at = now
        a.outcome_reason = reason or a.outcome_reason
    else:
        a.closed_at = None
    a.save()
    text = {Application.APPLIED: 'You applied.', Application.ASSESSMENT: 'They sent a test.',
            Application.INTERVIEW: 'Interview stage.', Application.OFFER: 'They made an offer.',
            Application.REJECTED: 'They chose someone else.', Application.NO_REPLY: 'Closed with no reply.',
            Application.WITHDRAWN: 'You withdrew.', Application.PREPARING: 'Back to preparing.',
            Application.TO_APPLY: 'Back to the list.'}[stage]
    if reason and stage in Application.CLOSED:
        text += f' Reason: {review.REASONS.get(reason, reason)}.'
    ApplicationEvent.objects.create(application=a, kind=stage, text=text)

    if stage == Application.APPLIED and previous in Application.OPEN:
        packs.plan_followups(a, profile)
    if stage == Application.INTERVIEW:
        if not a.followups.filter(kind='thanks').exists():
            packs.thank_you(a, profile)
        if not a.questions.exists():
            interview.questions_for(a, profile)
    if stage in (Application.ASSESSMENT, Application.INTERVIEW, Application.OFFER, Application.REJECTED, Application.NO_REPLY):
        a.followups.filter(state=FollowUp.DUE, kind__in=('first', 'second', 'check')).update(state=FollowUp.SKIPPED)
    if stage in Application.CLOSED and stage != Application.WITHDRAWN:
        review.review_application(a, profile)
    if a.job:
        lesson = {Application.APPLIED: 'applied', Application.INTERVIEW: 'interview', Application.OFFER: 'offer'}.get(stage)
        if lesson:
            profile.learned = matching.learn(profile.learned, a.job, lesson)
            profile.save(update_fields=['learned'])
    daily.plan_for()
    return Response({'application': application_out(a, full=True), 'progress': weekly.progress(profile)})


@api_view(['POST'])
def application_pack(request, pk):
    """Write the pack again (after the profile changed, or to get Claude's version)."""
    a = get_object_or_404(Application, pk=pk)
    by = packs.build_pack(a, _profile(request), use_ai=bool(request.data.get('ai', True)))
    ApplicationEvent.objects.create(application=a, kind='pack', text='The documents were written again'
                                    + (' by Claude.' if by == 'ai' else ' from your resume.'))
    return Response({'application': application_out(a, full=True)})


@api_view(['POST'])
def followup_done(request, pk):
    f = get_object_or_404(FollowUp, pk=pk)
    state = request.data.get('state', FollowUp.DONE)
    if state not in (FollowUp.DONE, FollowUp.SKIPPED, FollowUp.DUE):
        return bad('Unknown state.')
    f.state = state
    f.done_at = timezone.now() if state == FollowUp.DONE else None
    f.save()
    if state == FollowUp.DONE:
        ApplicationEvent.objects.create(application=f.application, kind='followup', text=f'Follow-up sent ({f.subject}).')
    daily.plan_for()
    return Response({'followup': followup_out(f)})


MIME = {'pdf': 'application/pdf',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}


@api_view(['GET'])
@authentication_classes([])
@permission_classes([])
def application_file(request, pk, kind, ext):
    """The resume or the letter for one application. The link carries its own
    signature (good for a day), because a browser download sends no token."""
    try:
        signed = signing.loads(request.query_params.get('sig', ''), salt='dreamjob-files', max_age=86400)
    except signing.BadSignature:
        return HttpResponse('This link has expired. Open the application again for a new one.', status=403,
                            content_type='text/plain; charset=utf-8')
    if signed.get('a') != pk or (kind, ext) not in (('resume', 'pdf'), ('resume', 'docx'), ('letter', 'pdf'),
                                                  ('letter', 'docx'), ('answers', 'pdf')):
        return HttpResponse('Not found.', status=404, content_type='text/plain; charset=utf-8')
    a = get_object_or_404(Application, pk=pk)
    profile = Profile.objects.first()
    make = {('resume', 'pdf'): lambda: docs.resume_pdf(profile, a.pack),
            ('resume', 'docx'): lambda: docs.resume_docx(profile, a.pack),
            ('letter', 'pdf'): lambda: docs.letter_pdf(profile, a.pack, a),
            ('letter', 'docx'): lambda: docs.letter_docx(profile, a.pack, a),
            ('answers', 'pdf'): lambda: docs.answers_pdf(profile, a.pack, a)}[(kind, ext)]
    name = re.sub(r'[^A-Za-z0-9]+', '_', profile.full_name).strip('_')
    firm = re.sub(r'[^A-Za-z0-9]+', '_', a.company or 'Application').strip('_')[:30]
    label = {'resume': 'Resume', 'letter': 'Cover_Letter', 'answers': 'Form_Answers'}[kind]
    response = HttpResponse(make(), content_type=MIME[ext])
    how = 'inline' if request.query_params.get('view') and ext == 'pdf' else 'attachment'
    response['Content-Disposition'] = f'{how}; filename="{name}_{label}_{firm}.{ext}"'
    response['Cache-Control'] = 'no-store'
    return response


# ---------------------------------------------------------------- practice

CATEGORY_NAMES = {'about_you': 'About you', 'behaviour': 'Behaviour', 'python': 'Python', 'coding': 'Python coding',
                  'sql': 'SQL', 'analysis': 'Data analysis', 'data': 'Data engineering', 'web': 'Web',
                  'react': 'React', 'powerbi': 'Power BI', 'git': 'Git and GitHub', 'cloud': 'AWS and DigitalOcean',
                  'servers': 'Servers and Docker', 'system': 'Systems', 'remote': 'Remote work',
                  'ai_training': 'AI training', 'close': 'Closing'}


@api_view(['GET'])
def practice(request):
    plan = daily.plan_for()
    answers = PracticeAnswer.objects.select_related('question')[:20]
    scores = list(PracticeAnswer.objects.values_list('score', flat=True)[:30])
    by_category = {}
    for a in PracticeAnswer.objects.select_related('question')[:200]:
        by_category.setdefault(a.question.category, []).append(a.score)
    return Response({
        'today': question_out(plan.question) if plan.question else None, 'today_done': plan.question_done,
        'answers': [answer_out(a) for a in answers],
        'stats': {'answered': PracticeAnswer.objects.count(),
                  'average': round(sum(scores) / len(scores), 1) if scores else None,
                  'by_category': [{'key': k, 'name': CATEGORY_NAMES.get(k, k), 'answered': len(v),
                                   'average': round(sum(v) / len(v), 1)} for k, v in by_category.items()]},
        'categories': [{'key': k, 'name': n, 'questions': InterviewQuestion.objects.filter(category=k).exclude(rating=-1).count()}
                       for k, n in CATEGORY_NAMES.items()],
        'real': [question_out(q) for q in InterviewQuestion.objects.filter(source=InterviewQuestion.REAL).order_by('-created_at')[:20]],
        'assessments': [assessment_out(x) for x in Assessment.objects.all()[:20]],
        'ai_on': bool(settings.ANTHROPIC_API_KEY),
        'ai': ai.status(),
    })


@api_view(['GET'])
def practice_next(request):
    """Another question, from one category if asked."""
    pool = InterviewQuestion.objects.exclude(rating=-1)
    category = request.query_params.get('category')
    if category in CATEGORY_NAMES:
        pool = pool.filter(category=category)
    skip = request.query_params.get('not')
    if skip and skip.isdigit():
        pool = pool.exclude(pk=int(skip))
    question = pool.order_by('times_asked', 'last_asked', '?').first()
    return Response({'question': question_out(question) if question else None})


@api_view(['POST'])
def practice_answer(request):
    question = get_object_or_404(InterviewQuestion, pk=request.data.get('question'))
    answer = str(request.data.get('answer', '')).strip()
    if len(answer) < 15:
        return bad('Write a real answer first: a few sentences, as you would say them.', code='short_answer')
    try:
        seconds = max(0, min(3600, int(request.data.get('seconds', 0))))
    except (TypeError, ValueError):
        seconds = 0
    row = interview.save_answer(question, answer[:6000], seconds, _profile(request))
    plan = daily.plan_for()
    if not plan.question_done:
        plan.question_done = True
        plan.save(update_fields=['question_done'])
    return Response({'answer': answer_out(row), 'good_answer': question.good_answer, 'solution': question.solution},
                    status=201)


@api_view(['POST'])
def practice_rate(request):
    """The owner's view of a question: useful (1), not useful (-1, never asked again) or neutral."""
    question = get_object_or_404(InterviewQuestion, pk=request.data.get('question'))
    try:
        question.rating = max(-1, min(1, int(request.data.get('rating', 0))))
    except (TypeError, ValueError):
        return bad('rating must be -1, 0 or 1.')
    question.rating_note = str(request.data.get('note', ''))[:300]
    question.save(update_fields=['rating', 'rating_note'])
    plan = daily.plan_for()
    if question.rating == -1 and plan.question_id == question.id and not plan.question_done:
        plan.question = interview.next_question()
        plan.save(update_fields=['question'])
    return Response({'question': question_out(question),
                     'today': question_out(plan.question) if plan.question else None})


@api_view(['POST'])
def practice_real(request):
    """A question a real interviewer asked. It comes back first in the daily practice."""
    text = str(request.data.get('text', '')).strip()
    if len(text) < 8:
        return bad('Write the question they asked.')
    application = Application.objects.filter(pk=request.data.get('application')).first()
    category = request.data.get('category')
    question = InterviewQuestion.objects.create(
        text=text[:1000], category=category if category in CATEGORY_NAMES else 'behaviour',
        source=InterviewQuestion.REAL, application=application,
        asked_by=str(request.data.get('asked_by', '') or (application.company if application else ''))[:200],
        tip='A real interviewer asked you this. Answer it better than you did that day.')
    return Response({'question': question_out(question)}, status=201)


@api_view(['GET', 'POST'])
def assessments(request):
    if request.method == 'POST':
        name = str(request.data.get('name', '')).strip()
        if not name:
            return bad('Give the test or interview a name.')
        application = Application.objects.filter(pk=request.data.get('application')).first()
        result = request.data.get('result', 'waiting')
        x = Assessment.objects.create(
            application=application, name=name[:200],
            kind=request.data.get('kind') if request.data.get('kind') in ('test', 'interview', 'screening') else 'test',
            result=result if result in ('passed', 'failed', 'waiting') else 'waiting',
            asked=str(request.data.get('asked', ''))[:5000], went_well=str(request.data.get('went_well', ''))[:3000],
            was_hard=str(request.data.get('was_hard', ''))[:3000])
        asked = review.assessment_lessons(x, _profile(request))
        # Each question they asked becomes a practice question.
        made = 0
        for line in asked[:10]:
            if not InterviewQuestion.objects.filter(text=line[:1000]).exists():
                InterviewQuestion.objects.create(
                    text=line[:1000], category='behaviour' if x.kind == 'interview' else 'python',
                    source=InterviewQuestion.REAL, application=application,
                    asked_by=(application.company if application else name)[:200],
                    tip='From a real test or interview you took.')
                made += 1
        if application:
            ApplicationEvent.objects.create(application=application, kind='assessment',
                                            text=f'You described "{x.name}" ({x.result}).')
        return Response({'assessment': assessment_out(x), 'questions_added': made}, status=201)
    return Response({'assessments': [assessment_out(x) for x in Assessment.objects.all()[:50]]})


@api_view(['PATCH'])
def assessment_detail(request, pk):
    x = get_object_or_404(Assessment, pk=pk)
    if request.data.get('result') in ('passed', 'failed', 'waiting'):
        x.result = request.data['result']
        x.save(update_fields=['result'])
    return Response({'assessment': assessment_out(x)})


# ---------------------------------------------------------------- learn

@api_view(['GET'])
def learn(request):
    lessons = list(FrenchLesson.objects.all())
    current = next((l for l in lessons if not l.done_at), None)
    last = WeeklyRun.objects.filter(finished_at__isnull=False).first()
    done = sum(1 for l in lessons if l.done_at)
    names = {k: t['name'] for k, t in skills.tracks().items()}
    by_track = {}
    for lesson in SkillLesson.objects.all():
        by_track.setdefault(lesson.track, []).append(lesson)
    nxt = skills.next_lesson()
    stack = []
    for key, track in skills.tracks().items():
        rows = by_track.get(key, [])
        if not rows:
            continue
        stack.append({'key': key, 'name': track['name'], 'blurb': track['blurb'],
                      'done': sum(1 for l in rows if l.done_at), 'total': len(rows),
                      'lessons': [skill_out(l, names=names) for l in rows]})
    return Response({
        'lessons': [lesson_out(l) for l in lessons], 'current': current.number if current else None,
        'done': done, 'total': len(lessons),
        'level': (current.level if current else 'B1'),
        'gaps': (last.report.get('gaps') if last else []) or [],
        'stack': stack,
        'stack_next': skill_out(nxt, names=names) if nxt else None,
        'stack_done': sum(t['done'] for t in stack), 'stack_total': sum(t['total'] for t in stack),
        'ai': ai.status(),
    })


@api_view(['GET'])
def lesson_detail(request, number):
    return Response({'lesson': lesson_out(get_object_or_404(FrenchLesson, number=number), full=True), 'ai': ai.status()})


@api_view(['POST'])
def lesson_quiz(request, number):
    lesson = get_object_or_404(FrenchLesson, number=number)
    answers = request.data.get('answers')
    if not isinstance(answers, list):
        return bad('Send your answers as a list.')
    result = french.mark_quiz(lesson, answers)
    if result['passed']:
        plan = daily.plan_for()
        plan.lesson_done = True
        plan.save(update_fields=['lesson_done'])
    nxt = french.next_lesson()
    return Response({'result': result, 'lesson': lesson_out(lesson), 'next': nxt.number if nxt else None})


def _tutor_reply(lesson, request):
    question = str(request.data.get('question', '')).strip()
    if len(question) < 5:
        return bad('Write your question first.', code='short_question')
    if len(question) > skills.QUESTION_LIMIT:
        return bad(f'Keep the question under {skills.QUESTION_LIMIT} characters.', code='long_question')
    status = ai.status()
    if not status['claude'] and not status['local']:
        return bad('No AI helper is switched on for this app.', status=503, code='ai_off')
    text, provider = skills.ask_tutor(lesson, question)
    if not text:
        return bad('The AI helper did not answer this time. Try again in a minute.', status=503, code='ai_busy')
    return Response({'answer': text, 'by': provider})


@api_view(['POST'])
def lesson_ask(request, number):
    """A question about a French lesson, answered by the AI helper."""
    return _tutor_reply(get_object_or_404(FrenchLesson, number=number), request)


@api_view(['GET'])
def skill_detail(request, track, number):
    return Response({'lesson': skill_out(get_object_or_404(SkillLesson, track=track, number=number), full=True),
                     'ai': ai.status()})


@api_view(['POST'])
def skill_quiz(request, track, number):
    lesson = get_object_or_404(SkillLesson, track=track, number=number)
    answers = request.data.get('answers')
    if not isinstance(answers, list):
        return bad('Send your answers as a list.')
    result = skills.mark_quiz(lesson, answers)
    if result['passed']:
        plan = daily.plan_for()
        if not plan.skill_done:  # any stack lesson passed today counts, as with French
            plan.skill_done = True
            plan.save(update_fields=['skill_done'])
    nxt = skills.next_lesson()
    return Response({'result': result, 'lesson': skill_out(lesson),
                     'next': skill_out(nxt) if nxt else None})


@api_view(['POST'])
def skill_ask(request, track, number):
    """A question about a skill lesson, answered by the AI helper."""
    return _tutor_reply(get_object_or_404(SkillLesson, track=track, number=number), request)


# ---------------------------------------------------------------- messages

@api_view(['GET'])
def messages(request):
    rows = Message.objects.all()[:40]
    return Response({
        'messages': [{'id': m.id, 'at': m.at, 'channel': m.channel, 'kind': m.kind, 'to': m.to,
                      'subject': m.subject, 'body': m.body, 'ok': m.ok, 'note': m.note} for m in rows],
        'whatsapp_ready': bool(settings.SHORTMESH_URL and settings.SHORTMESH_TOKEN and settings.SHORTMESH_DEVICE_ID),
        'email_ready': bool(settings.N8N_EMAIL_WEBHOOK_URL), 'sending': settings.SEND_FOR_REAL,
    })


@api_view(['POST'])
def message_test(request):
    profile = _profile(request)
    if Message.objects.filter(kind='test', at__gte=timezone.now() - timedelta(minutes=2)).exists():
        return bad('A test was sent less than two minutes ago.', 429, 'too_soon')
    result = notify.tell(profile, 'test', 'Test message',
                         ['*DreamJob: test message*', 'If you can read this, your daily messages will reach you here.'],
                         None, ('Open DreamJob', settings.PUBLIC_BASE_URL))
    return Response(result)
