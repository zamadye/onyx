import datetime
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy import select
from sqlalchemy.orm import Session

from onyx.db.enums import HookFailStrategy
from onyx.db.enums import HookPoint
from onyx.db.models import Hook
from onyx.db.models import HookExecutionLog
from onyx.error_handling.error_codes import OnyxErrorCode
from onyx.error_handling.exceptions import OnyxError


# ── Hook CRUD ────────────────────────────────────────────────────────────


def get_hook_by_id(
    db_session: Session,
    hook_id: int,
    include_deleted: bool = False,
) -> Hook | None:
    stmt = select(Hook).where(Hook.id == hook_id)
    if not include_deleted:
        stmt = stmt.where(Hook.deleted.is_(False))
    return db_session.scalar(stmt)


def get_hook_by_hook_point(
    db_session: Session,
    hook_point: HookPoint,
    include_deleted: bool = False,
) -> Hook | None:
    stmt = select(Hook).where(Hook.hook_point == hook_point)
    if not include_deleted:
        stmt = stmt.where(Hook.deleted.is_(False))
    return db_session.scalar(stmt)


def get_hooks(
    db_session: Session,
    include_deleted: bool = False,
) -> list[Hook]:
    stmt = select(Hook)
    if not include_deleted:
        stmt = stmt.where(Hook.deleted.is_(False))
    stmt = stmt.order_by(Hook.hook_point)
    return list(db_session.scalars(stmt).all())


def create_hook(
    *,
    db_session: Session,
    name: str,
    hook_point: HookPoint,
    endpoint_url: str | None = None,
    api_key: str | None = None,
    fail_strategy: HookFailStrategy = HookFailStrategy.HARD,
    timeout_seconds: float = 30.0,
    is_active: bool = False,
    creator_id: UUID | None = None,
) -> Hook:
    existing = get_hook_by_hook_point(db_session, hook_point)
    if existing:
        raise OnyxError(
            OnyxErrorCode.CONFLICT,
            f"A hook for '{hook_point.value}' already exists (id={existing.id}).",
        )

    hook = Hook(
        name=name,
        hook_point=hook_point,
        endpoint_url=endpoint_url,
        api_key=api_key,
        fail_strategy=fail_strategy,
        timeout_seconds=timeout_seconds,
        is_active=is_active,
        creator_id=creator_id,
    )
    db_session.add(hook)
    db_session.flush()
    return hook


def update_hook(
    *,
    db_session: Session,
    hook_id: int,
    name: str | None = None,
    endpoint_url: str | None = None,
    api_key: str | None = None,
    fail_strategy: HookFailStrategy | None = None,
    timeout_seconds: float | None = None,
    is_active: bool | None = None,
    is_reachable: bool | None = None,
) -> Hook:
    hook = get_hook_by_id(db_session, hook_id)
    if hook is None:
        raise OnyxError(OnyxErrorCode.NOT_FOUND, f"Hook with id {hook_id} not found.")

    if name is not None:
        hook.name = name
    if endpoint_url is not None:
        hook.endpoint_url = endpoint_url
    if api_key is not None:
        hook.api_key = api_key
    if fail_strategy is not None:
        hook.fail_strategy = fail_strategy
    if timeout_seconds is not None:
        hook.timeout_seconds = timeout_seconds
    if is_active is not None:
        hook.is_active = is_active
    if is_reachable is not None:
        hook.is_reachable = is_reachable

    db_session.flush()
    return hook


def delete_hook(
    db_session: Session,
    hook_id: int,
) -> None:
    hook = get_hook_by_id(db_session, hook_id)
    if hook is None:
        raise OnyxError(OnyxErrorCode.NOT_FOUND, f"Hook with id {hook_id} not found.")

    hook.deleted = True
    hook.is_active = False
    db_session.flush()


# ── HookExecutionLog CRUD ────────────────────────────────────────────────


def create_hook_execution_log(
    *,
    db_session: Session,
    hook_id: int,
    is_success: bool = False,
    error_message: str | None = None,
    status_code: int | None = None,
    duration_ms: int | None = None,
) -> HookExecutionLog:
    log = HookExecutionLog(
        hook_id=hook_id,
        is_success=is_success,
        error_message=error_message,
        status_code=status_code,
        duration_ms=duration_ms,
    )
    db_session.add(log)
    db_session.flush()
    return log


def get_hook_execution_logs(
    db_session: Session,
    hook_id: int,
    limit: int = 100,
) -> list[HookExecutionLog]:
    stmt = (
        select(HookExecutionLog)
        .where(HookExecutionLog.hook_id == hook_id)
        .order_by(HookExecutionLog.created_at.desc())
        .limit(limit)
    )
    return list(db_session.scalars(stmt).all())


def cleanup_old_execution_logs(
    db_session: Session,
    max_age_days: int = 30,
) -> int:
    """Delete execution logs older than max_age_days. Returns the number of rows deleted."""
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(
        days=max_age_days
    )
    result = db_session.execute(
        delete(HookExecutionLog).where(HookExecutionLog.created_at < cutoff)
    )
    db_session.flush()
    return result.rowcount  # type: ignore[return-value]
