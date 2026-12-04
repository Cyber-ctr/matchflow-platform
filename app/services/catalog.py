from app.models import Skill


def get_skill_categories():
    rows = (
        Skill.query.with_entities(Skill.category)
        .distinct()
        .order_by(Skill.category)
        .all()
    )
    return [category for (category,) in rows]
