"""AI training and expert review platforms. These are standing sign up pages,
not one job each: you apply once, pass their tests, and then take paid tasks.
The weekly search keeps them on the list until the owner applies or skips.

Each one decides which countries it pays in, and that changes, so the app says
plainly: check that Cameroon is accepted before spending time on the tests.
"""

NOTE = 'Check on their site that they accept people in Cameroon before you take the tests.'

PLATFORMS = [
    {'key': 'alignerr', 'company': 'Alignerr', 'title': 'AI Trainer: Software Engineering and Coding',
     'url': 'https://app.alignerr.com',
     'about': 'Experts review and write code, and judge AI answers. You apply, take an AI interview and skill checks, then get matched to projects. Your resume for this one is already written.'},
    {'key': 'outlier', 'company': 'Outlier', 'title': 'AI Trainer: Coding and Data',
     'url': 'https://outlier.ai',
     'about': 'Write and review code and prompts, and rate AI answers for quality. Paid by the hour or by the task after an entry test.'},
    {'key': 'dataannotation', 'company': 'DataAnnotation', 'title': 'AI Trainer: Programming',
     'url': 'https://www.dataannotation.tech',
     'about': 'Coding and writing tasks that train AI models. A starter test first, then a coding test for the better paid work.'},
    {'key': 'mercor', 'company': 'Mercor', 'title': 'Software Engineering Expert for AI projects',
     'url': 'https://mercor.com',
     'about': 'An AI interview builds your profile, then you are matched to contract work with AI labs.'},
    {'key': 'turing', 'company': 'Turing', 'title': 'Remote Software Engineer and LLM Trainer',
     'url': 'https://www.turing.com/jobs',
     'about': 'Vetted remote developers for US companies, and coding work that trains large language models. Tests in your stack come first.'},
    {'key': 'mindrift', 'company': 'Mindrift', 'title': 'AI Tutor: Coding',
     'url': 'https://mindrift.ai',
     'about': 'Freelance experts write and check content that teaches AI models, on flexible hours.'},
    {'key': 'invisible', 'company': 'Invisible Technologies', 'title': 'AI Trainer and Operations Specialist',
     'url': 'https://www.invisible.co',
     'about': 'Remote contract roles training AI models and running operations for clients.'},
    {'key': 'micro1', 'company': 'micro1', 'title': 'Remote Engineer and AI Expert',
     'url': 'https://www.micro1.ai',
     'about': 'An AI interviewer tests your skills, then companies hire from the vetted pool.'},
    {'key': 'toloka', 'company': 'Toloka', 'title': 'AI Expert: Coding Tasks',
     'url': 'https://toloka.ai',
     'about': 'Expert tasks for AI training, with coding projects for developers.'},
    {'key': 'appen', 'company': 'Appen', 'title': 'AI Training Contributor',
     'url': 'https://www.appen.com',
     'about': 'Many small data and review projects for AI, on flexible hours.'},
    {'key': 'telus', 'company': 'TELUS Digital', 'title': 'AI Community Contributor',
     'url': 'https://www.telusdigital.com',
     'about': 'Part time rating and data work for AI.'},
    {'key': 'oneforma', 'company': 'OneForma', 'title': 'AI Data Contributor',
     'url': 'https://www.oneforma.com',
     'about': 'Data, language and review tasks for AI. Every language you speak can count.'},
]


def as_jobs():
    """The platforms in the same shape as jobs from the feeds."""
    rows = []
    for p in PLATFORMS:
        rows.append({
            'source': 'platform', 'external_id': p['key'], 'url': p['url'], 'title': p['title'],
            'company': p['company'], 'location': 'Remote', 'remote': True,
            'description': f"{p['about']}\n\n{NOTE}", 'tags': ['ai training', 'contract', 'remote'],
            'salary_text': '', 'salary_usd': None, 'posted_at': None, 'visa_help': False, 'is_platform': True,
        })
    return rows
