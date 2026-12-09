"""Checks for the whole backend. No network: the feeds are replaced by a few
jobs in memory, Claude is off (no key), and nothing is ever sent for real.

    DEBUG=1 .venv/Scripts/python.exe manage.py test core
"""
from datetime import timedelta
from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core.models import (Application, DailyPlan, FollowUp, FrenchLesson, InterviewQuestion, Job, Message,
                         Profile, WeeklyRun)
from core.services import daily, docs, interview, matching, sources, weekly

DJANGO_JOB = {
    'source': 'test', 'external_id': '1', 'url': 'https://example.com/1', 'title': 'Python Django Developer',
    'company': 'Acme', 'location': 'Worldwide', 'remote': True, 'tags': ['python', 'django'],
    'description': 'We need Python, Django, PostgreSQL and React. REST APIs, Docker and Linux. 2+ years. TypeScript is a plus.',
    'salary_text': 'USD 60,000 a year', 'salary_usd': 60000, 'posted_at': None, 'visa_help': False}


def job(**changes):
    base = dict(DJANGO_JOB)
    base.update(changes)
    return base


def fake_feed():
    return [
        job(),
        job(external_id='2', title='Senior Data Engineer', company='Beta', location='EMEA Only',
            description='Python, SQL, ETL pipelines, Airflow, dbt, Snowflake. 6+ years.', salary_usd=140000,
            salary_text='USD 140,000 a year'),
        job(external_id='3', title='Software Engineer', company='Gamma', location='USA',
            description='Python and SQL. Must be authorized to work in the US.'),
        job(external_id='4', title='Backend Engineer (Colombia)', company='Delta', location='Anywhere in the World'),
        job(external_id='5', title='Full Stack Engineer', company='Epsilon', location='Berlin', remote=False,
            visa_help=True, description='Python, Django, React. We offer visa sponsorship and a relocation package.'),
        job(external_id='6', title='Account Executive', company='Zeta', description='Sell software to enterprises.', tags=[]),
        job(external_id='7', title='AI Trainer - Python Code Reviewer', company='Eta',
            description='Review code written by AI models and rate it against guidelines.'),
        job(external_id='8', title='Python Django Developer', company='Acme'),  # the same advert on a second feed
        job(external_id='9', title='Data Analyst', company='Theta', location='Europe',
            description='SQL, Power BI, Excel dashboards and reporting.'),
        job(external_id='10', title='React Developer', company='Iota', description='React, JavaScript, REST APIs.'),
        job(external_id='11', title='Junior Python Developer', company='Kappa', description='Python, pandas, SQL, Git.'),
    ]


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('setup_owner', password='a-good-password', stdout=StringIO())
        cls.profile = Profile.objects.get()

    def setUp(self):
        cache.clear()   # the sign in limit counts per minute
        self.api = APIClient()
        signed = self.api.post('/api/auth/sign-in/', {'email': 'njeinicodona@gmail.com', 'password': 'a-good-password'}, format='json')
        self.assertEqual(signed.status_code, 200, signed.content)
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {signed.data['token']}")

    def search(self):
        return weekly.run(readers={'test': fake_feed}, use_ai=False)


