"""Where the weekly search reads jobs from. Each reader turns one free public
feed into the same plain shape. A feed that is down or has changed never stops
the others: its error is kept in the run's report and the search goes on.

The feeds (all free, no account, read once a week):
remotive.com, remoteok.com, jobicy.com, himalayas.app, workingnomads.com,
weworkremotely.com and arbeitnow.com (which also lists jobs with visa help).
"""
import html
import logging
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone as dt_timezone

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# Rough yearly rates to the US dollar, only to compare offers with each other.
TO_USD = {'USD': 1.0, 'EUR': 1.08, 'GBP': 1.27, 'CAD': 0.73, 'AUD': 0.66, 'CHF': 1.13, 'SEK': 0.095,
          'NOK': 0.093, 'DKK': 0.145, 'PLN': 0.25, 'INR': 0.012, 'SGD': 0.74, 'NZD': 0.6, 'BRL': 0.18,
          'ZAR': 0.055, 'JPY': 0.0066, 'MXN': 0.055}
PER_YEAR = {'yearly': 1, 'annual': 1, 'year': 1, 'annually': 1, 'monthly': 12, 'month': 12, 'weekly': 50,
            'week': 50, 'daily': 230, 'day': 230, 'hourly': 1900, 'hour': 1900}

_TAG = re.compile(r'<[^>]+>')
_SPACE = re.compile(r'[ \t\r\f\v]+')
_LINES = re.compile(r'\n\s*\n+')


def clean_text(raw, limit=6000):
    """Advert HTML as plain text, short enough to keep."""
    if not raw:
        return ''
    text = html.unescape(str(raw))
    text = re.sub(r'(?i)<\s*(br|/p|/div|/li|/h[1-6]|/tr)\s*/?>', '\n', text)
    text = re.sub(r'(?i)<\s*li[^>]*>', '- ', text)
    text = html.unescape(_TAG.sub(' ', text))
    text = _LINES.sub('\n\n', _SPACE.sub(' ', text)).strip()
    return text[:limit]


def _number(value):
    try:
        number = float(str(value).replace(',', '').strip())
        return number if number > 0 else None
    except (TypeError, ValueError):
        return None


def salary(low, high, currency='USD', period='yearly'):
    """(text to show, top of the range in US dollars a year) or ('', None)."""
    low, high = _number(low), _number(high)
    if not (low or high):
        return '', None
    currency = (currency or 'USD').upper()
    period = (period or 'yearly').lower()
    top = high or low
    usd = top * TO_USD.get(currency, 1.0) * PER_YEAR.get(period, 1)
    # A feed that says 60 when it means 60,000 a year.
    if usd < 1000 and PER_YEAR.get(period, 1) == 1:
        usd *= 1000
        low, high = (low or 0) * 1000 or None, (high or 0) * 1000 or None
    span = f'{int(low):,} to {int(high):,}' if low and high and low != high else f'{int(high or low):,}'
    unit = {1: 'a year', 12: 'a month', 50: 'a week', 230: 'a day', 1900: 'an hour'}[PER_YEAR.get(period, 1)]
    return f'{currency} {span} {unit}', int(usd)


def _when(value):
    """A feed's date (text or seconds) as an aware datetime, or None."""
    if value in (None, ''):
        return None
    try:
        if isinstance(value, (int, float)) or str(value).isdigit():
            return datetime.fromtimestamp(int(value), tz=dt_timezone.utc)
        parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt_timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


def _get(url, params=None):
    response = requests.get(url, params=params, timeout=settings.JOB_FEED_TIMEOUT,
                            headers={'User-Agent': settings.JOB_FEED_USER_AGENT, 'Accept': 'application/json, */*'})
    response.raise_for_status()
    return response


def _job(source, external_id, url, title, **more):
    return {
        'source': source, 'external_id': str(external_id)[:200], 'url': str(url)[:600],
        'title': clean_text(title, 250), 'company': clean_text(more.get('company', ''), 200),
        'location': clean_text(more.get('location', ''), 250), 'remote': more.get('remote', True),
        'description': clean_text(more.get('description', '')),
        'tags': [str(t).strip().lower()[:40] for t in (more.get('tags') or []) if str(t).strip()][:25],
        'salary_text': more.get('salary_text', '')[:120], 'salary_usd': more.get('salary_usd'),
        'posted_at': more.get('posted_at'), 'visa_help': bool(more.get('visa_help', False)),
    }


def remotive():
    jobs = []
    for category in ('software-dev', 'data', 'devops', 'qa', 'all-others'):
        for row in _get('https://remotive.com/api/remote-jobs', {'category': category, 'limit': 60}).json().get('jobs', []):
            text, usd = '', None
            raw = (row.get('salary') or '').strip()
            if raw:
                text = raw[:120]
                found = [float(n.replace(',', '')) * (1000 if k else 1)
                         for n, k in re.findall(r'(\d[\d,]*\.?\d*)\s*(k)?', raw.lower()) if n.strip(',')]
                found = [n for n in found if n >= 1000]
                if found:
                    usd = int(max(found) * (1900 if 'hour' in raw.lower() else 12 if 'month' in raw.lower() else 1)) \
                        if max(found) < 1_000_000 else None
            jobs.append(_job('remotive', row['id'], row['url'], row['title'], company=row.get('company_name'),
                             location=row.get('candidate_required_location'), description=row.get('description'),
                             tags=row.get('tags'), salary_text=text, salary_usd=usd,
                             posted_at=_when(row.get('publication_date'))))
    return jobs


