from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import DbSession, ManagerOrAdvisor
from app.schemas.audit import AuditLogFilter, AuditLogOut
from app.schemas.common import Page
from app.services import audit as audit_service

router = APIRouter(tags=["audit log"])


@router.get("/audit-logs", response_model=Page[AuditLogOut])
def list_audit_logs(filters: Annotated[AuditLogFilter, Query()], _: ManagerOrAdvisor, db: DbSession):
    """`entity_type` is the table's name, such as `contests`."""
    return audit_service.list_audit_logs(db, filters)
