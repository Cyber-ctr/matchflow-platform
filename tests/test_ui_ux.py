import re

from app.extensions import db
from app.models import Assessment, Application, Job, Notification, Skill, TalentProfile, User


def _login(client, email, password='StrongPass123'):
    return client.post('/auth/login', data={
        'email': email,
        'password': password,
    })


def _seed_demo(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=['bootstrap-db']).exit_code == 0
    assert runner.invoke(args=['seed-demo']).exit_code == 0


def test_talent_dashboard_recommendations_do_not_show_empty_state(app, client):
    _seed_demo(app)
    _login(client, 'demo.talent@mekwok.local', 'DemoTalent@123')

    response = client.get('/talent/dashboard')

    assert response.status_code == 200
    assert b'Junior Frontend Developer Apprentice' in response.data
    assert b'{else}' not in response.data
    assert b'No matching opportunities yet.' not in response.data


def test_talent_dashboard_has_clear_empty_state(client, app):
    with app.app_context():
        user = User(email='empty-talent@example.com', role='talent', is_email_verified=True)
        user.set_password('StrongPass123')
        db.session.add(user)
        db.session.flush()
        db.session.add(TalentProfile(user_id=user.id, full_name='Empty Talent'))
        db.session.commit()

    _login(client, 'empty-talent@example.com')
    response = client.get('/talent/dashboard')

    assert response.status_code == 200
    assert b'No matching opportunities yet.' in response.data
    assert b'Browse opportunities' in response.data
    assert b'{else}' not in response.data


def test_employer_talent_search_renders_results_and_accessible_filters(app, client):
    _seed_demo(app)
    _login(client, 'demo.sme@mekwok.local', 'DemoEmployer@123')

    response = client.get('/employer/talent')

    assert response.status_code == 200
    assert b'Demo Talent' in response.data
    assert b'{else}' not in response.data
    assert b'No profiles found.' not in response.data
    assert b'aria-label="Search talent by name or headline"' in response.data
    assert b'aria-label="Filter talent by city"' in response.data
    assert b'aria-label="Filter talent by skill"' in response.data

    empty_response = client.get('/employer/talent?q=no-such-profile')
    assert b'No profiles found.' in empty_response.data
    assert b'Clear filters' in empty_response.data


def test_applicant_status_controls_have_accessible_names(app, client):
    _seed_demo(app)
    with app.app_context():
        job = Job.query.one()
        talent = TalentProfile.query.one()
        db.session.add(Application(
            job_id=job.id,
            talent_id=talent.id,
            cover_letter='I would like to apply.',
        ))
        db.session.commit()
        job_id = job.id

    _login(client, 'demo.sme@mekwok.local', 'DemoEmployer@123')
    response = client.get(f'/employer/jobs/{job_id}/applicants')

    assert response.status_code == 200
    assert b'aria-label="Application status for Demo Talent"' in response.data
    assert b'aria-label="Optional note for Demo Talent"' in response.data


def test_job_form_explains_and_groups_skills_by_category(app, client):
    _seed_demo(app)
    _login(client, 'demo.sme@mekwok.local', 'DemoEmployer@123')

    response = client.get('/employer/jobs/new')

    assert response.status_code == 200
    assert b'<h2 id="job-skills-heading">Skills for matching</h2>' in response.data
    assert b'<legend>Choose relevant skills</legend>' in response.data
    assert b'<p class="required-note"><span aria-hidden="true">*</span> Required fields</p>' in response.data
    assert b'Duration in weeks <span class="optional-mark">Optional</span>' in response.data
    assert b'do not prevent anyone from applying' in response.data
    assert b'data-job-category' in response.data
    assert b'data-skill-category-list' in response.data
    assert b'value="Agriculture &amp; Agribusiness"' in response.data
    assert b'value="Healthcare &amp; Social Care"' in response.data
    assert b'value="Domestic &amp; Home Services"' in response.data
    assert b'value="Childcare &amp; Babysitting"' in response.data
    assert b'value="Driving &amp; Transport"' in response.data
    assert b'value="Automotive &amp; Mechanics"' in response.data
    assert b'value="Fisheries &amp; Aquaculture"' in response.data
    assert b'value="Forestry &amp; Timber"' in response.data
    assert b'value="Mining &amp; Extractives"' in response.data
    assert b'value="Beauty &amp; Personal Care"' in response.data
    assert b'value="Media &amp; Languages"' in response.data
    assert b'value="Community &amp; Development Services"' in response.data
    assert b'value="Security &amp; Safety"' in response.data
    assert b'Fish Farming' in response.data
    assert b'French-English Translation' in response.data
    assert b'data-skill-category="Technology &amp; Digital" hidden' in response.data
    assert b'data-skill-category="Agriculture &amp; Agribusiness" hidden' in response.data
    assert b'<summary>Technology &amp; Digital skills</summary>' in response.data