class Matching(Base):
    def test_region_rules(self):
        cases = [
            (job(), Job.REGION_YES), (job(location='EMEA Only'), Job.REGION_YES), (job(location='USA'), Job.REGION_NO),
            (job(location='Remote, Florida'), Job.REGION_NO), (job(location='Europe'), Job.REGION_MAYBE),
            (job(location='Remote'), Job.REGION_MAYBE), (job(location='Poland'), Job.REGION_NO),
            (job(location='Time zone: CET (+/- 3 hours)'), Job.REGION_MAYBE),
            (job(title='Engineer (Colombia)', location='Anywhere in the World'), Job.REGION_NO),
            (job(title='Arabic Support Engineer'), Job.REGION_NO),
            (job(description='You must be authorized to work in the US.'), Job.REGION_NO),
            (job(location='Nigeria, Kenya, Cameroon, Ghana, Egypt, Togo, Benin, Mali, Chad'), Job.REGION_YES),
            (job(location='Albania, Algeria, Angola, Austria, Belgium, Chile, Peru, Spain, Italy'), Job.REGION_NO),
            (job(remote=False, location='Berlin', visa_help=True), Job.REGION_YES),
            (job(remote=False, location='Berlin'), Job.REGION_MAYBE),
            (job(remote=False, location='Amsterdam', visa_help=True, title='Engineer (Candidates Based in the Netherlands)'), Job.REGION_NO),
            (job(description=' und wir mit für der die das ' * 4), Job.REGION_NO),
        ]
        for row, expected in cases:
            self.assertEqual(matching.region(row)[0], expected, (row['title'], row['location'], matching.region(row)))

    def test_tracks_and_scores(self):
        fit = matching.judge(job())
        self.assertEqual(fit['track'], Job.FIT)
        self.assertGreaterEqual(fit['score'], 70)
        self.assertIn('typescript', fit['gaps'])
        senior = matching.judge(job(title='Senior Data Engineer', salary_usd=140000, salary_text='USD 140,000 a year'))
        self.assertEqual(senior['track'], Job.HIGH_PAY)
        self.assertTrue(any('senior' in r.lower() for r in senior['reasons']))
        self.assertEqual(matching.judge(job(title='Senior Python Developer', salary_usd=None))['track'], Job.STRETCH)
        self.assertEqual(matching.judge(job(title='Full Stack Engineer', remote=False, location='Berlin', visa_help=True))['track'], Job.TRAVEL)
        self.assertEqual(matching.judge(job(title='AI Trainer - Python'))['track'], Job.AI_TRAINING)
        # Chance and pay: open to Cameroon beats "maybe", pay lifts, a senior title and a move abroad lower.
        base = matching.judge(job(salary_usd=None))['rank']
        self.assertGreater(matching.judge(job(salary_usd=120000))['rank'], base)
        self.assertLess(matching.judge(job(location='Europe', salary_usd=None))['rank'], base)
        self.assertLess(matching.judge(job(title='Senior Python Django Developer', salary_usd=None))['rank'], base)
        self.assertLess(matching.judge(job(remote=False, location='Berlin', visa_help=True, salary_usd=None))['rank'], base)
        self.assertEqual(matching.chance_label(95), 'High chance')
        self.assertNotEqual(matching.judge(job(title='Senior CAE and AI Expert', remote=False, location='Lausanne'))['track'], Job.AI_TRAINING)
        self.assertLess(matching.judge(job(title='Account Executive', description='Sell software.', tags=[]))['score'], 30)
        self.assertLess(matching.judge(job(title='Principal Engineer'))['score'], fit['score'])

    def test_the_search_learns_from_choices(self):
        row = Job.objects.create(**job(title='Clinical Data Manager', tags=['redcap']), **matching.judge(job()))
        learned = matching.learn({}, row, 'applied')
        self.assertGreater(learned['clinical'], 0)
        before = matching.judge(job(title='Clinical Data Coordinator', description='x'))['score']
        after = matching.judge(job(title='Clinical Data Coordinator', description='x'), learned)['score']
        self.assertGreater(after, before)
        self.assertLess(matching.learn({}, row, 'not_my_field')['clinical'], 0)

    def test_feed_text_and_salary(self):
        self.assertEqual(sources.clean_text('<p>Hello&nbsp;<b>world</b></p><ul><li>one</li></ul>').split(), ['Hello', 'world', '-', 'one'])
        self.assertEqual(sources.salary('60000', '80000'), ('USD 60,000 to 80,000 a year', 80000))
        self.assertEqual(sources.salary(None, 40, 'EUR', 'hourly')[1], int(40 * 1.08 * 1900))
        self.assertEqual(sources.salary('', ''), ('', None))
        jobs, report = sources.read_all({'good': fake_feed, 'broken': lambda: 1 / 0})
        self.assertEqual(len(jobs), 11)
        self.assertFalse(report['broken']['ok'])


