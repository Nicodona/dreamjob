"""The application pack: everything prepared for one job so that applying
takes minutes. A tailored resume (headline, summary, skills order, the best
bullets), a cover letter, answers to the questions forms ask, the email to
send, the steps, and later the follow-up messages.

Claude writes it when a key is set. Without one, or when a call fails, the
same pack is built from the resume by rules: it picks the skills and bullets
the advert asks about and fills honest templates. The owner can edit every
word in the app before using it.
"""
from datetime import timedelta

from django.utils import timezone

from ..models import Application, FollowUp, Job
from . import ai
from .matching import _has
from .profile_seed import SKILL_WEIGHTS


def _job_text(application):
    job = application.job
    described = (job.description if job else '') or ''
    return f"{application.title}\n{application.company}\n{described}".lower()


def _first_name(profile):
    return profile.full_name.split()[0]


def _matched_skills(profile, text):
    """The profile's skills in the order the advert cares about them."""
    every = [s for group in (profile.skills or {}).values() for s in group]
    scored = []
    for position, skill in enumerate(every):
        low = skill.lower()
        # A one letter name such as "C" would match stray letters, and tools everyone has say nothing.
        hit = len(low) > 1 and SKILL_WEIGHTS.get(low, 3) >= 3 and _has(text, low)
        scored.append((0 if hit else 1, -SKILL_WEIGHTS.get(low, 1) if hit else position, skill, hit))
    scored.sort(key=lambda row: row[:2])
    return [s for _, _, s, _ in scored], [s for _, _, s, hit in scored if hit]


def _best_bullets(profile, text, per_job=3, total=11):
    """Experience with the bullets that speak to this advert first."""
    words = [w for w in SKILL_WEIGHTS if _has(text, w)]
    blocks, used = [], 0
    for position, role in enumerate(profile.experience or []):
        ranked = sorted(
            role.get('bullets') or [],
            key=lambda b: -sum(SKILL_WEIGHTS[w] for w in words if _has(b.lower(), w)))
        # The two newest roles keep more lines.
        keep = ranked[: (per_job + 1 if position < 2 else max(1, per_job - 1))]
        keep = keep[: max(1, total - used)]
        used += len(keep)
        blocks.append({'title': role['title'], 'company': role['company'], 'place': role.get('place', ''),
                       'start': role['start'], 'end': role['end'], 'bullets': keep})
    return blocks


def _top_proof(profile, text, count=2):
    """The strongest single lines of experience for this advert, with their employer."""
    words = [w for w in SKILL_WEIGHTS if _has(text, w)]
    lines = []
    for role in profile.experience or []:
        for bullet in role.get('bullets') or []:
            worth = sum(SKILL_WEIGHTS[w] for w in words if _has(bullet.lower(), w))
            lines.append((worth, role['company'], bullet))
    lines.sort(key=lambda row: -row[0])
    return [(company, bullet) for _, company, bullet in lines[:count]]


def _lower_first(sentence):
    return sentence[:1].lower() + sentence[1:] if sentence and not sentence[:2].isupper() else sentence


def _salary_answer(application, profile):
    job = application.job
    if job and job.salary_usd:
        return (f'The range in your advert ({job.salary_text}) works for me. '
                'I am happy to settle the exact figure once we have talked about the role.')
    low = max(profile.min_salary_usd, 30000)
    return (f'I am looking for about USD {low:,} to {int(low * 1.4):,} a year for full time work, '
            'and I am open to talk once I understand the role and the whole offer.')


