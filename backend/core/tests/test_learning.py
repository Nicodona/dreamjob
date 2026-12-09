"""Checks for the stack lessons, the coding tasks and the AI helpers. No
network: the small model on the server is replaced by a fake answer.

    DEBUG=1 .venv/Scripts/python.exe manage.py test core
"""
import io
import json
from contextlib import redirect_stdout
from unittest import mock

from django.test import override_settings
from django.utils import timezone

from core.models import AiCall, DailyPlan, InterviewQuestion, Message, SkillLesson
from core.services import ai, daily, interview, skills
from core.services.skill_content import TRACK_KEYS, check

from .test_all import Base

LOCAL = {'LOCAL_AI_URL': 'http://dream-llm:11434', 'LOCAL_AI_MODEL': 'llama3.2:3b'}


class FakeOllama:
    """Stands in for urllib's urlopen: answers every chat with `content`."""

    def __init__(self, content, done_reason='stop'):
        self.content, self.done_reason, self.bodies = content, done_reason, []

    def __call__(self, request, timeout=None):
        self.bodies.append(json.loads(request.data))
        body = {'message': {'role': 'assistant', 'content': json.dumps(self.content) if not isinstance(self.content, str) else self.content},
                'done_reason': self.done_reason, 'prompt_eval_count': 300, 'eval_count': 120}
        return io.BytesIO(json.dumps(body).encode())


class StackLessons(Base):
    def test_every_track_is_written_to_the_rules(self):
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(check.main([]), 0, out.getvalue())
        self.assertEqual(SkillLesson.objects.count(), 5 * len(TRACK_KEYS))
        self.assertEqual(set(SkillLesson.objects.values_list('track', flat=True)), set(TRACK_KEYS))
        self.assertEqual(skills.load_lessons(), 0)                              # a second load adds nothing

    def test_basics_of_every_track_first_then_the_quiz(self):
        page = self.api.get('/api/learn/').data
        self.assertEqual(len(page['stack']), len(TRACK_KEYS))
        self.assertEqual((page['stack_done'], page['stack_total']), (0, 5 * len(TRACK_KEYS)))
        self.assertEqual((page['stack_next']['track'], page['stack_next']['number']), ('python', 1))
        lesson = self.api.get('/api/learn/stack/python/1/').data['lesson']
        self.assertNotIn('answer', lesson['quiz'][0])                           # the answers stay on the server
        self.assertTrue(lesson['points'] and lesson['example']['code'])
        self.assertEqual(self.api.get('/api/learn/stack/python/9/').status_code, 404)
        right = [q['answer'] for q in SkillLesson.objects.get(track='python', number=1).content['quiz']]
        wrong = [(a + 1) % 3 for a in right]
        failed = self.api.post('/api/learn/stack/python/1/quiz/', {'answers': wrong}, format='json').data
        self.assertFalse(failed['result']['passed'])
        self.assertEqual(len(failed['result']['why']), 3)
        self.assertFalse(daily.plan_for().skill_done)
        passed = self.api.post('/api/learn/stack/python/1/quiz/', {'answers': right}, format='json').data
        self.assertTrue(passed['result']['passed'])
        self.assertEqual((passed['next']['track'], passed['next']['number']), (TRACK_KEYS[1], 1))   # breadth first
        self.assertTrue(DailyPlan.objects.get(day=timezone.localdate()).skill_done)
        self.assertEqual(daily.streak(), 1)

    def test_today_and_the_messages_carry_the_stack_lesson(self):
        self.search()
        page = self.api.get('/api/today/').data
        self.assertEqual((page['skill']['track'], page['skill']['number']), ('python', 1))
        self.assertFalse(page['skill_done'])
        Message.objects.all().delete()
        daily.morning()
        body = Message.objects.filter(kind='morning', channel='whatsapp').get().body
        self.assertIn('Your stack', body)
        self.assertIn('Python, lesson 1', body)
        daily.evening()
        self.assertIn('the Python lesson', Message.objects.filter(kind='evening', channel='whatsapp').get().body)

    def test_a_plan_made_before_the_stack_lessons_gets_one(self):
        day = timezone.localdate()
        DailyPlan.objects.filter(day=day).delete()
        plan = DailyPlan.objects.create(day=day, question=interview.next_question(day))
        self.assertIsNone(plan.skill)
        self.assertEqual(daily.plan_for(day).skill.number, 1)