class WeeklySearch(Base):
    def test_a_week_is_planned(self):
        result = self.search()
        self.assertTrue(result['ok'])
        titles = set(Job.objects.values_list('title', flat=True))
        self.assertNotIn('Account Executive', titles)
        self.assertNotIn('Backend Engineer (Colombia)', titles)
        self.assertFalse(Job.objects.filter(region=Job.REGION_NO).exists())
        self.assertEqual(Job.objects.filter(title='Python Django Developer').count(), 1)       # no twin
        self.assertEqual(Job.objects.filter(is_platform=True).count(), 12)
        picked = Job.objects.filter(picked=True)
        self.assertEqual(picked.count(), 5)
        # The five are the best chance and pay together: no job left out ranks above one that is in.
        lowest = min(picked.values_list('rank', flat=True))
        self.assertFalse(Job.objects.filter(picked=False, rank__gt=lowest).exists())
        self.assertFalse(picked.filter(is_platform=True).exists())             # sign up pages stay on their own list
        self.assertEqual(picked.order_by('-rank').first().title, 'Python Django Developer')
        self.assertEqual(len(set(picked.values_list('company', flat=True))), 5)
        apps = Application.objects.all()
        self.assertEqual(apps.count(), 5)
        start = weekly.week_start()
        for a in apps:
            self.assertTrue(a.pack['cover_letter'].startswith('Dear'))
            self.assertEqual(a.pack_by, 'template')
            self.assertTrue(start <= a.due_date <= start + timedelta(days=6))
        run = WeeklyRun.objects.get()
        self.assertEqual(run.counts['picked'], 5)
        self.assertTrue(Message.objects.filter(kind='weekly', channel='whatsapp').exists())
        self.assertFalse(Message.objects.filter(ok=True).exists())                           # nothing really sent
        self.assertNotIn('—', Message.objects.filter(kind='weekly').first().body)

    def test_a_second_search_does_not_repeat_or_pile_up(self):
        self.search()
        skipped = Job.objects.filter(picked=False, is_platform=False).first()
        self.api.post(f'/api/jobs/{skipped.id}/skip/', {'reason': 'not_my_field'}, format='json')
        self.search()
        self.assertEqual(Job.objects.get(pk=skipped.id).state, Job.SKIPPED)
        self.assertEqual(Application.objects.filter(stage__in=Application.OPEN).count(), 5)   # still five, not ten
        self.assertEqual(Job.objects.filter(source='test', external_id='1').count(), 1)

    def test_it_stops_when_the_owner_has_a_job(self):
        self.api.post('/api/me/hired/', {'hired': True, 'note': 'Got it!'}, format='json')
        self.assertFalse(self.search()['ok'])
        self.assertFalse(daily.morning()['ok'])
        self.assertEqual(self.api.post('/api/jobs/search/').status_code, 400)
        self.api.post('/api/me/hired/', {'hired': False}, format='json')
        self.assertTrue(self.search()['ok'])

    def test_skipping_a_choice_plans_the_next_best(self):
        self.search()
        first = Job.objects.filter(picked=True, is_platform=False).first()
        answer = self.api.post(f'/api/jobs/{first.id}/skip/', {'reason': 'low_pay'}, format='json')
        self.assertEqual(answer.status_code, 200)
        self.assertIsNotNone(answer.data['application'])
        self.assertEqual(Application.objects.filter(stage__in=Application.OPEN).count(), 5)


