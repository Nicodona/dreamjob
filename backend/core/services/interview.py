"""Interview practice. One question a day, answered in a few minutes.

The bank below holds questions that interviewers really ask for the jobs the
owner applies to: about himself, behaviour, Python, SQL, web, data, system
design, remote work and AI training, and (from practice_extra.py) data
analysis, React, Power BI, Git, cloud, servers and Python coding tasks with a
model solution. Questions he writes down after a real interview join the bank
and come back first. With a Claude key, new questions are also written for the
jobs he has applied to. Each answer gets written feedback from Claude, else
from the small model on the server, else from rules that check the answer
against the points a strong answer makes.
"""
import re

from django.utils import timezone

from ..models import Application, InterviewQuestion, Job, PracticeAnswer
from . import ai
from .practice_extra import CODING, TECH

STAR = 'Use the STAR order: the Situation, your Task, the Action you took, the Result (with a number if you have one).'

# (category, question, the points a strong answer makes, a tip)
BANK = [
    ('about_you', 'Tell me about yourself.',
     ['Who you are in one line: computer engineer, Master\'s degree, three years building real systems',
      'One proof from software: the school management system (Django, React, PostgreSQL) used every day',
      'One proof from data: Python ETL pipelines, REDCap and Power BI for tuberculosis research',
      'Why you are here: what you want next and why this role'],
     'Keep it under two minutes. Present, past, future. Do not read your resume aloud.'),
    ('about_you', 'Why do you want to leave your current job?',
     ['Say what you want to move towards, not what you run from', 'A bigger product, a stronger team, harder problems',
      'Stay kind about your current employer'],
     'Never speak badly about an employer. It is the one thing interviewers always remember.'),
    ('about_you', 'What is your biggest weakness?',
     ['A real weakness, not a hidden boast', 'What it cost you once', 'What you now do about it, as a habit'],
     'A true example: working alone for years means you had few code reviews, so you now ask for review early.'),
    ('about_you', 'Where do you see yourself in three years?',
     ['Deeper in the craft: a senior engineer others rely on', 'Tied to what this company does', 'Honest, not a speech'],
     'They ask to learn if you will stay and grow. Link your answer to their product.'),
    ('about_you', 'Why should we hire you over someone with more years of experience?',
     ['You have owned whole systems alone: database, API, front end, server, backups, users',
      'You learn fast: REDCap, Airflow and Power BI picked up on the job',
      'You explain well, because you teach'],
     'Do not apologise for three years. Talk about ownership.'),
    ('about_you', 'You are based in Cameroon. How will you work with a team in another time zone?',
     ['UTC+1: the whole European day, and the US morning', 'You write things down, so nobody waits for you',
      'Reliable internet and power, with a backup plan', 'You already support studies and servers in other towns'],
     'Answer the worry behind the question: will you be reachable and reliable?'),
    ('behaviour', 'Tell me about a time something you built broke in production. What did you do?',
     ['The situation in two sentences', 'How you found the cause', 'How you fixed it and told the users',
      'What you changed so it cannot happen again'],
     STAR),
    ('behaviour', 'Describe a time you disagreed with a colleague or a manager.',
     ['What the disagreement was about (work, not personality)', 'You listened first', 'You brought facts or a small test',
      'What was decided and that you stayed on good terms'],
     STAR),
    ('behaviour', 'Tell me about a project you are proud of.',
     ['The school management system: the problem it solved', 'What you built yourself and the hard decisions',
      'The result: report cards in minutes, not days', 'What you would do differently'],
     'Choose one project and go deep. Depth beats a list.'),
    ('behaviour', 'Tell me about a time you had to learn something new quickly.',
     ['What you had to learn and why it was urgent (REDCap, Airflow or Power BI at the laboratory)',
      'How you learned: documentation, a small test project, asking', 'How soon it was in real use'],
     STAR),
    ('behaviour', 'Describe a time you missed a deadline or made a mistake.',
     ['Own it plainly', 'What it cost', 'What you did at once', 'The habit you changed'],
     'They are testing honesty. A real mistake told calmly scores higher than a perfect story.'),
    ('behaviour', 'How do you decide what to do first when everything is urgent?',
     ['Ask who is blocked and what breaks first', 'Say no or later, with a date', 'Tell people early when something will slip'],
     'Give a real week as the example.'),
    ('behaviour', 'Tell me about a time you explained something technical to a person who is not technical.',
     ['Who they were (a principal investigator, a head teacher)', 'You started from what they needed to decide',
      'You used their words and a picture or example', 'They made the decision'],
     'Your teaching is your advantage here. Use it.'),
    ('python', 'What is the difference between a list and a tuple in Python, and when do you use each?',
     ['A list can change, a tuple cannot', 'Tuples can be dictionary keys and are a little lighter',
      'Lists for a collection that grows, tuples for a fixed record'],
     'Short and exact. Then give one example from your own code.'),
    ('python', 'Explain what a Python decorator is and give an example of one you have used.',
     ['A function that takes a function and returns a new one', 'The @ line is shorthand for f = decorator(f)',
      'Real use: login_required, permission checks, timing, caching'],
     'Django gives you good examples: @login_required, @api_view.'),
    ('python', 'How would you find and fix a slow piece of Python code?',
     ['Measure first: cProfile or timing, never guess', 'Look for work repeated in loops and database queries in loops',
      'Use the right structure (set or dict lookups), or pandas and polars for tables', 'Measure again after the change'],
     'Say "measure" before anything else.'),
    ('python', 'What are generators, and why would you use one?',
     ['A function that yields values one at a time', 'It keeps almost nothing in memory', 'Good for big files and streams, as in an ETL step'],
     'Link it to your pipelines: reading a large export row by row.'),
    ('python', 'How do you handle errors in a data pipeline so that one bad row does not stop the run?',
     ['Validate each row and set bad ones aside with the reason', 'Log what was skipped and count it',
      'Fail loudly when too many rows are bad', 'Make the run safe to repeat'],
     'This is your daily work. Describe your REDCap to SharePoint pipeline.'),
    ('python', 'pandas or polars: when would you choose one over the other?',
     ['pandas: every library speaks it, fine for small and medium data', 'polars: faster, uses all cores, lazy queries, strict types',
      'You use both, and say where'],
     'Few candidates have used both in production. You have.'),
    ('sql', 'What is the difference between INNER JOIN and LEFT JOIN?',
     ['INNER keeps only rows that match in both tables', 'LEFT keeps every row of the left table, with empty values where nothing matches',
      'An example: every student, with their payment if they have one'],
     'Draw the two tables in words with a tiny example.'),
    ('sql', 'A query is slow. How do you find out why and speed it up?',
     ['EXPLAIN ANALYZE to read the plan', 'Look for a full table scan where an index should be used',
      'Add the right index, select only needed columns, avoid a query per row', 'Check again with real data sizes'],
     'Name PostgreSQL and EXPLAIN ANALYZE.'),
    ('sql', 'Write a query to find the second highest salary in a table.',
     ['SELECT MAX(salary) below the maximum, or DENSE_RANK() = 2', 'Say what happens with ties and with one row only'],
     'Say the edge cases aloud before writing. That is what they mark.'),
    ('sql', 'What is a database transaction and why does it matter?',
     ['A group of changes that all happen or none do', 'Example: recording a fee payment and its receipt together',
      'ACID in one line each'],
     'Use a money example from the school system.'),
    ('sql', 'What is the N+1 query problem and how do you avoid it in Django?',
     ['One query for a list, then one more for each row', 'select_related for single links, prefetch_related for many',
      'Find it with the debug toolbar or query logging'],
     'A favourite Django interview question. Have a real case ready.'),
    ('web', 'Walk me through what happens when a user logs in to a Django and React application.',
     ['React sends the name and password over HTTPS', 'Django checks the password hash and returns a token or sets a session',
      'React keeps it and sends it with each request', 'The server checks it and the user\'s permissions every time'],
     'Mention hashing, HTTPS and where the token is kept.'),
    ('web', 'How do you design a REST API? What makes one good?',
     ['Nouns for resources, HTTP verbs for actions', 'Clear status codes and error messages', 'Paging, filtering, versioning',
      'Authentication and permissions on every route'],
     'Give two routes from an API you built as the example.'),
    ('web', 'How do you keep a web application secure?',
     ['Hash passwords, use HTTPS', 'Check permissions on the server, never only in the page', 'Use the ORM to stop SQL injection, escape output against XSS',
      'Keep secrets out of the code, update packages, back up'],
     'Speak from what you did: roles, audit trail, backups.'),
    ('web', 'In React, what is the difference between state and props?',
     ['Props come from the parent and are read only', 'State belongs to the component and changes over time',
      'A change in either draws the component again'],
     'One clean sentence each, then an example.'),
    ('web', 'How would you add a new feature to a live system without breaking it for users?',
     ['A branch and a review', 'Tests, and a migration that is safe to run', 'A backup first, deploy at a quiet hour, watch the logs',
      'A way back if it goes wrong'],
     'Describe your real deployment steps. Real beats ideal.'),
    ('data', 'Explain ETL. Describe a pipeline you built.',
     ['Extract, transform, load', 'Your pipeline: REDCap export, cleaning and validation in pandas or polars, load to SharePoint',
      'Scheduled with Airflow, with alerts', 'Traceable and safe to run twice'],
     'Tell it as a story with one real problem you solved.'),
    ('data', 'How do you make sure the data in a report can be trusted?',
     ['Rules at entry: required fields, ranges, branching logic', 'Checks in the pipeline, with counts in and out',
      'Reconcile against the source', 'Record every change'],
     'Clinical research is strict about this. Say so.'),
    ('data', 'A dashboard number looks wrong to a manager. What do you do?',
     ['Do not defend, check', 'Trace the number back to the source rows', 'Find if it is the data, the logic or the definition',
      'Fix, explain in plain words, add a check'],
     'Show calm and method.'),
    ('data', 'What is the difference between a data analyst, a data engineer and an analytics engineer?',
     ['Engineer: moves and stores data reliably', 'Analyst: answers questions from it', 'Analytics engineer: models clean tables between the two',
      'You have done parts of all three'],
     'Then say which one this job is and why you fit.'),
    ('system', 'How would you design a system to send report cards to 2,000 parents by WhatsApp?',
     ['A queue, not one long request', 'Limits per minute so the number is not blocked', 'Retry failures, record each result',
      'A link to the document instead of a big file'],
     'Think aloud. They mark the thinking, not the final drawing.'),
    ('system', 'How do you back up a production database, and how do you know the backup works?',
     ['Scheduled dumps, kept off the server', 'Keep several days', 'Restore one to a test database regularly: a backup you never restored is a hope'],
     'The last point is what experienced people listen for.'),
    ('system', 'Your web server is slow at 8 am every Monday. How do you investigate?',
     ['Look at what happens then: logins, a report, a scheduled job', 'Check CPU, memory, database connections and slow queries',
      'Fix the cause: cache, index, move the job, add workers', 'Add monitoring so you see it first next time'],
     'Start with questions, not with a solution.'),
    ('remote', 'How do you stay productive and visible when working remotely?',
     ['A fixed routine and clear hours', 'Write updates without being asked', 'Small pieces of work delivered often',
      'Ask early when blocked'],
     'Give your real routine.'),
    ('remote', 'Your internet or power goes down during the working day. What do you do?',
     ['A backup connection and power', 'Tell the team at once by phone data', 'Work that can be done offline, pushed later'],
     'Only say what is true for you today, then say what you are adding.'),
    ('ai_training', 'An AI model wrote this function and it runs without error. How do you judge whether it is a good answer?',
     ['Running is not correct: test normal, edge and bad inputs', 'Does it do exactly what the prompt asked?',
      'Readable, efficient enough, safe', 'Write down the reasons for your score'],
     'This is the heart of AI training work. Be systematic.'),
    ('ai_training', 'Two AI answers are both correct. How do you decide which is better?',
     ['Follow the rubric first', 'Then: fuller, clearer, safer, better explained', 'Explain the choice so another reviewer would agree'],
     'Mention that you mark national exams with a marking scheme.'),
    ('ai_training', 'The task guidelines seem to contradict each other. What do you do?',
     ['Do not guess', 'Re-read, look for the more specific rule', 'Ask in the project channel and note the case', 'Stay consistent meanwhile'],
     'They want people who ask instead of inventing.'),
    ('ai_training', 'Write a prompt that would test whether an AI model really understands recursion.',
     ['A problem where recursion is natural (a tree, nested data)', 'Ask for the base case and why it ends',
      'Ask for a trace on a small input', 'Add an input that breaks a naive answer'],
     'Good prompts ask for reasoning, not only code.'),
    ('ai_training', 'Why do you want to do AI training work, and how many hours can you give?',
     ['You already judge code against marking schemes as an examiner', 'You like explaining why an answer is right or wrong',
      'Honest hours each week, and when'],
     'Give a number of hours you can truly keep.'),
    ('close', 'Do you have any questions for us?',
     ['What would success look like in the first three months?', 'How does the team review code and share knowledge?',
      'What is the hardest problem the team has now?'],
     'Always have two questions. "No" sounds like no interest.'),
    ('close', 'What are your salary expectations?',
     ['Give a range based on the role, not on your last pay', 'Say you are open once you know the whole offer',
      'For remote roles, quote in dollars or euros a year'],
     'Say the range calmly, then stop talking.'),
]


