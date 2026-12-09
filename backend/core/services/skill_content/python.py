"""Python track: the language behind his ETL pipelines and the Django backend."""

TRACK = {
    'key': 'python',
    'name': 'Python',
    'blurb': 'Python runs your ETL pipelines and your Django backend, and every interview for these jobs tests it.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'Lists, tuples, sets and dicts',
            'goal': 'Pick the right container for the data and say why.',
            'points': [
                'A list keeps order and can change. Use it for a sequence you add to, like the rows you read from a CSV file.',
                'A tuple keeps order but cannot change once made. Use it for a fixed record, like (latitude, longitude).',
                'A set keeps each value once and has no order you can rely on. "x in my_set" is fast, so use a set to drop repeats or test membership.',
                'A dict maps keys to values, and lookup by key is fast. Since Python 3.7 a dict keeps the order you added the keys. Use it to find a student by matricule.',
                'Lists, dicts and sets are mutable. Strings, numbers and tuples are not. Only hashable values, such as strings, numbers and tuples of them, can be dict keys or set members.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
ids = ['S01', 'S02', 'S01', 'S03']
print(len(ids), len(set(ids)))        # 4 3
print(list(dict.fromkeys(ids)))       # ['S01', 'S02', 'S03'], first order kept

point = (5.96, 10.15)                 # a fixed pair: tuple
marks = {'S01': 14, 'S02': 9}         # lookup by key: dict
marks['S03'] = 17
print(marks.get('S04', 'no mark'))    # no mark
print('S02' in marks)                 # True, checks the keys

by_term = {(2026, 'T1'): 'open'}      # a tuple can be a key
print(by_term[(2026, 'T1')])          # open''',
                'note': 'A set drops repeats but loses order, dict.fromkeys drops repeats and keeps the first order, and a tuple works as a dict key.',
            },
            'quiz': [
                {'q': 'You must check each of 2,000 student ids against 50,000 known ids. What should the 50,000 ids be stored in?',
                 'options': ['A list', 'A set', 'A tuple', 'One long string'],
                 'answer': 1,
                 'why': 'Checking "x in a_set" takes about the same time at any size. A list or tuple is checked item by item.'},
                {'q': 'Which of these can be a dict key?',
                 'options': ['{"year": 2026}', '[2026, "T1"]', '(2026, "T1")'],
                 'answer': 2,
                 'why': 'A key must be hashable. A tuple of strings and numbers is hashable. Lists and dicts can change, so they are not.'},
                {'q': 'What does d.get("x", 0) do when "x" is not in d?',
                 'options': ['Returns 0 and leaves d as it was', 'Raises KeyError', 'Adds "x" with the value 0'],
                 'answer': 0,
                 'why': 'get returns the default for a missing key and does not change the dict. d["x"] would raise KeyError.'},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Functions, *args, **kwargs and defaults',
            'goal': 'Write functions with clear arguments and avoid the mutable default trap.',
            'points': [
                'Pass arguments by position or by name. Names make calls clear. Arguments after a bare * must be named: def send(to, *, dry_run=False).',
                '*args collects extra positional arguments into a tuple. **kwargs collects extra named arguments into a dict. The stars do the work; the names are only a habit.',
                'A default value is made once, when Python runs the def line. A list or dict default is then shared by every call. Use None as the default and make a new list inside.',
                'A function with no return statement returns None. To give back several values, return a tuple: return total, count.',
                'Functions are objects. You can pass one to another function, like sorted(rows, key=lambda r: r["mark"]). Decorators are built on this.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
def add_mark(mark, marks=[]):         # the trap
    marks.append(mark)
    return marks

print(add_mark(12))                   # [12]
print(add_mark(15))                   # [12, 15], the same list again

def add_mark_ok(mark, marks=None):
    if marks is None:
        marks = []
    marks.append(mark)
    return marks

print(add_mark_ok(12), add_mark_ok(15))   # [12] [15]

def log(*args, **kwargs):
    print(args, kwargs)
log('etl', 'tb', rows=2000)           # ('etl', 'tb') {'rows': 2000}''',
                'note': 'The first function shares one default list across calls. The None version makes a new list each time.',
            },
            'quiz': [
                {'q': 'def f(*args, **kwargs). Inside f, what is args after the call f(1, 2, x=3)?',
                 'options': ['(1, 2)', '[1, 2]', '(1, 2, 3)', '{"x": 3}'],
                 'answer': 0,
                 'why': '*args gathers the extra positional values into a tuple. x=3 is named, so it goes into kwargs.'},
                {'q': 'Why is def f(items=[]) a bug?',
                 'options': ['Lists cannot be default values', 'The list is copied on every call, which is slow', 'Every call that uses the default shares one list'],
                 'answer': 2,
                 'why': 'The default is made once, when def runs. What one call adds to it is still there in the next call.'},
                {'q': 'A function ends without a return statement. What does a call to it give?',
                 'options': ['0', 'An empty tuple', 'An error', 'None'],
                 'answer': 3,
                 'why': 'Python returns None when a function ends without return.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Comprehensions and generators',
            'goal': 'Build lists and dicts in one line, and process big data without loading it all.',
            'points': [
                'A list comprehension builds a list in one expression: [m for m in marks if m >= 10]. Dicts and sets have the same form: {k: v for ...} and {x for ...}.',
                'Keep comprehensions short. If you need two loops, several conditions or side effects, a normal for loop is easier to read and review.',
                'A generator gives values one at a time, only when asked. Write (x for x in rows) or a function with yield. It never holds the whole result in memory.',
                'A generator can be used only once. After it runs out, a second loop over it gets nothing.',
                'Generators suit big files, like a large research data export: read a row, check it, pass it on. sum(), any() and max() read a generator directly.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
marks = {'S01': 14, 'S02': 8, 'S03': 17}

passed = [sid for sid, m in marks.items() if m >= 10]
print(passed)                         # ['S01', 'S03']

out_of_100 = {sid: m * 5 for sid, m in marks.items()}
print(out_of_100['S02'])              # 40

def read_rows(lines):
    for line in lines:                # an open file works the same way
        yield line.strip().split(',')

rows = read_rows(['S01,14', 'S02,8'])
print(next(rows))                     # ['S01', '14']
print(sum(1 for _ in rows))           # 1, only one row was left

squares = (n * n for n in range(1_000_000))
print(sum(squares))                   # 333332833333500000, no big list made''',
                'note': 'The comprehensions build a full list and dict; the generators give one value at a time and are used up after one pass.',
            },
            'quiz': [
                {'q': 'What is the main gain of (x * 2 for x in data) over [x * 2 for x in data]?',
                 'options': ['It does not build the whole list in memory', 'It is always faster', 'You can loop over it many times'],
                 'answer': 0,
                 'why': 'A generator makes each value when asked. The list comprehension builds every value first.'},
                {'q': 'You loop over the same generator a second time. What happens?',
                 'options': ['It starts again from the first value', 'It raises an error', 'The loop gets no values'],
                 'answer': 2,
                 'why': 'A generator is used up after one pass. Make a new one, or keep a list if you need the values again.'},
                {'q': 'When is a normal for loop better than a comprehension?',
                 'options': ['Never, comprehensions are always better', 'When the loop has several steps or side effects', 'When the list has more than 100 items'],
                 'answer': 1,
                 'why': 'Comprehensions are for building a value. Long logic or side effects like saving or printing read better as a loop.'},
            ],
        },
        {
            'level': 'Working',
            'title': 'Classes, dataclasses and dunder methods',
            'goal': 'Model records with classes and explain __init__, self and dataclasses.',
            'points': [
                'A class is a blueprint for objects. __init__ sets up a new object. self is the object the method is working on.',
                'A dataclass writes __init__, __repr__ and __eq__ for you from the fields. Use it for records like a Student or a validation error. frozen=True makes it read only.',
                'A dataclass field cannot have a plain list as default. Use field(default_factory=list), the same idea as the None default in functions.',
                'Dunder (double underscore) methods let objects work with Python syntax: __len__ for len(), __eq__ for ==, __lt__ for sorting, __repr__ and __str__ for printing.',
                'Inherit only for a true "is a" link: class Teacher(Staff). When one thing has another, like a teacher has a timetable, keep it as an attribute. This is called composition.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
from dataclasses import dataclass, field

@dataclass
class Student:
    matricule: str
    name: str
    marks: list = field(default_factory=list)

    def average(self):
        return sum(self.marks) / len(self.marks) if self.marks else 0
    def __lt__(self, other):
        return self.average() < other.average()

a = Student('S01', 'Ngum', [14, 16])
b = Student('S02', 'Bih', [9, 11])
print(a)                              # Student(matricule='S01', name='Ngum', marks=[14, 16])
print(sorted([a, b])[0].name)         # Bih, the lower average comes first
print(a == Student('S01', 'Ngum', [14, 16]))   # True, fields are compared''',
                'note': '@dataclass wrote __init__, __repr__ and __eq__, and __lt__ lets sorted() compare two students by average.',
            },
            'quiz': [
                {'q': 'What does @dataclass give you with no extra code?',
                 'options': ['A database table for the class', 'Type checks when the program runs', '__init__, __repr__ and __eq__ built from the fields'],
                 'answer': 2,
                 'why': 'A dataclass writes those methods from the field list. It does not check types at run time.'},
                {'q': 'print(report) shows <__main__.Report object at 0x...>. What should you add to the class?',
                 'options': ['__repr__ or __str__', '__init__', '__eq__'],
                 'answer': 0,
                 'why': 'print() uses __str__, and falls back to __repr__. The default repr only shows the class and address.'},
                {'q': 'A Teacher has a Timetable. How should you model that?',
                 'options': ['class Teacher(Timetable)', 'Give Teacher a timetable attribute', 'Copy the Timetable methods into Teacher'],
                 'answer': 1,
                 'why': 'A teacher is not a timetable, so inheritance is wrong. Holding one object inside another is composition.'},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Errors, context managers and interview classics',
            'goal': 'Handle errors cleanly and answer the Python questions most interviews ask.',
            'points': [
                'Catch the error you expect, like except ValueError, never a bare except. else runs only when nothing failed. finally always runs, so put cleanup there.',
                'A with block uses a context manager: setup at the start, cleanup at the end, even after an error. with open(path) as f closes the file for you.',
                '== asks "same value?". is asks "same object?". Use is only for None. A list passed to a function is not copied, so changes inside are seen by the caller.',
                'In standard CPython the GIL lets one thread run Python code at a time. Threads still help when they wait on network or disk. For heavy CPU work, use processes.',
                'A decorator takes a function and returns a new one that wraps it, like Django\'s @login_required. Use functools.wraps so the wrapper keeps the name and docstring.',
            ],
            'example': {
                'lang': 'python',
                'code': '''\
from functools import wraps
def logged(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        finally:
            print('ran', func.__name__)    # runs on success and on error
    return wrapper

@logged
def parse_mark(text):
    return int(text)
print(parse_mark('14'))               # ran parse_mark, then 14
try:
    parse_mark('twelve')
except ValueError as exc:
    print('bad mark:', exc)           # ran parse_mark, then bad mark: ...''',
                'note': '@logged wraps parse_mark, its finally line runs on success and on error, and except catches only the ValueError.',
            },
            'quiz': [
                {'q': 'a = [1, 2] and b = [1, 2]. What are a == b and a is b?',
                 'options': ['True and False', 'True and True', 'False and False'],
                 'answer': 0,
                 'why': 'The values are equal, so == is True. They are two separate list objects, so is is False.'},
                {'q': 'A script downloads 200 files. Can threads make it faster in standard CPython?',
                 'options': ['No, the GIL makes threads run one by one', 'Only if each file is under 1 MB', 'Yes, a thread waiting on the network lets the others run'],
                 'answer': 2,
                 'why': 'The GIL limits Python code running on the CPU. A thread that waits on the network releases it.'},
                {'q': 'Why write with open(path) as f instead of f = open(path)?',
                 'options': ['It reads the file faster', 'The file is closed even if an error happens', 'It opens the file read only'],
                 'answer': 1,
                 'why': 'The context manager closes the file when the block ends, whether it ends normally or with an error.'},
            ],
        },
    ],
}