def template_pack(application, profile):
    text = _job_text(application)
    track = application.track
    company = application.company or 'your team'
    role = application.title
    ordered, matched = _matched_skills(profile, text)
    named = matched[:5] if len(matched) >= 2 else ['Python', 'Django', 'SQL', 'React']
    proof = _top_proof(profile, text)
    first = _first_name(profile)
    ai_training = track == Job.AI_TRAINING

    if ai_training:
        headline = 'Software Engineer and Computer Science Examiner | Python, SQL, JavaScript'
        summary = (
            "Computer engineer with a Master's degree and three years of production Python, SQL and JavaScript: "
            'Django and React applications, ETL pipelines and automated reporting for clinical research. '
            'I also teach Advanced Level computer science and mark national examinations, so I read other '
            "people's code and answers every week, judge them against a marking scheme, and explain in clear "
            'written English why a solution is correct or where it fails. Careful with detail and available for remote contract work.')
    else:
        # His own trade in the advert's words, never the advert's rank: no "Senior" he has not held.
        low_title = role.lower()
        trade = ('Data Engineer' if 'data engineer' in low_title or 'etl' in low_title
                 else 'Data Analyst' if 'analyst' in low_title or 'analytics' in low_title or 'bi ' in low_title
                 else 'Full Stack Developer' if 'full' in low_title
                 else 'Backend Engineer' if 'back' in low_title
                 else 'Clinical Data Manager' if 'clinical' in low_title or 'redcap' in low_title
                 else 'Software Engineer')
        headline = f"{trade} | {', '.join(named[:4])}"
        summary = (
            f"Computer engineer with a Master's degree and three years of experience building and running real systems with "
            f"{', '.join(named[:4])}. I designed, built and deployed a school management system used every day "
            '(Django, React, PostgreSQL), and I now build the Python data pipelines, dashboards and servers behind '
            'tuberculosis research studies. I ship complete work on my own, write clearly, and work well across time zones from UTC+1.')

    why = []
    for owner, bullet in proof:
        why.append(f'At {owner} I {_lower_first(bullet.rstrip("."))}.')
    middle = ' '.join(why) if why else profile.summary

    if ai_training:
        letter = (
            f'Dear {company} team,\n\n'
            f'I am applying for the {role} role. I write production Python, SQL and JavaScript at work, and I also '
            'teach Advanced Level computer science and mark national examinations. That second job is the reason I '
            'fit this work: every week I read code and written answers from other people, score them against a '
            'marking scheme, and write down exactly why an answer is right or where it goes wrong.\n\n'
            f'{middle}\n\n'
            'I am careful, I follow guidelines closely, and I ask when an instruction is not clear instead of guessing. '
            'I can give 15 to 20 hours a week at first, from Cameroon (UTC+1), and more when a project needs it.\n\n'
            f'Thank you for reading this.\n\n{profile.full_name}\n{profile.email}\n{profile.phone}')
    else:
        letter = (
            f'Dear {company} team,\n\n'
            f'I am applying for the {role} role. The work you describe is close to what I do every day'
            + (f', especially with {", ".join(named[:3])}' if named else '') + '.\n\n'
            f'{middle}\n\n'
            'I work without close supervision, I write things down so the next person can follow, and I am used to '
            'being the one who answers when a live system has a problem. I am based in Cameroon (UTC+1), which '
            'overlaps the European working day and the US morning'
            + ('. I am ready to relocate for this role.' if track == Job.TRAVEL else '.') + '\n\n'
            f'I would be glad to show you the systems I have built and talk about what you need in the first months.\n\n'
            f'Thank you for your time.\n\n{profile.full_name}\n{profile.email}\n{profile.phone}')

    links = profile.links or {}
    answers = [
        {'q': 'Tell us about yourself.',
         'a': (f"I am {profile.full_name}, a computer engineer in Bamenda, Cameroon, with a Master's degree in Computer Engineering. "
               'For three years I have built and run real systems: a school management system in Django, React and PostgreSQL '
               'that a school uses every day, and now the Python data pipelines, REDCap projects and Power BI dashboards behind '
               'tuberculosis research. I also teach Advanced Level computer science, which keeps my explanations clear.')},
        {'q': f'Why do you want to work at {company}?',
         'a': (f'The role is close to work I already do well'
               + (f' ({", ".join(named[:3])})' if named else '') +
               ', and it would let me do it on a bigger product with a stronger team than I have around me now. '
               'I learn fast when the people beside me are good, and I want that. '
               '[Add one true sentence about this company: a product of theirs you used, or something from their site.]')},
        {'q': 'Why should we choose you?',
         'a': ('I finish things. I have taken systems from an empty folder to daily use by real people, including the server, '
               'the backups and the training. ' + (why[0] if why else '') +
               ' I also explain my work in writing, which matters in a remote team.')},
        {'q': 'Describe a project you are proud of.',
         'a': ('A school management system for CCEC Bamenda. I designed the database, built the Django API and the React front end, '
               'and deployed it on the school network with scripted deployment and off-site backups. It handles students, staff, marks, '
               'fees and messages, and it prints the report cards automatically, work that used to take teachers days. '
               'The hard part was not the code. It was getting every role in a school to trust it, so I added roles and permissions, '
               'a record of who changed what, and plain messages when something is refused.')},
        {'q': 'What are your salary expectations?', 'a': _salary_answer(application, profile)},
        {'q': 'When can you start?',
         'a': 'I can start four weeks after an offer, and sooner for part time or contract work. [Change this if your notice is different.]'},
        {'q': 'Where are you based, and what hours can you work?',
         'a': 'Bamenda, Cameroon (UTC+1). I can work the European day in full and overlap the US East Coast until early afternoon their time.'},
        {'q': 'Do you need visa sponsorship?',
         'a': ('For remote work, no: I work from Cameroon as a contractor. '
               'For a role on site I would need a work visa, and I am ready to relocate.')},
        {'q': 'Tell us about your experience working remotely.',
         'a': ('I already work with people I do not sit beside: I support studies in other towns, deploy to servers over SSH, '
               'and keep written notes and handover documents so nobody waits for me. I have a steady internet connection with a backup, and power backup.'
               ' [Keep the last sentence only if it is true today.]')},
        {'q': 'Links to your work.',
         'a': '\n'.join(f'{name.title()}: {url}' for name, url in links.items())},
    ]
    if ai_training:
        answers = [
            {'q': 'Which programming languages can you review and write at a professional level?',
             'a': 'Python (daily, production), SQL (PostgreSQL and MySQL, daily), JavaScript (React and Node.js). I also teach C and C++ at Advanced Level.'},
            {'q': 'Describe your experience reviewing or grading code.',
             'a': ('I mark national GCE Advanced Level Computer Science examinations and serve as a regional mock examiner, '
                   "so I score code and written answers against a marking scheme and must justify every mark. I also train interns at my "
                   'own small company and check their work line by line.')},
            {'q': 'How many hours a week can you work?',
             'a': '15 to 20 hours a week to start, mostly evenings and weekends (UTC+1), and more for a project with a deadline.'},
        ] + answers[:2] + answers[4:7] + answers[-1:]

    subject = f'Application: {role} ({profile.full_name})'
    email_body = (
        f'Hello,\n\nI would like to apply for the {role} role'
        + (f' at {application.company}' if application.company else '') + '.\n\n'
        + (f'I have three years of experience with {", ".join(named[:4])}. ' if named else '')
        + (why[0] if why else '') + '\n\n'
        'My resume and a short cover letter are attached. '
        + (f"My work is at {links.get('github', '')}" + (f" and {links.get('portfolio')}" if links.get('portfolio') else '') + '.\n\n' if links.get('github') else '\n\n')
        + f'I am in Cameroon (UTC+1) and can talk at any time that suits you.\n\nThank you,\n{profile.full_name}\n{profile.phone}')

    return {
        'headline': headline, 'summary': summary, 'skills_first': (matched[:12] if len(matched) >= 3 else named),
        'keywords': matched[:10],
        'experience': _best_bullets(profile, text), 'cover_letter': letter, 'answers': answers,
        'email': {'subject': subject, 'body': email_body},
        'advice': [], 'salutation': first,
    }


