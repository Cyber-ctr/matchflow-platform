from app.extensions import db
from app.models import User


def add_demo_user(email, role):
    user = User(email=email, role=role, is_email_verified=False)
    user.set_password('StrongPass123')
    db.session.add(user)
    return user


def test_seed_demo_repairs_verification_for_existing_accounts(app):
    with app.app_context():
        talent = add_demo_user('demo.talent@matchflow.local', 'talent')
        employer = add_demo_user('demo.sme@matchflow.local', 'employer')
        db.session.commit()
        talent_id = talent.id
        employer_id = employer.id

    result = app.test_cli_runner().invoke(args=['seed-demo'])

    assert result.exit_code == 0
    assert 'demo accounts are verified' in result.output
    with app.app_context():
        assert db.session.get(User, talent_id).is_email_verified is True
        assert db.session.get(User, employer_id).is_email_verified is True


def test_seed_demo_reports_incomplete_existing_accounts(app):
    with app.app_context():
        add_demo_user('demo.talent@matchflow.local', 'talent')
        db.session.commit()

    result = app.test_cli_runner().invoke(args=['seed-demo'])

    assert result.exit_code != 0
    assert 'Demo data is incomplete' in result.output
