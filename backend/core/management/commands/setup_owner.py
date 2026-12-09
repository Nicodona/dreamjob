"""Create the owner's account once, from the resume, with the interview
questions and the French lessons. Safe to run again: it never overwrites a
profile that exists, it only adds new questions and lessons.

    python manage.py setup_owner                  # prints a first password once
    python manage.py setup_owner --password ...   # or set it yourself
"""
import secrets

from django.core.management.base import BaseCommand

from core.models import Profile, User
from core.services import french, interview, skills
from core.services.profile_seed import PROFILE


class Command(BaseCommand):
    help = "Create the owner's account and load the questions and lessons."

    def add_arguments(self, parser):
        parser.add_argument('--password', default='')
        parser.add_argument('--reset-password', action='store_true')
        parser.add_argument('--content-only', action='store_true',
                            help='Only add new interview questions and French lessons (run at every start).')

    def handle(self, *args, **options):
        if options['content_only']:
            self.stdout.write(f'Interview questions added: {interview.load_bank()}')
            self.stdout.write(f'French lessons added: {french.load_lessons()}')
            self.stdout.write(f'Skill lessons added: {skills.load_lessons()}')
            return
        email = PROFILE['email']
        user, created = User.objects.get_or_create(username=email, defaults={'email': email})
        if created or options['reset_password']:
            password = options['password'] or secrets.token_urlsafe(9)
            user.set_password(password)
            user.save()
            self.stdout.write(f'Sign in with {email} and this password: {password}')
            self.stdout.write('Change it in the app under Me.')
        if not hasattr(user, 'profile'):
            Profile.objects.create(user=user, **PROFILE)
            self.stdout.write('Profile loaded from the resume.')
        self.stdout.write(f'Interview questions added: {interview.load_bank()}')
        self.stdout.write(f'French lessons added: {french.load_lessons()}')
        self.stdout.write(f'Skill lessons added: {skills.load_lessons()}')
