
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.database.models.decision import Decision


def get_decision_history(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    shipment_id: str | None = None,
    selected_action: str | None = None,
    decision_status: str | None = None,
):
    if page < 1:
        raise ValueError("Page must be greater than or equal to 1.")

    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100.")

    filters = []

    if shipment_id:
        filters.append(Decision.shipment_id == shipment_id.strip())

    if selected_action:
        filters.append(Decision.selected_action == selected_action)

    if decision_status:
        filters.append(Decision.status == decision_status)

    count_statement = (
        select(func.count())
        .select_from(Decision)
        .where(*filters)
    )

    total = db.execute(count_statement).scalar_one()

    history_statement = (
        select(Decision)
        .where(*filters)
        .order_by(Decision.created_at.desc(), Decision.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    decisions = db.execute(history_statement).scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return {
        "items": decisions,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
