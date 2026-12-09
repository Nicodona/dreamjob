"""How a job is judged against the owner's resume.

Each job gets a score from 0 to 100, a plain list of reasons, the skills it
asks for that the resume does not show, a view on whether someone living in
Cameroon can apply, and one of five lists (tracks):

- fit          the resume already matches
- stretch      close enough to grow into
- high_pay     pays well and is within reach
- travel       on site abroad, with visa or relocation help
- ai_training  AI training and expert review work

The scoring also learns: when the owner saves, skips, applies or gets an
interview, the words of that job gain or lose a few points for next week
(`learn`). Nothing here calls a network.
"""
import re

from ..models import Job
from .profile_seed import GAP_WORDS, SKILL_WEIGHTS

HIGH_PAY_USD = 80000

ROLE_WORDS = {
    # words in a title, and what they are worth
    'software engineer': 22, 'software developer': 22, 'full stack': 24, 'full-stack': 24, 'fullstack': 24,
    'backend': 22, 'back-end': 22, 'back end': 22, 'python': 26, 'django': 28, 'data engineer': 24,
    'analytics engineer': 20, 'data analyst': 20, 'bi developer': 20, 'business intelligence': 18,
    'power bi': 22, 'react': 18, 'react native': 20, 'web developer': 20, 'javascript': 14,
    'automation': 16, 'clinical data': 26, 'data manager': 22, 'redcap': 30, 'etl': 20,
    'developer': 10, 'engineer': 8, 'programmer': 12, 'mobile developer': 14, 'node': 10,
    'it support': 10, 'system administrator': 14, 'sysadmin': 14, 'devops': 8, 'data': 6,
    'technical support engineer': 12, 'support engineer': 10, 'integration': 10, 'implementation': 8,
    'instructor': 8, 'teacher': 6, 'technical writer': 10, 'qa engineer': 8, 'test engineer': 6,
}
AI_TRAINING_WORDS = (
    'ai trainer', 'ai training', 'ai tutor', 'llm trainer', 'model trainer', 'data annotation', 'annotator',
    'ai evaluator', 'code reviewer', 'ai rater', 'prompt engineer', 'rlhf', 'model evaluation',
    'llm evaluation', 'training ai', 'coding expert', 'ai code', 'code evaluator', 'ai data trainer',
)
AI_TRAINING_COMPANIES = ('alignerr', 'outlier', 'dataannotation', 'mercor', 'mindrift', 'invisible tech',
                         'micro1', 'toloka', 'appen', 'oneforma', 'labelbox', 'scale ai', 'turing')
# Titles far above three years of experience, or a different trade.
TOO_SENIOR = ('staff ', 'principal', 'director', 'vp ', 'vice president', 'head of', 'chief', 'distinguished', 'architect')
SENIOR = ('senior', 'sr.', 'sr ', 'lead ', 'manager')
JUNIOR = ('junior', 'jr.', 'jr ', 'entry level', 'entry-level', 'graduate', 'associate', 'mid-level', 'mid level', 'intern')
OTHER_TRADES = ('sales', 'account executive', 'marketing', 'recruiter', 'nurse', 'physician', 'lawyer', 'attorney',
                'accountant', 'designer', 'copywriter', 'customer success', 'paralegal', 'therapist', 'seo',
                'social media', 'bookkeeper', 'underwriter', 'pharmacist', 'electrician', 'driver', 'chef')

# Who may apply, read from the advert's location line and text.
OPEN_PLACES = ('worldwide', 'anywhere', 'global', 'international', 'africa', 'emea', 'cameroon', 'all countries',
               'any location', 'remote - any', 'work from anywhere')
# Regions and time zones that Cameroon (UTC+1) sits in or beside. A single
# country is different: it nearly always means you must live there.
NEAR_PLACES = ('europe', 'eu', 'cet', 'utc+1', 'utc +1', 'gmt+1', 'european', 'middle east', 'mena',
               'nigeria', 'south africa', 'kenya', 'ghana', 'time zone', 'timezone')
