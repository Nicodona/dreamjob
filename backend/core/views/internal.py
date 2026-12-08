"""What n8n calls on its schedule. The header secret is the only way in; Caddy
answers 404 for /internal/ from outside the server."""
import hmac

from django.conf import settings
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from ..services import daily, weekly


class HasInternalSecret(BasePermission):
    def has_permission(self, request, view):
        given = request.headers.get('X-Internal-Secret', '')
        return bool(settings.INTERNAL_SECRET) and hmac.compare_digest(given, settings.INTERNAL_SECRET)


def _clock(function):
    @api_view(['POST'])
    @authentication_classes([])
    @permission_classes([HasInternalSecret])
    def view(_request):
        return Response(function())
    return view


weekly_search = _clock(lambda: weekly.run(trigger='schedule'))   # Tuesday 06:00
morning = _clock(daily.morning)                                   # every day 07:00
evening = _clock(daily.evening)                                   # every day 19:30
