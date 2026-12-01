from app.extensions import db
from app.models import (
    Application, Apprenticeship, ApprenticeshipMilestone, EmployerProfile,
    Job, TalentProfile, User,
)


def create_apprenticeship():
    employer_user = User(
        email='coach@example.com', role='employer', is_email_verified=True,
    )
    employer_user.set_password('StrongPass123')
    employer_user.employer_profile = EmployerProfile(
        business_name='Local Studio',
    )
    talent_user = User(
        email='apprentice@example.com', role='talent', is_email_verified=True,
    )
    talent_user.set_password('StrongPass123')
    talent_user.talent_profile = TalentProfile(full_name='Amina N.')
    job = Job(
        employer=employer_user.employer_profile,
        title='Junior Designer',
        description='Learn by doing.',
        category='Graphic Design',
        engagement_type='Apprenticeship',
        work_type='Hybrid',
    )
    application = Application(job=job, talent=talent_user.talent_profile, status='accepted')
    item = Apprenticeship(application=application, status='active')
    db.session.add_all([employer_user, talent_user, job, application, item])
    db.session.commit()
    return item.id, employer_user.email, talent_user.email


def login(client, email):
    return client.post('/auth/login', data={
        'email': email,
        'password': 'StrongPass123',
    })


def test_apprenticeship_milestone_review_cycle(client, app):
    with app.app_context():
        apprenticeship_id, employer_email, talent_email = create_apprenticeship()

    login(client, employer_email)
    create_response = client.post(
        f'/employer/apprenticeships/{apprenticeship_id}/milestones',
        data={
            'title': 'Present a mobile-first portfolio',
            'description': 'Share a working page and explain the design decisions.',
            'due_date': '2026-12-20',
        },
    )
    assert create_response.status_code == 302
    with app.app_context():
        milestone = ApprenticeshipMilestone.query.one()
        milestone_id = milestone.id
        assert milestone.status == 'planned'
    employer_page = client.get(f'/employer/apprenticeships/{apprenticeship_id}')
    assert employer_page.status_code == 200
    assert b'Learning milestones' in employer_page.data

    client.post('/auth/logout')
    login(client, talent_email)
    talent_page = client.get(f'/apprenticeships/{apprenticeship_id}')
    assert talent_page.status_code == 200
    assert b'Present a mobile-first portfolio' in talent_page.data
    submit_response = client.post(
        f'/apprenticeships/{apprenticeship_id}/milestones/{milestone_id}/submit',
        data={
            'evidence_note': 'I built the page and tested the mobile layout.',
            'evidence_url': 'https://example.com/portfolio',
        },
    )
    assert submit_response.status_code == 302
    with app.app_context():
        milestone = db.session.get(ApprenticeshipMilestone, milestone_id)
        assert milestone.status == 'submitted'
        assert milestone.evidence_url == 'https://example.com/portfolio'
        assert milestone.submitted_at is not None

    client.post('/auth/logout')
    login(client, employer_email)
    revise_response = client.post(
        f'/employer/apprenticeships/{apprenticeship_id}/milestones/{milestone_id}/review',
        data={
            'decision': 'request_revision',
            'feedback': 'Please add a short note explaining your layout choices.',
        },
    )
    assert revise_response.status_code == 302
    with app.app_context():
        milestone = db.session.get(ApprenticeshipMilestone, milestone_id)
        assert milestone.status == 'revision_requested'
        assert milestone.employer_feedback.startswith('Please add')

    client.post('/auth/logout')
    login(client, talent_email)
    client.post(
        f'/apprenticeships/{apprenticeship_id}/milestones/{milestone_id}/submit',
        data={'evidence_note': 'I added the explanation and updated the work.'},
    )
    client.post('/auth/logout')
    login(client, employer_email)
    approve_response = client.post(
        f'/employer/apprenticeships/{apprenticeship_id}/milestones/{milestone_id}/review',
        data={'decision': 'complete', 'feedback': 'Clear improvement.'},
    )
    assert approve_response.status_code == 302
    with app.app_context():
        milestone = db.session.get(ApprenticeshipMilestone, milestone_id)
        assert milestone.status == 'completed'
        assert milestone.employer_feedback == 'Clear improvement.'
        assert milestone.reviewed_at is not None


def test_apprenticeship_milestone_rejects_bad_evidence_and_foreign_owner(client, app):
    with app.app_context():
        apprenticeship_id, employer_email, talent_email = create_apprenticeship()
        milestone = ApprenticeshipMilestone(
            apprenticeship_id=apprenticeship_id,
            title='First delivery',
        )
        db.session.add(milestone)
        db.session.commit()
        milestone_id = milestone.id
        outsider = User(email='outsider@example.com', role='employer')
        outsider.set_password('StrongPass123')
        outsider.employer_profile = EmployerProfile(business_name='Other Studio')
        db.session.add(outsider)
        db.session.commit()
        outsider_email = outsider.email

    login(client, talent_email)
    invalid_response = client.post(
        f'/apprenticeships/{apprenticeship_id}/milestones/{milestone_id}/submit',
        data={
            'evidence_note': 'Attempting an unsupported evidence URL.',
            'evidence_url': 'javascript:alert(1)',
        },
    )
    assert invalid_response.status_code == 302
    with app.app_context():
        milestone = db.session.get(ApprenticeshipMilestone, milestone_id)
        assert milestone.status == 'planned'
        assert milestone.evidence_url is None

    client.post('/auth/logout')
    login(client, outsider_email)
    forbidden_response = client.get(
        f'/employer/apprenticeships/{apprenticeship_id}',
    )
    assert forbidden_response.status_code == 404


def test_apprenticeship_milestone_limit_is_enforced(client, app):
    with app.app_context():
        apprenticeship_id, employer_email, _ = create_apprenticeship()
        db.session.add_all([
            ApprenticeshipMilestone(
                apprenticeship_id=apprenticeship_id,
                title=f'Milestone {number}',
            )
            for number in range(12)
        ])
        db.session.commit()

    login(client, employer_email)
    response = client.post(
        f'/employer/apprenticeships/{apprenticeship_id}/milestones',
        data={'title': 'Thirteenth milestone'},
    )
    assert response.status_code == 302
    with app.app_context():
        assert ApprenticeshipMilestone.query.count() == 12