CLOSED_PHRASES = (
    'us only', 'usa only', 'united states only', 'u.s. only', 'us-based', 'u.s.-based', 'us based',
    'must be located in the us', 'must reside in the us', 'must be based in the us', 'authorized to work in the u',
    'authorised to work in the u', 'work authorization in the u', 'us citizen', 'u.s. citizen', 'green card',
    'security clearance', 'canada only', 'uk only', 'must be based in the uk', 'right to work in the uk',
    'eu only', 'must be located in canada', 'latam only', 'latin america only', 'india only', 'australia only',
    'no visa sponsorship', 'unable to sponsor', 'not able to sponsor', 'cannot sponsor', 'do not sponsor',
    'does not offer visa sponsorship', 'candidates based in', 'must be based in', 'must live in', 'must reside in',
    'residents only', 'only for candidates in',
)
CLOSED_PLACES = ('united states', 'usa', 'us', 'canada', 'north america', 'americas', 'latam', 'latin america',
                 'india', 'australia', 'apac', 'asia', 'brazil', 'mexico', 'philippines', 'japan', 'new zealand',
                 'us only', 'canada only', 'uk only', 'argentina', 'colombia', 'china', 'singapore')
# Countries and regions that, in a job title such as "Engineer (Colombia)",
# mean the job is for people living there.
TITLE_PLACES = ('turkey', 'colombia', 'brazil', 'mexico', 'argentina', 'chile', 'peru', 'india', 'pakistan',
                'philippines', 'vietnam', 'indonesia', 'japan', 'china', 'korea', 'singapore', 'malaysia',
                'thailand', 'australia', 'new zealand', 'canada', 'usa', 'us', 'united states', 'uk',
                'united kingdom', 'ireland', 'germany', 'france', 'spain', 'portugal', 'italy', 'poland',
                'romania', 'ukraine', 'netherlands', 'sweden', 'norway', 'denmark', 'finland', 'greece',
                'hungary', 'czech republic', 'bulgaria', 'serbia', 'croatia', 'egypt', 'kenya', 'nigeria',
                'south africa', 'ghana', 'morocco', 'israel', 'uae', 'saudi arabia', 'latam', 'emea', 'apac',
                'europe', 'north america', 'americas', 'asia', 'eu', 'costa rica', 'uruguay', 'ecuador')
# A job that needs another language than English or French.
OTHER_LANGUAGES = ('arabic', 'german', 'deutsch', 'spanish', 'portuguese', 'italian', 'dutch', 'japanese', 'chinese',
                   'mandarin', 'korean', 'turkish', 'polish', 'russian', 'hindi', 'swedish', 'hebrew', 'thai',
                   'vietnamese', 'indonesian', 'ukrainian', 'czech', 'danish', 'norwegian', 'finnish', 'greek')
_GERMAN = (' und ', ' wir ', ' mit ', ' für ', ' der ', ' die ', ' das ', ' sie ', ' ist ', ' deine ', ' unser')

VISA_PHRASES = ('visa sponsorship', 'sponsor your visa', 'sponsor visa', 'relocation package', 'relocation support',
                'relocation assistance', 'help with relocation', 'we sponsor', 'visa support', 'blue card',
                'relocation bonus', 'visa and relocation')

_WORD = re.compile(r"[a-z][a-z+#.\-]{1,}")


def _has(text, phrase):
    """`phrase` as whole words in lower case `text`."""
    return re.search(r'(?<![a-z0-9])' + re.escape(phrase) + r'(?![a-z0-9])', text) is not None