PACK_SCHEMA = ai.obj({
    'headline': ai.STR,
    'summary': ai.STR,
    'skills_first': ai.STRS,
    'keywords': ai.STRS,
    'experience': {'type': 'array', 'items': ai.obj({'company': ai.STR, 'bullets': ai.STRS})},
    'cover_letter': ai.STR,
    'answers': {'type': 'array', 'items': ai.obj({'q': ai.STR, 'a': ai.STR})},
    'email_subject': ai.STR,
    'email_body': ai.STR,
    'advice': ai.STRS,
})


def ai_pack(application, profile, base):
    job = application.job
    advert = (job.description if job else '')[:5000] or '(no description was given)'
    prompt = (
        f'Prepare his application for this job.\n\nJOB: {application.title} at {application.company}\n'
        f'LIST: {application.get_track_display()}\nADVERT:\n{advert}\n\nHIS PROFILE:\n{ai.profile_text(profile)}\n\n'
        'Write:\n'
        '- headline: one resume headline for this job (under 90 characters).\n'
        '- summary: 3 or 4 sentences for the top of the resume, aimed at this advert.\n'
        '- skills_first: up to 14 of HIS skills, the ones this advert cares about first.\n'
        '- keywords: words from the advert that his resume can honestly carry.\n'
        '- experience: for each of his employers (same company names, same order), his 2 to 4 best bullets for this '
        'job. You may reword a bullet to use the advert\'s words, but every fact must come from his profile.\n'
        '- cover_letter: 180 to 260 words, starting "Dear ... team," and ending with his name. Specific to this advert. '
        'No clichés such as "I am excited" or "passionate".\n'
        '- answers: 8 to 10 questions this application form is likely to ask (include salary, start date, location and '
        'hours, visa, why this company, a project he is proud of), each with a ready answer of 40 to 110 words. '
        'Where he must add a fact you cannot know, put it in [square brackets].\n'
        '- email_subject and email_body: a short email to send with the resume attached (under 120 words).\n'
        '- advice: 2 to 4 short, concrete tips for this application (for example a gap to prepare for).\n')
    data = ai.ask('pack', prompt, PACK_SCHEMA, effort='medium', max_tokens=12000)
    if not data:
        return None
    # Claude chooses the words; the employers, titles and dates stay the profile's own.
    by_company = {block['company'].lower(): block['bullets'] for block in data['experience']}
    experience = []
    for block in base['experience']:
        bullets = by_company.get(block['company'].lower()) or block['bullets']
        experience.append({**block, 'bullets': [b for b in bullets if b.strip()][:4] or block['bullets']})
    return {
        'headline': data['headline'][:120], 'summary': data['summary'], 'skills_first': data['skills_first'][:14],
        'keywords': data['keywords'][:12], 'experience': experience, 'cover_letter': data['cover_letter'],
        'answers': data['answers'][:12],
        'email': {'subject': data['email_subject'][:200], 'body': data['email_body']},
        'advice': data['advice'][:5], 'salutation': base['salutation'],
    }


