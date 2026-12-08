"""Learning from results. When an application ends, or after a test or an
interview, the app looks at what happened and says what to change next time.
Claude writes the review when a key is set; otherwise rules read the facts.
`patterns` looks across every application for what keeps happening."""
from collections import Counter

from ..models import Application, Assessment, Job
from . import ai

REVIEW_SCHEMA = ai.obj({'likely_reasons': ai.STRS, 'change_next_time': ai.STRS, 'keep_doing': ai.STRS, 'one_line': ai.STR})
LESSONS_SCHEMA = ai.obj({'lessons': ai.STRS, 'practice': ai.STRS})

REASONS = {
    'no_reply': 'No reply at all',
    'region': 'They do not hire in Cameroon',
    'experience': 'They wanted more years of experience',
    'skills': 'They wanted a skill I do not have yet',
    'test': 'I did not pass the test',
    'interview': 'The interview did not go well',
    'pay': 'The pay or terms did not fit',
    'filled': 'The role was filled or closed',
    'other': 'Another reason',
}


def rule_review(application):
    job = application.job
    reason = application.outcome_reason
    likely, change, keep = [], [], []
    if application.stage == Application.NO_REPLY or reason == 'no_reply':
        likely.append('Most applications sent through a form get no answer. Silence is normal and says little about you.')
        change.append('Find one person at the company on LinkedIn and send them the short follow-up message.')
        if job and job.region != Job.REGION_YES:
            likely.append('The advert did not clearly accept people in Cameroon.')
            change.append('Put jobs marked "open to people anywhere" first.')
    if reason == 'region':
        likely.append('The company cannot hire or pay people in Cameroon.')
        change.append('Before applying, look for the words "worldwide" or "anywhere", or ask them first by email.')
    if reason == 'experience':
        likely.append('They wanted more years than you have.')
        change.append('Choose titles without "Senior", or lead your resume with the systems you owned alone.')
    if reason == 'skills' or (job and job.gaps):
        gaps = ', '.join((job.gaps if job else [])[:4])
        likely.append('The advert asked for skills that are not on your resume' + (f' ({gaps}).' if gaps else '.'))
        change.append('Pick one of these skills and build a small project with it, then add it to your profile.')
    if reason == 'test':
        likely.append('The test was the hurdle.')
        change.append('Write down what the test asked in Practice, so the same questions come back to you.')
    if reason == 'interview':
        likely.append('The interview was the hurdle.')
        change.append('Write down every question they asked in Practice and answer each one again this week.')
    if reason == 'pay':
        likely.append('The pay or the terms did not fit.')
        keep.append('You said no to terms that do not fit. That is a good decision, not a failure.')
    if reason == 'filled':
        likely.append('The role closed before they reached your application.')
        change.append('Apply in the first three days after an advert appears. Tuesday jobs are best sent by Thursday.')
    if application.stage in (Application.INTERVIEW, Application.ASSESSMENT) or application.assessments.exists():
        keep.append('Your application got you to the next stage: the resume and letter for this kind of job work.')
    if application.stage == Application.OFFER:
        keep.append('This application won an offer. Use its resume and letter as your model.')
    if not likely:
        likely.append('There is not enough information to say. Add the reason they gave, if any.')
    if not change:
        change.append('Keep the pace: five applications a week matter more than any one result.')
    return {'likely_reasons': likely[:4], 'change_next_time': change[:4], 'keep_doing': keep[:3],
            'one_line': likely[0]}


def review_application(application, profile):
    """Write the review of a finished application. Returns 'ai' or 'template'."""
    base = rule_review(application)
    job = application.job
    events = '\n'.join(f'- {e.at:%d %b}: {e.text}' for e in application.events.order_by('at')[:25])
    tests = '\n'.join(f'- {a.name} ({a.result}). Asked: {a.asked[:300]} Hard: {a.was_hard[:300]}'
                      for a in application.assessments.all()[:5])
    prompt = (
        f'His application for {application.title} at {application.company} ended as: {application.get_stage_display()}.\n'
        f'Reason he noted: {REASONS.get(application.outcome_reason, application.outcome_reason) or "(none)"}\n'
        f'His notes: {application.notes[:800] or "(none)"}\nWhat happened:\n{events or "(nothing recorded)"}\n'
        f'Tests and interviews:\n{tests or "(none)"}\n'
        f'Who may apply, as the search read it: {job.region_note if job else "(unknown)"}\n'
        f'ADVERT:\n{(job.description if job else "")[:3000]}\n\nHIS PROFILE:\n{ai.profile_text(profile, short=True)}\n\n'
        'Review it honestly, like a mentor who wants him hired. likely_reasons: 1 to 3 most likely reasons, from the facts '
        'above only (say when it is a guess). change_next_time: 1 to 3 concrete actions. keep_doing: 0 to 2 things that '
        'worked. one_line: the single most useful sentence.')
    data = ai.ask('review', prompt, REVIEW_SCHEMA, effort='medium', max_tokens=4000)
    application.review = {**(data or base), 'by': 'ai' if data else 'template'}
    application.save(update_fields=['review'])
    return application.review['by']


