"""Django and DRF track: the framework behind his school system's backend."""

TRACK = {
    'key': 'django',
    'name': 'Django and DRF',
    'blurb': 'Your school system runs on Django and Django REST Framework, so you must explain it from the request to the database.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'Projects, apps, models and migrations',
            'goal': 'Explain how a Django project is laid out and how model changes reach the database.',
            'points': [
                'A project is the whole site: settings, the root URLs and the WSGI or ASGI entry point. An app is one feature package inside it, with its own models, views and migrations.',
                'A model is a class that maps to a table, and each field is a column. Django adds an id primary key unless you set one. ForeignKey is many to one; ManyToManyField is many to many.',
                'on_delete says what happens to students when their class is deleted. CASCADE deletes them too, PROTECT refuses the delete, SET_NULL empties the field (it needs null=True).',
                'makemigrations writes a migration file from your model changes. migrate applies it to the database. Commit the migration files with the code that needs them.',
                'Django records each applied migration in the django_migrations table. Never edit a migration that already ran on a live database; write a new one.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
from django.conf import settings
from django.db import models

class SchoolClass(models.Model):
    code = models.CharField(max_length=20, unique=True)
    teachers = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='classes')

class Student(models.Model):
    matricule = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120)
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.PROTECT, related_name='students')
    balance = models.IntegerField(default=0)

    def __str__(self):
        return f'{self.matricule} {self.name}'