def _all_questions():
    """(category, text, points, tip, solution) for every question the app ships with."""
    rows = [(category, text, points, tip, '') for category, text, points, tip in BANK + TECH]
    for task in CODING:
        solution = task['solution'].rstrip() + '\n\n# Check it: these lines should run without an error.\n' + task['tests'].rstrip() + '\n'
        rows.append(('coding', task['question'], task['points'], task['tip'], solution))
    return rows


def load_bank():
    """Add the bank questions that are not in the table yet. A coding task also
    gets its model solution when it has none."""
    known = dict(InterviewQuestion.objects.filter(source=InterviewQuestion.BANK).values_list('text', 'id'))
    fresh = []
    for category, text, points, tip, solution in _all_questions():
        if text not in known:
            fresh.append(InterviewQuestion(category=category, text=text, good_answer=points, tip=tip, solution=solution))
        elif solution:
            InterviewQuestion.objects.filter(pk=known[text], solution='').update(solution=solution)
    InterviewQuestion.objects.bulk_create(fresh)
    return len(fresh)


def _wanted_categories():
    """Which kinds of question matter now, from the applications in hand."""
    tracks = list(Application.objects.exclude(stage__in=Application.CLOSED).values_list('track', flat=True))
    # The stories (about you, behaviour) come back most often; the stack questions take turns.
    order = ['about_you', 'python', 'behaviour', 'coding', 'sql', 'analysis', 'about_you', 'react', 'web',
             'behaviour', 'data', 'powerbi', 'git', 'about_you', 'servers', 'cloud', 'behaviour', 'system',
             'remote', 'close']
    if Job.AI_TRAINING in tracks or not tracks:
        order.insert(2, 'ai_training')
    return order


