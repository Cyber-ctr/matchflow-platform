from app.extensions import db
from app.models import EmployerProfile, Payment, User


def test_payunit_is_not_presented_as_live_checkout(client, app):
    with app.app_context():
        employer = User(
            email='billing@example.com',
            role='employer',
            is_email_verified=True,
        )
        employer.set_password('StrongPass123')
        employer.employer_profile = EmployerProfile(business_name='Billing Studio')
        db.session.add(employer)
        db.session.commit()

    client.post('/auth/login', data={
        'email': 'billing@example.com',
        'password': 'StrongPass123',
    })
    billing_page = client.get('/employer/billing')
    assert b'PayUnit is MatchFlow' in billing_page.data
    assert b'setup in progress' in billing_page.data
    assert b'no charge' in billing_page.data

    unsupported_checkout = client.post(
        '/employer/billing/checkout',
        data={'plan': 'starter', 'provider': 'payunit'},
    )
    assert unsupported_checkout.status_code == 302
    with app.app_context():
        assert Payment.query.count() == 0

    manual_reference = client.post(
        '/employer/billing/checkout',
        data={'plan': 'starter', 'provider': 'manual'},
        follow_redirects=True,
    )
    assert b'No payment was processed' in manual_reference.data
    with app.app_context():
        payment = Payment.query.one()
        assert payment.provider == 'manual'
        assert payment.status == 'pending'
