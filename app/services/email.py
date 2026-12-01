import logging
import ssl
import smtplib
from email.message import EmailMessage

from flask import current_app

logger = logging.getLogger(__name__)


def send_email(to_address, subject, body):
    """Send an email when SMTP is configured; return False otherwise."""
    config = current_app.config
    host = config.get('MAIL_SERVER')
    if not host:
        return False
    port = config.get('MAIL_PORT', 587)
    username = config.get('MAIL_USERNAME')
    password = config.get('MAIL_PASSWORD')
    sender = config.get('MAIL_DEFAULT_SENDER') or username or 'no-reply@matchflow.cm'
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
