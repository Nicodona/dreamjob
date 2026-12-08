"""The web version of the app. `mobile/build_web.sh` builds the phone app for
the browser into backend/webapp/. WhiteNoise serves its files; every page
address the app uses gets index.html, so a reload or a link opens the right page."""
from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.views.decorators.http import require_safe


@require_safe
def app_page(request, path=''):
    index = settings.WEBAPP_DIR / 'index.html'
    if not index.is_file():
        return HttpResponse('DreamJob', content_type='text/plain; charset=utf-8', status=404)
    response = FileResponse(open(index, 'rb'), content_type='text/html; charset=utf-8')
    response['Cache-Control'] = 'no-cache'
    response['X-Frame-Options'] = 'DENY'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Referrer-Policy'] = 'same-origin'
    return response