class CodingAndTechQuestions(Base):
    def test_the_bank_has_every_kind(self):
        counts = {c: InterviewQuestion.objects.filter(category=c).count()
                  for c in ('coding', 'analysis', 'react', 'powerbi', 'git', 'cloud', 'servers')}
        self.assertEqual(counts['coding'], 20)
        self.assertTrue(all(counts.values()), counts)
        self.assertFalse(InterviewQuestion.objects.filter(category='coding', solution='').exists())
        self.assertEqual(interview.load_bank(), 0)
        names = {c['key'] for c in self.api.get('/api/practice/').data['categories'] if c['questions']}
        self.assertTrue({'coding', 'analysis', 'react', 'powerbi', 'git', 'cloud', 'servers'} <= names)
        # Each model solution passes its own checks.
        for q in InterviewQuestion.objects.filter(category='coding'):
            exec(compile(q.solution, q.text[:40], 'exec'), {})

    def test_code_is_judged_as_code_and_the_solution_shown_after(self):
        q = InterviewQuestion.objects.filter(category='coding', text__contains='dedupe(items)').get()
        page = self.api.get('/api/practice/next/?category=coding').data['question']
        self.assertTrue(page['coding'])
        self.assertNotIn('solution', page)                                      # not before he answers
        wrong_name = 'def remove_repeats(items):\n    return list(set(items))'
        good = ('def dedupe(items):\n    # one pass, a set remembers what was seen, order kept\n    seen = set()\n'
                '    out = []\n    for item in items:\n        if item not in seen:\n            seen.add(item)\n'
                '            out.append(item)\n    return out')
        weak = self.api.post('/api/practice/answer/', {'question': q.id, 'answer': wrong_name}, format='json').data
        strong = self.api.post('/api/practice/answer/', {'question': q.id, 'answer': good}, format='json').data
        self.assertGreater(strong['answer']['score'], weak['answer']['score'])
        self.assertIn('dedupe', ' '.join(weak['answer']['feedback']['improve']))
        self.assertIn('def dedupe', strong['solution'])
        self.assertEqual(strong['answer']['feedback_by'], 'template')
        self.assertIn('solution', strong['answer']['question'])
        # The small model never judges code: it got correct code wrong when tried.
        fake = FakeOllama({'answers_it': 'yes', 'good': ['x'], 'improve': ['y'], 'score': 6})
        with override_settings(**LOCAL), mock.patch('core.services.ai.urllib.request.urlopen', fake):
            again = self.api.post('/api/practice/answer/', {'question': q.id, 'answer': good}, format='json').data
        self.assertEqual((again['answer']['feedback_by'], fake.bodies), ('template', []))


