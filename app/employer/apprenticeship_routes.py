from datetime import date
from flask import abort, flash, redirect, render_template, request, url_for
from flask import Blueprint
from flask_login import current_user, login_required
from app.extensions import db
from app.models import Apprenticeship, ApprenticeshipMilestone, Review
from app.utils.security import role_required
from app.utils.time import utcnow_naive

bp = Blueprint('employer_apprenticeships', __name__, url_prefix='/employer')


def _owned_apprenticeship(apprenticeship_id):
    item = db.session.get(Apprenticeship, apprenticeship_id)
    employer = current_user.employer_profile
    if not item or not employer or item.application.job.employer_id != employer.id:
        abort(404)
    return item


@bp.route('/apprenticeships/<int:apprenticeship_id>', methods=['GET', 'POST'])
@login_required
@role_required('employer')
def detail(apprenticeship_id):
    item = _owned_apprenticeship(apprenticeship_id)
    if request.method == 'POST':
        status = request.form.get('status')
        if status in {'active', 'paused', 'completed', 'cancelled'}:
            item.status = status
        item.supervisor_name = request.form.get('supervisor_name', '').strip()
        item.supervisor_phone = request.form.get('supervisor_phone', '').strip()
        item.objectives = request.form.get('objectives', '').strip()
        item.terms = request.form.get('terms', '').strip()
        item.allowance = float(request.form['allowance']) if request.form.get('allowance') else None
        db.session.commit()
        flash('Apprenticeship record updated.', 'success')
    return render_template('apprenticeships/employer_detail.html', apprenticeship=item)


@bp.post('/apprenticeships/<int:apprenticeship_id>/milestones')
@login_required
@role_required('employer')
def add_milestone(apprenticeship_id):
    item = _owned_apprenticeship(apprenticeship_id)
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    due_date_text = request.form.get('due_date', '').strip()
    if item.status not in {'proposed', 'active'}:
        flash('Milestones can only be added to proposed or active apprenticeships.', 'error')
    elif len(item.milestones) >= 12:
        flash('An apprenticeship can have at most 12 milestones.', 'error')
    elif not title or len(title) > 160 or len(description) > 1000:
        flash('Enter a milestone title (up to 160 characters) and description (up to 1,000 characters).', 'error')
    else:
        try:
            due_date = date.fromisoformat(due_date_text) if due_date_text else None
        except ValueError:
            flash('Enter a valid milestone due date.', 'error')
        else:
            db.session.add(ApprenticeshipMilestone(
                apprenticeship_id=item.id,
                title=title,
                description=description,
                due_date=due_date,
            ))
            db.session.commit()
            flash('Milestone added to the apprenticeship journey.', 'success')
    return redirect(url_for('employer_apprenticeships.detail', apprenticeship_id=item.id))


@bp.post('/apprenticeships/<int:apprenticeship_id>/milestones/<int:milestone_id>/review')
@login_required
@role_required('employer')
def review_milestone(apprenticeship_id, milestone_id):
    item = _owned_apprenticeship(apprenticeship_id)
    milestone = db.session.get(ApprenticeshipMilestone, milestone_id)
    if not milestone or milestone.apprenticeship_id != item.id:
        abort(404)
    decision = request.form.get('decision')
    feedback = request.form.get('feedback', '').strip()
    if milestone.status != 'submitted':
        flash('Only submitted milestones can be reviewed.', 'error')
    elif decision not in {'complete', 'request_revision'}:
        flash('Choose whether to approve the milestone or request a revision.', 'error')
    elif len(feedback) > 2000 or (decision == 'request_revision' and not feedback):
        flash('Revision requests need feedback of up to 2,000 characters.', 'error')
    else:
        milestone.status = 'completed' if decision == 'complete' else 'revision_requested'
        milestone.employer_feedback = feedback or None
        milestone.reviewed_at = utcnow_naive()
        db.session.commit()
        flash('Milestone review saved.', 'success')
    return redirect(url_for('employer_apprenticeships.detail', apprenticeship_id=item.id))


@bp.post('/apprenticeships/<int:apprenticeship_id>/review')
@login_required
@role_required('employer')
def review(apprenticeship_id):
    item = _owned_apprenticeship(apprenticeship_id)
    rating = int(request.form.get('rating', '0'))
    if rating not in range(1, 6):
        flash('Rating must be between 1 and 5.', 'error')
        return redirect(url_for('employer_apprenticeships.detail', apprenticeship_id=apprenticeship_id))
    db.session.add(Review(
        reviewer_id=current_user.id,
        reviewee_id=item.application.talent.user.id,
        application_id=item.application.id,
        rating=rating,
        comment=request.form.get('comment', '').strip(),
    ))
    db.session.commit()
    flash('Talent feedback submitted.', 'success')
    return redirect(url_for('employer_apprenticeships.detail', apprenticeship_id=apprenticeship_id))