def test_employer_can_post_and_filter_non_technology_opportunities(app, client):
    _seed_demo(app)
    _login(client, 'demo.sme@mekwok.local', 'DemoEmployer@123')

    response = client.post('/employer/jobs/new', data={
        'title': 'Poultry Farm Assistant',
        'description': 'Support daily poultry farm operations.',
        'category': 'Agriculture & Agribusiness',
        'engagement_type': 'Full-time',
        'work_type': 'On-site',
        'city': 'Bamenda',
    })

    assert response.status_code == 302
    with app.app_context():
        job = Job.query.filter_by(title='Poultry Farm Assistant').one()
        assert job.category == 'Agriculture & Agribusiness'

    results = client.get('/jobs?category=Agriculture+%26+Agribusiness')

    assert results.status_code == 200
    assert b'Poultry Farm Assistant' in results.data
    assert b'Junior Frontend Developer Apprentice' not in results.data
    assert b'value="Agriculture &amp; Agribusiness" selected' in results.data


def test_bootstrap_db_reclassifies_legacy_job_skill_and_assessment_categories(app):
    _seed_demo(app)
    with app.app_context():
        job = Job.query.one()
        job.category = 'Graphic Design'
        Skill.query.filter_by(name='HTML').one().category = 'Frontend Development'
        Skill.query.filter_by(name='Auto Mechanics').one().category = 'Construction & Skilled Trades'
        db.session.add(Assessment(name='Legacy bookkeeping test', category='Bookkeeping'))
        db.session.commit()

    result = app.test_cli_runner().invoke(args=['bootstrap-db'])

    assert result.exit_code == 0
    with app.app_context():
        assert Job.query.one().category == 'Creative Arts & Design'
        assert Skill.query.filter_by(name='HTML').one().category == 'Technology & Digital'
        assert Skill.query.filter_by(name='Auto Mechanics').one().category == 'Automotive & Mechanics'
        assert Assessment.query.filter_by(name='Legacy bookkeeping test').one().category == 'Finance & Accounting'


def test_messaging_empty_states_render_without_template_syntax(app, client):
    with app.app_context():
        employer = User(
            email='messages-employer@example.com',
            role='employer',
            is_email_verified=True,
        )
        employer.set_password('StrongPass123')
        talent = User(
            email='messages-talent@example.com',
            role='talent',
            is_email_verified=True,
        )
        talent.set_password('StrongPass123')
        db.session.add_all([employer, talent])
        db.session.flush()
        talent_id = talent.id
        db.session.commit()

    _login(client, 'messages-employer@example.com')
    inbox_response = client.get('/messages/')
    assert inbox_response.status_code == 200
    assert b'No conversations yet.' in inbox_response.data
    assert b'href="/employer/talent"' in inbox_response.data
    assert b'{else}' not in inbox_response.data

    thread_response = client.get(f'/messages/{talent_id}')
    assert thread_response.status_code == 200
    assert b'Say hello to start the conversation.' in thread_response.data
    assert b'aria-label="Back to messages"' in thread_response.data
    assert b'role="log"' in thread_response.data
    assert b'<label for="message-body">Your message</label>' in thread_response.data
    assert b'id="message-limit"' in thread_response.data
    assert b'data-message-list' in thread_response.data
    assert b'{else}' not in thread_response.data


