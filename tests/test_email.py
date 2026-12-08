import base64
import json
import smtplib
from urllib.error import HTTPError
from urllib.parse import parse_qs

import pytest

from app.services.email import send_email
from app.utils.urls import build_public_url


def test_smtp_email_uses_configured_starttls_and_auth(app, monkeypatch):
    class FakeSMTP:
        def __init__(self, host, port, timeout):
            self.connection = (host, port, timeout)
            self.started_tls = False
            self.credentials = None
            self.message = None

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def starttls(self):
            self.started_tls = True

        def login(self, username, password):
            self.credentials = (username, password)

        def send_message(self, message):
            self.message = message

    fake = FakeSMTP('smtp.gmail.com', 587, 15)
    monkeypatch.setattr(smtplib, 'SMTP', lambda *args, **kwargs: fake)
    app.config.update(
        MAIL_SERVER='smtp.gmail.com',
        MAIL_PORT=587,
        MAIL_USERNAME='sender@example.com',
        MAIL_PASSWORD='test-app-password',
        MAIL_DEFAULT_SENDER='sender@example.com',
        MAIL_USE_TLS=True,
        MAIL_USE_SSL=False,
    )

    with app.app_context():
        sent = send_email('recipient@example.com', 'Welcome', 'Hello')

    assert sent is True
    assert fake.connection == ('smtp.gmail.com', 587, 15)
    assert fake.started_tls is True
    assert fake.credentials == ('sender@example.com', 'test-app-password')
    assert fake.message['From'] == 'sender@example.com'
    assert fake.message['To'] == 'recipient@example.com'
    assert fake.message.get_content().strip() == 'Hello'


def test_smtp_rejects_partial_credentials_without_connecting(app, monkeypatch):
    def unexpected_connection(*_args, **_kwargs):
        raise AssertionError('SMTP must not connect with incomplete credentials')

    monkeypatch.setattr(smtplib, 'SMTP', unexpected_connection)
    app.config.update(
        MAIL_SERVER='smtp.gmail.com',
        MAIL_USERNAME='sender@example.com',
        MAIL_PASSWORD='',
    )

    with app.app_context():
        assert send_email('recipient@example.com', 'Welcome', 'Hello') is False


def test_smtp_rejects_conflicting_tls_modes_without_connecting(app, monkeypatch):
    def unexpected_connection(*_args, **_kwargs):
        raise AssertionError('SMTP must not connect with conflicting TLS settings')

    monkeypatch.setattr(smtplib, 'SMTP', unexpected_connection)
    app.config.update(
        MAIL_SERVER='smtp.gmail.com',
        MAIL_USE_TLS=True,
        MAIL_USE_SSL=True,
    )

    with app.app_context():
        assert send_email('recipient@example.com', 'Welcome', 'Hello') is False


def test_resend_email_uses_api_over_https(app, monkeypatch):
    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        return FakeResponse()

    monkeypatch.setattr('app.services.email.urlopen', fake_urlopen)
    app.config.update(
        EMAIL_PROVIDER='resend',
        RESEND_API_KEY='test-api-key',
        MAIL_DEFAULT_SENDER='MekWOK <no-reply@example.com>',
    )

    with app.app_context():
        sent = send_email('recipient@example.com', 'Welcome', 'Hello')

    assert sent is True
    request, timeout = requests[0]
    assert request.full_url == 'https://api.resend.com/emails'
    assert request.get_header('Authorization') == 'Bearer test-api-key'
    assert request.get_header('Content-type') == 'application/json'
    assert request.data.decode('utf-8') == (
        '{"from": "MekWOK <no-reply@example.com>", '
        '"to": ["recipient@example.com"], "subject": "Welcome", "text": "Hello"}'
    )
    assert timeout == 15


def test_resend_requires_api_key_and_verified_sender(app, monkeypatch):
    def unexpected_request(*_args, **_kwargs):
        raise AssertionError('Resend must not be called without its credentials')

    monkeypatch.setattr('app.services.email.urlopen', unexpected_request)
    app.config.update(EMAIL_PROVIDER='resend', RESEND_API_KEY='', MAIL_DEFAULT_SENDER='')

    with app.app_context():
        assert send_email('recipient@example.com', 'Welcome', 'Hello') is False


def test_resend_http_error_returns_false(app, monkeypatch):
    def rejected_request(*_args, **_kwargs):
        raise HTTPError('https://api.resend.com/emails', 401, 'Unauthorized', {}, None)

    monkeypatch.setattr('app.services.email.urlopen', rejected_request)
    app.config.update(
        EMAIL_PROVIDER='resend',
        RESEND_API_KEY='invalid-api-key',
        MAIL_DEFAULT_SENDER='no-reply@example.com',
    )

    with app.app_context():
        assert send_email('recipient@example.com', 'Welcome', 'Hello') is False


