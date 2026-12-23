from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession, ManagerOrAdvisor, StudentNotBanned, StudentOnly
from app.schemas.common import Page
from app.schemas.sessions import (
    EnrollmentDecision, EnrollmentFilter, SessionCreate, SessionEnrollmentOut, SessionFilter, SessionListItemOut,
    SessionMaterialCreate, SessionMaterialOut, SessionMaterialUpdate, SessionOut, SessionUpdate,
)
from app.services import sessions as sessions_service

router = APIRouter(tags=["sessions"])


# Where a route takes CurrentUser, the service checks the scope on that session.

@router.get("/sessions", response_model=Page[SessionListItemOut])
def list_sessions(filters: Annotated[SessionFilter, Query()], db: DbSession):
    """The current semester's sessions, unless `semester_id` is given."""
    return sessions_service.list_sessions(db, filters)


@router.get("/sessions/{session_id}", response_model=SessionOut)
def get_session(session_id: int, db: DbSession):
    return sessions_service.get_session(db, session_id)


@router.post("/sessions", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
def create_session(body: SessionCreate, by: ManagerOrAdvisor, db: DbSession):
    return sessions_service.create_session(db, body, by)


@router.patch("/sessions/{session_id}", response_model=SessionOut)
def update_session(session_id: int, body: SessionUpdate, user: CurrentUser, db: DbSession):
    return sessions_service.update_session(db, session_id, body, user)


@router.post("/sessions/{session_id}/close", response_model=SessionOut)
def close_session(session_id: int, by: ManagerOrAdvisor, db: DbSession):
    return sessions_service.close_session(db, session_id, by)


@router.post(
    "/sessions/{session_id}/enroll", response_model=SessionEnrollmentOut, status_code=status.HTTP_201_CREATED,
)
def enroll(session_id: int, student: StudentNotBanned, db: DbSession):
    return sessions_service.enroll(db, session_id, student)


@router.get("/sessions/{session_id}/enrollments", response_model=Page[SessionEnrollmentOut])
def list_enrollments(
    session_id: int, filters: Annotated[EnrollmentFilter, Query()], user: CurrentUser, db: DbSession,
):
    return sessions_service.list_enrollments(db, session_id, filters, user)


@router.post("/enrollments/{enrollment_id}/decide", response_model=SessionEnrollmentOut)
def decide_enrollment(enrollment_id: int, body: EnrollmentDecision, user: CurrentUser, db: DbSession):
    return sessions_service.decide_enrollment(db, enrollment_id, body.approve, user)


@router.get("/me/enrollments", response_model=list[SessionEnrollmentOut])
def list_my_enrollments(student: StudentOnly, db: DbSession):
    return sessions_service.list_my_enrollments(db, student)


@router.get("/sessions/{session_id}/materials", response_model=list[SessionMaterialOut])
def list_materials(session_id: int, user: CurrentUser, db: DbSession):
    return sessions_service.list_materials(db, session_id, user)


@router.post(
    "/sessions/{session_id}/materials", response_model=SessionMaterialOut, status_code=status.HTTP_201_CREATED,
)
def create_material(session_id: int, body: SessionMaterialCreate, user: CurrentUser, db: DbSession):
    return sessions_service.create_material(db, session_id, body, user)


@router.patch("/materials/{material_id}", response_model=SessionMaterialOut)
def update_material(material_id: int, body: SessionMaterialUpdate, user: CurrentUser, db: DbSession):
    return sessions_service.update_material(db, material_id, body, user)


@router.delete("/materials/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_material(material_id: int, user: CurrentUser, db: DbSession):
    sessions_service.delete_material(db, material_id, user)