class Applications(Base):
    def setUp(self):
        super().setUp()
        self.search()
        self.app = Application.objects.exclude(job__is_platform=True).first()

    def test_review_then_download(self):
        url = f'/api/applications/{self.app.id}/'
        before = self.api.get(url).data['application']
        self.assertFalse(before['reviewed'])
        self.assertEqual([s['key'] for s in before['checklist']][:4], ['read', 'review', 'approve', 'download'])
        first = before['pack']['experience'][0]
        edited = self.api.patch(url, {'pack': {
            'headline': 'Backend Engineer | Python, Django',
            'skills_first': ['Python', 'Django', ''],
            'experience': [{'company': 'A company I never worked at', 'title': 'CEO of Google', 'bullets': ['My own line about the pipelines.']}],
        }}, format='json').data['application']
        self.assertEqual(edited['pack']['headline'], 'Backend Engineer | Python, Django')
        self.assertEqual(edited['pack']['skills_first'], ['Python', 'Django'])
        self.assertEqual(edited['pack']['experience'][0]['bullets'], ['My own line about the pipelines.'])
        self.assertEqual(edited['pack']['experience'][0]['company'], first['company'])     # facts cannot be edited away
        self.assertEqual(edited['pack']['experience'][0]['title'], first['title'])
        self.assertEqual(len(edited['pack']['experience']), len(before['pack']['experience']))
        self.assertFalse(edited['reviewed'])
        ready = self.api.patch(url, {'pack': {'reviewed': True}}, format='json').data['application']
        self.assertTrue(ready['reviewed'])
        self.assertEqual(ready['stage'], 'preparing')
        self.assertTrue(all(s['done'] for s in ready['checklist'] if s['key'] in ('review', 'approve')))
        anonymous = APIClient()
        seen = anonymous.get(ready['files']['resume_view'].split('localhost:8000')[1])
        self.assertTrue(seen['Content-Disposition'].startswith('inline'))
        answers = anonymous.get(ready['files']['answers_pdf'].split('localhost:8000')[1])
        self.assertEqual(answers.content[:4], b'%PDF')
        # Writing the pack again asks for a new review.
        again = self.api.post(f'/api/applications/{self.app.id}/pack/', {'ai': False}, format='json').data['application']
        self.assertFalse(again['reviewed'])

    def test_choosing_the_week_again_keeps_what_i_touched(self):
        touched = self.app
        self.api.patch(f'/api/applications/{touched.id}/', {'pack': {'reviewed': True}}, format='json')
        result = weekly.run(readers={'test': fake_feed}, use_ai=False, replan=True, send=False)
        self.assertEqual(result['cleared'], 4)
        self.assertTrue(Application.objects.filter(pk=touched.id).exists())
        self.assertEqual(Application.objects.filter(stage__in=Application.OPEN).count(), 5)
        page = self.api.get('/api/jobs/').data
        self.assertEqual(len(page['week']), 5)
        self.assertEqual([b['name'] for b in page['boards'] if not b['read']], ['Remote.co'])
        self.assertTrue(all(job['chance'] for job in page['jobs']))

    def test_pack_and_files(self):
        data = self.api.get(f'/api/applications/{self.app.id}/').data['application']
        self.assertGreaterEqual(len(data['pack']['answers']), 8)
        self.assertIn(self.app.company, data['pack']['cover_letter'])
        for text in (data['pack']['cover_letter'], data['pack']['summary'], data['pack']['email']['body']):
            self.assertNotIn('—', text)
            self.assertNotIn(' -- ', text)
        anonymous = APIClient()
        for name, link in data['files'].items():
            if name.endswith('_view'):
                continue
            path = link.split('localhost:8000')[1]
            got = anonymous.get(path)
            self.assertEqual(got.status_code, 200, name)
            self.assertGreater(len(got.content), 2000)
            self.assertIn(got.content[:4], (b'%PDF', b'PK\x03\x04'), name)
        self.assertEqual(anonymous.get(f'/api/files/{self.app.id}/resume.pdf?sig=wrong').status_code, 403)
        other = Application.objects.exclude(pk=self.app.id).first()
        stolen = data['files']['resume_pdf'].split('localhost:8000')[1].replace(f'/files/{self.app.id}/', f'/files/{other.id}/')
        self.assertEqual(anonymous.get(stolen).status_code, 404)

    def test_the_whole_road_of_one_application(self):
        url = f'/api/applications/{self.app.id}/stage/'
        done = self.api.post(url, {'stage': 'applied'}, format='json').data
        self.assertEqual(done['progress']['week_sent'], 1)
        self.assertEqual(done['progress']['total_sent'], 1)
        followups = FollowUp.objects.filter(application=self.app)
        self.assertEqual([f.kind for f in followups], ['first', 'second'])
        self.assertEqual((followups[0].due_on - timezone.localdate()).days, 7)
        # A week later the follow-up is on the day's list.
        tasks = daily.tasks_for(timezone.localdate() + timedelta(days=7))
        self.assertTrue(any(t['kind'] == 'followup' and t['ref'] == self.app.id for t in tasks))
        self.api.post(f'/api/followups/{followups[0].id}/', {'state': 'done'}, format='json')
        self.api.post(url, {'stage': 'interview'}, format='json')
        self.assertTrue(FollowUp.objects.filter(application=self.app, kind='thanks', state='due').exists())
        self.assertFalse(FollowUp.objects.filter(application=self.app, kind='second', state='due').exists())
        closed = self.api.post(url, {'stage': 'rejected', 'reason': 'interview'}, format='json').data['application']
        self.assertEqual(closed['review']['by'], 'template')
        self.assertTrue(any('question' in line.lower() for line in closed['review']['change_next_time']))
        self.assertTrue(Profile.objects.get().learned)

    def test_silence_for_a_month_closes_it(self):
        self.api.post(f'/api/applications/{self.app.id}/stage/', {'stage': 'applied'}, format='json')
        Application.objects.filter(pk=self.app.id).update(applied_at=timezone.now() - timedelta(days=31))
        self.assertEqual(daily.close_silent(self.profile), 1)
        self.app.refresh_from_db()
        self.assertEqual(self.app.stage, Application.NO_REPLY)
        self.assertTrue(self.app.review['likely_reasons'])

    def test_add_my_own_job_and_edit_the_pack(self):
        made = self.api.post('/api/jobs/add/', {'title': 'REDCap Developer', 'company': 'Health Org', 'url': 'health.org/jobs/1',
                                                'description': 'REDCap, Python, SQL and Power BI for clinical research data.'}, format='json')
        self.assertEqual(made.status_code, 201)
        app_id = made.data['application']['id']
        self.assertGreaterEqual(made.data['job']['score'], 60)
        self.assertEqual(made.data['job']['url'], 'https://health.org/jobs/1')
        edited = self.api.patch(f'/api/applications/{app_id}/', {'pack': {'cover_letter': 'Dear team,\n\nMy own words.'},
                                                                  'notes': 'Found on LinkedIn'}, format='json').data['application']
        self.assertEqual(edited['pack']['cover_letter'], 'Dear team,\n\nMy own words.')
        self.assertTrue(edited['pack']['summary'])
        pdf = docs.letter_pdf(self.profile, edited['pack'], Application.objects.get(pk=app_id))
        self.assertEqual(pdf[:4], b'%PDF')

    def test_platform_followup_is_a_check(self):
        alignerr = Job.objects.get(company='Alignerr')
        started = self.api.post(f'/api/jobs/{alignerr.id}/start/').data['application']
        platform = Application.objects.get(pk=started['id'])
        self.assertIn('account', ' '.join(s['key'] for s in platform.checklist))
        self.api.post(f'/api/applications/{platform.id}/stage/', {'stage': 'applied'}, format='json')
        self.assertEqual([f.kind for f in platform.followups.all()], ['check'])