def test_gmail_api_refreshes_token_and_sends_message(app, monkeypatch):
    class FakeResponse:
        def __init__(self, status, payload):
            self.status = status
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps(self.payload).encode('utf-8')

    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        if request.full_url == 'https://oauth2.googleapis.com/token':
            return FakeResponse(200, {'access_token': 'test-access-token'})
        return FakeResponse(200, {'id': 'gmail-message-id'})

    monkeypatch.setattr('app.services.email.urlopen', fake_urlopen)
    app.config.update(
        EMAIL_PROVIDER='gmail_api',
        GMAIL_CLIENT_ID='test-client-id',
        GMAIL_CLIENT_SECRET='test-client-secret',
        GMAIL_REFRESH_TOKEN='test-refresh-token',
        MAIL_DEFAULT_SENDER='sender@gmail.com',
    )

    with app.app_context():
        sent = send_email('recipient@example.com', 'Welcome', 'Hello')

    assert sent is True
    token_request, token_timeout = requests[0]
    assert token_request.full_url == 'https://oauth2.googleapis.com/token'
    assert parse_qs(token_request.data.decode('utf-8')) == {
        'client_id': ['test-client-id'],
        'client_secret': ['test-client-secret'],
        'refresh_token': ['test-refresh-token'],
        'grant_type': ['refresh_token'],
    }
    send_request, send_timeout = requests[1]
    assert send_request.full_url == (
        'https://gmail.googleapis.com/gmail/v1/users/me/messages/send'
    )
    assert send_request.get_header('Authorization') == 'Bearer test-access-token'
    raw_message = json.loads(send_request.data.decode('utf-8'))['raw']
    raw_message += '=' * (-len(raw_message) % 4)
    decoded_message = base64.urlsafe_b64decode(raw_message).decode('utf-8')
    assert 'From: sender@gmail.com' in decoded_message
    assert 'To: recipient@example.com' in decoded_message
    assert 'Subject: Welcome' in decoded_message
    assert '\n\nHello\n' in decoded_message
    assert token_timeout == send_timeout == 15


def test_gmail_api_requires_oauth_credentials(app, monkeypatch):
    def unexpected_request(*_args, **_kwargs):
        raise AssertionError('Gmail API must not be called without OAuth credentials')

    monkeypatch.setattr('app.services.email.urlopen', unexpected_request)
    app.config.update(EMAIL_PROVIDER='gmail_api', MAIL_DEFAULT_SENDER='sender@gmail.com')

    with app.app_context():
        assert send_email('recipient@example.com', 'Welcome', 'Hello') is False


def test_email_urls_use_the_configured_public_base_url(app):
    app.config['PUBLIC_BASE_URL'] = 'http://127.0.0.1:5000'

    with app.test_request_context('/auth/verify'):
        url = build_public_url('verify.verify', token='example-token')

    assert url == 'http://127.0.0.1:5000/auth/verify/example-token'


def test_email_urls_use_the_configured_public_base_url_without_request_context(app):
    app.config['PUBLIC_BASE_URL'] = 'https://mekwok-platform.fly.dev'

    with app.app_context():
        url = build_public_url('verify.verify', token='example-token')

    assert url == 'https://mekwok-platform.fly.dev/auth/verify/example-token'


def test_email_urls_require_public_base_url_outside_request_context(app):
    app.config['PUBLIC_BASE_URL'] = ''

    with app.app_context():
        with pytest.raises(RuntimeError, match='PUBLIC_BASE_URL'):
            build_public_url('verify.verify', token='example-token')


def test_email_urls_reject_invalid_public_base_url(app):
    app.config['PUBLIC_BASE_URL'] = 'javascript:alert(1)'

    with app.test_request_context('/auth/verify'):
        with pytest.raises(ValueError, match='PUBLIC_BASE_URL'):
            build_public_url('verify.verify', token='example-token')


def test_send_test_email_command_reports_success(app, monkeypatch):
    monkeypatch.setattr('app.services.email.send_email', lambda *_args: True)

    result = app.test_cli_runner().invoke(
        args=['send-test-email', 'recipient@example.com'],
    )

    assert result.exit_code == 0
    assert 'Test email sent.' in result.output


@pytest.mark.parametrize('delivery_succeeds', [True, False])
def test_create_admin_attempts_verification_email(app, monkeypatch, delivery_succeeds):
    sent_to = []

    def send_verification(user):
        sent_to.append(user.email)
        return delivery_succeeds

    monkeypatch.setattr(
        'app.auth.verify_routes.send_verification_email',
        send_verification,
    )
    result = app.test_cli_runner().invoke(
        args=[
            'create-admin',
            '--email', 'admin@example.com',
            '--password', 'StrongPass123',
        ],
        input='StrongPass123\n',
    )

    assert result.exit_code == 0
    assert sent_to == ['admin@example.com']
    if delivery_succeeds:
        assert 'verification email sent' in result.output
    else:
        assert 'verification email could not be sent' in result.output
    with app.app_context():
        from app.models import User

        admin = User.query.filter_by(email='admin@example.com').one()
        assert admin.is_email_verified is False