def test_admin_dashboard_has_navigation_and_accessible_management_tables(app, client):
    _seed_demo(app)
    with app.app_context():
        admin = User(
            email='dashboard-admin@example.com',
            role='admin',
            is_email_verified=True,
        )
        admin.set_password('StrongPass123')
        db.session.add(admin)
        db.session.commit()

    _login(client, 'dashboard-admin@example.com')
    response = client.get('/admin/')

    assert response.status_code == 200
    assert b'MekWOK operations' in response.data
    assert b'href="#accounts"' in response.data
    assert b'href="#verifications"' in response.data
    assert b'href="#opportunities"' in response.data
    assert b'href="#reports"' in response.data
    assert b'aria-label="Recent accounts table"' in response.data
    assert b'aria-label="Verification requests table"' in response.data
    assert b'aria-label="Open user reports table"' in response.data
    assert b'scope="col"' in response.data
    assert b'aria-label="Disable Demo Talent"' in response.data
    primary_nav = re.search(
        rb'<nav class="nav-links"[^>]*>(.*?)</nav>',
        response.data,
        re.DOTALL,
    )
    assert primary_nav is not None
    assert primary_nav.group(1).count(b'>Admin dashboard</a>') == 1
    assert b'>Dashboard</a>' not in primary_nav.group(1)


def test_saved_opportunities_empty_state_renders_without_template_syntax(app):
    _seed_demo(app)
    client = app.test_client()
    _login(client, 'demo.talent@mekwok.local', 'DemoTalent@123')

    response = client.get('/talent/saved')

    assert response.status_code == 200
    assert b'No saved opportunities.' in response.data
    assert b'{else}' not in response.data


def test_registration_preserves_employer_selection_after_validation_error(client):
    response = client.post('/auth/register', data={
        'role': 'employer',
        'email': 'company@example.com',
        'password': 'StrongPass123',
        'confirm_password': 'StrongPass123',
    })
    html = response.get_data(as_text=True)
    employer_fields = re.search(
        r'<div data-register-role="employer"[^>]*>',
        html,
    )

    assert response.status_code == 400
    assert 'value="employer" checked' in html
    assert 'value="talent" checked' not in html
    assert 'value="company@example.com"' in html
    assert employer_fields is not None
    assert 'hidden' not in employer_fields.group(0)
    assert 'Please provide your business name.' in html


def test_registration_reports_verification_email_failure(app, client, monkeypatch):
    monkeypatch.setattr(
        'app.auth.verify_routes.send_verification_email',
        lambda _user: False,
    )
    response = client.post('/auth/register', data={
        'role': 'talent',
        'email': 'new-talent@example.com',
        'password': 'StrongPass123',
        'confirm_password': 'StrongPass123',
        'full_name': 'New Talent',
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Your account was created, but we could not send the verification email.' in response.data
    assert b'Resend verification email' in response.data
    with app.app_context():
        user = User.query.filter_by(email='new-talent@example.com').one()
        assert user.is_email_verified is False


def test_notifications_explain_empty_state_and_offer_next_step(client, app):
    with app.app_context():
        user = User(email='notifications@example.com', role='talent', is_email_verified=True)
        user.set_password('StrongPass123')
        db.session.add(user)
        db.session.commit()

    _login(client, 'notifications@example.com')
    response = client.get('/talent/notifications')

    assert response.status_code == 200
    assert b'No notifications yet.' in response.data
    assert b'Updates about your applications and messages will appear here.' in response.data
    assert b'Browse opportunities' in response.data
    with app.app_context():
        assert Notification.query.count() == 0
