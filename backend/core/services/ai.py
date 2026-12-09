"""The one door to AI. Every caller passes a JSON schema and gets a dict back,
or None. Two providers stand behind it:

1. Claude, when ANTHROPIC_API_KEY is set and AI_CALLS_PER_DAY is not reached.
2. A small free model on the server (Ollama in the dream-llm container), when
   LOCAL_AI_URL is set and the caller allows it (`local=True`). It is used when
   Claude is off, past its limit or fails, and first for the purposes in
   AI_LOCAL_FIRST (the lesson tutor), so Claude's paid calls are kept for the
   work that needs them.

The callers always have rules or a template to fall back on, so None is
normal. Application packs and reviews never use the small model: it is too
likely to invent facts about the owner.
"""
import json
import logging
import time
import urllib.error
import urllib.request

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

# Shorter, for the small model: long instructions confuse it.
LOCAL_VOICE = (
    'You help Njei, a software and data engineer in Bamenda, Cameroon, prepare for job interviews and learn his stack. '
    'Write plain, simple English with short sentences. Never use long dashes. Be correct and specific. '
    'Never invent facts about him. If you are not sure of something, say so.'
)


def _calls_today(provider):
    return AiCall.objects.filter(at__date=timezone.localdate(), provider=provider).count()


def claude_ready():
    return bool(settings.ANTHROPIC_API_KEY) and _calls_today(AiCall.CLAUDE) < settings.AI_CALLS_PER_DAY


def local_ready():
    return bool(settings.LOCAL_AI_URL) and _calls_today(AiCall.LOCAL) < settings.LOCAL_AI_CALLS_PER_DAY


def available():
    """Claude can be asked now (kept for the callers that only use Claude)."""
    return claude_ready()


def status():
    """What the app shows: which helpers are switched on."""
    return {'claude': bool(settings.ANTHROPIC_API_KEY), 'local': bool(settings.LOCAL_AI_URL),
            'local_model': settings.LOCAL_AI_MODEL if settings.LOCAL_AI_URL else ''}


def ask(purpose, prompt, schema, effort='medium', max_tokens=8000, **local_options):
    """A dict that fits `schema`, or None. See `answer` for the local options."""
    return answer(purpose, prompt, schema, effort=effort, max_tokens=max_tokens, **local_options)[0]


def answer(purpose, prompt, schema, effort='medium', max_tokens=8000,
           local=False, local_prompt=None, local_tokens=700, local_schema=None):
    """(dict, 'claude' or 'local') or (None, None).

    local:        the small model may answer when Claude does not.
    local_prompt: a shorter prompt for the small model (default: `prompt`).
    local_tokens: the most tokens it may write (on this server it writes 2 to 3 a second).
    local_schema: a smaller shape for it (default: `schema`). It writes the keys
                  in the order given, so put the judgement (a score) last.
    """
    order = ['claude', 'local']
    if local and purpose in settings.AI_LOCAL_FIRST:
        order.reverse()
    for provider in order:
        if provider == 'claude' and claude_ready():
            data = _ask_claude(purpose, prompt, schema, effort, max_tokens)
        elif provider == 'local' and local and local_ready():
            data = _ask_local(purpose, local_prompt or prompt, local_schema or schema, local_tokens)
        else:
            continue
        if data is not None:
            return data, provider
    return None, None


def _ask_claude(purpose, prompt, schema, effort, max_tokens):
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
        return _failed(AiCall.CLAUDE, purpose, f'key refused: {exc}')
    except anthropic.RateLimitError as exc:
        return _failed(AiCall.CLAUDE, purpose, f'rate limit: {exc}')
    except anthropic.APIStatusError as exc:
        return _failed(AiCall.CLAUDE, purpose, f'status {exc.status_code}')
    except anthropic.APIConnectionError as exc:  # also covers timeouts
        return _failed(AiCall.CLAUDE, purpose, f'no connection: {exc}')
    usage = getattr(response, 'usage', None)
    tokens_in, tokens_out = getattr(usage, 'input_tokens', 0) or 0, getattr(usage, 'output_tokens', 0) or 0
    if response.stop_reason in ('refusal', 'max_tokens'):
        return _failed(AiCall.CLAUDE, purpose, f'stopped: {response.stop_reason}', tokens_in, tokens_out)
    try:
        text = next(block.text for block in response.content if block.type == 'text')
        data = json.loads(text)
    except (StopIteration, ValueError) as exc:
        return _failed(AiCall.CLAUDE, purpose, f'unreadable answer: {exc}', tokens_in, tokens_out)
    AiCall.objects.create(provider=AiCall.CLAUDE, purpose=purpose, ok=True, tokens_in=tokens_in, tokens_out=tokens_out)
    return data


