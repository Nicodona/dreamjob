"""Check skill track modules against the rules in __init__.py.

    python -m core.services.skill_content.check            every track
    python -m core.services.skill_content.check python git  some tracks
Exit code 1 when a rule is broken.
"""
import importlib
import re
import sys

from . import TRACK_KEYS

LANGS = {'python', 'sql', 'bash', 'js', 'dax', 'm', 'yaml', 'nginx', 'caddy', 'json', 'text'}
LEVELS = ['Basics', 'Basics', 'Working', 'Working', 'Interview']
DASHES = re.compile(r'[‒–—―]| -- ')


def prose_problems(where, text):
    out = []
    if not isinstance(text, str) or not text.strip():
        return [f'{where}: empty or not text']
    if DASHES.search(text):
        out.append(f'{where}: long dash or " -- " in "{text[:60]}"')
    if text != text.strip():
        out.append(f'{where}: spaces at the start or end')
    return out


def check_track(key):
    problems = []
    try:
        track = importlib.import_module(f'{__package__}.{key}').TRACK
    except ModuleNotFoundError:
        return [f'{key}: no module']
    if track.get('key') != key:
        problems.append(f'{key}: TRACK key is {track.get("key")!r}')
    for field in ('name', 'blurb'):
        problems += prose_problems(f'{key}.{field}', track.get(field))
    lessons = track.get('lessons') or []
    if len(lessons) != 5:
        problems.append(f'{key}: {len(lessons)} lessons, want 5')
    titles = set()
    for n, lesson in enumerate(lessons, start=1):
        at = f'{key} lesson {n}'
        if lesson.get('level') != LEVELS[min(n, 5) - 1]:
            problems.append(f'{at}: level {lesson.get("level")!r}, want {LEVELS[min(n, 5) - 1]!r}')
        for field in ('title', 'goal'):
            problems += prose_problems(f'{at} {field}', lesson.get(field))
        if len(lesson.get('title', '')) > 60:
            problems.append(f'{at}: title longer than 60 characters')
        if lesson.get('title') in titles:
            problems.append(f'{at}: title used twice')
        titles.add(lesson.get('title'))
        points = lesson.get('points') or []
        if not 3 <= len(points) <= 5:
            problems.append(f'{at}: {len(points)} points, want 3 to 5')
        for i, point in enumerate(points, start=1):
            problems += prose_problems(f'{at} point {i}', point)
            if isinstance(point, str) and len(point) > 220:
                problems.append(f'{at} point {i}: longer than 220 characters')
        ex = lesson.get('example') or {}
        if ex.get('lang') not in LANGS:
            problems.append(f'{at}: example lang {ex.get("lang")!r}')
        code = ex.get('code') or ''
        if not code.strip():
            problems.append(f'{at}: example has no code')
        if code.count('\n') + 1 > 18:
            problems.append(f'{at}: example longer than 18 lines')
        if re.search(r'[‒–—―]', code):
            problems.append(f'{at}: long dash inside the example code')
        if ex.get('lang') == 'python':
            try:
                compile(code, at, 'exec')
            except SyntaxError as exc:
                problems.append(f'{at}: Python example does not compile: {exc}')
        problems += prose_problems(f'{at} example note', ex.get('note'))
        quiz = lesson.get('quiz') or []
        if len(quiz) != 3:
            problems.append(f'{at}: {len(quiz)} quiz questions, want 3')
        for i, item in enumerate(quiz, start=1):
            qat = f'{at} quiz {i}'
            problems += prose_problems(f'{qat} q', item.get('q'))
            problems += prose_problems(f'{qat} why', item.get('why'))
            options = item.get('options') or []
            if not 3 <= len(options) <= 4:
                problems.append(f'{qat}: {len(options)} options, want 3 or 4')
            if len(set(options)) != len(options):
                problems.append(f'{qat}: the same option twice')
            for option in options:
                if not isinstance(option, str) or not option.strip() or re.search(r'[‒–—―]', option):
                    problems.append(f'{qat}: bad option {option!r}')
            if not isinstance(item.get('answer'), int) or not 0 <= item['answer'] < len(options):
                problems.append(f'{qat}: answer {item.get("answer")!r} is not an option index')
    return problems


def main(keys):
    keys = keys or TRACK_KEYS
    total = 0
    for key in keys:
        problems = check_track(key)
        total += len(problems)
        print(f'{key}: ' + ('ok' if not problems else f'{len(problems)} problems'))
        for p in problems:
            print('   ', p)
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