class AiHelpers(Base):
    def test_the_small_model_writes_feedback_when_claude_is_off(self):
        fake = FakeOllama({'answers_it': 'yes', 'good': ['You named the real port problem.'], 'improve': ['Say what you changed after.'], 'score': 6})
        q = InterviewQuestion.objects.filter(category='behaviour').first()
        with override_settings(**LOCAL), mock.patch('core.services.ai.urllib.request.urlopen', fake):
            got = self.api.post('/api/practice/answer/', {'question': q.id, 'answer': 'At CCEC I fixed the server when bots filled the workers.'},
                                format='json').data
            me = self.api.get('/api/me/').data['me']
        self.assertEqual(got['answer']['feedback_by'], 'local')
        self.assertEqual(got['answer']['score'], 6)
        sent = fake.bodies[0]
        self.assertEqual(sent['model'], 'llama3.2:3b')
        self.assertEqual(list(sent['format']['properties']), ['answers_it', 'good', 'improve', 'score'])   # the score last
        self.assertNotIn('think', sent)
        call = AiCall.objects.get()
        self.assertEqual((call.provider, call.purpose, call.ok, call.tokens_out), ('local', 'feedback', True, 120))
        self.assertTrue(me['ai']['local'])
        self.assertEqual((me['ai_calls_today'], me['local_calls_today']), (0, 1))

    def test_a_bad_answer_from_the_small_model_falls_back_to_rules(self):
        q = InterviewQuestion.objects.filter(category='behaviour').first()
        for content, reason in (({'score': 'high', 'good': [], 'improve': [], 'better': ''}, 'stop'),
                                ('{"score": 7, "good": ["cut', 'length'),
                                ({'good': ['x']}, 'stop')):
            with override_settings(**LOCAL), mock.patch('core.services.ai.urllib.request.urlopen', FakeOllama(content, reason)):
                got = self.api.post('/api/practice/answer/', {'question': q.id, 'answer': 'At CCEC I fixed the server for the teachers.'},
                                    format='json').data
            self.assertEqual(got['answer']['feedback_by'], 'template', content)
        self.assertEqual(AiCall.objects.filter(ok=False, provider='local').count(), 3)

    def test_an_answer_to_another_question_is_capped(self):
        q = InterviewQuestion.objects.filter(category='behaviour').first()
        for fit, score, cap in (('no', 7, 3), ('partly', 8, 6), ('yes', 8, 8)):
            fake = FakeOllama({'answers_it': fit, 'good': ['Clear.'], 'improve': ['More detail.'], 'score': score})
            with override_settings(**LOCAL), mock.patch('core.services.ai.urllib.request.urlopen', fake):
                got = self.api.post('/api/practice/answer/', {'question': q.id, 'answer': 'An INNER JOIN keeps only rows that match.'},
                                    format='json').data['answer']
            self.assertEqual((got['feedback_by'], got['score']), ('local', cap), fit)
            if fit == 'no':
                self.assertEqual(got['feedback']['good'], [])
                self.assertIn('does not answer the question', got['feedback']['improve'][0])

    def test_the_daily_limit_of_the_small_model(self):
        for _ in range(2):
            AiCall.objects.create(provider='local', purpose='feedback')
        with override_settings(LOCAL_AI_CALLS_PER_DAY=2, **LOCAL):
            self.assertFalse(ai.local_ready())
        AiCall.objects.create(provider='claude', purpose='pack')
        with override_settings(LOCAL_AI_CALLS_PER_DAY=3, **LOCAL):
            self.assertTrue(ai.local_ready())                                    # Claude calls do not count

    def test_the_tutor_asks_the_small_model_first(self):
        lesson = self.api.get('/api/learn/stack/docker/3/').data
        self.assertFalse(lesson['ai']['local'])
        self.assertEqual(self.api.post('/api/learn/stack/docker/3/ask/', {'question': 'Volume or bind mount for Postgres?'}, format='json').data['code'], 'ai_off')
        fake = FakeOllama({'answer': 'Use a named volume for the database.'})
        claude = mock.Mock(return_value={'answer': 'From Claude.'})
        with override_settings(ANTHROPIC_API_KEY='test-key', **LOCAL), mock.patch('core.services.ai.urllib.request.urlopen', fake), \
                mock.patch('core.services.ai._ask_claude', claude):
            got = self.api.post('/api/learn/stack/docker/3/ask/', {'question': 'Volume or bind mount for Postgres?'}, format='json')
            self.assertEqual((got.status_code, got.data['by']), (200, 'local'))
            claude.assert_not_called()                                           # the free one first for the tutor
            self.assertIn('Volume or bind mount', fake.bodies[0]['messages'][1]['content'])
            self.assertIn('LESSON: Docker, lesson 3', fake.bodies[0]['messages'][1]['content'])
            french = self.api.post('/api/learn/4/ask/', {'question': 'How do I say I am available on Monday?'}, format='json')
            self.assertEqual(french.status_code, 200)
            self.assertIn('FRENCH LESSON 4', fake.bodies[1]['messages'][1]['content'])
            # Feedback goes to Claude first when it has a key.
            q = InterviewQuestion.objects.filter(category='sql').first()
            claude.return_value = {'score': 8, 'good': ['Clear.'], 'improve': ['Add an example.'], 'better': 'Better.'}
            got = self.api.post('/api/practice/answer/', {'question': q.id, 'answer': 'ROW_NUMBER gives each row its own number.'}, format='json').data
            self.assertEqual(got['answer']['feedback_by'], 'ai')
        self.assertEqual(self.api.post('/api/learn/stack/docker/3/ask/', {'question': 'Hi'}, format='json').status_code, 400)

    def test_qwen3_is_told_not_to_think(self):
        fake = FakeOllama({'answer': 'Short.'})
        with override_settings(LOCAL_AI_MODEL='qwen3:1.7b', LOCAL_AI_URL='http://dream-llm:11434'), \
                mock.patch('core.services.ai.urllib.request.urlopen', fake):
            self.assertEqual(ai.ask('tutor', 'Say hi', skills.TUTOR_SCHEMA, local=True), {'answer': 'Short.'})
        self.assertIs(fake.bodies[0]['think'], False)

    def test_the_shape_check(self):
        schema = ai.obj({'score': ai.INT, 'good': ai.STRS, 'kind': {'type': 'string', 'enum': ['a', 'b']}})
        self.assertEqual(ai.fits(schema, {'score': 3, 'good': ['x'], 'kind': 'a'}), '')
        self.assertIn('kind', ai.fits(schema, {'score': 3, 'good': ['x'], 'kind': 'c'}))
        self.assertIn('score', ai.fits(schema, {'score': True, 'good': [], 'kind': 'a'}))
        self.assertIn('good', ai.fits(schema, {'score': 3, 'good': [1], 'kind': 'a'}))
        self.assertIn('no kind', ai.fits(schema, {'score': 3, 'good': []}))
