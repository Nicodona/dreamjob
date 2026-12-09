"""DreamJob API settings. Everything that differs between the laptop and the
server comes from the environment, so the same code runs in both."""
import os
import re
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent


def env(name, default=''):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    return env(name, '1' if default else '0').strip().lower() in ('1', 'true', 'yes', 'on')


DEBUG = env_bool('DEBUG', False)
SECRET_KEY = env('SECRET_KEY') or ('local-only-not-for-production' if DEBUG else '')
if not SECRET_KEY:
    raise RuntimeError('SECRET_KEY must be set when DEBUG is off.')
ALLOWED_HOSTS = [h.strip() for h in env('ALLOWED_HOSTS', 'localhost,127.0.0.1,dream-web').split(',') if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env('CSRF_TRUSTED_ORIGINS').split(',') if o.strip()]
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework.authtoken',
    'core',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
]
ROOT_URLCONF = 'jobapi.urls'
WSGI_APPLICATION = 'jobapi.wsgi.application'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [],
    'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
    ]},
}]
DATABASES = {'default': dj_database_url.parse(env('DATABASE_URL', f'sqlite:///{BASE_DIR / "local.sqlite3"}'), conn_max_age=60)}
AUTH_USER_MODEL = 'core.User'
AUTH_PASSWORD_VALIDATORS = [{'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
                             'OPTIONS': {'min_length': 8}}]
LANGUAGE_CODE = 'en'
TIME_ZONE = 'Africa/Douala'
USE_I18N = False
USE_TZ = True
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# The web version of the app (mobile/build_web.sh builds it here). WhiteNoise
# serves its files at the site's root.
WEBAPP_DIR = Path(env('WEBAPP_DIR', str(BASE_DIR / 'webapp')))
WHITENOISE_ROOT = str(WEBAPP_DIR) if WEBAPP_DIR.is_dir() else None


def _built_with_hash(path, url):
    # Expo names each build's script by its content, so it never changes.
    return bool(re.search(r'[.-][0-9a-f]{20,}\.[a-z0-9]+$', url))


WHITENOISE_IMMUTABLE_FILE_TEST = _built_with_hash
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.TokenAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'NUM_PROXIES': 1,  # Caddy
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_THROTTLE_RATES': {'sign_in': '10/min'},
}

PUBLIC_BASE_URL = env('PUBLIC_BASE_URL', 'http://localhost:8000').rstrip('/')
INTERNAL_SECRET = env('INTERNAL_SECRET') or ('local-internal-secret' if DEBUG else '')

# --- Claude writes the application packs, the interview feedback and the
# reviews. Without a key every one of these falls back to careful templates
# built from the profile, so the app never stops working.
ANTHROPIC_API_KEY = env('ANTHROPIC_API_KEY', '')
AI_MODEL = env('AI_MODEL', 'claude-opus-5-5')
AI_CALLS_PER_DAY = int(env('AI_CALLS_PER_DAY', '60'))  # a spending guard

# A small free model on the server (Ollama, the dream-llm container). It answers when
# Claude has no key, is past its daily limit or fails, and first for the purposes in
# AI_LOCAL_FIRST. Empty LOCAL_AI_URL turns it off (the rules and templates still work).
LOCAL_AI_URL = env('LOCAL_AI_URL', '').rstrip('/')
# llama3.2:3b judged answers best of six small models tried on this server (2026-12-09).
LOCAL_AI_MODEL = env('LOCAL_AI_MODEL', 'llama3.2:3b')
LOCAL_AI_CALLS_PER_DAY = int(env('LOCAL_AI_CALLS_PER_DAY', '200'))  # it is free, but it shares the server's CPU
LOCAL_AI_TIMEOUT = int(env('LOCAL_AI_TIMEOUT', '180'))
AI_LOCAL_FIRST = [p.strip() for p in env('AI_LOCAL_FIRST', 'tutor').split(',') if p.strip()]

# --- Messages to the owner: WhatsApp through the ShortMesh gateway on this
# server, email through the n8n relay (DigitalOcean blocks SMTP).
SHORTMESH_URL = env('SHORTMESH_URL', '').rstrip('/')
SHORTMESH_TOKEN = env('SHORTMESH_TOKEN', '')
SHORTMESH_DEVICE_ID = env('SHORTMESH_DEVICE_ID', '')
N8N_EMAIL_WEBHOOK_URL = env('N8N_EMAIL_WEBHOOK_URL', '')
# Tests and the laptop never send for real unless this is on.
SEND_FOR_REAL = env_bool('SEND_FOR_REAL', False)

# --- The weekly search.
JOB_FEED_TIMEOUT = int(env('JOB_FEED_TIMEOUT', '40'))
JOB_FEED_USER_AGENT = env('JOB_FEED_USER_AGENT', 'DreamJob personal job reader')
KEEP_JOBS_DAYS = int(env('KEEP_JOBS_DAYS', '45'))

LOGGING = {
    'version': 1, 'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'INFO'},
}