def next_question(today=None):
    """The question for today: real interview questions the owner logged come
    first, then the kinds his applications need, least practised first."""
    today = today or timezone.localdate()
    pool = InterviewQuestion.objects.exclude(rating=-1)
    real = pool.filter(source=InterviewQuestion.REAL, times_asked=0).order_by('created_at').first()
    if real:
        return real
    categories = _wanted_categories()
    # Walk the categories day by day so each week covers all of them.
    start = today.toordinal() % len(categories)
    for offset in range(len(categories)):
        category = categories[(start + offset) % len(categories)]
        question = pool.filter(category=category).order_by('times_asked', 'last_asked', 'id').first()
        if question:
            return question
    return pool.order_by('times_asked', 'id').first()


_WORDS = re.compile(r"[a-z][a-z+#']{2,}")
_FILLER = {'the', 'and', 'for', 'with', 'that', 'this', 'you', 'your', 'from', 'are', 'was', 'not', 'one', 'have',
           'has', 'what', 'when', 'how', 'why', 'say', 'then', 'who', 'each', 'out', 'use', 'can', 'its', 'they'}


def rule_feedback(question, answer):
    """Feedback without AI: is the answer long enough, does it use a real
    example, and which points of a strong answer does it touch?"""
    if question.category == 'coding':
        return rule_code_feedback(question, answer)
    low = answer.lower()
    words = len(answer.split())
    touched, missed = [], []
    for point in question.good_answer or []:
        keys = {w for w in _WORDS.findall(point.lower()) if w not in _FILLER}
        hits = sum(1 for key in keys if key in low)
        (touched if keys and hits >= max(1, len(keys) // 4) else missed).append(point)
    good, improve = [], []
    if touched:
        good.append('You covered: ' + '; '.join(touched[:3]) + '.')
    example = any(mark in low for mark in (' i built', ' i designed', ' i fixed', ' i led', ' when i ', ' at chpr', ' at ccec',
                                           'for example', ' i wrote', ' i set up', ' i found', ' we '))
    if example:
        good.append('You spoke from your own experience, which is what interviewers remember.')
    else:
        improve.append('Add one real example from your work. "At CCEC I ..." is stronger than a general statement.')
    number = bool(re.search(r'\d', answer))
    if question.category == 'behaviour' and not number:
        improve.append('End with the result, and a number if you have one (days saved, students, records).')
    if words < 45:
        improve.append('Too short to convince. Aim for 80 to 150 words, about a minute of speech.')
    elif words > 260:
        improve.append('Too long. Cut it to the three strongest points, about 150 words.')
    else:
        good.append('The length is right for a spoken answer.')
    if missed:
        improve.append('A strong answer also says: ' + '; '.join(missed[:3]) + '.')
    total = max(1, len(question.good_answer or []))
    score = round(3 + 4 * len(touched) / total + (1.5 if example else 0) + (1 if 45 <= words <= 260 else 0)
                  + (0.5 if number else 0))
    return {'score': max(1, min(10, score)), 'good': good, 'improve': improve,
            'better': '', 'points': question.good_answer or []}


def rule_code_feedback(question, answer):
    """Feedback on code without AI. The code is never run on the server: it
    checks the function name, a return, and the points of a strong answer."""
    name = re.search(r'\b(?:function|class)\s+([A-Za-z_]\w*)', question.text)
    if not name:
        name = re.search(r'\b([a-z_]\w*)\(', question.text)
    wanted = name.group(1) if name else ''
    low = answer.lower()
    good, improve = [], []
    defines = bool(wanted) and bool(re.search(rf'\b(def|class)\s+{re.escape(wanted)}\b', answer))
    if defines:
        good.append(f'You wrote {wanted} with the name the task asked for.')
    elif wanted:
        improve.append(f'Name it {wanted}, as the task says: interviewers and their tests call that name.')
    if defines and 'return' not in low and 'yield' not in low:
        improve.append('Your function never returns anything, so it gives back None.')
    touched, missed = [], []
    for point in question.good_answer or []:
        keys = {w for w in _WORDS.findall(point.lower()) if w not in _FILLER}
        hits = sum(1 for key in keys if key in low)
        (touched if keys and hits >= max(1, len(keys) // 3) else missed).append(point)
    if touched:
        good.append('It looks like you handled: ' + '; '.join(touched[:2]) + '.')
    if missed:
        improve.append('Check these too: ' + '; '.join(missed[:3]) + '.')
    improve.append('Run your code with the "Check it" lines under the model solution. That is the real test.')
    total = max(1, len(question.good_answer or []))
    score = round(2 + (3 if defines else 0) + 4 * len(touched) / total)
    return {'score': max(1, min(9, score)), 'good': good, 'improve': improve[:3], 'better': '',
            'points': question.good_answer or []}


FEEDBACK_SCHEMA = ai.obj({'score': ai.INT, 'good': ai.STRS, 'improve': ai.STRS, 'better': ai.STR})
# The small model judges first and scores last, and writes no "stronger version":
# that halves its time on this server, and its rewrites added things he never said.
# It says first whether the answer answers the question at all: without that it
# gave 6 of 10, with praise, to an answer about JOINs under a question on transactions.
ANSWERS_IT = {'type': 'string', 'enum': ['yes', 'partly', 'no']}
LOCAL_FEEDBACK_SCHEMA = ai.obj({'answers_it': ANSWERS_IT, 'good': ai.STRS, 'improve': ai.STRS, 'score': ai.INT})
# The highest score the small model may give when the answer misses the question.
LOCAL_CAP = {'no': 3, 'partly': 6}


def _local_feedback_prompt(question, answer):
    """A short prompt for the small model on the server. Never for code: tried on
    2026-12-09, it told correct code it lost the order and gave buggy code 6 of 10."""
    return (
        'Judge this practice interview answer like a fair, experienced interviewer.\n\n'
        f'QUESTION ({question.category}): {question.text}\n\n'
        'POINTS A STRONG ANSWER MAKES:\n- ' + '\n- '.join(question.good_answer or ['(none listed)']) +
        f'\n\nHIS ANSWER:\n{answer}\n\n'
        'Write to him as "you". Return JSON. answers_it: does his answer actually answer THIS question? yes, partly, '
        'or no (an answer about another topic is no). good: 1 to 3 short, specific things you did well. improve: 1 to 3 '
        'short, specific things to change, most important first. If the answer says something the points above '
        'contradict, say so plainly as the first item of improve, in the words of the points. Do not correct anything '
        'the points do not cover. Then score from 1 to 10 (7 means it would pass a real interview, 3 or less if it does '
        'not answer the question).')


def give_feedback(question, answer, profile):
    """Score one practice answer. Returns (feedback dict, by): by is 'ai' for
    Claude, 'local' for the small model on the server, 'template' for rules."""
    base = rule_feedback(question, answer)
    reference = (f'A CORRECT SOLUTION, FOR REFERENCE (do not paste it as his):\n{question.solution}\n\n'
                 if question.solution else '')
    prompt = (
        f'He is practising interview questions. Judge this answer as a fair, experienced interviewer would.\n\n'
        f'QUESTION ({question.category}): {question.text}\n\nHIS ANSWER:\n{answer}\n\n'
        f'POINTS A STRONG ANSWER MAKES:\n- ' + '\n- '.join(question.good_answer or ['(none listed)']) + '\n\n'
        + reference +
        f'HIS PROFILE (for facts):\n{ai.profile_text(profile, short=True)}\n\n'
        'Return: score from 1 to 10 (7 means it would pass a real interview); good: 1 to 3 specific things he did well; '
        'improve: 1 to 3 specific things to change, most important first; better: a stronger version of HIS answer in his '
        'own voice, 90 to 150 words, using only facts from his answer and his profile. If his answer is technically wrong, '
        'say so plainly in improve and correct it in better.')
    data, provider = ai.answer('feedback', prompt, FEEDBACK_SCHEMA, effort='low', max_tokens=4000,
                               local=question.category != 'coding',
                               local_prompt=_local_feedback_prompt(question, answer), local_tokens=350,
                               local_schema=LOCAL_FEEDBACK_SCHEMA)
    if not data:
        return base, 'template'
    good = [g.strip() for g in data['good'] if g.strip()][:3]
    improve = [g.strip() for g in data['improve'] if g.strip()][:3]
    if not good and not improve:
        return base, 'template'
    score = max(1, min(10, int(data['score'])))
    fit = data.get('answers_it') if provider == 'local' else 'yes'
    if fit in LOCAL_CAP:
        score = min(score, LOCAL_CAP[fit])
    if fit == 'no':
        # Praise for an answer to another question only misleads him.
        good = []
        improve = ['This answer does not answer the question yet. Read it again and answer exactly what it asks: '
                   'the points below are what a strong answer says.'] + improve[:2]
    return {'score': score, 'good': good, 'improve': improve,
            'better': (data.get('better') or '').strip(), 'points': question.good_answer or []}, ('ai' if provider == 'claude' else 'local')


QUESTIONS_SCHEMA = ai.obj({'questions': {'type': 'array', 'items': ai.obj({
    'text': ai.STR, 'category': {'type': 'string', 'enum': ['about_you', 'behaviour', 'python', 'sql', 'web', 'data',
                                                             'system', 'remote', 'ai_training', 'close', 'analysis',
                                                             'react', 'powerbi', 'git', 'cloud', 'servers']},
    'good_answer': ai.STRS, 'tip': ai.STR})}})


def questions_for(application, profile, count=5):
    """With Claude: questions this employer is likely to ask for this job."""
    job = application.job
    advert = (job.description if job else '')[:4000]
    prompt = (
        f'He has applied for: {application.title} at {application.company}.\nADVERT:\n{advert or "(not given)"}\n\n'
        f'HIS PROFILE:\n{ai.profile_text(profile, short=True)}\n\n'
        f'Write the {count} interview questions he is most likely to be asked for THIS job, the way a real interviewer '
        'would say them: at least two technical ones from the advert\'s own stack, and one about the gap between his '
        'experience and what they ask. For each: good_answer is 3 or 4 short points a strong answer makes (using his real '
        'experience where it fits), tip is one line of advice.')
    data = ai.ask('questions', prompt, QUESTIONS_SCHEMA, effort='low', max_tokens=5000)
    if not data:
        return 0
    made = 0
    for row in data['questions'][:count]:
        if InterviewQuestion.objects.filter(text=row['text']).exists():
            continue
        InterviewQuestion.objects.create(text=row['text'], category=row['category'], source=InterviewQuestion.AI,
                                         application=application, asked_by=application.company,
                                         good_answer=row['good_answer'][:5], tip=row['tip'][:300])
        made += 1
    return made


def save_answer(question, answer, seconds, profile):
    feedback, by = give_feedback(question, answer, profile)
    row = PracticeAnswer.objects.create(question=question, answer=answer, seconds=seconds or 0,
                                        score=feedback['score'], feedback=feedback, feedback_by=by)
    question.times_asked += 1
    question.last_asked = timezone.localdate()
    question.save(update_fields=['times_asked', 'last_asked'])
    return row
