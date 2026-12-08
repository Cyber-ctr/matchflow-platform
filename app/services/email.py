import base64
import json
import logging
import smtplib
import ssl
from email.message import EmailMessage
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import current_app

logger = logging.getLogger(__name__)


def _send_with_resend(config, to_address, subject, body):
    api_key = config.get('RESEND_API_KEY')
    sender = config.get('MAIL_DEFAULT_SENDER')
    if not api_key or not sender:
        logger.error('Resend requires RESEND_API_KEY and MAIL_DEFAULT_SENDER')
        return False

    request = Request(
        'https://api.resend.com/emails',
        data=json.dumps({
            'from': sender,
            'to': [to_address],
            'subject': subject,
            'text': body,
        }).encode('utf-8'),
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    try:
        with urlopen(request, timeout=15) as response:
            if 200 <= response.status < 300:
                return True
            logger.error('Resend API returned unexpected HTTP status %s', response.status)
            return False
    except HTTPError as error:
        logger.error('Resend API rejected email with HTTP status %s', error.code)
        return False
    except (OSError, URLError):
        logger.exception('Resend API delivery failed')
        return False


def _send_with_gmail_api(config, to_address, subject, body):
    client_id = config.get('GMAIL_CLIENT_ID')
    client_secret = config.get('GMAIL_CLIENT_SECRET')
    refresh_token = config.get('GMAIL_REFRESH_TOKEN')
    sender = config.get('MAIL_DEFAULT_SENDER')
    if not all((client_id, client_secret, refresh_token, sender)):
        logger.error(
            'Gmail API requires GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, '
            'GMAIL_REFRESH_TOKEN, and MAIL_DEFAULT_SENDER'
        )
        return False

    token_request = Request(
        'https://oauth2.googleapis.com/token',
        data=urlencode({
            'client_id': client_id,
            'client_secret': client_secret,
            'refresh_token': refresh_token,
            'grant_type': 'refresh_token',
        }).encode('utf-8'),
        headers={'Content-Type': 'application/x-www-form-urlencoded'},
        method='POST',
    )
    try:
        with urlopen(token_request, timeout=15) as response:
            token_payload = json.loads(response.read().decode('utf-8'))
        access_token = token_payload.get('access_token')
        if not access_token:
            logger.error('Google OAuth token response did not contain an access token')
            return False
    except HTTPError as error:
        logger.error('Google OAuth token refresh failed with HTTP status %s', error.code)
        return False
    except (OSError, URLError, json.JSONDecodeError):
        logger.exception('Google OAuth token refresh failed')
        return False

    message = EmailMessage()
    message['From'] = sender
    message['To'] = to_address
    message['Subject'] = subject
    message.set_content(body)
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('ascii').rstrip('=')
    send_request = Request(
        'https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
        data=json.dumps({'raw': raw_message}).encode('utf-8'),
        headers={
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    try:
        with urlopen(send_request, timeout=15) as response:
            if 200 <= response.status < 300:
                return True
            logger.error('Gmail API returned unexpected HTTP status %s', response.status)
            return False
    except HTTPError as error:
        logger.error('Gmail API rejected email with HTTP status %s', error.code)
        return False
    except (OSError, URLError):
        logger.exception('Gmail API delivery failed')
        return False


def send_email(to_address, subject, body):
    config = current_app.config
    provider = config.get('EMAIL_PROVIDER', 'smtp').strip().lower()
    if provider == 'resend':
        return _send_with_resend(config, to_address, subject, body)
    if provider == 'gmail_api':
        return _send_with_gmail_api(config, to_address, subject, body)
    if provider != 'smtp':
        logger.error('Unsupported email provider: %s', provider)
        return False

    host = config.get('MAIL_SERVER')
    if not host:
        return False
    port = config.get('MAIL_PORT', 587)
    username = config.get('MAIL_USERNAME')
    password = config.get('MAIL_PASSWORD')
    sender = config.get('MAIL_DEFAULT_SENDER') or username or 'no-reply@mekwok.cm'
    use_tls = config.get('MAIL_USE_TLS', True)
    use_ssl = config.get('MAIL_USE_SSL', False)
    if bool(username) != bool(password):
        logger.error('SMTP authentication requires both MAIL_USERNAME and MAIL_PASSWORD')
        return False
    if use_tls and use_ssl:
        logger.error('Configure either SMTP STARTTLS or SMTP SSL, not both')
        return False

    message = EmailMessage()
    message['Subject'] = subject
    message['From'] = sender
    message['To'] = to_address
    message.set_content(body)
    try:
        if use_ssl:
            connection = smtplib.SMTP_SSL(
                host, port, timeout=15, context=ssl.create_default_context(),
            )
        else:
            connection = smtplib.SMTP(host, port, timeout=15)
        with connection as server:
            if use_tls:
                server.starttls()
            if username and password:
                server.login(username, password)
            server.send_message(message)
        return True
    except (OSError, smtplib.SMTPException):
        logger.exception('SMTP delivery failed')
        return False
