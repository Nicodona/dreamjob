"""Skill lessons: the owner's own stack, five short lessons per track.

Each track is one module in this package with a TRACK dict:

    TRACK = {
        'key': 'python',                      # short id, also the module name
        'name': 'Python',                     # shown in the app
        'blurb': 'One plain sentence: why this matters for his jobs.',
        'lessons': [                          # 5 lessons, basics first, interview ready last
            {
                'level': 'Basics',            # Basics (1 and 2), Working (3 and 4), Interview (5)
                'title': 'Lists, tuples, sets and dicts',          # at most 60 characters
                'goal': 'Pick the right container and say why.',   # one sentence
                'points': [                   # 3 to 5 lines, one idea each, at most 220 characters
                    'A list keeps order and can change. Use it for a sequence you add to.',
                ],
                'example': {                  # one short example, at most 18 lines of code
                    'lang': 'python',         # python, sql, bash, js, dax, m, yaml, nginx, caddy, json, text
                    'code': 'scores = [12, 15]\\nscores.append(9)',
                    'note': 'What the example shows, in one sentence.',
                },
                'quiz': [                     # exactly 3 questions
                    {'q': 'Which keeps only one copy of each value?',
                     'options': ['list', 'set', 'tuple'],          # 3 or 4 options
                     'answer': 1,                                  # index of the right option
                     'why': 'A set drops repeated values.'},       # one or two short sentences
                ],
            },
        ],
    }

Rules for every text: plain English, short sentences, no long dashes (no em or
en dash, no " -- " used as a dash; command flags like --force are fine), facts
that are true today, no filler. `check.py` tests a module against these rules.
"""
import importlib

# The order tracks are shown in, and taken in for the daily lesson.
TRACK_KEYS = ['python', 'data', 'sql', 'django', 'react', 'powerbi', 'git', 'linux', 'docker',
              'nginx', 'caddy', 'aws', 'digitalocean']


def all_tracks():
    """Every track module that exists, in TRACK_KEYS order."""
    tracks = []
    for key in TRACK_KEYS:
        try:
            module = importlib.import_module(f'{__name__}.{key}')
        except ModuleNotFoundError:
            continue
        tracks.append(module.TRACK)
    return tracks