# then: python manage.py makemigrations, and python manage.py migrate''',
                'note': 'A class has many students and many teachers, and PROTECT stops a class from being deleted while it still has students.',
            },
            'quiz': [
                {'q': 'You added a field to a model. What are the two steps to get it into the database?',
                 'options': ['migrate, then makemigrations', 'makemigrations, then migrate', 'collectstatic, then migrate'],
                 'answer': 1,
                 'why': 'makemigrations writes the change as a file. migrate runs that file against the database.'},
                {'q': 'Deleting a class must never delete its students. Which on_delete fits?',
                 'options': ['CASCADE', 'DO_NOTHING', 'PROTECT'],
                 'answer': 2,
                 'why': 'PROTECT raises an error while students still point to the class. CASCADE would delete them with it.'},
                {'q': 'What is the difference between a project and an app?',
                 'options': ['The project is the whole site and its settings; an app is one feature inside it', 'An app holds the settings; the project holds the models', 'They are two names for the same thing'],
                 'answer': 0,
                 'why': 'One project has one settings module and many apps. Each app groups the models and views of one feature.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'The request path: URL, view, response',
            'goal': 'Trace one request through Django and say what each part does.',
            'points': [
                'A request passes through the middleware first, then the URL patterns in urls.py. The first pattern that matches picks the view.',
                'A view takes the request and returns a response. It can be a function or a class. It reads and writes data through models.',
                'For a web page, the view renders a template with a context dict. For an API, a DRF serializer turns the objects into JSON instead.',
                'Path converters read values from the URL: "students/<int:pk>/" passes pk to the view as an int. Name each URL and build links with reverse(), so links survive changes.',
                'The response goes back out through the middleware in reverse order. Then the app server, like gunicorn, sends it to the client.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
# urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('students/<int:pk>/', views.student_detail, name='student-detail'),
]

# views.py
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from .models import Student

def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    return JsonResponse({'matricule': student.matricule, 'name': student.name})''',
                'note': 'GET /students/7/ matches the pattern, Django calls student_detail(request, pk=7), and a missing student gives a 404 instead of a server error.',
            },
            'quiz': [
                {'q': 'Two URL patterns both match a path. Which one runs?',
                 'options': ['The last one in the list', 'The most specific one', 'The first one in the list'],
                 'answer': 2,
                 'why': 'Django tries the patterns in order and stops at the first match.'},
                {'q': 'What must every Django view return?',
                 'options': ['An HttpResponse, or a subclass like JsonResponse', 'A dict', 'A template name'],
                 'answer': 0,
                 'why': 'Django sends the response object back to the client. A dict or a name alone is not a response.'},
                {'q': 'Why use get_object_or_404 instead of Student.objects.get?',
                 'options': ['It is faster', 'A missing row gives a 404 instead of a server error', 'It caches the result'],
                 'answer': 1,
                 'why': 'objects.get raises DoesNotExist, which becomes a 500 error if nothing catches it.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'ORM queries, N+1, F and Q',
            'goal': 'Write ORM queries that are correct and fast, and spot the N+1 problem.',
            'points': [
                'A QuerySet is lazy. It runs SQL only when you use the results: a loop, list(), len(), bool(), or calls like count() and exists().',
                'N+1 means one query for a list, then one more per row when you touch a related object. 2,000 students with their class code can become 2,001 queries.',
                'select_related follows a ForeignKey with a SQL JOIN in the same query. prefetch_related runs one extra query for reverse or many to many relations and matches them in Python.',
                'F("balance") points to the column in the database, so update(balance=F("balance") - 5000) runs in SQL. Two requests at once cannot overwrite each other.',
                'Q objects build OR and NOT: filter(Q(form="F1") | Q(form="F2")). Plain keyword arguments in one filter() are joined with AND.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
from django.db.models import Count, F, Q

# N+1: one query for the students, then one per student for the class
for s in Student.objects.all():
    print(s.school_class.code)

# One query with a JOIN
for s in Student.objects.select_related('school_class'):
    print(s.school_class.code)

# Count in SQL, not in Python
big = SchoolClass.objects.annotate(n=Count('students')).filter(n__gt=40)

# OR with Q, and an update done inside the database with F
owing = Student.objects.filter(Q(balance__gt=0) | Q(name__istartswith='b'))
Student.objects.filter(pk=3).update(balance=F('balance') - 5000)''',
                'note': 'The first loop makes 1 + N queries and the second makes one, annotate counts in SQL, and F changes the balance inside the database.',
            },
            'quiz': [
                {'q': 'A page lists 2,000 students with their class code and runs 2,001 queries. What fixes it?',
                 'options': ['.only("name")', 'select_related("school_class")', 'prefetch_related("marks")', 'A bigger server'],
                 'answer': 1,
                 'why': 'select_related loads each student\'s class in the same query with a JOIN.'},
                {'q': 'Why write update(views=F("views") + 1) instead of reading the value, adding 1 and saving?',
                 'options': ['It is shorter', 'F runs it in the background', 'The database does the add, so two requests at once do not lose a count'],
                 'answer': 2,
                 'why': 'Read, change, save can let one request overwrite the other. F does the change in one SQL statement.'},
                {'q': 'When does qs = Student.objects.filter(balance__gt=0) run its SQL?',
                 'options': ['When the results are first used, for example in a loop', 'On that line', 'When the request ends'],
                 'answer': 0,
                 'why': 'QuerySets are lazy. Building one adds conditions; using the results runs the query.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Django REST Framework: serializers, viewsets, auth',
            'goal': 'Build and explain a small, safe API with DRF.',
            'points': [
                'A serializer turns model objects into JSON and checks incoming data. ModelSerializer builds the fields from the model. Call is_valid() before save().',
                'A ModelViewSet gives list, create, retrieve, update and delete in one class. A router builds the URLs for it.',
                'Authentication finds out who is calling: TokenAuthentication reads the header "Authorization: Token <key>". Permissions decide what that user may do.',
                'Set a safe default in the REST_FRAMEWORK setting: DEFAULT_PERMISSION_CLASSES with IsAuthenticated. Then a new view is closed unless you open it on purpose.',
                'Override get_queryset to limit rows to the user, like a teacher who sees only the classes they teach. A permission class alone does not filter a list.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
from rest_framework import permissions, routers, serializers, viewsets

class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ['id', 'matricule', 'name', 'school_class']
        read_only_fields = ['id']

class StudentViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Student.objects.filter(
            school_class__teachers=self.request.user).select_related('school_class')

router = routers.DefaultRouter()
router.register('students', StudentViewSet, basename='student')''',
                'note': 'The router makes /students/ and /students/<pk>/, and each teacher sees only the students in the classes they teach.',
            },
            'quiz': [
                {'q': 'A logged in teacher opens /students/ and sees every student in the school. What is missing?',
                 'options': ['A get_queryset that filters by the user', 'A permission class', 'A field in the serializer'],
                 'answer': 0,
                 'why': 'Permissions say yes or no to the request. Only the queryset decides which rows come back.'},
                {'q': 'What does serializer.is_valid() do?',
                 'options': ['Saves the object', 'Checks the user\'s token', 'Checks the incoming data and fills serializer.errors when it is bad'],
                 'answer': 2,
                 'why': 'is_valid runs the field and object checks. save() is a separate step you call after it.'},
                {'q': 'What is the difference between authentication and permissions in DRF?',
                 'options': ['They are the same thing', 'Authentication finds who the user is; permissions decide if they may do this', 'Authentication is for reads, permissions are for writes'],
                 'answer': 1,
                 'why': 'DRF first works out the user from the request, then checks the permission classes for that user.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Signals, middleware, caching and security',
            'goal': 'Answer the Django questions that test real production experience.',
            'points': [
                'Signals run code when something happens, like post_save after a save. They hide the flow, so an explicit function call is often clearer. bulk_create and queryset.update() send no save signals.',
                'Middleware wraps every request and response. Django uses it for sessions, login, CSRF and security headers. Write your own for work every request needs, like timing.',
                'Cache what is slow to compute and read often. Django has a cache framework with a Redis backend, a per view cache, and cache.get_or_set for one value. Plan when each value expires.',
                'In production: DEBUG = False, SECRET_KEY from the environment, ALLOWED_HOSTS set to your domains, HTTPS and secure cookies. python manage.py check --deploy lists what is missing.',
                'CSRF protection stops another site from posting as your logged in user, because the browser sends cookies by itself. DRF checks CSRF for session login, not for a token header.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
import logging
import time

log = logging.getLogger(__name__)

class TimingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        ms = (time.monotonic() - start) * 1000
        if ms > 500:
            log.warning('slow %s %s %.0f ms', request.method, request.path, ms)
        return response

# settings.py: add 'core.middleware.TimingMiddleware' to MIDDLEWARE''',
                'note': 'Middleware is a callable that wraps the view, and this one logs every request slower than half a second.',
            },
            'quiz': [
                {'q': 'Why must DEBUG be False in production?',
                 'options': ['It makes pages faster', 'Error pages would show code and settings to anyone', 'Django will not start with it on'],
                 'answer': 1,
                 'why': 'With DEBUG on, an error page shows the stack trace, settings and request data to whoever caused it.'},
                {'q': 'You run Student.objects.filter(...).update(active=False) and a post_save handler does not run. Why?',
                 'options': ['update() runs one SQL statement and sends no save signals', 'Signals need DEBUG on', 'The handler must live in models.py'],
                 'answer': 0,
                 'why': 'queryset.update() does not call save() on each object, so pre_save and post_save are not sent.'},
                {'q': 'What does ALLOWED_HOSTS protect against?',
                 'options': ['SQL injection', 'Cross site scripting', 'Requests with a fake Host header'],
                 'answer': 2,
                 'why': 'Django refuses hosts not on the list, so a forged Host header cannot poison links or password reset emails.'},
            ],
        },
    ],
}
