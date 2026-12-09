"""More interview practice: technical questions and Python coding tasks.

TECH has the same shape as BANK in interview.py: (category, question, the
points a strong answer makes, a tip). It covers data analysis, React, Power BI,
Git, cloud (AWS and DigitalOcean) and servers (Linux, Docker, Nginx, Caddy).

CODING holds short Python tasks the way interviewers set them. Each task has
the question, the points a strong answer makes, a tip, a model solution and a
few asserts that check the solution. Standard library only.
"""

# (category, question, the points a strong answer makes, a tip)
TECH = [
    # Data analysis
    ('analysis', 'You get a messy export: blank rows, dates in three formats and the same person entered twice. How do you clean it?',
     ['Keep the raw file as it is and clean a copy with a script you can run again',
      'Fix types first: parse the dates, turn text into numbers, trim spaces',
      'Find duplicates on a real key (an ID, not a name) and decide which row to keep',
      'Count rows in and out, and log every row you drop and why'],
     'Name your tools (pandas or polars) and say the same script runs again on next month\'s export.'),
    ('analysis', 'A manager asks what "completion rate" on your dashboard means. How do you explain it, and how do you make sure everyone counts it the same way?',
     ['Say exactly what is counted on top and what is counted below',
      'Who is in, who is out, and over which dates',
      'Write the definition next to the report so it does not drift',
      'Walk through one small example with real numbers'],
     'A rate is a fraction. Say the top and the bottom out loud.'),
    ('analysis', 'Salaries in a dataset are skewed: most are small and a few are very large. Do you report the mean or the median, and why?',
     ['The mean is pulled up by a few large values',
      'The median is the middle value, so outliers hardly move it',
      'Report the median for skewed data, with the spread (quartiles or a histogram)',
      'First check whether the large values are real or errors'],
     'Give a tiny example: four people earn 100 and one earns 1,000. The mean is 280, the median is 100.'),
    ('analysis', 'A team changed something and the numbers went up. How do you check whether the change really caused it?',
     ['Before and after alone does not prove cause: seasons and other changes also move numbers',
      'Best is a control group chosen at random, as in an A/B test',
      'Check the groups are alike and big enough, and fix the metric before you look',
      'Report the size of the effect with a confidence interval, not only a p value'],
     'Ask "compared with what?" early. It is the question they want to hear.'),
    ('analysis', 'How do you present your findings to people who are not technical?',
     ['Start with the answer and what they should do about it',
      'One chart per message, with a title that states the finding',
      'Plain words and rounded numbers, no jargon',
      'Say how sure you are and what the data cannot tell'],
     'Lead with the decision they need to make. Keep the method for their questions.'),

    # React
    ('react', 'What does useEffect do, and what is the dependency array for?',
     ['It runs code after React renders the component: fetching data, timers, subscriptions',
      'The array lists the values that make the effect run again when they change',
      'An empty array runs it after the first render only; no array runs it after every render',
      'Return a cleanup function to stop timers and subscriptions'],
     'Name a real bug: a missing dependency shows old data; an effect that sets a value it depends on can loop forever.'),
    ('react', 'Why does React need a key on each item in a list, and why is the array index a poor key?',
     ['The key tells React which item is which between renders',
      'With stable keys React updates only the rows that changed',
      'The index changes when you add, remove or sort items, so input state can stick to the wrong row',
      'Use a real ID from the data'],
     'Use the example of a sortable list of students with a text box in each row.'),
    ('react', 'A React page feels slow. How do you find out why and fix it?',
     ['Measure first with the Profiler in React DevTools',
      'Look for components that render too often and for very long lists',
      'Use memo, useMemo or useCallback where the Profiler shows a gain, and virtualise long lists',
      'Check the network too: big bundles and too many requests; split code with lazy loading'],
     'Say "measure first", then walk through one fix step by step.'),
    ('react', 'How do you share state between components that are far apart in the tree?',
     ['First lift the state up to the closest common parent',
      'Context for values many components read, like the signed in user or the theme',
      'A store such as Redux Toolkit or Zustand when the state is large and changes often',
      'Keep server data in a fetching library like TanStack Query, not in global state'],
     'Show that you start simple and add a library only when the simple way hurts.'),
    ('react', 'How do you build a form in React that checks the input and shows errors from the server?',
     ['Controlled inputs: each value lives in state',
      'Check fields on change or on submit, and show each error next to its field',
      'Disable the button while sending, then show the server\'s errors in plain words',
      'The server checks everything again: checks in the browser are only for comfort'],
     'Link it to a real form you built, and say what the server checks.'),

    # Power BI
    ('powerbi', 'What is a star schema, and why does Power BI work best with one?',
     ['A fact table in the middle with the events and numbers: payments, visits, tests',
      'Dimension tables around it that describe them: date, person, place',
      'One to many relationships from each dimension to the fact table, filtering in one direction',
      'Simpler DAX and faster, smaller models than one wide flat table'],
     'Describe a real model in words, and mention a proper date table.'),
    ('powerbi', 'What does CALCULATE do in DAX, and what is filter context?',
     ['Filter context is every filter on a calculation: slicers, rows, columns, other visuals',
      'CALCULATE works out an expression in a changed filter context',
      'Its filter arguments add or replace filters; ALL or REMOVEFILTERS takes them away',
      'In a row context it turns the current row into filters (context transition)'],
     'Give one measure as the example, such as a share of the total using ALL.'),
    ('powerbi', 'What is the difference between a measure and a calculated column? When do you use each?',
     ['A calculated column is worked out row by row at refresh and stored in the model',
      'A measure is worked out when a visual asks for it, inside that visual\'s filters',
      'Columns for values you slice or filter by; measures for totals, rates and ratios',
      'Many columns make the model bigger: prefer measures, or build the column in Power Query'],
     'One line to remember: a column uses memory, a measure uses CPU when the report runs.'),
    ('powerbi', 'A Power BI report is slow to open and to filter. How do you speed it up?',
     ['Find the slow visual with Performance Analyzer and look at its DAX query',
      'Fix the model: star schema, remove unused columns, lower cardinality, right data types',
      'Simplify heavy measures (DAX Studio helps) and put fewer visuals on each page',
      'Filter and shape early in Power Query so query folding sends the work to the source'],
     'Measure before and after each change, as you would with slow code.'),
    ('powerbi', 'How do you set up row level security so each user sees only their own data?',
     ['Make roles in Power BI Desktop with a DAX filter on a dimension table',
      'For dynamic security, match USERPRINCIPALNAME() against a table of users',
      'Add people or groups to the roles in the Power BI service',
      'Test with "View as" before you publish; workspace Admins, Members and Contributors are not limited by it'],
     'Use an example: each district sees only its own clinics.'),

    # Git
    ('git', 'What is the difference between git merge and git rebase? When do you use each?',
     ['Merge joins two branches with a merge commit and keeps history as it happened',
      'Rebase replays your commits on top of another branch for a straight history',
      'Rebase your own branch to bring it up to date; merge into shared branches',
      'Never rebase commits that others have already pulled'],
     'The last point is the golden rule. Say it clearly.'),
    ('git', 'You pull and Git reports a merge conflict. Walk me through how you fix it.',
     ['git status lists the files in conflict',
      'In each file, read both sides between the <<<<<<< and >>>>>>> markers and keep the right code',
      'Remove the markers, run the tests, then git add and git commit',
      'If you are unsure, ask the author of the other change, or abort the merge and start again'],
     'Understand both changes before you choose. Never just keep your own side.'),
    ('git', 'You pushed a bad commit to main and others have already pulled it. How do you undo it?',
     ['git revert makes a new commit that undoes the bad one',
      'Do not rewrite shared history with reset and a force push',
      'Run the tests, push the revert, then fix the real problem on a branch',
      'Tell the team what happened and what you did'],
     'Revert on shared branches. Reset only for commits nobody else has.'),
    ('git', 'What branching strategy do you use, and why?',
     ['A protected main branch that is always ready to deploy',
      'Short-lived feature branches, merged by pull request after review and tests',
      'Small, frequent merges so conflicts stay small (trunk based style)',
      'Tags or release branches when the product ships versions'],
     'Say what fits a small team today and what you would change for a big one.'),
    ('git', 'You committed a password or API key and pushed it. What do you do?',
     ['Treat it as leaked: revoke or rotate the key at once',
      'Move secrets to environment variables or a secret store, and add the file to .gitignore',
      'Clean the history with git filter-repo or BFG if needed, knowing copies may already exist',
      'Turn on secret scanning or a pre-commit hook so it does not happen again'],
     'Rotating the key comes first. Deleting the commit is not enough.'),

    # Cloud: AWS and DigitalOcean
    ('cloud', 'How would you keep database backups in Amazon S3 safely?',
     ['A private bucket with Block Public Access on and encryption at rest',
      'An IAM user or role that may only write to that one bucket',
      'Versioning, plus lifecycle rules that move old copies to Glacier and later delete them',
      'Restore one regularly to prove the backups work'],
     'Also say how you would know a backup failed: an alert, not a hope.'),
    ('cloud', 'What is IAM in AWS, and what does least privilege mean?',
     ['IAM decides who can do which actions on which AWS resources',
      'Users, groups and roles get their permissions from JSON policies',
      'Least privilege: only the actions and resources the job needs, nothing more',
      'Roles with short-lived credentials for apps, MFA for people, and no daily use of the root account'],
     'Give a policy in words: this server may only put files into one bucket.'),
    ('cloud', 'When would you run PostgreSQL yourself on a server, and when would you pay for a managed database like Amazon RDS?',
     ['Self-managed: cheaper and full control, but backups, updates and failover are your job',
      'Managed: automatic backups, point-in-time recovery, patching and replicas, for a higher bill',
      'Decide from the cost of downtime and the time the team has',
      'Either way, test restores and watch disk space'],
     'Show you know the hidden cost of running it yourself: your own time at 2 am.'),
    ('cloud', 'What is the difference between object storage, like S3 or DigitalOcean Spaces, and block storage, like EBS or a DigitalOcean Volume?',
     ['Block storage is a disk attached to a server, with a file system: good for databases',
      'Object storage keeps whole files under a key, reached over HTTP: good for backups and uploads',
      'Object storage is cheaper per gigabyte and almost unlimited, but you cannot change part of a file in place',
      'Live data on block storage; backups, media and static files on object storage'],
     'End by saying where you would put the database, the user uploads and the backups.'),
    ('cloud', 'How do you keep a cloud bill under control?',
     ['Right-size servers from their real CPU and memory use',
      'Set a budget and billing alerts',
      'Delete unused volumes, snapshots, IP addresses and old backups',
      'Tag resources so every cost has an owner'],
     'Show that you read the bill every month, not only when it is a surprise.'),
    ('cloud', 'Your app runs on one server. How would you make it survive that server going down?',
     ['Name the single points of failure: the server, the database, the disk',
      'Backups off the server, and a tested way to rebuild it from code (Compose files in Git)',
      'Two or more app servers behind a load balancer, and a replicated or managed database',
      'Health checks, alerts and a written plan with a target time to recover'],
     'Be honest about cost: say what you would do first on a small budget.'),

    # Servers: Linux, Docker, Nginx, Caddy
    ('servers', 'What is the difference between a Docker image and a container?',
     ['An image is a read-only template: the app, its libraries and how to start it',
      'A container is a running copy of an image, with its own writable layer',
      'Many containers can run from one image',
      'Data that must survive goes in a volume, because a removed container loses its layer'],
     'The short way: the image is the class, the container is the object.'),
    ('servers', 'How do you build a small, fast Docker image for a Python web app?',
     ['Start from a slim official base image',
      'Copy requirements.txt and install it before copying the code, so the cache is reused',
      'A .dockerignore that keeps out .git, virtual environments and .env files',
      'A multi-stage build to leave build tools behind, and run as a non-root user'],
     'Explain why the order of the lines changes the build time.'),
    ('servers', 'What does Docker Compose give you, and how do the containers in one project talk to each other?',
     ['One YAML file for services, networks and volumes, started with docker compose up',
      'Services on the same network reach each other by service name; Docker\'s DNS finds them',
      'Only the reverse proxy publishes ports to the internet',
      'Settings come from an .env file that stays out of Git'],
     'Add that a database should never publish its port to the world.'),
    ('servers', 'What does a reverse proxy like Nginx or Caddy do in front of your app?',
     ['It takes public traffic on ports 80 and 443 and passes it to the app inside',
      'It handles HTTPS: Caddy gets and renews certificates by itself; Nginx usually needs Certbot',
      'It routes many domains to many apps on one server',
      'It can serve static files, compress responses, set headers and limit request size'],
     'Explain how one server hosts several sites by domain name.'),
    ('servers', 'A site behind your reverse proxy shows "502 Bad Gateway". How do you find the cause?',
     ['502 means the proxy got no good answer from the app behind it',
      'Is the app container running and healthy? docker ps, then docker logs',
      'Does the proxy point to the right name and port, on the same network?',
      'Read the proxy log, fix the cause, and add a health check so you hear first next time'],
     'Work from the outside in, one layer at a time.'),
    ('servers', 'A Linux server is slow. Which commands do you run first?',
     ['uptime and top (or htop) for load, CPU and memory',
      'df -h for disk space and free -h for memory and swap',
      'docker stats for each container, and journalctl or the app logs for errors',
      'Ask what changed and when'],
     'Name real commands. Interviewers listen for them.'),
    ('servers', 'How do you deploy a new version of an app on one server with almost no downtime?',
     ['Build or pull the new image while the old one still runs',
      'Back up the database and use migrations that the old code can live with',
      'Swap containers behind the proxy with health checks, or run two copies and switch',
      'Watch the logs after, and keep the old image to roll back'],
     'Describe your real steps, then one thing you would improve.'),
    ('servers', 'How do you secure a new Linux server that faces the internet?',
     ['SSH keys only: turn off password login, also for root',
      'A firewall such as ufw that opens only 22, 80 and 443',
      'Ports published by Docker can bypass ufw, so check them from outside',
      'Automatic security updates, and fail2ban against password guessing'],
     'Check from another machine which ports are really open, for example with nmap.'),
]