def region(job):
    """('yes' | 'maybe' | 'no', a short note) for someone living in Cameroon."""
    place = f" {(job.get('location') or '').lower()} "
    text = (job.get('description') or '').lower()
    title = (job.get('title') or '').lower()
    if sum(text.count(word) for word in _GERMAN) >= 12:
        return Job.REGION_NO, 'The advert is written in German.'
    for language in OTHER_LANGUAGES:
        if _has(title, language) or f'fluent in {language}' in text or f'native {language}' in text \
                or f'{language} speaking' in text or f'{language}-speaking' in text:
            return Job.REGION_NO, f'It needs {language.title()}.'
    if not job.get('remote', True):
        if 'candidates based in' in title or 'based in the' in title:
            return Job.REGION_NO, 'The title says it is for people who already live there.'
        if job.get('visa_help') or any(p in text for p in VISA_PHRASES):
            return Job.REGION_YES, 'On site, and they say they help with the visa or the move.'
        return Job.REGION_MAYBE, 'On site abroad. The advert does not mention visa help: ask before applying.'
    for phrase in CLOSED_PHRASES:
        if phrase in text or phrase in place or phrase in title:
            return Job.REGION_NO, f'The advert says "{phrase}".'
    parts = [p.strip() for p in re.split(r'[,;/|]| and | or ', place) if p.strip()]
    if 'cameroon' in place:
        return Job.REGION_YES, 'Cameroon is on their list of countries.'
    if len(parts) >= 8:
        return Job.REGION_NO, 'The advert lists the countries it accepts and Cameroon is not among them.'
    # "Engineer (Colombia)" or "Developer - Brazil": the title names where you must live.
    named = [c for c in TITLE_PLACES
             if re.search(r'[(\-–,|:]\s*(?:remote\s*)?(?:in\s+)?' + re.escape(c) + r'\s*(?:only|based|remote)?\s*[)]?\s*$', title)]
    if named:
        place_name = named[0].upper() if len(named[0]) <= 3 else named[0].title()
        if named[0] in ('europe', 'emea', 'eu'):
            return Job.REGION_MAYBE, 'For Europe or nearby time zones. Your UTC+1 hours fit: ask if Cameroon is accepted.'
        return Job.REGION_NO, f'The title says it is for people in {place_name}.'
    if 'emea' in place or 'africa' in place:
        return Job.REGION_YES, 'For Europe, the Middle East and Africa, which includes Cameroon.'
    if any(p in place for p in OPEN_PLACES):
        return Job.REGION_YES, 'Open to people anywhere.'
    near = [p for p in parts if any(_has(p, n.strip()) for n in NEAR_PLACES)]
    if near:
        return Job.REGION_MAYBE, 'For Europe or nearby time zones. Your UTC+1 hours fit: ask if Cameroon is accepted.'
    plain = [p for p in parts if p not in ('remote', 'remote only', 'fully remote', 'hybrid', 'flexible')]
    if not plain:
        return Job.REGION_MAYBE, 'Remote, with no country named. Check the advert.'
    return Job.REGION_NO, f"For people in {(job.get('location') or '').strip()[:60]}."


def _years_asked(text):
    found = [int(n) for n in re.findall(r'(\d{1,2})\s*\+?\s*(?:years|yrs)', text)]
    found = [n for n in found if 1 <= n <= 20]
    return max(found) if found else None