class DailyTen(Base):
    def test_morning_evening_and_today(self):
        self.search()
        Message.objects.all().delete()
        self.assertTrue(daily.morning()['ok'])
        self.assertTrue(daily.morning().get('already'))                        # once a day
        self.assertEqual(Message.objects.filter(kind='morning').count(), 2)    # WhatsApp and email
        body = Message.objects.filter(kind='morning', channel='whatsapp').get().body
        self.assertIn('Interview question', body)
        self.assertIn('French', body)
        page = self.api.get('/api/today/').data
        self.assertEqual(len(page['timeline']), 7)
        self.assertEqual(page['timeline'][0]['name'], 'Tue')
        self.assertEqual(sum(len(d['planned']) for d in page['timeline']), 5)
        self.assertEqual(page['progress']['week_goal'], 5)
        self.assertEqual(page['progress']['total_goal'], 15)
        self.assertTrue(daily.evening()['reminded'])
        self.assertTrue(daily.evening().get('already'))

    def test_practice_feedback_and_real_questions(self):
        page = self.api.get('/api/practice/').data
        question = page['today']
        self.assertEqual(self.api.post('/api/practice/answer/', {'question': question['id'], 'answer': 'Yes.'}, format='json').status_code, 400)
        weak = self.api.post('/api/practice/answer/', {'question': question['id'], 'answer': 'I am a hard worker and I like computers very much indeed.'}, format='json').data
        strong_text = ("I am a computer engineer with a Master's degree and three years of experience. At CCEC I built a school "
                       'management system in Django, React and PostgreSQL that 800 students use every day. Now at CHPR I build '
                       'Python ETL pipelines, REDCap projects and Power BI dashboards for tuberculosis research. I want a role '
                       'on a bigger product with a stronger team, which is why this job interests me.')
        strong = self.api.post('/api/practice/answer/', {'question': question['id'], 'answer': strong_text, 'seconds': 120}, format='json').data
        self.assertGreater(strong['answer']['score'], weak['answer']['score'])
        self.assertTrue(weak['answer']['feedback']['improve'])
        self.assertTrue(DailyPlan.objects.get(day=timezone.localdate()).question_done)
        # A real question comes back first; a question marked not useful never comes back.
        real = self.api.post('/api/practice/real/', {'text': 'How would you migrate a live database with no downtime?', 'asked_by': 'Acme'}, format='json').data['question']
        self.assertEqual(interview.next_question().id, real['id'])
        self.api.post('/api/practice/rate/', {'question': real['id'], 'rating': -1, 'note': 'not relevant'}, format='json')
        self.assertNotEqual(interview.next_question().id, real['id'])
        self.assertEqual(self.api.get('/api/practice/next/?category=sql').data['question']['category'], 'sql')

    def test_a_test_i_took_becomes_practice(self):
        made = self.api.post('/api/assessments/', {
            'name': 'Alignerr coding check', 'kind': 'test', 'result': 'failed',
            'asked': 'Find the bug in this recursive function\nExplain the time complexity of your fix',
            'was_hard': 'Explaining complexity under time pressure'}, format='json')
        self.assertEqual(made.status_code, 201)
        self.assertEqual(made.data['questions_added'], 2)
        self.assertTrue(made.data['assessment']['lessons']['practice'])
        self.assertEqual(InterviewQuestion.objects.filter(source='real').count(), 2)

    def test_french_lessons(self):
        self.assertEqual(FrenchLesson.objects.count(), 30)
        for lesson in FrenchLesson.objects.all():
            self.assertEqual(len(lesson.content['phrases']), 6, lesson.number)
            self.assertEqual(len(lesson.content['quiz']), 3, lesson.number)
            for item in lesson.content['quiz']:
                self.assertEqual(len(item['options']), 3)
                self.assertIn(item['answer'], (0, 1, 2))
        page = self.api.get('/api/learn/').data
        self.assertEqual((page['current'], page['done'], page['total']), (1, 0, 30))
        lesson = self.api.get('/api/learn/1/').data['lesson']
        self.assertNotIn('answer', lesson['quiz'][0])                           # the answers stay on the server
        failed = self.api.post('/api/learn/1/quiz/', {'answers': [0, 0, 0]}, format='json').data
        self.assertFalse(failed['result']['passed'])
        self.assertEqual(failed['next'], 1)
        right = [q['answer'] for q in FrenchLesson.objects.get(number=1).content['quiz']]
        passed = self.api.post('/api/learn/1/quiz/', {'answers': right}, format='json').data
        self.assertTrue(passed['result']['passed'])
        self.assertEqual(passed['next'], 2)
        self.assertTrue(DailyPlan.objects.get(day=timezone.localdate()).lesson_done)
        self.assertEqual(daily.streak(), 1)


