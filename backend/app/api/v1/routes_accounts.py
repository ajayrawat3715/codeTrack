"""Platform account linking, bio-code verification, and manual refresh routes."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.tables import PlatformAccount, User
from app.schemas.accounts import (
    LinkAccountRequest,
    PlatformAccountResponse,
    RefreshAccountResponse,
    VerifyAccountResponse,
)
from app.services.verification_service import (
    build_verification_instructions,
    link_platform_account,
    verify_platform_ownership,
)
from app.workers.tasks import dispatch_account_sync, run_account_sync

router = APIRouter(prefix="/accounts", tags=["accounts"])


def _to_response(account: PlatformAccount) -> PlatformAccountResponse:
    dto = PlatformAccountResponse.model_validate(account)
    if not account.verified and account.verification_code:
        dto.verification_instructions = build_verification_instructions(
            account.platform, account.verification_code
        )
    return dto


@router.get("", response_model=list[PlatformAccountResponse])
async def list_accounts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PlatformAccountResponse]:
    rows = (
        await db.execute(
            select(PlatformAccount)
            .where(PlatformAccount.user_id == current_user.id)
            .order_by(PlatformAccount.platform.asc())
        )
    ).scalars()
    return [_to_response(acc) for acc in rows]


@router.post("/link", response_model=PlatformAccountResponse, status_code=status.HTTP_201_CREATED)
async def link_account(
    payload: LinkAccountRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PlatformAccountResponse:
    try:
        account = await link_platform_account(db, current_user, payload.platform, payload.username)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return _to_response(account)


@router.post("/{account_id}/verify", response_model=VerifyAccountResponse)
async def verify_account(
    account_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> VerifyAccountResponse:
    account = (
        await db.execute(
            select(PlatformAccount).where(
                PlatformAccount.id == account_id,
                PlatformAccount.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Platform account not found")

    ok, message = await verify_platform_ownership(db, account)
    if ok:
        # On serverless without Redis/Celery, run initial snapshot inline so stats show immediately
        import os

        if os.getenv("VERCEL") and not get_settings().REDIS_URL:
            try:
                synced = await run_account_sync(account.id, force=True)
                await db.refresh(account)
                if synced:
                    message = f"{message} Initial snapshot synced."
                elif account.last_error:
                    message = f"{message} Initial sync failed: {account.last_error}"
            except Exception as exc:  # noqa: BLE001
                await db.refresh(account)
                detail = account.last_error or str(exc)
                message = f"{message} Initial sync failed: {detail}"
        else:
            dispatch_account_sync(account.id, background_tasks=background_tasks, force=True)

    return VerifyAccountResponse(
        verified=ok,
        message=message,
        account=_to_response(account),
    )


@router.post(
    "/{account_id}/refresh",
    response_model=RefreshAccountResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def refresh_account(
    account_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RefreshAccountResponse:
    account = (
        await db.execute(
            select(PlatformAccount).where(
                PlatformAccount.id == account_id,
                PlatformAccount.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Platform account not found")
    if not account.verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verify account ownership before syncing",
        )

    import os

    if os.getenv("VERCEL") and not get_settings().REDIS_URL:
        try:
            synced = await run_account_sync(account.id, force=True)
            await db.refresh(account)
            if synced:
                msg = "Sync completed."
            elif account.last_error:
                msg = f"Sync failed: {account.last_error}"
            else:
                msg = "Sync attempted; showing last cached snapshot."
        except Exception as exc:  # noqa: BLE001
            await db.refresh(account)
            detail = account.last_error or str(exc)
            msg = f"Sync failed ({detail}); showing last cached snapshot."
        return RefreshAccountResponse(
            queued=False,
            message=msg,
            account=_to_response(account),
        )

    dispatch_account_sync(account.id, background_tasks=background_tasks, force=True)
    return RefreshAccountResponse(
        queued=True,
        message="Refresh queued in background.",
        account=_to_response(account),
    )


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
async def unlink_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    account = (
        await db.execute(
            select(PlatformAccount).where(
                PlatformAccount.id == account_id,
                PlatformAccount.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Platform account not found")

    await db.delete(account)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
