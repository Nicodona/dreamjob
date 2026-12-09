"""Git and GitHub: daily commands, branches, rebase, the GitHub workflow, then interview answers."""
from textwrap import dedent


def _code(text):
    return dedent(text).strip('\n')


TRACK = {
    'key': 'git',
    'name': 'Git and GitHub',
    'blurb': 'Every project you build lives in Git and GitHub, and every interview expects you to explain branches, merges and how to undo a mistake safely.',
    'lessons': [
        {
            'level': 'Basics',
            'title': 'The three places and the daily commands',
            'goal': 'Say where a change lives at each step and use the daily commands without fear.',
            'points': [
                'The working tree is the files you edit. The staging area (the index) is what goes into '
                'the next commit. The repository is the saved history of commits.',
                'git add copies changes from the working tree to staging. git commit saves what is staged '
                'as a new commit. Changes you did not add stay out of it.',
                'A commit is a snapshot of the whole project with a message, an author and a link to its '
                'parent. Its id is a hash, shown short like a1b2c3d.',
                'git status shows what changed and what is staged. git diff shows changes not yet staged; '
                'git diff --staged shows what the next commit will hold.',
                'git fetch downloads new commits from the remote and changes none of your files. git pull '
                'is a fetch plus a merge into your branch. git push sends your commits up.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    git status
                    git diff                       # changed, not staged yet
                    git add core/views/api.py
                    git diff --staged              # what the next commit holds
                    git commit -m "Fix the week filter on the jobs list"
                    git log --oneline -5           # the last five commits
                    git pull                       # get new commits from GitHub
                    git push                       # send yours up
                '''),
                'note': 'A normal round: look, stage one file, check it, commit, then sync with GitHub.',
            },
            'quiz': [
                {'q': 'You edited two files, ran git add on one of them, then git commit. What is in the commit?',
                 'options': ['Both files', 'Only the file you added', 'Nothing, you must add both first'],
                 'answer': 1,
                 'why': ('A commit saves only what is staged. '
                         'The other file stays changed in your working tree.')},
                {'q': 'Which command shows exactly what your next commit will contain?',
                 'options': ['git diff', 'git log', 'git fetch', 'git diff --staged'],
                 'answer': 3,
                 'why': ('git diff --staged compares staging with the last commit. '
                         'Plain git diff shows only what you have not staged.')},
                {'q': 'You want to see what is new on GitHub without touching your files. Which command?',
                 'options': ['git fetch', 'git pull', 'git reset'],
                 'answer': 0,
                 'why': ('fetch only downloads commits and updates origin/main. '
                         'pull would also merge them into your branch.')},
            ],
        },
        {
            'level': 'Basics',
            'title': 'Branches, merging and conflicts',
            'goal': 'Work on a branch, merge it back, and fix a conflict calmly.',
            'points': [
                'A branch is a name that points to a commit and moves forward as you commit. Making one '
                'is cheap. HEAD shows where you are now, usually a branch.',
                'Create and switch with git switch -c name. Commit your work, switch back to main, '
                'then run git merge name.',
                'Fast forward: if main has no new commits since you branched, Git just moves main up to '
                'your last commit. No merge commit is made.',
                'If both sides have new commits, Git makes a merge commit with two parents. '
                'git merge --no-ff makes a merge commit even when a fast forward was possible.',
                'A conflict happens when both sides changed the same lines. Git marks them with <<<<<<<, '
                '======= and >>>>>>>. Edit the file to the right result, git add it, then git commit.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    git switch -c fix-report-rank      # new branch from where you are
                    # edit, then commit the tracked files you changed
                    git commit -am "Fix rank on the report card"
                    git switch main
                    git pull
                    git merge fix-report-rank          # fast forward or a merge commit
                    # on a conflict:
                    git status                         # lists the files in conflict
                    # edit each file, keep the right lines, remove the markers
                    git add school/reports.py
                    git commit                         # finishes the merge
                    git branch -d fix-report-rank      # delete the merged branch
                '''),
                'note': 'A branch from start to finish, including what to do when the merge stops on a conflict.',
            },
            'quiz': [
                {'q': 'You branched from main and made 3 commits. Nobody touched main. What does git merge do?',
                 'options': ['Makes a merge commit with two parents',
                             'Moves main forward to your last commit',
                             'Stops with a conflict',
                             'Rebases your commits'],
                 'answer': 1,
                 'why': ('main is behind your branch on the same line, so Git only moves the name. '
                         'That is a fast forward.')},
                {'q': 'When does a merge conflict happen?',
                 'options': ['When both branches changed the same lines of a file',
                             'When the branches changed different files',
                             'Every time both branches have new commits'],
                 'answer': 0,
                 'why': ('Git combines different files and different lines by itself. '
                         'It stops only when both sides changed the same part.')},
                {'q': 'You fixed the conflict markers in a file. What comes next?',
                 'options': ['git push --force',
                             'Start the merge again',
                             'git add the file, then git commit'],
                 'answer': 2,
                 'why': ('git add tells Git the conflict is solved. '
                         'The commit then records the merge.')},
            ],
        },
        {
            'level': 'Working',
            'title': 'Rebase or merge, and when never to rebase',
            'goal': 'Explain what rebase does, when it helps, and why you never rebase shared history.',
            'points': [
                'Merge joins two histories with a merge commit. Nothing is rewritten, and the history '
                'shows what really happened, branches and all.',
                'Rebase replays your commits on top of another branch. The history becomes a straight '
                'line, but your commits get new ids because they are new commits.',
                'Use rebase to tidy your own branch before you share it: git rebase main to catch up, '
                'or git rebase -i to squash small fix commits into one.',
                'Never rebase commits others have already pulled. Their copies keep the old ids, and the '
                'next pull mixes old and new copies. The rule: rebase private work, merge shared work.',
                'If you must push a rebased branch that only you use, use git push --force-with-lease. '
                'It refuses when the remote has commits you have not fetched; plain --force does not.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    # on your own feature branch, catch up with main
                    git switch feature-ca-marks
                    git fetch origin
                    git rebase origin/main
                    # a conflict? fix the file, then:
                    git add school/views.py
                    git rebase --continue          # or git rebase --abort to go back
                    # the branch was pushed before, but only you use it
                    git push --force-with-lease

                    # keep a straight line when you pull
                    git pull --rebase
                '''),
                'note': ('Rebase your own branch onto the latest main and push it safely; '
                         'git pull --rebase puts your local commits on top of what you pulled.'),
            },
            'quiz': [
                {'q': 'Why do rebased commits get new ids?',
                 'options': ['Their parent changed, so they are new commits',
                             'Rebase deletes the old history on GitHub',
                             'GitHub gives new ids on every push'],
                 'answer': 0,
                 'why': ('A commit id is a hash of its content and its parent. '
                         'A new parent means a new id.')},
                {'q': 'Your teammate already pulled your branch. You want a cleaner history. What do you do?',
                 'options': ['Rebase it and git push --force',
                             'Leave it and merge, or agree with the team before any rewrite',
                             'Delete the branch on GitHub and push it again'],
                 'answer': 1,
                 'why': ('Rewriting shared commits breaks everyone who has the old ones. '
                         'Merging keeps their copies valid.')},
                {'q': 'What does git push --force-with-lease add over --force?',
                 'options': ['It also pushes your tags',
                             'It makes a backup branch on GitHub',
                             'It skips the hooks',
                             'It refuses if the remote has commits you have not fetched'],
                 'answer': 3,
                 'why': ('It checks the remote is where you last saw it. '
                         'So you cannot wipe out a push you did not know about.')},
            ],
        },
        {
            'level': 'Working',
            'title': 'GitHub workflow: pull requests, review, secrets',
            'goal': 'Run a clean GitHub workflow with pull requests, a protected main and no secrets in the repo.',
            'points': [
                'A pull request (PR) asks to merge one branch into another. Reviewers read the diff, '
                'comment, ask for changes or approve. Checks like tests run on it.',
                'A fork is your own copy of someone else\'s repo on GitHub. You push to your fork and open '
                'a PR to the original. Inside your own team you use branches instead.',
                'Protect main with a ruleset or a branch protection rule: require a PR, at least one '
                'approval and passing checks, and block force pushes.',
                'A .gitignore lists files Git should not track: .env, .venv/, node_modules/, '
                '__pycache__/, build output. It does not untrack a file that is already committed.',
                'Never commit secrets. If one is pushed, change it at once (a new password or key). '
                'Deleting it in a new commit is not enough: it stays in the history.',
            ],
            'example': {
                'lang': 'bash',
                'code': _code('''
                    # .env was committed by mistake: stop tracking it, keep the file
                    echo ".env" >> .gitignore
                    git rm --cached .env
                    git commit -m "Stop tracking .env"
                    # then change every secret that was in it

                    # a normal pull request round
                    git switch -c add-fee-report
                    git push -u origin add-fee-report
                    # open the PR on GitHub, get a review, merge it there
                    git switch main
                    git pull
                '''),
                'note': 'How to untrack a file that should never have been committed, and the commands around a pull request.',
            },
            'quiz': [
                {'q': 'You want to send a fix to an open source project where you have no write access. What do you do?',
                 'options': ['Fork the repo, push to your fork, then open a pull request',
                             'Clone it, commit locally, and push straight to their main',
                             'Push a new branch to their repo and merge it yourself'],
                 'answer': 0,
                 'why': ('A fork is a copy you can push to. '
                         'The pull request asks the owners to take your change.')},
                {'q': 'You added .env to .gitignore, but git status still shows changes to .env. Why?',
                 'options': ['.gitignore works only after a push',
                             'The file was already tracked, and .gitignore does not untrack it',
                             'The pattern needs a slash in front'],
                 'answer': 1,
                 'why': ('.gitignore only stops new files from being added. '
                         'Run git rm --cached .env to stop tracking it.')},
                {'q': 'You pushed an AWS access key to GitHub by mistake. What is the first thing to do?',
                 'options': ['Delete it in a new commit',
                             'Make the repo private',
                             'Deactivate the key and make a new one',
                             'Rename the file'],
                 'answer': 2,
                 'why': ('The key is in the history and bots may have copied it already. '
                         'Only a new key makes the old one useless.')},
            ],
        },
        {
            'level': 'Interview',
            'title': 'Interview: GitHub Actions and undoing safely',
            'goal': 'Read a small GitHub Actions workflow and pick the safe way to undo any mistake.',
            'points': [
                'GitHub Actions runs workflows from YAML files in .github/workflows/. A workflow has '
                'triggers (on: push, pull_request), jobs, and steps that run commands or use actions.',
                'Each job runs on a fresh runner like ubuntu-latest. Steps check out the code, set up Python, '
                'install and test. Secrets live in the repo settings and are read as ${{ secrets.NAME }}.',
                'git restore file throws away edits you have not staged. git restore --staged file '
                'unstages it but keeps the edits. Neither one changes history.',
                'git revert makes a new commit that undoes an old one, so it is safe on shared branches. '
                'git reset moves the branch back and drops commits: use it only on work not pushed yet.',
                'reset --soft keeps the changes staged, --mixed (the default) keeps them unstaged, --hard '
                'throws them away. Lost a commit? git reflog lists where HEAD has been, so you can get it back.',
            ],
            'example': {
                'lang': 'yaml',
                'code': _code('''
                    name: tests
                    on:
                      push:
                        branches: [main]
                      pull_request:
                    jobs:
                      test:
                        runs-on: ubuntu-latest
                        steps:
                          - uses: actions/checkout@v4
                          - uses: actions/setup-python@v5
                            with:
                              python-version: "3.12"
                          - run: pip install -r requirements.txt
                          - run: python manage.py test
                            env:
                              SECRET_KEY: ${{ secrets.SECRET_KEY }}
                '''),
                'note': ('Run the Django tests on every push to main and on every pull request, '
                         'with the secret key taken from the repo secrets.'),
            },
            'quiz': [
                {'q': 'A bad commit is on main on GitHub and others have pulled it. How do you undo it?',
                 'options': ['git reset --hard HEAD~1, then force push',
                             'git revert the commit, then push',
                             'Delete the repo and push again',
                             'git restore the files'],
                 'answer': 1,
                 'why': ('revert adds a new commit that undoes the bad one. '
                         'Nobody else\'s history breaks.')},
                {'q': 'You ran git reset --hard and lost a commit you needed. What can bring it back?',
                 'options': ['git reflog, then git branch or git reset to its id',
                             'Nothing, it is gone',
                             'git fetch'],
                 'answer': 0,
                 'why': ('The commit still exists for a while after a reset. '
                         'reflog shows its id, and you point a branch at it again.')},
                {'q': 'In a workflow, where should a deploy password go?',
                 'options': ['In the YAML file',
                             'In a comment in the code',
                             'In the repo secrets, read as ${{ secrets.NAME }}',
                             'In the commit message'],
                 'answer': 2,
                 'why': ('Repo secrets are encrypted and hidden in the logs. '
                         'Anything in a file or a commit is readable by everyone with the repo.')},
            ],
        },
    ],
}