class Doors(Base):
    def test_who_gets_in(self):
        anonymous = APIClient()
        for path in ('/api/me/', '/api/today/', '/api/jobs/', '/api/applications/', '/api/practice/', '/api/learn/', '/api/messages/'):
            self.assertEqual(anonymous.get(path).status_code, 401, path)
            self.assertEqual(self.api.get(path).status_code, 200, path)
        self.assertEqual(anonymous.post('/api/auth/sign-in/', {'email': 'njeinicodona@gmail.com', 'password': 'nope'}, format='json').status_code, 401)
        self.assertEqual(anonymous.post('/internal/weekly/').status_code, 403)
        self.assertEqual(anonymous.post('/internal/morning/', HTTP_X_INTERNAL_SECRET='wrong').status_code, 403)
        with override_settings(INTERNAL_SECRET='the-secret'):
            self.assertEqual(anonymous.post('/internal/morning/', HTTP_X_INTERNAL_SECRET='the-secret').status_code, 200)
            self.assertEqual(anonymous.post('/internal/evening/', HTTP_X_INTERNAL_SECRET='the-secret').status_code, 200)

    def test_profile_and_password(self):
        changed = self.api.patch('/api/me/', {'weekly_goal': 7, 'min_salary_usd': '45000', 'extra_notes': 'From LinkedIn: ...'}, format='json').data['me']
        self.assertEqual((changed['weekly_goal'], changed['min_salary_usd']), (7, 45000))
        self.assertEqual(self.api.patch('/api/me/', {'skills': 'not a dict'}, format='json').status_code, 400)
        self.assertEqual(self.api.post('/api/auth/password/', {'old': 'wrong', 'new': 'another-good-one'}, format='json').status_code, 400)
        token = self.api.post('/api/auth/password/', {'old': 'a-good-password', 'new': 'another-good-one'}, format='json').data['token']
        self.assertEqual(self.api.get('/api/me/').status_code, 401)             # the old token is dead
        self.api.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(self.api.get('/api/me/').status_code, 200)

    def test_messages_never_leave_the_laptop(self):
        sent = self.api.post('/api/messages/test/').data
        self.assertEqual(sent, {'whatsapp': False, 'email': False})
        rows = self.api.get('/api/messages/').data
        self.assertEqual(len(rows['messages']), 2)
        self.assertIn('sending is off', rows['messages'][0]['note'])
        self.assertEqual(self.api.post('/api/messages/test/').status_code, 429)
