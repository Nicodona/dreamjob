"""Everything DreamJob remembers. One owner uses the app, so nothing here is
shared between people, but every row still hangs off the owner's account."""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    pass


class Profile(models.Model):
    """Who the owner is (from the resume) and what they are looking for."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=120)
    headline = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    location = models.CharField(max_length=120, blank=True)
    timezone_label = models.CharField(max_length=40, blank=True)
    links = models.JSONField(default=dict, blank=True)            # {"github": ..., "linkedin": ...}
    summary = models.TextField(blank=True)
    skills = models.JSONField(default=dict, blank=True)           # {"Languages": [...], ...}
    experience = models.JSONField(default=list, blank=True)       # [{title, company, place, start, end, bullets}]
    education = models.JSONField(default=list, blank=True)
    certifications = models.JSONField(default=list, blank=True)
    languages = models.JSONField(default=list, blank=True)
    awards = models.JSONField(default=list, blank=True)
    extra_notes = models.TextField(blank=True)                    # anything pasted from LinkedIn

    # What to look for.
    target_roles = models.JSONField(default=list, blank=True)
    min_salary_usd = models.IntegerField(default=30000)           # a year
    open_to_relocation = models.BooleanField(default=True)
    weekly_goal = models.PositiveSmallIntegerField(default=5)
    total_goal = models.PositiveSmallIntegerField(default=15)

    # Messages.
    whatsapp_on = models.BooleanField(default=True)
    email_on = models.BooleanField(default=True)

    # The search runs until the owner says they have a job.
    search_active = models.BooleanField(default=True)
    hired_at = models.DateTimeField(null=True, blank=True)
    hired_note = models.CharField(max_length=200, blank=True)

    # What the weekly search has learned from the owner's choices and results:
    # {"word": points}. Positive words lift a job, negative ones push it down.
    learned = models.JSONField(default=dict, blank=True)
    daily_minutes = models.PositiveSmallIntegerField(default=10)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name


class WeeklyRun(models.Model):
    """One Tuesday search."""
    week_start = models.DateField()                               # the Tuesday
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    sources = models.JSONField(default=dict, blank=True)          # {"remotive": {"ok": true, "jobs": 15}}
    counts = models.JSONField(default=dict, blank=True)           # seen, new, kept, by track
    report = models.JSONField(default=dict, blank=True)           # skill gaps, review of last week
    trigger = models.CharField(max_length=20, default='schedule')

    class Meta:
        ordering = ['-started_at']


class Job(models.Model):
    FIT, STRETCH, HIGH_PAY, TRAVEL, AI_TRAINING = 'fit', 'stretch', 'high_pay', 'travel', 'ai_training'
    TRACKS = [(FIT, 'Strong fit'), (STRETCH, 'Easy to grow into'), (HIGH_PAY, 'High pay'),
              (TRAVEL, 'Work abroad'), (AI_TRAINING, 'AI training')]
    NEW, SAVED, SKIPPED, STARTED = 'new', 'saved', 'skipped', 'started'
    STATES = [(NEW, 'New'), (SAVED, 'Saved'), (SKIPPED, 'Skipped'), (STARTED, 'Application started')]
    REGION_YES, REGION_MAYBE, REGION_NO = 'yes', 'maybe', 'no'

    source = models.CharField(max_length=30)
    external_id = models.CharField(max_length=200)
    url = models.URLField(max_length=600)
    title = models.CharField(max_length=250)
    company = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=250, blank=True)
    remote = models.BooleanField(default=True)
    description = models.TextField(blank=True)                    # plain text, cut to a sane length
    tags = models.JSONField(default=list, blank=True)
    salary_text = models.CharField(max_length=120, blank=True)
    salary_usd = models.IntegerField(null=True, blank=True)       # a year, the top of the range
    posted_at = models.DateTimeField(null=True, blank=True)
    visa_help = models.BooleanField(default=False)
    is_platform = models.BooleanField(default=False)              # a standing sign up page, not one opening

    run = models.ForeignKey(WeeklyRun, null=True, blank=True, on_delete=models.SET_NULL, related_name='jobs')
    first_seen = models.DateTimeField(default=timezone.now)
    last_seen = models.DateTimeField(default=timezone.now)
    score = models.PositiveSmallIntegerField(default=0)           # 0 to 100
    track = models.CharField(max_length=20, choices=TRACKS, default=FIT)
    region = models.CharField(max_length=10, default=REGION_MAYBE)
    region_note = models.CharField(max_length=200, blank=True)
    reasons = models.JSONField(default=list, blank=True)          # why it matches
    gaps = models.JSONField(default=list, blank=True)             # asked for, not on the resume
    picked = models.BooleanField(default=False)                   # one of this week's five
    # Chance of getting it and pay together, 0 to 130: what the week's five are chosen by.
    rank = models.PositiveSmallIntegerField(default=0)
    state = models.CharField(max_length=10, choices=STATES, default=NEW)
    skip_reason = models.CharField(max_length=40, blank=True)

    class Meta:
        unique_together = [('source', 'external_id')]
        ordering = ['-picked', '-score', '-first_seen']

    def __str__(self):
        return f'{self.title} at {self.company}'


class Application(models.Model):
    TO_APPLY, PREPARING, APPLIED, ASSESSMENT, INTERVIEW, OFFER, REJECTED, NO_REPLY, WITHDRAWN = (
        'to_apply', 'preparing', 'applied', 'assessment', 'interview', 'offer', 'rejected', 'no_reply', 'withdrawn')
    STAGES = [(TO_APPLY, 'To apply'), (PREPARING, 'Preparing'), (APPLIED, 'Applied'),
              (ASSESSMENT, 'Test'), (INTERVIEW, 'Interview'), (OFFER, 'Offer'),
              (REJECTED, 'Not chosen'), (NO_REPLY, 'No reply'), (WITHDRAWN, 'Withdrawn')]
    OPEN = (TO_APPLY, PREPARING)
    SENT = (APPLIED, ASSESSMENT, INTERVIEW, OFFER, REJECTED, NO_REPLY)
    CLOSED = (OFFER, REJECTED, NO_REPLY, WITHDRAWN)

    job = models.ForeignKey(Job, null=True, blank=True, on_delete=models.SET_NULL, related_name='applications')
    title = models.CharField(max_length=250)
    company = models.CharField(max_length=200, blank=True)
    url = models.URLField(max_length=600, blank=True)
    track = models.CharField(max_length=20, choices=Job.TRACKS, default=Job.FIT)
    stage = models.CharField(max_length=12, choices=STAGES, default=TO_APPLY)
    created_at = models.DateTimeField(default=timezone.now)
    due_date = models.DateField(null=True, blank=True)            # the day planned for sending it
    applied_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    contact_name = models.CharField(max_length=120, blank=True)
    contact_email = models.EmailField(blank=True)
    notes = models.TextField(blank=True)
    # The documents and answers prepared for this job.
    pack = models.JSONField(default=dict, blank=True)
    pack_by = models.CharField(max_length=10, blank=True)         # 'ai' or 'template'
    checklist = models.JSONField(default=list, blank=True)        # [{key, text, done}]
    # After a result: what happened and what to change.
    outcome_reason = models.CharField(max_length=200, blank=True)
    review = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} at {self.company} ({self.stage})'


class ApplicationEvent(models.Model):
    """The story of one application, line by line."""
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='events')
    at = models.DateTimeField(default=timezone.now)
    kind = models.CharField(max_length=20)
    text = models.CharField(max_length=300)

    class Meta:
        ordering = ['-at', '-id']


class FollowUp(models.Model):
    DUE, DONE, SKIPPED = 'due', 'done', 'skipped'
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='followups')
    kind = models.CharField(max_length=20)                        # first, second, thanks, result
    due_on = models.DateField()
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField(blank=True)
    short_text = models.TextField(blank=True)                     # for WhatsApp or LinkedIn
    state = models.CharField(max_length=10, default=DUE)
    done_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['due_on', 'id']


class InterviewQuestion(models.Model):
    BANK, AI, REAL = 'bank', 'ai', 'real'
    text = models.TextField()
    category = models.CharField(max_length=30)                    # about_you, behaviour, python, sql, web, data, system, ai_training, remote
    source = models.CharField(max_length=10, default=BANK)
    asked_by = models.CharField(max_length=200, blank=True)       # the company, for a real one
    application = models.ForeignKey(Application, null=True, blank=True, on_delete=models.SET_NULL, related_name='questions')
    good_answer = models.JSONField(default=list, blank=True)      # the points a strong answer makes
    tip = models.CharField(max_length=300, blank=True)
    solution = models.TextField(blank=True)                       # a model answer, for coding tasks (shown after answering)
    rating = models.SmallIntegerField(default=0)                  # the owner's view: 1 useful, -1 not
    rating_note = models.CharField(max_length=300, blank=True)
    times_asked = models.PositiveSmallIntegerField(default=0)
    last_asked = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.text[:80]


class PracticeAnswer(models.Model):
    question = models.ForeignKey(InterviewQuestion, on_delete=models.CASCADE, related_name='answers')
    answer = models.TextField()
    seconds = models.PositiveIntegerField(default=0)
    score = models.PositiveSmallIntegerField(default=0)           # 0 to 10
    feedback = models.JSONField(default=dict, blank=True)         # {good: [], improve: [], better: ""}
    feedback_by = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']


class Assessment(models.Model):
    """A test or an interview the owner really took, in their own words."""
    application = models.ForeignKey(Application, null=True, blank=True, on_delete=models.SET_NULL, related_name='assessments')
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, default='test')        # test, interview, screening
    taken_on = models.DateField(default=timezone.localdate)
    result = models.CharField(max_length=10, default='waiting')   # passed, failed, waiting
    asked = models.TextField(blank=True)                          # what they asked
    went_well = models.TextField(blank=True)
    was_hard = models.TextField(blank=True)
    lessons = models.JSONField(default=dict, blank=True)          # {lessons: [], practice: []}
    lessons_by = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-taken_on', '-id']


class FrenchLesson(models.Model):
    number = models.PositiveSmallIntegerField(unique=True)
    level = models.CharField(max_length=4, default='A1')
    title = models.CharField(max_length=120)
    goal = models.CharField(max_length=200, blank=True)
    content = models.JSONField(default=dict)                      # {phrases: [{fr, en, say}], note, dialogue: [], quiz: [{q, options, answer}]}
    done_at = models.DateTimeField(null=True, blank=True)
    quiz_score = models.PositiveSmallIntegerField(null=True, blank=True)   # percent
    tries = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['number']


class SkillLesson(models.Model):
    """A five minute lesson on one part of the owner's stack (Python, SQL, Docker...).
    The text lives in services/skill_content and is loaded by setup_owner."""
    track = models.CharField(max_length=20)                       # python, data, sql, ... (skill_content.TRACK_KEYS)
    number = models.PositiveSmallIntegerField()                   # 1 to 5 within the track, basics first
    position = models.PositiveSmallIntegerField(default=0)        # the track's place in TRACK_KEYS
    level = models.CharField(max_length=12, default='Basics')     # Basics, Working, Interview
    title = models.CharField(max_length=120)
    goal = models.CharField(max_length=200, blank=True)
    content = models.JSONField(default=dict)                      # {points: [], example: {lang, code, note}, quiz: [{q, options, answer, why}]}
    done_at = models.DateTimeField(null=True, blank=True)
    quiz_score = models.PositiveSmallIntegerField(null=True, blank=True)   # percent
    tries = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['position', 'number']
        constraints = [models.UniqueConstraint(fields=['track', 'number'], name='skill_lesson_track_number')]

    def __str__(self):
        return f'{self.track} {self.number}: {self.title}'


class DailyPlan(models.Model):
    """The ten minutes of one day."""
    day = models.DateField(unique=True)
    question = models.ForeignKey(InterviewQuestion, null=True, blank=True, on_delete=models.SET_NULL)
    lesson = models.ForeignKey(FrenchLesson, null=True, blank=True, on_delete=models.SET_NULL)
    skill = models.ForeignKey(SkillLesson, null=True, blank=True, on_delete=models.SET_NULL)
    tasks = models.JSONField(default=list, blank=True)            # [{key, text, kind, ref, done}]
    question_done = models.BooleanField(default=False)
    lesson_done = models.BooleanField(default=False)
    skill_done = models.BooleanField(default=False)
    morning_sent = models.DateTimeField(null=True, blank=True)
    evening_sent = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-day']


class Message(models.Model):
    """Every WhatsApp and email the system sent, or would have sent."""
    at = models.DateTimeField(default=timezone.now)
    channel = models.CharField(max_length=10)                     # whatsapp, email
    kind = models.CharField(max_length=20)                        # morning, evening, weekly, followup, test
    to = models.CharField(max_length=120)
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    ok = models.BooleanField(default=False)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-at']


class AiCall(models.Model):
    """One line per AI call (Claude or the small model on the server), to keep spending and load in sight."""
    CLAUDE, LOCAL = 'claude', 'local'
    at = models.DateTimeField(default=timezone.now)
    provider = models.CharField(max_length=10, default=CLAUDE)
    purpose = models.CharField(max_length=30)
    ok = models.BooleanField(default=True)
    tokens_in = models.IntegerField(default=0)
    tokens_out = models.IntegerField(default=0)
    note = models.CharField(max_length=200, blank=True)
