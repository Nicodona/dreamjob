"""Run one scheduled job by hand, the same way n8n does.

    python manage.py run_clock weekly      # the Tuesday search
    python manage.py run_clock morning     # the morning plan and message
    python manage.py run_clock evening     # the evening reminder
"""
import json

from django.core.management.base import BaseCommand

from core.services import daily, weekly


class Command(BaseCommand):
    help = 'Run the weekly search, the morning plan or the evening reminder now.'

    def add_arguments(self, parser):
        parser.add_argument('job', choices=['weekly', 'morning', 'evening'])
        parser.add_argument('--quiet', action='store_true', help='Do everything but send no message.')
        parser.add_argument('--no-ai', action='store_true')
        parser.add_argument('--replan', action='store_true',
                            help="Weekly only: choose the week's five again. Applications already started on stay.")

    def handle(self, *args, **options):
        send = not options['quiet']
        if options['job'] == 'weekly':
            result = weekly.run(trigger='hand', send=send, use_ai=not options['no_ai'], replan=options['replan'])
        elif options['job'] == 'morning':
            result = daily.morning(send=send)
        else:
            result = daily.evening(send=send)
        self.stdout.write(json.dumps(result, default=str, indent=1))
