"""One small door to Claude. Every caller passes a JSON schema and gets a dict
back, or None when there is no key, the day's limit is reached or the call
failed. The callers always have a template to fall back on, so None is normal.
"""
import json
import logging

import anthropic
from django.conf import settings
from django.utils import timezone

from ..models import AiCall

logger = logging.getLogger(__name__)

VOICE = (
    'You help one person, Njei Nicodemus Mbacham, a software and data engineer in Bamenda, Cameroon, '
    'get his next job. Write in plain, natural English with short sentences. Never use long dashes. '
    'Never invent experience, employers, numbers or skills: use only what his profile says. '
    'If the job asks for something he has not done, say how his real experience is close to it, '
    'or leave it out. He is honest and direct, and his writing should sound like a person, not a template.'
)


def available():
    if not settings.ANTHROPIC_API_KEY:
        return False
    today = timezone.localdate()
    return AiCall.objects.filter(at__date=today).count() < settings.AI_CALLS_PER_DAY


def ask(purpose, prompt, schema, effort='medium', max_tokens=8000):
    """Ask Claude for JSON that fits `schema`. Returns a dict or None."""
    if not available():
        return None
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY, timeout=120.0, max_retries=2)
    try:
        response = client.beta.messages.create(
            model=settings.AI_MODEL,
            max_tokens=max_tokens,
            betas=['server-side-fallback-2026-07-01'],
            fallbacks='default',  # if a request is declined, another Claude model answers instead
            system=VOICE,
            messages=[{'role': 'user', 'content': prompt}],
            output_config={'effort': effort, 'format': {'type': 'json_schema', 'schema': schema}},
        )
    except anthropic.AuthenticationError as exc:
        return _failed(purpose, f'key refused: {exc}')
    except anthropic.RateLimitError as exc:
        return _failed(purpose, f'rate limit: {exc}')
    except anthropic.APIStatusError as exc:
        return _failed(purpose, f'status {exc.status_code}')
    except anthropic.APIConnectionError as exc:  # also covers timeouts
        return _failed(purpose, f'no connection: {exc}')
    usage = getattr(response, 'usage', None)
    tokens_in, tokens_out = getattr(usage, 'input_tokens', 0) or 0, getattr(usage, 'output_tokens', 0) or 0
    if response.stop_reason in ('refusal', 'max_tokens'):
        return _failed(purpose, f'stopped: {response.stop_reason}', tokens_in, tokens_out)
    try:
        text = next(block.text for block in response.content if block.type == 'text')
        data = json.loads(text)
    except (StopIteration, ValueError) as exc:
        return _failed(purpose, f'unreadable answer: {exc}', tokens_in, tokens_out)
    AiCall.objects.create(purpose=purpose, ok=True, tokens_in=tokens_in, tokens_out=tokens_out)
    return data


def _failed(purpose, note, tokens_in=0, tokens_out=0):
    logger.warning('Claude call for %s failed: %s', purpose, note)
    AiCall.objects.create(purpose=purpose, ok=False, note=str(note)[:200], tokens_in=tokens_in, tokens_out=tokens_out)
    return None


def obj(properties, required=None):
    """A strict JSON object schema."""
    return {'type': 'object', 'properties': properties, 'required': required or list(properties),
            'additionalProperties': False}


STR = {'type': 'string'}
INT = {'type': 'integer'}
STRS = {'type': 'array', 'items': {'type': 'string'}}


def profile_text(profile, short=False):
    """The owner's profile as text for a prompt."""
    lines = [f'{profile.full_name}. {profile.headline}', f'Lives in {profile.location} ({profile.timezone_label}).',
             '', 'SUMMARY', profile.summary, '', 'SKILLS']
    for group, items in (profile.skills or {}).items():
        lines.append(f'{group}: {", ".join(items)}')
    lines += ['', 'EXPERIENCE']
    for job in profile.experience or []:
        lines.append(f"{job['title']}, {job['company']} ({job['start']} to {job['end']})")
        for bullet in (job.get('bullets') or [])[: 2 if short else 10]:
            lines.append(f'- {bullet}')
    lines += ['', 'EDUCATION'] + [f"{e['title']}, {e['school']} ({e['years']})" for e in profile.education or []]
    lines += ['', 'CERTIFICATIONS'] + list(profile.certifications or [])
    lines += ['', 'LANGUAGES'] + list(profile.languages or [])
    lines += ['', 'AWARDS AND VOLUNTEERING'] + list(profile.awards or [])
    if profile.extra_notes:
        lines += ['', 'MORE FROM HIM', profile.extra_notes]
    return '\n'.join(lines)
