import smtplib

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


def test_email_urls_use_the_configured_public_base_url(app):
    app.config['PUBLIC_BASE_URL'] = 'http://127.0.0.1:5000'

    with app.test_request_context('/auth/verify'):
        url = build_public_url('verify.verify', token='example-token')

    assert url == 'http://127.0.0.1:5000/auth/verify/example-token'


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
    assert 'SMTP test email sent.' in result.output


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
