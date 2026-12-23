from typing import Annotated, Literal

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession, OptionalUser, StudentNotBanned, StudentOnly
from app.models.enums import RegistrationFormItemType
from app.schemas.common import Page
from app.schemas.registrations import (
    MyRegistrationFilter, RegistrationAdminOut, RegistrationCreate, RegistrationFilter, RegistrationFormCreate,
    RegistrationFormOut, RegistrationOut,
)
from app.services import registrations as registrations_service

router = APIRouter(tags=["registrations"])

# The same routes serve /contests/{id}/... and /seminars/{id}/...
ItemPath = Literal["contests", "seminars"]
_ITEM_TYPE = {"contests": RegistrationFormItemType.CONTEST, "seminars": RegistrationFormItemType.SEMINAR}


@router.get("/{item}/{item_id}/form", response_model=RegistrationFormOut)
def get_form(item: ItemPath, item_id: int, user: OptionalUser, db: DbSession):
    return registrations_service.get_form(db, _ITEM_TYPE[item], item_id, user)


@router.put("/{item}/{item_id}/form", response_model=RegistrationFormOut)
def replace_form(item: ItemPath, item_id: int, body: RegistrationFormCreate, user: CurrentUser, db: DbSession):
    """Replace every field. Only possible before publishing."""
    return registrations_service.replace_form(db, _ITEM_TYPE[item], item_id, body, user)


@router.post(
    "/{item}/{item_id}/registrations", response_model=RegistrationOut, status_code=status.HTTP_201_CREATED,
)
def register(item: ItemPath, item_id: int, body: RegistrationCreate, student: StudentNotBanned, db: DbSession):
    return registrations_service.register(db, _ITEM_TYPE[item], item_id, body, student)


@router.get("/{item}/{item_id}/registrations", response_model=Page[RegistrationAdminOut])
def list_registrations(
    item: ItemPath, item_id: int, filters: Annotated[RegistrationFilter, Query()], user: CurrentUser, db: DbSession,
):
    return registrations_service.list_registrations(db, _ITEM_TYPE[item], item_id, filters, user)


@router.post("/registrations/{registration_id}/cancel", response_model=RegistrationOut)
def cancel(registration_id: int, user: CurrentUser, db: DbSession):
    return registrations_service.cancel(db, registration_id, user)


@router.get("/me/registrations", response_model=Page[RegistrationOut])
def list_my_registrations(filters: Annotated[MyRegistrationFilter, Query()], student: StudentOnly, db: DbSession):
    return registrations_service.list_my_registrations(db, filters, student)
