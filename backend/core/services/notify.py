"""Messages to the owner: WhatsApp through the ShortMesh gateway on the
server, email through the n8n relay. Every message is kept in the Message
table whether it went out or not, so the app can show what was said.

Nothing is sent for real unless SEND_FOR_REAL is on (the server), so the
laptop and the tests can never message anyone."""
import html
import logging

import requests
from django.conf import settings

from ..models import Message

logger = logging.getLogger(__name__)

NAVY, GOLD = '#0B1F3A', '#F5A524'


def _msisdn(phone):
    cleaned = ''.join(ch for ch in str(phone or '') if ch.isdigit())
    if len(cleaned) == 9:
        cleaned = '237' + cleaned
    return f'+{cleaned}' if cleaned else ''


def send_whatsapp(profile, text, kind):
    number = _msisdn(profile.phone)
    ok, note = False, ''
    if not profile.whatsapp_on:
        note = 'WhatsApp messages are turned off in the app.'
    elif not settings.SEND_FOR_REAL:
        note = 'Not sent: sending is off on this machine.'
    elif not (settings.SHORTMESH_URL and settings.SHORTMESH_TOKEN and settings.SHORTMESH_DEVICE_ID and number):
        note = 'Not sent: WhatsApp is not set up on the server yet.'
    else:
        try:
            response = requests.post(
                f'{settings.SHORTMESH_URL}/api/v1/devices/{settings.SHORTMESH_DEVICE_ID}/message',
                json={'platform': 'wa', 'contact': number, 'text': text},
                headers={'Authorization': f'Bearer {settings.SHORTMESH_TOKEN}'}, timeout=20)
            ok = 200 <= response.status_code < 300
            note = '' if ok else f'The gateway answered {response.status_code}.'
        except requests.RequestException as exc:
            note = f'The gateway could not be reached: {exc}'[:200]
    Message.objects.create(channel='whatsapp', kind=kind, to=number, body=text, ok=ok, note=note)
    return ok


def email_html(title, blocks, button=None):
    """A simple branded email. `blocks` are (heading or '', [lines]) pairs."""
    parts = []
    for heading, lines in blocks:
        if heading:
            parts.append(f'<div style="font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:{NAVY};'
                         f'font-weight:700;margin:22px 0 8px">{html.escape(heading)}</div>')
        for line in lines:
            parts.append(f'<div style="margin:0 0 8px">{html.escape(line)}</div>')
    link = ''
    if button:
        link = (f'<div style="margin:26px 0 6px"><a href="{html.escape(button[1])}" style="background:{GOLD};color:#1B1300;'
                f'text-decoration:none;font-weight:700;padding:12px 22px;border-radius:10px;display:inline-block">'
                f'{html.escape(button[0])}</a></div>')
    return (
        f'<!doctype html><html><body style="margin:0;padding:20px;background:#EEF2F7;font-family:Segoe UI,Helvetica,Arial,sans-serif">'
        f'<div style="max-width:560px;margin:0 auto;background:#fff;border-radius:16px;overflow:hidden;border:1px solid #DCE3EC">'
        f'<div style="background:{NAVY};padding:20px 26px"><div style="color:{GOLD};font-size:12px;letter-spacing:.2em;'
        f'text-transform:uppercase;font-weight:700">DreamJob</div><div style="color:#fff;font-size:20px;font-weight:700;'
        f'margin-top:4px">{html.escape(title)}</div></div>'
        f'<div style="padding:8px 26px 24px;font-size:15px;line-height:1.55;color:#1F2937">{"".join(parts)}{link}</div>'
        f'</div></body></html>')


def send_email(profile, subject, text, html_body, kind):
    ok, note = False, ''
    if not profile.email_on:
        note = 'Emails are turned off in the app.'
    elif not settings.SEND_FOR_REAL:
        note = 'Not sent: sending is off on this machine.'
    elif not (settings.N8N_EMAIL_WEBHOOK_URL and profile.email):
        note = 'Not sent: the email relay is not set up on the server yet.'
    else:
        try:
            response = requests.post(settings.N8N_EMAIL_WEBHOOK_URL, timeout=20,
                                     json={'to': profile.email, 'subject': subject, 'html': html_body, 'text': text})
            ok = 200 <= response.status_code < 300
            note = '' if ok else f'The relay answered {response.status_code}.'
        except requests.RequestException as exc:
            note = f'The relay could not be reached: {exc}'[:200]
    Message.objects.create(channel='email', kind=kind, to=profile.email, subject=subject, body=text, ok=ok, note=note)
    return ok


def tell(profile, kind, subject, lines, blocks=None, button=None):
    """One message on both channels. `lines` is the WhatsApp text; `blocks`
    the email's sections (the WhatsApp lines are used when none are given)."""
    text = '\n'.join(lines)
    whatsapp = send_whatsapp(profile, text, kind)
    html_body = email_html(subject, blocks or [('', [l for l in lines if l.strip()])], button)
    email = send_email(profile, f'DreamJob: {subject}', text, html_body, kind)
    return {'whatsapp': whatsapp, 'email': email}