def assessment_lessons(assessment, profile):
    """What to take from a test or interview the owner described."""
    asked = [line.strip(' -•\t') for line in assessment.asked.splitlines() if len(line.strip()) > 8]
    base = {'lessons': [], 'practice': []}
    if assessment.was_hard.strip():
        base['lessons'].append('What was hard is now your study list: ' + assessment.was_hard.strip()[:200])
    if assessment.went_well.strip():
        base['lessons'].append('Keep doing what went well: ' + assessment.went_well.strip()[:200])
    if assessment.result == 'failed':
        base['lessons'].append('A failed test is the best source of real questions. Every one you wrote down will come back in Practice.')
    base['practice'] = [f'Answer again: {q[:160]}' for q in asked[:5]] or ['Write down the questions you remember, one per line, so they come back in Practice.']
    prompt = (
        f'He took: {assessment.name} ({assessment.kind}), result: {assessment.result}.\n'
        f'What they asked:\n{assessment.asked[:2500] or "(not written)"}\nWhat went well:\n{assessment.went_well[:1200] or "(not written)"}\n'
        f'What was hard:\n{assessment.was_hard[:1200] or "(not written)"}\n\nHIS PROFILE:\n{ai.profile_text(profile, short=True)}\n\n'
        'lessons: 2 to 4 specific lessons from this experience. practice: 2 to 4 concrete things to practise this week '
        '(a topic, a kind of exercise, a question to answer again). Plain and encouraging, never vague.')
    data = ai.ask('lessons', prompt, LESSONS_SCHEMA, effort='low', max_tokens=3000)
    assessment.lessons = data or base
    assessment.lessons_by = 'ai' if data else 'template'
    assessment.save(update_fields=['lessons', 'lessons_by'])
    return asked


def patterns():
    """What the results say so far, across every application."""
    sent = Application.objects.filter(stage__in=Application.SENT)
    total = sent.count()
    if not total:
        return {'sent': 0, 'lines': ['No application sent yet. The first five will show where you stand.']}
    replies = sent.filter(stage__in=(Application.ASSESSMENT, Application.INTERVIEW, Application.OFFER, Application.REJECTED)).count()
    interviews = sent.filter(stage__in=(Application.INTERVIEW, Application.OFFER)).count()
    offers = sent.filter(stage=Application.OFFER).count()
    lines = [f'{total} sent, {replies} answered, {interviews} reached an interview, {offers} offer{"s" if offers != 1 else ""}.']
    by_track = Counter(sent.values_list('track', flat=True))
    won = Counter(sent.filter(stage__in=(Application.ASSESSMENT, Application.INTERVIEW, Application.OFFER)).values_list('track', flat=True))
    names = dict(Job.TRACKS)
    best = max(by_track, key=lambda t: (won[t] / by_track[t], won[t])) if won else None
    if best and won[best]:
        lines.append(f'"{names[best]}" jobs answer you most ({won[best]} of {by_track[best]}). Send more of these.')
    reasons = Counter(r for r in Application.objects.exclude(outcome_reason='').values_list('outcome_reason', flat=True))
    if reasons:
        reason, count = reasons.most_common(1)[0]
        if count >= 2:
            lines.append(f'The reason you meet most: {REASONS.get(reason, reason).lower()} ({count} times).')
    if total >= 8 and not replies:
        lines.append('Eight sent and no answer: the resume opening may not match the adverts. Open one pack and rewrite the summary in your own words.')
    failed = Assessment.objects.filter(result='failed').count()
    if failed >= 2:
        lines.append(f'{failed} tests not passed. Give the daily ten minutes to the topics you wrote under "what was hard".')
    return {'sent': total, 'replies': replies, 'interviews': interviews, 'offers': offers, 'lines': lines}
