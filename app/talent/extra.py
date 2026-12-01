from datetime import date
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from urllib.parse import urlsplit

from app.extensions import db
from app.models import Application, Apprenticeship, ApprenticeshipMilestone, Review
from app.utils.security import role_required
from app.utils.time import utcnow_naive

bp = Blueprint('talent_extra', __name__)


@bp.route('/apprenticeships/<int:apprenticeship_id>', methods=['GET', 'POST'])
@login_required
@role_required('talent')
def apprenticeship(apprenticeship_id):
    item = db.session.get(Apprenticeship, apprenticeship_id)
    if not item or item.application.talent_id != current_user.talent_profile.id:
        abort(404)
    if request.method == 'POST' and request.form.get('action') == 'accept':
        if item.status == 'proposed':
            item.status = 'active'
            item.start_date = date.fromisoformat(request.form.get('start_date')) if request.form.get('start_date') else date.today()
            item.end_date = date.fromisoformat(request.form.get('end_date')) if request.form.get('end_date') else None
            db.session.commit()
            flash('Apprenticeship accepted.', 'success')
    return render_template('apprenticeships/detail.html', apprenticeship=item)


@bp.post('/apprenticeships/<int:apprenticeship_id>/milestones/<int:milestone_id>/submit')
@login_required
@role_required('talent')
def submit_milestone(apprenticeship_id, milestone_id):
    item = db.session.get(Apprenticeship, apprenticeship_id)
    if not item or item.application.talent_id != current_user.talent_profile.id:
        abort(404)
    milestone = db.session.get(ApprenticeshipMilestone, milestone_id)
    if not milestone or milestone.apprenticeship_id != item.id:
        abort(404)
    evidence_note = request.form.get('evidence_note', '').strip()
    evidence_url = request.form.get('evidence_url', '').strip()
    try:
        parsed_url = urlsplit(evidence_url) if evidence_url else None
        valid_url = (
            not evidence_url
            or (
                len(evidence_url) <= 500
                and parsed_url.scheme in {'http', 'https'}
                and parsed_url.hostname
                and not parsed_url.username
                and not parsed_url.password
            )
        )
    except ValueError:
        valid_url = False
    if item.status != 'active':
        flash('Only active apprenticeships can receive milestone submissions.', 'error')
    elif milestone.status not in {'planned', 'revision_requested'}:
        flash('This milestone is not open for a submission.', 'error')
    elif not evidence_note or len(evidence_note) > 2000:
        flash('Add a short reflection or evidence note (up to 2,000 characters).', 'error')
    elif not valid_url:
        flash('Evidence links must be valid HTTP or HTTPS URLs.', 'error')
    else:
        milestone.status = 'submitted'
        milestone.evidence_note = evidence_note
        milestone.evidence_url = evidence_url or None
        milestone.submitted_at = utcnow_naive()
        milestone.employer_feedback = None
        milestone.reviewed_at = None
        db.session.commit()
        flash('Your milestone evidence has been submitted for review.', 'success')
    return redirect(url_for('talent_extra.apprenticeship', apprenticeship_id=item.id))


@bp.post('/apprenticeships/<int:apprenticeship_id>/review')
@login_required
@role_required('talent')
def review_apprenticeship(apprenticeship_id):
    item = db.session.get(Apprenticeship, apprenticeship_id)
    if not item or item.application.talent_id != current_user.talent_profile.id:
        abort(404)
    rating = int(request.form.get('rating', '0'))
    if rating not in range(1, 6):
        flash('Rating must be between 1 and 5.', 'error')
        return redirect(url_for('talent_extra.apprenticeship', apprenticeship_id=apprenticeship_id))
    review = Review(
        reviewer_id=current_user.id,
        reviewee_id=item.application.job.employer.user.id,
        application_id=item.application.id,
        rating=rating,
        comment=request.form.get('comment', '').strip(),
    )
    db.session.add(review)
    db.session.commit()
    flash('Thank you for your feedback.', 'success')
    return redirect(url_for('talent_extra.apprenticeship', apprenticeship_id=apprenticeship_id))
