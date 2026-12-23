from fastapi.encoders import jsonable_encoder
from sqlalchemy import event, insert, inspect, select
from sqlalchemy.orm import ORMExecuteState, Session

from app.models import (
    AIRequest, AuditLog, FormField, HistoryImage, Mention, Notification, RefreshToken, RegistrationAnswer, SentEmail,
)
from app.models.enums import AuditAction


# Written by the system, or part of another row that is logged.
_NOT_LOGGED = (
    AIRequest, AuditLog, FormField, HistoryImage, Mention, Notification, RefreshToken, RegistrationAnswer, SentEmail,
)
_HIDDEN = {"password"}  # the log says that it changed, but not to what


def set_actor(db: Session, user_id: int) -> None:
    """Every change made through this database session is logged as this user's."""
    db.info["actor_id"] = user_id


def add_log(db: Session, action: AuditAction, entity: object, details: dict | None = None) -> None:
    """For a change the listeners below don't log, such as replacing a form's fields."""
    db.add(AuditLog(**_row(db, action, entity, details)))


def _row(db: Session, action: AuditAction, entity: object, details: dict | None) -> dict:
    return {
        "actor_id": db.info["actor_id"],
        "action": action,
        "entity_type": entity.__tablename__,
        "entity_id": inspect(entity).mapper.primary_key_from_instance(entity)[0],
        "details": jsonable_encoder(details),
    }


def _changes(entity: object) -> dict:
    state = inspect(entity)
    changes = {}
    for column in state.mapper.column_attrs:
        history = state.attrs[column.key].history
        if column.key == "updated_at" or not history.has_changes():
            continue
        if column.key in _HIDDEN:
            changes[column.key] = "changed"
        else:
            changes[column.key] = {
                "old": history.deleted[0] if history.deleted else None,
                "new": history.added[0] if history.added else None,
            }
    return changes


def _values(entity: object) -> dict:
    return {c.key: getattr(entity, c.key) for c in inspect(entity).mapper.column_attrs if c.key not in _HIDDEN}


@event.listens_for(Session, "after_flush")
def _log_changes(db: Session, _) -> None:
    """Log every create, update and delete, in the same transaction as the change itself."""
    if "actor_id" not in db.info:  # nobody is signed in: registering, SSLCommerz, scripts
        return
    rows = [_row(db, AuditAction.CREATE, e, None) for e in db.new if not isinstance(e, _NOT_LOGGED)]
    for entity in db.dirty:
        if not isinstance(entity, _NOT_LOGGED) and (changes := _changes(entity)):
            rows.append(_row(db, AuditAction.UPDATE, entity, changes))
    # A deleted row is gone, so the log keeps all of it.
    rows += [_row(db, AuditAction.DELETE, e, _values(e)) for e in db.deleted if not isinstance(e, _NOT_LOGGED)]
    if rows:
        db.connection().execute(insert(AuditLog.__table__), rows)


@event.listens_for(Session, "do_orm_execute")
def _log_bulk_update(state: ORMExecuteState):
    """The same for a bulk update(), which after_flush can't see: compare the rows before and after it."""
    # shortcut: a bulk delete() isn't logged, add it here if one is ever used on a logged table
    db = state.session
    if not state.is_update or "actor_id" not in db.info or issubclass(state.bind_mapper.class_, _NOT_LOGGED):
        return None
    mapper = state.bind_mapper
    columns = select(*[mapper.all_orm_descriptors[c.key] for c in mapper.column_attrs])
    before = columns.with_for_update()  # so nobody changes the rows between this and the update
    if state.statement.whereclause is not None:
        before = before.where(state.statement.whereclause)
    old_rows = {row["id"]: row for row in db.execute(before).mappings()}
    result = state.invoke_statement()
    new_rows = db.execute(columns.where(mapper.class_.id.in_(old_rows))).mappings().all() if old_rows else []
    logs = []
    for new in new_rows:
        old = old_rows[new["id"]]
        changes = {
            key: "changed" if key in _HIDDEN else {"old": old[key], "new": new[key]}
            for key in new if key != "updated_at" and new[key] != old[key]
        }
        if changes:
            logs.append({
                "actor_id": db.info["actor_id"],
                "action": AuditAction.UPDATE,
                "entity_type": mapper.class_.__tablename__,
                "entity_id": new["id"],
                "details": jsonable_encoder(changes),
            })
    if logs:
        db.connection().execute(insert(AuditLog.__table__), logs)
    return result