def steps_for(application):
    job = application.job
    platform = bool(job and job.is_platform)
    steps = [
        ('read', 'Read the advert once and check that Cameroon can apply.'),
        ('review', 'Review the resume, the cover letter and the answers. Change anything that is not true or does not sound like you.'),
        ('approve', 'Tap "My documents are ready".'),
        ('download', 'Download the resume and the cover letter (PDF).'),
    ]
    if platform:
        steps += [('account', 'Open their site and create your account with your email. Upload the resume.'),
                  ('tests', 'Take their entry test in a quiet hour. Do not rush it.'),
                  ('send', 'When it is done, tap "I have applied" here.')]
    else:
        steps += [('form', 'Open their page, upload the two files and fill the form. Copy the ready answers.'),
                  ('send', 'Send it, then tap "I have applied" here.')]
    return [{'key': key, 'text': text, 'done': False} for key, text in steps]


def build_pack(application, profile, use_ai=True):
    """Make (or remake) the pack. Returns 'ai' or 'template'."""
    base = template_pack(application, profile)
    better = ai_pack(application, profile, base) if use_ai else None
    application.pack = better or base          # a new pack is not reviewed yet
    application.pack_by = 'ai' if better else 'template'
    if not application.checklist or not any(step.get('key') == 'approve' for step in application.checklist):
        application.checklist = steps_for(application)
    application.save(update_fields=['pack', 'pack_by', 'checklist'])
    return application.pack_by


def plan_followups(application, profile):
    """After 'I have applied': the messages to send if they stay quiet."""
    if application.followups.exists():
        return
    applied = timezone.localdate(application.applied_at) if application.applied_at else timezone.localdate()
    role, company, name = application.title, application.company or 'your team', profile.full_name
    platform = bool(application.job and application.job.is_platform)
    if platform:
        FollowUp.objects.create(
            application=application, kind='check', due_on=applied + timedelta(days=3),
            subject=f'Check your {company} account',
            body=(f'Sign in to {company} and look for the next step: a test, an interview or a project invitation. '
                  'Also search your email, with the spam folder, for their name.'),
            short_text=f'Sign in to {company} and check for a test or a project invitation.')
        return
    FollowUp.objects.create(
        application=application, kind='first', due_on=applied + timedelta(days=7),
        subject=f'Following up: {role} application',
        body=(f'Hello,\n\nI applied for the {role} role on {applied.strftime("%d %B")} and wanted to check that my '
              'application reached you. I am still very interested, and happy to send anything else you need, '
              f'such as code samples or references.\n\nThank you,\n{name}\n{profile.phone}'),
        short_text=(f'Hello, I applied for the {role} role at {company} on {applied.strftime("%d %B")}. '
                    'I am still very interested and would be glad to share more about my work. Is there a good person to speak with?'))
    FollowUp.objects.create(
        application=application, kind='second', due_on=applied + timedelta(days=14),
        subject=f'{role}: one more note',
        body=(f'Hello,\n\nA short second note on my application for the {role} role. I know hiring takes time. '
              'If the role is filled, I would be grateful to know, and I would like to be kept in mind for the next one.\n\n'
              f'Thank you,\n{name}'),
        short_text=(f'Hello, a short second note about the {role} role. If it is filled I would be grateful to know. '
                    'I would still like to work with you in future.'))


def thank_you(application, profile):
    """The note to send within a day of an interview."""
    return FollowUp.objects.create(
        application=application, kind='thanks', due_on=timezone.localdate() + timedelta(days=1),
        subject=f'Thank you: {application.title} interview',
        body=(f'Hello,\n\nThank you for the conversation about the {application.title} role. '
              '[One thing you liked hearing, in your own words.] It made me more sure that I can help with '
              '[the problem they described].\n\nPlease tell me if you need anything else from me.\n\n'
              f'Thank you,\n{profile.full_name}'),
        short_text=f'Thank you for the interview today. I enjoyed it and I am keen on the {application.title} role.')