# Python coding tasks: question, points, tip, solution, tests.
CODING = [
    {
        'question': "Write a function count_words(text) that returns a dict of how many times each word appears. Ignore case and punctuation. Example: count_words('The cat saw the dog.') returns {'the': 2, 'cat': 1, 'saw': 1, 'dog': 1}.",
        'points': ['Lower case the text first',
                   'A regular expression picks out the words and drops punctuation',
                   'collections.Counter counts in one pass: O(n)',
                   'Ask what counts as a word: numbers, apostrophes, accents'],
        'tip': 'Ask what counts as a word before you code. Interviewers like that question.',
        'solution': r'''import re
from collections import Counter


def count_words(text):
    # A word is a run of letters, with an apostrophe allowed inside (don't).
    words = re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower())
    return dict(Counter(words))
''',
        'tests': r'''assert count_words('The cat saw the dog.') == {'the': 2, 'cat': 1, 'saw': 1, 'dog': 1}
assert count_words('') == {}
assert count_words("Don't stop, don't!") == {"don't": 2, 'stop': 1}
''',
    },
    {
        'question': 'Write a function dedupe(items) that returns the items without repeats, keeping the first time each one appears. Example: dedupe([3, 1, 3, 2, 1]) returns [3, 1, 2].',
        'points': ['Keeps the order of first appearance',
                   'Uses a set to remember what was seen (fast lookups)',
                   'One pass over the list: O(n) time',
                   'Handles an empty list'],
        'tip': 'Say the time and memory cost out loud before you write code.',
        'solution': r'''def dedupe(items):
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out
''',
        'tests': r'''assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]
assert dedupe([]) == []
assert dedupe(['a', 'a', 'a']) == ['a']
''',
    },
    {
        'question': "Write a function group_by(records, key) that groups a list of dicts by the value of one field and returns a dict of lists. Example: group_by([{'name': 'Ana', 'form': 'F1'}, {'name': 'Ben', 'form': 'F2'}, {'name': 'Eli', 'form': 'F1'}], 'form') returns {'F1': [the Ana and Eli dicts], 'F2': [the Ben dict]}.",
        'points': ['defaultdict(list) saves checking whether the key exists',
                   'One pass: O(n) time',
                   'Records keep their original order inside each group',
                   'Decide what to do when a record has no such field'],
        'tip': 'Mention that itertools.groupby only groups items next to each other, so it needs sorted data first.',
        'solution': r'''from collections import defaultdict


def group_by(records, key):
    groups = defaultdict(list)
    for record in records:
        groups[record[key]].append(record)
    return dict(groups)
''',
        'tests': r'''rows = [{'name': 'Ana', 'form': 'F1'}, {'name': 'Ben', 'form': 'F2'}, {'name': 'Eli', 'form': 'F1'}]
assert group_by(rows, 'form') == {'F1': [rows[0], rows[2]], 'F2': [rows[1]]}
assert list(group_by(rows, 'form')) == ['F1', 'F2']
assert group_by([], 'form') == {}
''',
    },
    {
        'question': 'Write a function merge_intervals(intervals) that takes a list of (start, end) pairs and merges the ones that overlap or touch, sorted by start. Example: merge_intervals([(1, 3), (2, 6), (8, 10)]) returns [(1, 6), (8, 10)].',
        'points': ['Sort by start first: O(n log n)',
                   'Compare each interval only with the last merged one',
                   'Take the larger of the two ends, because one interval can sit inside another',
                   'Ask whether touching intervals like (1, 2) and (2, 3) should merge'],
        'tip': 'Real use: joining busy time slots in a calendar or a timetable.',
        'solution': r'''def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            # It overlaps the last one: stretch that one's end if needed.
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [tuple(pair) for pair in merged]
''',
        'tests': r'''assert merge_intervals([(1, 3), (2, 6), (8, 10)]) == [(1, 6), (8, 10)]
assert merge_intervals([(5, 7), (1, 2), (2, 4)]) == [(1, 4), (5, 7)]
assert merge_intervals([(1, 10), (2, 3)]) == [(1, 10)]
assert merge_intervals([]) == []
''',
    },
    {
        'question': 'Write a function two_sum(nums, target) that returns the positions (i, j), with i < j, of two numbers that add up to target, or None if there are none. Example: two_sum([2, 7, 11, 15], 9) returns (0, 1).',
        'points': ['Two loops work but cost O(n^2)',
                   'A dict from value to position gives O(n) in one pass',
                   'Look for the partner before storing the current number, so one item is not used twice',
                   'Return None when no pair exists'],
        'tip': 'Say the slow idea in one sentence first, then improve it. That shows how you think.',
        'solution': r'''def two_sum(nums, target):
    seen = {}  # value -> position
    for i, num in enumerate(nums):
        partner = target - num
        if partner in seen:
            return (seen[partner], i)
        seen[num] = i
    return None
''',
        'tests': r'''assert two_sum([2, 7, 11, 15], 9) == (0, 1)
assert two_sum([3, 2, 4], 6) == (1, 2)
assert two_sum([3, 3], 6) == (0, 1)
assert two_sum([1, 2], 7) is None
''',
    },
    {
        'question': "Write a function group_anagrams(words) that puts words made of the same letters into groups, in the order each group first appears. Example: group_anagrams(['eat', 'tea', 'tan', 'ate', 'nat', 'bat']) returns [['eat', 'tea', 'ate'], ['tan', 'nat'], ['bat']].",
        'points': ['The sorted letters of a word make a key shared by all its anagrams',
                   'A dict of lists groups them in one pass',
                   'Time O(n k log k) for n words of length k',
                   'Ask about capitals and spaces before you start'],
        'tip': 'Say the key idea first: the same letters give the same sorted string.',
        'solution': r'''from collections import defaultdict


def group_anagrams(words):
    groups = defaultdict(list)
    for word in words:
        groups[''.join(sorted(word))].append(word)
    return list(groups.values())
''',
        'tests': r'''assert group_anagrams(['eat', 'tea', 'tan', 'ate', 'nat', 'bat']) == [['eat', 'tea', 'ate'], ['tan', 'nat'], ['bat']]
assert group_anagrams([]) == []
assert group_anagrams(['abc']) == [['abc']]
''',
    },
    {
        'question': 'Write a function rolling_average(values, window) that returns the moving average over window values next to each other. Example: rolling_average([1, 2, 3, 4, 5], 3) returns [2.0, 3.0, 4.0].',
        'points': ['Keep a running total: add the new value, take away the one that left',
                   'O(n) time, not O(n times window)',
                   'No result until the window is full; refuse a window below 1',
                   'In pandas: s.rolling(3).mean(), which gives NaN until the window is full'],
        'tip': 'Mention the pandas one liner, then show you can write it by hand.',
        'solution': r'''def rolling_average(values, window):
    if window < 1:
        raise ValueError('window must be at least 1')
    out = []
    total = 0
    for i, value in enumerate(values):
        total += value
        if i >= window:
            total -= values[i - window]  # this value has left the window
        if i >= window - 1:
            out.append(total / window)
    return out
''',
        'tests': r'''assert rolling_average([1, 2, 3, 4, 5], 3) == [2.0, 3.0, 4.0]
assert rolling_average([10, 20], 3) == []
assert rolling_average([4, 8], 1) == [4.0, 8.0]
''',
    },
    {
        'question': 'Write a function flatten(nested) that turns a list of lists, nested to any depth, into one flat list. Example: flatten([1, [2, [3, 4]], 5]) returns [1, 2, 3, 4, 5].',
        'points': ['Recursion: a list inside the list is the same problem again',
                   'The base case is an item that is not a list',
                   'Strings stay whole, not split into letters',
                   'Very deep nesting can hit the recursion limit; a loop with a stack avoids it'],
        'tip': 'Ask what counts as nested (only lists, or tuples too) before you code.',
        'solution': r'''def flatten(nested):
    out = []
    for item in nested:
        if isinstance(item, list):
            out.extend(flatten(item))
        else:
            out.append(item)
    return out
''',
        'tests': r'''assert flatten([1, [2, [3, 4]], 5]) == [1, 2, 3, 4, 5]
assert flatten([]) == []
assert flatten([[], [[]], 'ab']) == ['ab']
''',
    },
    {
        'question': 'Write a function chunk(items, size) that splits a list into lists of size items; the last one may be shorter. Example: chunk([1, 2, 3, 4, 5], 2) returns [[1, 2], [3, 4], [5]].',
        'points': ['range with a step of size gives the start of each chunk',
                   'A slice past the end does not fail, so the last chunk is just shorter',
                   'Refuse a size below 1',
                   'Real use: sending records to an API in groups of 100'],
        'tip': 'Ask what to do with a short last chunk: keep it, fill it or drop it.',
        'solution': r'''def chunk(items, size):
    if size < 1:
        raise ValueError('size must be at least 1')
    return [items[i:i + size] for i in range(0, len(items), size)]
''',
        'tests': r'''assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
assert chunk([], 3) == []
assert chunk([1, 2], 5) == [[1, 2]]
''',
    },
    {
        'question': "Write a function is_cameroon_phone(number) that returns True for a Cameroon mobile number: +237, then 9 digits, the first one a 6. Spaces are allowed and ignored. Example: is_cameroon_phone('+237 6 12 34 56 78') returns True and is_cameroon_phone('+237 2 12 34 56 78') returns False.",
        'points': ['fullmatch, not match or search, so nothing extra can come before or after',
                   'Escape the plus sign in the pattern',
                   'Use [0-9]: \\d also accepts digits from other alphabets',
                   'Remove spaces first, and ask about dots, dashes and a missing +237'],
        'tip': 'Test the edges out loud: 8 digits, 10 digits, and a number that starts with 2.',
        'solution': r'''import re

# +237, then a 6, then 8 more digits.
PHONE = re.compile(r'\+2376[0-9]{8}')


def is_cameroon_phone(number):
    return PHONE.fullmatch(number.replace(' ', '')) is not None
''',
        'tests': r'''assert is_cameroon_phone('+237 6 12 34 56 78')
assert not is_cameroon_phone('+237 2 12 34 56 78')
assert not is_cameroon_phone('+23761234567')
assert not is_cameroon_phone('+2376123456789')
''',
    },
    {
        'question': "Write a function parse_csv(lines) that takes CSV lines, the first one being the header, and returns a list of dicts. Strip spaces around values and skip blank lines. Example: parse_csv(['name,age', 'Ana, 30']) returns [{'name': 'Ana', 'age': '30'}].",
        'points': ['Use the csv module: it handles quotes and commas inside values',
                   'The first row gives the field names',
                   'zip pairs each field name with its value',
                   'In real work csv.DictReader does most of this for you'],
        'tip': 'Show the edge case you know: a value with a comma inside quotes.',
        'solution': r'''import csv


def parse_csv(lines):
    rows = csv.reader(lines)
    header = [name.strip() for name in next(rows, [])]
    out = []
    for row in rows:
        if not any(cell.strip() for cell in row):
            continue  # a blank line
        out.append({name: cell.strip() for name, cell in zip(header, row)})
    return out
''',
        'tests': r'''assert parse_csv(['name,age', 'Ana, 30']) == [{'name': 'Ana', 'age': '30'}]
assert parse_csv(['name,town', '"Smith, Ana",Bamenda', '']) == [{'name': 'Smith, Ana', 'town': 'Bamenda'}]
assert parse_csv([]) == []
''',
    },
    {
        'question': "Write a function top_n(records, field, n) that returns the n records with the highest value in field, highest first. Example: top_n([{'name': 'Ana', 'score': 12}, {'name': 'Ben', 'score': 18}, {'name': 'Eli', 'score': 15}], 'score', 2) returns the Ben and Eli records, in that order.",
        'points': ['sorted with a key and reverse=True, then a slice: O(n log n)',
                   'heapq.nlargest gives the same result in O(n log k) for the top k',
                   'A key function (a lambda or operator.itemgetter) picks the field',
                   'Say what happens with ties and when n is bigger than the list'],
        'tip': 'Write the simple sorted version first, then mention the heap.',
        'solution': r'''import heapq


def top_n(records, field, n):
    # Same result as sorted(records, key=..., reverse=True)[:n].
    return heapq.nlargest(n, records, key=lambda record: record[field])
''',
        'tests': r'''rows = [{'name': 'Ana', 'score': 12}, {'name': 'Ben', 'score': 18}, {'name': 'Eli', 'score': 15}]
assert [r['name'] for r in top_n(rows, 'score', 2)] == ['Ben', 'Eli']
assert len(top_n(rows, 'score', 10)) == 3
assert top_n([], 'score', 3) == []
''',
    },
    {
        'question': 'Write a function second_largest(nums) that returns the second largest distinct number, or None if there is none. Example: second_largest([4, 9, 2, 9, 7]) returns 7.',
        'points': ['One pass with two variables: O(n) time, O(1) memory',
                   'Repeats of the largest number do not count',
                   'Return None when there are fewer than two different values',
                   'The short way, sorted(set(nums))[-2], works but costs O(n log n)'],
        'tip': 'Ask about repeats first: for [9, 9, 7], is the answer 9 or 7?',
        'solution': r'''def second_largest(nums):
    first = second = None
    for num in nums:
        if first is None or num > first:
            first, second = num, first
        elif num != first and (second is None or num > second):
            second = num
    return second
''',
        'tests': r'''assert second_largest([4, 9, 2, 9, 7]) == 7
assert second_largest([5, 5]) is None
assert second_largest([]) is None
assert second_largest([-3, -1, -2]) == -2
''',
    },
    {
        'question': "Write a function is_balanced(text) that returns True when every (, [ and { in the text is closed in the right order. Other characters are ignored. Example: is_balanced('{[()]}') returns True and is_balanced('([)]') returns False.",
        'points': ['A stack: push each opening bracket, pop on each closing one',
                   'The popped bracket must match the closing one',
                   'A closing bracket with an empty stack means False',
                   'At the end the stack must be empty: O(n) time'],
        'tip': 'Walk through ([)] by hand. It shows why a simple counter is not enough.',
        'solution': r'''def is_balanced(text):
    pairs = {')': '(', ']': '[', '}': '{'}
    stack = []
    for char in text:
        if char in '([{':
            stack.append(char)
        elif char in pairs:
            if not stack or stack.pop() != pairs[char]:
                return False
    return not stack
''',
        'tests': r'''assert is_balanced('{[()]}')
assert not is_balanced('([)]')
assert not is_balanced('(()')
assert is_balanced('print(x[0])')
''',
    },
    {
        'question': "Write a class Student with a name, a method add_mark(mark) that accepts marks from 0 to 20 and raises ValueError for others, and a method average() that returns the average rounded to 2 decimals, or None when there are no marks. Example: after add_mark(12) and add_mark(15), average() returns 13.5.",
        'points': ['__init__ gives each object its own list of marks',
                   'add_mark checks its input and raises ValueError on a bad mark',
                   'average returns None with no marks instead of dividing by zero',
                   'The data and the rules about it live together in one class'],
        'tip': 'Explain why marks = [] goes inside __init__ and not on the class or as a default argument.',
        'solution': r'''class Student:
    def __init__(self, name):
        self.name = name
        self.marks = []

    def add_mark(self, mark):
        if not 0 <= mark <= 20:
            raise ValueError('a mark must be between 0 and 20')
        self.marks.append(mark)

    def average(self):
        if not self.marks:
            return None
        return round(sum(self.marks) / len(self.marks), 2)
''',
        'tests': r'''s = Student('Ana')
assert s.average() is None
s.add_mark(12)
s.add_mark(15)
assert s.average() == 13.5
try:
    s.add_mark(21)
    refused = False
except ValueError:
    refused = True
assert refused and s.marks == [12, 15]
''',
    },
    {
        'question': 'Write a function missing_ids(ids, start, end) that returns, in order, the IDs from start to end (both included) that are not in ids. Example: missing_ids([1, 2, 4, 7], 1, 7) returns [3, 5, 6].',
        'points': ['Turn the list into a set for fast lookups',
                   'range(start, end + 1), because range stops before its end',
                   'O(n + m) time, not O(n times m) with lookups in a list',
                   'Repeats and IDs outside the range do no harm'],
        'tip': 'For a data role, add that PostgreSQL does the same with generate_series and a LEFT JOIN.',
        'solution': r'''def missing_ids(ids, start, end):
    present = set(ids)
    return [n for n in range(start, end + 1) if n not in present]
''',
        'tests': r'''assert missing_ids([1, 2, 4, 7], 1, 7) == [3, 5, 6]
assert missing_ids([], 1, 3) == [1, 2, 3]
assert missing_ids([3, 1, 2, 2], 1, 3) == []
''',
    },
    {
        'question': "Write a function run_length(text) that writes each run of the same character as the character followed by its count. Example: run_length('aaabcc') returns 'a3b1c2'.",
        'points': ['itertools.groupby groups runs of the same character that sit together',
                   'Count each run and join the parts',
                   'Build a list of parts and join once, instead of adding strings in a loop',
                   'Ask about digits in the input: they make the result hard to decode'],
        'tip': 'Offer to write the decoder too. It tests the same idea backwards.',
        'solution': r'''from itertools import groupby


def run_length(text):
    return ''.join(f'{char}{len(list(run))}' for char, run in groupby(text))
''',
        'tests': r'''assert run_length('aaabcc') == 'a3b1c2'
assert run_length('') == ''
assert run_length('zzzzzzzzzzzz') == 'z12'
''',
    },
    {
        'question': 'Write a generator read_in_batches(rows, size) that yields lists of up to size items from any iterable, such as an open file, without reading it all into memory. Example: list(read_in_batches(range(5), 2)) returns [[0, 1], [2, 3], [4]].',
        'points': ['yield gives one batch at a time, so memory stays small',
                   'iter() once, then islice takes the next size items from the same stream',
                   'Stop when a batch comes back empty',
                   'Python 3.12 added itertools.batched, which does this and yields tuples'],
        'tip': 'Link it to loading a large export into a database in batches.',
        'solution': r'''from itertools import islice


def read_in_batches(rows, size):
    if size < 1:
        raise ValueError('size must be at least 1')
    it = iter(rows)
    while True:
        batch = list(islice(it, size))
        if not batch:
            return
        yield batch
''',
        'tests': r'''assert list(read_in_batches(range(5), 2)) == [[0, 1], [2, 3], [4]]
assert list(read_in_batches([], 3)) == []
batches = read_in_batches(iter(range(10 ** 9)), 3)
assert next(batches) == [0, 1, 2]
''',
    },
    {
        'question': 'Write a function fib(n) that returns the nth Fibonacci number (fib(0) is 0, fib(1) is 1) and remembers the answers it has already worked out. Example: fib(10) returns 55.',
        'points': ['Plain recursion repeats work: the calls grow exponentially',
                   'functools.cache (or lru_cache) stores each answer, so the time becomes O(n)',
                   'Base cases: fib(0) is 0 and fib(1) is 1',
                   'A loop with two variables avoids the recursion limit for large n'],
        'tip': 'Draw the call tree for fib(5) to show the repeated work.',
        'solution': r'''from functools import cache


@cache
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
''',
        'tests': r'''assert fib(0) == 0
assert fib(1) == 1
assert fib(10) == 55
assert fib(50) == 12586269025
''',
    },
    {
        'question': 'Write a function rotate(items, k) that returns a new list moved k places to the right, with items from the end wrapping round to the front. Example: rotate([1, 2, 3, 4, 5], 2) returns [4, 5, 1, 2, 3].',
        'points': ['k % len(items) handles a k larger than the list',
                   'Two slices join the end and the start: O(n)',
                   'Guard the empty list, because % by zero fails',
                   'collections.deque has rotate(k) built in'],
        'tip': 'Check k = 0 by hand: items[-0:] is the whole list, so it still works.',
        'solution': r'''def rotate(items, k):
    if not items:
        return []
    k %= len(items)
    return items[-k:] + items[:-k]
''',
        'tests': r'''assert rotate([1, 2, 3, 4, 5], 2) == [4, 5, 1, 2, 3]
assert rotate([1, 2, 3], 4) == [3, 1, 2]
assert rotate([1, 2, 3], 0) == [1, 2, 3]
assert rotate([], 3) == []
''',
    },
]