def judge(job, learned=None):
    """Score one job (a plain dict from sources.py). Returns the fields to save."""
    learned = learned or {}
    title = f" {job['title'].lower()} "
    text = f"{title} {' '.join(job.get('tags') or [])} {(job.get('description') or '').lower()}"
    company = (job.get('company') or '').lower()
    reasons, points = [], 0

    remote = job.get('remote', True)
    ai_training = bool(job.get('is_platform')) or (remote and (
        any(w in title for w in AI_TRAINING_WORDS)
        or any(c in company for c in AI_TRAINING_COMPANIES) and any(w in text for w in AI_TRAINING_WORDS)
        and any(_has(title, w) for w in ('ai', 'llm', 'code', 'coding', 'software', 'python', 'data', 'developer', 'engineer'))))

    # 1. The title: is this the kind of work the owner does?
    role_hits = sorted(((worth, word) for word, worth in ROLE_WORDS.items() if _has(title, word)), reverse=True)
    if role_hits:
        points += min(34, role_hits[0][0] + 3 * (len(role_hits) - 1))
        reasons.append(f'The title matches your work ({role_hits[0][1]}).')
    if job.get('is_platform'):
        # Standing sign up pages. Alignerr first: the owner asked for it and has a resume written for it.
        points = 80 if 'alignerr' in company else 48
        reasons.append('AI training work: your teaching and exam marking are what they look for.')
        reasons.append('A sign up page that stays open: apply once, pass their tests, then take paid tasks.')
    elif ai_training:
        points = max(points, 34)
        reasons.append('AI training work: your teaching and exam marking are what they look for.')
    if any(_has(title, t) for t in OTHER_TRADES) and not role_hits:
        points -= 25

    # 2. Skills named in the advert that are on the resume.
    hits = sorted(((worth, word) for word, worth in SKILL_WEIGHTS.items() if _has(text, word)), reverse=True)
    seen, skill_points, shown = set(), 0, []
    if job.get('is_platform'):
        hits = []
    for worth, word in hits:
        # "full-stack", "fullstack" and "full stack" are one skill; so are "node" and "node.js".
        root = re.sub(r'[^a-z0-9+#]', '', word).rstrip('s')
        if any(root in known or known in root for known in seen):
            continue
        seen.add(root)
        skill_points += worth
        if len(shown) < 6:
            shown.append(word)
    points += min(46, int(skill_points * 0.9))
    if shown:
        reasons.append('It asks for skills you have: ' + ', '.join(shown) + '.')

    # 3. Level.
    senior = False
    years = _years_asked(text)
    if any(t in title for t in TOO_SENIOR):
        points -= 22
        reasons.append('The title is far above three years of experience.')
    elif any(s in title for s in SENIOR):
        points -= 10
        senior = True
        reasons.append('A senior title: a stretch at three years. Apply when the stack matches closely.')
    elif any(j in title for j in JUNIOR):
        points += 6
        reasons.append('The level suits you.')
    if years and years >= 8:
        points -= 14
    elif years and years >= 6:
        points -= 7
    elif years and years <= 3:
        points += 5

    # 4. Pay and place.
    where, note = region(job)
    if job.get('is_platform'):
        where, note = Job.REGION_MAYBE, 'Check on their site that they accept people in Cameroon before you take the tests.'
    usd = job.get('salary_usd')
    if usd and usd >= HIGH_PAY_USD:
        points += 6
        reasons.append(f"It pays well ({job.get('salary_text')}).")
    elif usd:
        points += 3
    if where == Job.REGION_YES:
        points += 8
    elif where == Job.REGION_NO:
        points -= 30
    travel = (not remote) and where != Job.REGION_NO
    if travel and where == Job.REGION_YES:
        reasons.append('A job abroad with visa or relocation help.')
    elif travel:
        points -= 10
        reasons.append('A job abroad. Ask about the visa before you apply.')

    # 5. What the owner's own choices have taught the search.
    lift = sum(v for word, v in learned.items() if _has(text if ' ' in word else title, word))
    lift = max(-15, min(15, lift))
    if lift >= 4:
        reasons.append('It looks like jobs you saved or applied to before.')
    points += lift

    score = max(0, min(100, int(points)))
    gaps = [w for w in GAP_WORDS if _has(text, w)][:6]

    if ai_training:
        track = Job.AI_TRAINING
    elif travel:
        track = Job.TRAVEL
    elif usd and usd >= HIGH_PAY_USD and score >= 45:
        track = Job.HIGH_PAY
    elif score >= 62 and not senior:
        track = Job.FIT
    else:
        track = Job.STRETCH
    return {'score': score, 'track': track, 'region': where, 'region_note': note,
            'reasons': reasons[:5], 'gaps': gaps,
            'rank': chance_and_pay(score, where, usd, senior, travel, bool(job.get('is_platform')))}


