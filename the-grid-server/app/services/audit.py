from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import AuditLog
from app.schemas.audit import AuditLogFilter, AuditLogOut
from app.schemas.common import Page


def list_audit_logs(db: Session, filters: AuditLogFilter) -> Page[AuditLogOut]:
    stmt = select(AuditLog)
    if filters.actor_id:
        stmt = stmt.where(AuditLog.actor_id == filters.actor_id)
    if filters.entity_type:
        stmt = stmt.where(AuditLog.entity_type == filters.entity_type)
    if filters.entity_id:
        stmt = stmt.where(AuditLog.entity_id == filters.entity_id)
    if filters.action:
        stmt = stmt.where(AuditLog.action == filters.action)
    if filters.since:
        stmt = stmt.where(AuditLog.created_at >= filters.since)
    if filters.until:
        stmt = stmt.where(AuditLog.created_at < filters.until)

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(
        stmt.options(selectinload(AuditLog.actor))
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset(filters.offset)
        .limit(filters.size)
    ).all()
    return Page[AuditLogOut](items=rows, total=total, page=filters.page, size=filters.size)