def _ask_local(purpose, prompt, schema, max_tokens):
    """Ollama's chat API with the schema as `format`, so the answer is JSON of that shape."""
    model = settings.LOCAL_AI_MODEL
    body = {
        # 2048 tokens hold every prompt here; a bigger window costs memory the schools need.
        'model': model, 'stream': False, 'format': schema, 'keep_alive': '5m',
        'options': {'temperature': 0.2, 'num_predict': max_tokens, 'num_ctx': 2048},
        'messages': [{'role': 'system', 'content': LOCAL_VOICE}, {'role': 'user', 'content': prompt}],
    }
    if model.startswith('qwen3'):
        body['think'] = False  # its thinking would spend the time on words nobody reads
    request = urllib.request.Request(f'{settings.LOCAL_AI_URL}/api/chat', data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=settings.LOCAL_AI_TIMEOUT) as response:
            out = json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return _failed(AiCall.LOCAL, purpose, f'no answer: {exc}')
    seconds = round(time.monotonic() - started)
    tokens_in, tokens_out = out.get('prompt_eval_count', 0) or 0, out.get('eval_count', 0) or 0
    if out.get('done_reason') == 'length':
        return _failed(AiCall.LOCAL, purpose, f'cut off at {tokens_out} tokens', tokens_in, tokens_out)
    try:
        data = json.loads((out.get('message') or {}).get('content') or '')
    except ValueError as exc:
        return _failed(AiCall.LOCAL, purpose, f'unreadable answer: {exc}', tokens_in, tokens_out)
    problem = fits(schema, data)
    if problem:
        return _failed(AiCall.LOCAL, purpose, f'wrong shape: {problem}', tokens_in, tokens_out)
    AiCall.objects.create(provider=AiCall.LOCAL, purpose=purpose, ok=True, tokens_in=tokens_in,
                          tokens_out=tokens_out, note=f'{model}, {seconds} s')
    return data


def fits(schema, value, where='answer'):
    """'' when `value` has the shape of `schema` (the small subset used here), else what is wrong."""
    kind = schema.get('type')
    if kind == 'object':
        if not isinstance(value, dict):
            return f'{where} is not an object'
        for key in schema.get('required', []):
            if key not in value:
                return f'{where} has no {key}'
        for key, sub in schema.get('properties', {}).items():
            if key in value:
                problem = fits(sub, value[key], f'{where}.{key}')
                if problem:
                    return problem
        return ''
    if kind == 'array':
        if not isinstance(value, list):
            return f'{where} is not a list'
        for i, item in enumerate(value):
            problem = fits(schema.get('items', {}), item, f'{where}[{i}]')
            if problem:
                return problem
        return ''
    if kind == 'string':
        if not isinstance(value, str):
            return f'{where} is not text'
        if 'enum' in schema and value not in schema['enum']:
            return f'{where} is not one of the choices'
        return ''
    if kind == 'integer':
        return '' if isinstance(value, int) and not isinstance(value, bool) else f'{where} is not a whole number'
    return ''


def _failed(provider, purpose, note, tokens_in=0, tokens_out=0):
    logger.warning('%s call for %s failed: %s', provider, purpose, note)
    AiCall.objects.create(provider=provider, purpose=purpose, ok=False, note=str(note)[:200],
                          tokens_in=tokens_in, tokens_out=tokens_out)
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