def remoteok():
    jobs = []
    for row in _get('https://remoteok.com/api').json():
        if not isinstance(row, dict) or not row.get('position'):
            continue
        text, usd = salary(row.get('salary_min'), row.get('salary_max'))
        jobs.append(_job('remoteok', row['id'], row.get('url') or row.get('apply_url'), row['position'],
                         company=row.get('company'), location=row.get('location') or 'Remote',
                         description=row.get('description'), tags=row.get('tags'), salary_text=text,
                         salary_usd=usd, posted_at=_when(row.get('date'))))
    return jobs


def jobicy():
    jobs = []
    for industry in ('dev', 'data-science', 'admin-support', 'technical-support'):
        try:
            rows = _get('https://jobicy.com/api/v2/remote-jobs', {'count': 50, 'industry': industry}).json().get('jobs', [])
        except requests.RequestException:
            if industry == 'dev':
                raise
            continue
        for row in rows:
            text, usd = salary(row.get('salaryMin'), row.get('salaryMax'), row.get('salaryCurrency'), row.get('salaryPeriod'))
            jobs.append(_job('jobicy', row['id'], row['url'], row['jobTitle'], company=row.get('companyName'),
                             location=row.get('jobGeo') or 'Anywhere',
                             description=row.get('jobDescription') or row.get('jobExcerpt'),
                             tags=(row.get('jobIndustry') or []) + (row.get('jobType') or []),
                             salary_text=text, salary_usd=usd, posted_at=_when(row.get('pubDate'))))
    return jobs


def himalayas():
    jobs, cursor = [], None
    for _page in range(6):  # about 120 of the newest
        params = {'limit': 20}
        if cursor:
            params['cursor'] = cursor
        data = _get('https://himalayas.app/jobs/api', params).json()
        for row in data.get('jobs', []):
            text, usd = salary(row.get('minSalary'), row.get('maxSalary'), row.get('currency'), row.get('salaryPeriod'))
            places = row.get('locationRestrictions') or []
            jobs.append(_job('himalayas', row.get('guid') or row.get('applicationLink'), row.get('applicationLink') or row.get('guid'),
                             row['title'], company=row.get('companyName'),
                             location=', '.join(places) if places else 'Worldwide',
                             description=row.get('description') or row.get('excerpt'),
                             tags=(row.get('categories') or [])[:8] + (row.get('seniority') or []),
                             salary_text=text, salary_usd=usd, posted_at=_when(row.get('pubDate'))))
        cursor = data.get('nextCursor')
        if not cursor:
            break
    return jobs


def workingnomads():
    jobs = []
    for row in _get('https://www.workingnomads.com/api/exposed_jobs/').json():
        jobs.append(_job('workingnomads', row['url'], row['url'], row['title'], company=row.get('company_name'),
                         location=row.get('location') or 'Anywhere', description=row.get('description'),
                         tags=[t for t in (row.get('tags') or '').split(',')] + [row.get('category_name') or ''],
                         posted_at=_when(row.get('pub_date'))))
    return jobs


def weworkremotely():
    jobs = []
    feeds = ('remote-programming-jobs', 'remote-full-stack-programming-jobs', 'remote-back-end-programming-jobs',
             'remote-devops-sysadmin-jobs', 'all-other-remote-jobs')
    for index, feed in enumerate(feeds):
        try:
            root = ET.fromstring(_get(f'https://weworkremotely.com/categories/{feed}.rss').content)
        except (requests.RequestException, ET.ParseError):
            if index == 0:
                raise
            continue
        for item in root.iter('item'):
            def text(tag):
                node = item.find(tag)
                return (node.text or '').strip() if node is not None else ''
            title = text('title')
            company, _, role = title.partition(':')
            posted = None
            try:
                from email.utils import parsedate_to_datetime
                posted = parsedate_to_datetime(text('pubDate')) if text('pubDate') else None
            except (TypeError, ValueError):
                posted = None
            jobs.append(_job('weworkremotely', text('guid') or text('link'), text('link'), (role or title).strip(),
                             company=company.strip() if role else '', location=text('region') or 'Anywhere',
                             description=text('description'), tags=[text('category')], posted_at=posted))
    return jobs


def arbeitnow():
    """Mostly jobs in Europe. Read twice: the ones that say they help with a
    visa (jobs to travel for), then the remote ones."""
    jobs = {}
    for params, visa in (({'visa_sponsorship': 'true'}, True), ({'remote': 'true'}, False)):
        for page in (1, 2):
            rows = _get('https://www.arbeitnow.com/api/job-board-api', {**params, 'page': page}).json().get('data', [])
            for row in rows:
                job = _job('arbeitnow', row['slug'], row['url'], row['title'], company=row.get('company_name'),
                           location=row.get('location') or '', remote=bool(row.get('remote')),
                           description=row.get('description'),
                           tags=(row.get('tags') or []) + (row.get('job_types') or []),
                           posted_at=_when(row.get('created_at')), visa_help=visa)
                if row['slug'] in jobs:
                    job['visa_help'] = job['visa_help'] or jobs[row['slug']]['visa_help']
                jobs[row['slug']] = job
            if len(rows) < 100:
                break
    return list(jobs.values())


READERS = {
    'remotive': remotive, 'remoteok': remoteok, 'jobicy': jobicy, 'himalayas': himalayas,
    'workingnomads': workingnomads, 'weworkremotely': weworkremotely, 'arbeitnow': arbeitnow,
}


def read_all(readers=None):
    """Every feed in turn: (jobs, {"name": {"ok": bool, "jobs": n, "error": ""}})."""
    jobs, report = [], {}
    for name, reader in (readers or READERS).items():
        try:
            found = reader()
            jobs.extend(found)
            report[name] = {'ok': True, 'jobs': len(found)}
        except Exception as exc:  # noqa: BLE001 - one broken feed must not stop the week
            logger.warning('job feed %s failed: %s', name, exc)
            report[name] = {'ok': False, 'jobs': 0, 'error': str(exc)[:160]}
    return jobs, report
