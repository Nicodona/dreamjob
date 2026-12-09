"""Skill lessons: five short lessons for each part of the owner's stack
(Python, data analysis, SQL, Django, React, Power BI, Git, server commands,
Docker, Nginx, Caddy, AWS, DigitalOcean). The text is in skill_content/, one
module per track. One lesson a day joins the daily plan, all the first
lessons before any second one, so every part of the stack comes round.

A lesson ends with a three question quiz; two right passes it. "Ask about
this lesson" sends his question to the tutor: the small model on the server
first (it is free), Claude if that does not answer.
"""
from django.utils import timezone

from ..models import FrenchLesson, SkillLesson
from . import ai
from .skill_content import TRACK_KEYS, all_tracks


def tracks():
    """{key: TRACK} in the order they are shown."""
    return {t['key']: t for t in all_tracks()}


def load_lessons():
    """Create the lessons that are not in the table yet, and refresh the text of the others."""
    made = 0
    for position, track in enumerate(all_tracks()):
        for number, lesson in enumerate(track['lessons'], start=1):
            content = {'points': lesson['points'], 'example': lesson['example'], 'quiz': lesson['quiz']}
            _row, created = SkillLesson.objects.update_or_create(
                track=track['key'], number=number,
                defaults={'position': TRACK_KEYS.index(track['key']), 'level': lesson['level'],
                          'title': lesson['title'], 'goal': lesson['goal'], 'content': content})
            made += int(created)
    return made


def next_lesson():
    """The first lesson not yet passed: every track's lesson 1, then every lesson 2, and so on."""
    return SkillLesson.objects.filter(done_at__isnull=True).order_by('number', 'position').first()


def mark_quiz(lesson, answers):
    """Check the quiz answers ([index, ...]). Two of three passes. Each answer comes back with why."""
    quiz = lesson.content.get('quiz') or []
    right = sum(1 for item, given in zip(quiz, answers) if given == item['answer'])
    percent = round(100 * right / len(quiz)) if quiz else 100
    lesson.tries += 1
    lesson.quiz_score = percent
    passed = right >= max(1, len(quiz) - 1)
    if passed and not lesson.done_at:
        lesson.done_at = timezone.now()
    lesson.save(update_fields=['tries', 'quiz_score', 'done_at'])
    return {'right': right, 'of': len(quiz), 'percent': percent, 'passed': passed,
            'correct': [item['answer'] for item in quiz], 'why': [item.get('why', '') for item in quiz]}


TUTOR_SCHEMA = ai.obj({'answer': ai.STR})
QUESTION_LIMIT = 600


def _skill_context(lesson):
    track = tracks().get(lesson.track, {})
    example = lesson.content.get('example') or {}
    code = example.get('code', '')
    if len(code) > 700:  # every token of the prompt costs time on the small model
        code = code[:700].rsplit('\n', 1)[0] + '\n...'
    return (f'LESSON: {track.get("name", lesson.track)}, lesson {lesson.number}: {lesson.title}\n'
            f'GOAL: {lesson.goal}\nKEY POINTS (checked, trust these):\n- ' + '\n- '.join(lesson.content.get('points') or []) +
            f'\nEXAMPLE ({example.get("lang", "")}):\n{code}\n')


def _french_context(lesson):
    phrases = '\n'.join(f'- {p["fr"]} = {p["en"]}' for p in (lesson.content.get('phrases') or [])[:12])
    return (f'FRENCH LESSON {lesson.number} ({lesson.level}): {lesson.title}\nGOAL: {lesson.goal}\n'
            f'PHRASES:\n{phrases}\nRULE: {lesson.content.get("rule", "")}\n')


def ask_tutor(lesson, question):
    """(answer text, 'local' or 'claude') or (None, None) when no AI answered."""
    question = ' '.join(str(question).split())[:QUESTION_LIMIT]
    if isinstance(lesson, FrenchLesson):
        context = _french_context(lesson)
        task = ('He is learning French from English (he lives in Cameroon, where both are spoken). Answer his question '
                'about this lesson. Give the French with its English meaning, and keep the French correct.')
    else:
        context = _skill_context(lesson)
        task = ('He is a working software and data engineer reviewing this topic for job interviews. Answer his '
                'question about this lesson like a good teacher: correct, concrete, with a tiny example when it helps.')
    # The lesson comes first and the question last, so a second question on the
    # same lesson reuses the work the small model already did on the lesson.
    prompt = (f'{context}\n{task} Use 40 to 110 words of plain English and speak to him as "you". Base the answer on '
              'the key points. If the question has nothing to do with the lesson, answer it briefly anyway. If you are '
              f'not sure, say so. Return JSON with one field, answer.\n\nHIS QUESTION: {question}')
    data, provider = ai.answer('tutor', prompt, TUTOR_SCHEMA, effort='low', max_tokens=2000, local=True,
                               local_tokens=320)
    if not data or not data['answer'].strip():
        return None, None
    return data['answer'].strip(), provider
