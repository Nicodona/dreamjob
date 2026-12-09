# DreamJob

Njei's own job search companion, built 2026-12-08. One owner, one account.
Every Tuesday it finds jobs for his resume, prepares the documents for each,
tracks every application, and gives him practice every day (one interview
question, one lesson on his stack, one French lesson) until he says he has a job.
Live at https://apply.martac.org since 2026-12-08. The workspace rules in
`../CLAUDE.md` apply (plain words, no long dashes, deploy only on "deploy").

**State on 2026-12-08: deployed** (`/opt/dreamjob`, containers `dream-web` and
`dream-db`, n8n workflow "DreamJob Clock" active, first search run, WhatsApp and
email accepted by the gateway and the relay). Repo `Nicodona/dreamjob`, branch
`master`, remote `origin`. Still open: no APK, no `ANTHROPIC_API_KEY`.

**2026-12-09, built, NOT deployed** (the server still runs 8683f0a; this batch
also carries 4867569, the job ranking, and migrations 0002 and 0003):
1. **Your stack** in Learn: 13 tracks of 5 lessons (Python, data analysis, SQL,
   Django and DRF, React, Power BI, Git, server commands, Docker, Nginx, Caddy,
   AWS, DigitalOcean), each with points, one example and a 3 question quiz
   with a "why" per answer. Text in `core/services/skill_content/<track>.py`,
   rules in its `__init__.py`, checked by
   `python -m core.services.skill_content.check`. One a day joins the daily
   plan (`DailyPlan.skill`), every lesson 1 before any lesson 2.
2. **Practice**: 34 more questions (data analysis, React, Power BI, Git, cloud,
   servers) and 20 Python coding tasks with a model solution and asserts
   (`core/services/practice_extra.py`). The solution shows after he answers.
   His code is never run on the server.
3. **A small free AI on the server**: the `dream-llm` container (Ollama
   0.40.21, internal network only, 1.5 CPUs with a low CPU share, 3 GB,
   2048 token window, unloads after 5 idle minutes). It IS installed and running since 2026-12-09
   (model `llama3.2:3b` in the `dream_llm` volume); dream-web only uses it
   after the deploy and the `.env` lines below. See "AI" below.
Later deploys: steps 3 and the tests of "First deploy" below; the domain and
n8n steps are done. The server's `.env` holds the ShortMesh token and device
copied from `/opt/mentor/deploy/.env` (the platform's own number).

## Layout

```
backend/        Django 6 + DRF (project jobapi/, app core/), SQLite locally, Postgres on the server
  core/services/
    profile_seed.py  the owner's profile from his two resumes, skill weights, gap words
    sources.py       seven free job feeds (remotive, remoteok, jobicy, himalayas, workingnomads,
                     weworkremotely, arbeitnow with its visa filter), one plain shape
    platforms.py     12 AI training sign up pages (Alignerr first), always on the list
    matching.py      score 0-100, who may apply from Cameroon (yes, maybe, no), five lists
                     (fit, stretch, high_pay, travel, ai_training), the week's choices, learning
    weekly.py        the Tuesday run: read, judge, keep, choose 5, open applications with packs and days
    daily.py         the day's plan, morning and evening messages, 30 days of silence closes an application
    packs.py         the application pack (resume summary, bullets, cover letter, form answers,
                     email, steps, follow-ups): Claude when a key is set, rules otherwise
    docs.py          resume and cover letter as PDF (reportlab) and Word (python-docx)
    interview.py     99 questions (45 here, the rest in practice_extra.py), next question, feedback
                     (Claude, the small model or rules), questions per job (Claude only)
    french.py        30 lessons A1 to B1, quiz marking (2 of 3 passes)
    review.py        why an application ended, lessons from a test, patterns across all results
    notify.py        WhatsApp (ShortMesh) and email (n8n relay); every message kept in Message
    ai.py            the one door to AI: Claude, then the small model on the server (dream-llm)
    skills.py        stack lessons: load, next lesson, quiz, the lesson tutor ("Ask the AI helper")
    skill_content/   the 13 tracks of stack lessons, one module each, and check.py
    practice_extra.py  tech interview questions and the 20 coding tasks
  core/views/     api.py (the app), internal.py (what n8n calls), webapp.py (the website's pages)
  core/tests/     35 tests (test_all.py, test_learning.py), no network, nothing sent
  webapp/         the built website, COMMITTED (mobile/build_web.sh makes it)
mobile/         Expo 54 app "DreamJob", package com.martiantech.dreamjob: Android APK and the website
  src/screens/    SignIn, Today, Jobs, Job, Track, Application, Practice, Learn, Lesson, Skill, Me
  src/learning.js the code block and the "Ask the AI helper" box
deploy/         docker-compose.yml (dream-web, dream-db, dream-llm), caddy-dream.snippet, enable_domain.sh,
                deploy_dreamjob.sh, n8n/dreamjob-clock.json, .env.example
```

## Rules of this app

- **It never applies by itself.** It prepares everything and the owner sends:
  the form on the employer's site, or an email from his own mail app (a
  `mailto:` link). "I have applied" is always his tap. Do not add automatic
  form filling or sending in his name.
- **Never invent facts about him.** Packs use only the profile. The resume
  headline names his trade, never the advert's rank (no "Senior").
  Things only he knows go in [square brackets] for him to fill.
- **Honest about Cameroon.** `matching.region` reads who may apply. A single
  country, a US state, a country in the title, a long country list without
  Cameroon, another language or a German advert mean "no", and those jobs are
  not kept. Platforms say "check that Cameroon is accepted".