def chance_and_pay(score, where, usd, senior, travel, platform):
    """One number for "how likely is he to get it, and how well does it pay".
    The week's five are the jobs with the highest numbers.

    The match score is the base. Jobs clearly open to Cameroon gain, jobs that
    only might be lose a little. A senior title and a move abroad (a visa is
    never sure) lower the chance. Pay adds up to 15 points: nothing below
    USD 40,000 a year, the full 15 from USD 160,000."""
    points = score
    points += 10 if where == Job.REGION_YES else -6
    if senior:
        points -= 8
    if travel:
        points -= 10
    if usd:
        points += max(0, min(15, (usd - 40000) / 8000))
    if platform:
        points -= 12   # a sign up page is a side income, not the job itself
    return max(0, min(130, int(round(points))))


def chance_label(rank):
    return 'High chance' if rank >= 88 else 'Good chance' if rank >= 72 else 'Fair chance'


# How many of each list the owner sees in a week, and the least score for each.
KEEP = {Job.FIT: (10, 62), Job.STRETCH: (6, 45), Job.HIGH_PAY: (6, 45), Job.TRAVEL: (6, 38), Job.AI_TRAINING: (5, 0)}


def choose_week(judged, want=5):
    """From judged jobs ([(job dict, verdict)]) keep the week's short lists and
    mark the few to apply to first. Returns [(job, verdict, picked)]."""
    kept = []
    for track, (limit, least) in KEEP.items():
        rows = [(j, v) for j, v in judged
                if v['track'] == track and v['score'] >= least and v['region'] != Job.REGION_NO]
        # One advert per company and list, so the week is not ten jobs at one firm.
        rows.sort(key=lambda r: (-r[1]['score'], r[0].get('company', '')))
        firms, chosen, adverts = set(), [], 0
        for job, verdict in rows:
            firm = (job.get('company') or job['title']).lower()
            if firm in firms:
                continue
            # The sign up platforms always stay on the list; `limit` counts adverts only.
            if not job.get('is_platform'):
                if adverts >= limit:
                    continue
                adverts += 1
            firms.add(firm)
            chosen.append((job, verdict))
        kept.extend(chosen)

    # The week's five: the best chance of getting the job together with the
    # best pay (`rank`), whatever list the job is on. One company once.
    best = sorted(kept, key=lambda r: (-r[1]['rank'], -r[1]['score']))
    picked, firms = [], set()
    for job, _verdict in best:
        if len(picked) >= want:
            break
        firm = (job.get('company') or job['title']).lower()
        if firm in firms:
            continue
        firms.add(firm)
        picked.append(id(job))
    return [(job, verdict, id(job) in picked) for job, verdict in kept]


# What each of the owner's actions teaches the search about a job's words.
LESSONS = {'saved': 1.0, 'started': 1.5, 'applied': 2.0, 'interview': 3.0, 'offer': 4.0,
           'skipped': -1.0, 'not_my_field': -3.0, 'too_senior': -1.5, 'low_pay': -0.5, 'rejected': 0.0}
_STOP = {'and', 'the', 'for', 'with', 'remote', 'senior', 'junior', 'engineer', 'developer', 'of', 'in', 'to',
         'at', 'a', 'an', 'sr', 'jr', 'ii', 'iii', 'lead', 'full', 'time', 'part', 'contract', 'm', 'f', 'd', 'w'}


def learn(learned, job, what):
    """Return `learned` after the owner did `what` with `job` (a Job row)."""
    step = LESSONS.get(what, 0)
    if not step:
        return learned
    learned = dict(learned or {})
    words = {w for w in _WORD.findall(job.title.lower()) if w not in _STOP and len(w) > 2}
    words |= {t for t in (job.tags or []) if 2 < len(t) < 25 and t not in _STOP}
    for word in list(words)[:12]:
        value = max(-6.0, min(6.0, learned.get(word, 0) + step))
        if abs(value) < 0.01:
            learned.pop(word, None)
        else:
            learned[word] = round(value, 2)
    # Keep the strongest 150 so the list cannot grow without end.
    strongest = sorted(learned.items(), key=lambda kv: -abs(kv[1]))[:150]
    return dict(strongest)