- Nothing is sent unless `SEND_FOR_REAL=1` (server only). WhatsApp goes to the
  profile's phone (680949841), email to njeinicodona@gmail.com: his own.
- Without `ANTHROPIC_API_KEY` everything still works on rules and templates.
  With it, `AI_CALLS_PER_DAY` (60) caps spending.
- **AI** (`core/services/ai.py`): Claude first when it has a key and calls
  left, then the small model on the server (`LOCAL_AI_URL`), then rules. The
  tutor (`AI_LOCAL_FIRST=tutor`) asks the small model first, to save Claude.
  The small model (`llama3.2:3b`, the best judge of six tried on 2026-12-09)
  only does feedback on spoken and technical answers and the lesson tutor:
  never code (it called correct code wrong), application packs, reviews or job
  questions (it invents facts). It writes 2 to 3 words a second on this
  server: a tutor answer takes 1 to 2 minutes, a second question on the same
  lesson about 50 s (the lesson part is reused), feedback 1 to 2 minutes
  (`LOCAL_AI_TIMEOUT` 180 s, the app waits 200 s). Its feedback has no
  "stronger version" and scores last; it speaks to him as "you". Every call is an `AiCall` row (`provider` claude or local;
  `LOCAL_AI_CALLS_PER_DAY` caps it). A wrong shape, a cut off answer or no
  answer falls back to the rules. The app says who wrote each answer.
- The search stops when he taps "I got a job" in Me (`Profile.search_active`).
- The feeds ask for a named client: `JOB_FEED_USER_AGENT` is "DreamJob
  personal job reader". RemoteOK drops some other names.
- The website must fit every screen (phone, tablet, computer), like Posmedia.

## Run and check

```bash
cd backend
DEBUG=1 .venv/Scripts/python.exe manage.py test core            # 35 tests
DEBUG=1 .venv/Scripts/python.exe manage.py migrate
DEBUG=1 .venv/Scripts/python.exe manage.py setup_owner --password local-test-pass
DEBUG=1 .venv/Scripts/python.exe manage.py run_clock weekly --quiet   # a real search, about a minute, sends nothing
DEBUG=1 PUBLIC_BASE_URL=http://127.0.0.1:8123 .venv/Scripts/python.exe manage.py runserver 127.0.0.1:8123 --noreload
cd ../mobile && bash build_web.sh        # after any app change; restart runserver after it (WhiteNoise reads the files at start)
```

`run_clock weekly|morning|evening` does by hand what n8n does on schedule.
A browser check of every page at phone and computer size was done with
Playwright against the local server (38 checks).

## Next deploy (the 2026-12-09 batch)

1. Add to `/opt/dreamjob/deploy/.env` the `LOCAL_AI_*` and `AI_LOCAL_FIRST`
   lines of `.env.example`. Copy the new `docker-compose.yml` (already on the
   server since 2026-12-09, with a `.bak-20261209`).
2. Commit, then the archive and `deploy_dreamjob.sh` as in step 3 below. It
   backs up the database, migrates (0002, 0003) and `setup_owner
   --content-only` loads the 65 stack lessons and the new questions.
3. Test on the site: Learn > Your stack, one lesson and its quiz, Ask the AI
   helper, a coding task in Practice, Me > AI helpers.

## First deploy (done 2026-12-08, kept for a new server)

1. Git: `git init` is done locally. Create the private repo and commit first.
2. Server folder `/opt/dreamjob/deploy`: copy `docker-compose.yml`,
   `caddy-dream.snippet`, `enable_domain.sh`, and write `.env` from
   `.env.example` (new SECRET_KEY, POSTGRES_PASSWORD, INTERNAL_SECRET; the
   ShortMesh token and device are the platform's own number, the same values
   as `SYSTEM_SHORTMESH_TOKEN` and `SYSTEM_SHORTMESH_DEVICE` in
   `/opt/martacpost/deploy/.env`).
3. `git -c core.autocrlf=false archive --format=tar HEAD:backend` to
   `/tmp/dreamjob_backend.tar` on the server, then `deploy_dreamjob.sh`.
4. Once: `docker exec dream-web python manage.py setup_owner` prints the first
   password. Give it to the user; he changes it in Me.
5. `enable_domain.sh` adds `apply` to `PLATFORM_TLS_HOSTS`, rolls the platform
   web replicas with a stand-in (it uses Investam's `roll_platform_web.py`
   already on the server) and appends the Caddy block. Not in school hours
   without the user's word: it restarts the platform's web containers.
6. n8n: import `deploy/n8n/dreamjob-clock.json` with `__INTERNAL_SECRET__`
   replaced, and activate it. Tuesday 06:00 search, 07:00 morning message,
   19:30 evening reminder (Africa/Douala).
7. Test: the Me page's "Send me a test message" (to his own number and email),
   then `run_clock weekly` once.
8. APK (ask first): `eas init` once for the project id, bump nothing for 1.0.0,
   build in WSL as for Posmedia. The app's server address is in
   `mobile/app.json` (`extra.apiUrl`).

## Not done yet

- No push notifications in the app: the daily messages are WhatsApp and email.
- LinkedIn refuses automated reading, so the profile comes from the resumes;
  "More about me" in Me takes anything pasted from LinkedIn.
- Experience and skills are shown in Me but edited in `profile_seed.py` or the
  Django admin, on purpose, so resume facts do not drift.
- An in-app updater like Posmedia's (`appUpdate.js`) is not there.
