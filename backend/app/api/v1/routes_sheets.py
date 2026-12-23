"""DSA Sheets API routes (import URL, view checklist/embed, track solved problems)."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.tables import DsaSheet, DsaSheetItem, User
from app.schemas.sheets import (
    CreateDsaSheetRequest,
    CreateSheetItemRequest,
    DsaSheetDetailResponse,
    DsaSheetItemResponse,
    DsaSheetReaderResponse,
    DsaSheetSummaryResponse,
    UpdateSheetItemRequest,
)
from app.services.sheet_service import (
    _detect_platform,
    auto_match_sheet_solved_items,
    build_sheet_reader_payload,
    create_dsa_sheet_from_url,
    validate_public_http_url,
)

router = APIRouter(prefix="/sheets", tags=["sheets"])


async def _load_sheet_items(db: AsyncSession, sheet_id: str) -> list[DsaSheetItem]:
    return list(
        (
            await db.execute(
                select(DsaSheetItem)
                .where(DsaSheetItem.sheet_id == sheet_id)
                .order_by(DsaSheetItem.position.asc(), DsaSheetItem.created_at.asc())
            )
        ).scalars()
    )


def _to_summary(sheet: DsaSheet, items: list[DsaSheetItem]) -> DsaSheetSummaryResponse:
    done = sum(1 for item in items if item.completed)
    return DsaSheetSummaryResponse(
        id=sheet.id,
        title=sheet.title,
        source_url=sheet.source_url,
        embed_url=sheet.embed_url,
        import_status=sheet.import_status,
        last_error=sheet.last_error,
        completed_count=done,
        total_count=len(items),
        created_at=sheet.created_at,
    )


@router.get("", response_model=list[DsaSheetSummaryResponse])
async def list_sheets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DsaSheetSummaryResponse]:
    sheets = list(
        (
            await db.execute(
                select(DsaSheet)
                .where(DsaSheet.user_id == current_user.id)
                .order_by(DsaSheet.created_at.desc())
            )
        ).scalars()
    )
    summaries: list[DsaSheetSummaryResponse] = []
    for sheet in sheets:
        items = await _load_sheet_items(db, sheet.id)
        summaries.append(_to_summary(sheet, items))
    return summaries


@router.post("", response_model=DsaSheetDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_sheet(
    payload: CreateDsaSheetRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DsaSheetDetailResponse:
    try:
        sheet = await create_dsa_sheet_from_url(db, current_user, payload.url, payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    items = await _load_sheet_items(db, sheet.id)
    summary = _to_summary(sheet, items)
    return DsaSheetDetailResponse(
        **summary.model_dump(),
        items=[DsaSheetItemResponse.model_validate(i) for i in items],
    )


@router.get("/{sheet_id}", response_model=DsaSheetDetailResponse)
async def get_sheet(
    sheet_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DsaSheetDetailResponse:
    sheet = (
        await db.execute(
            select(DsaSheet).where(DsaSheet.id == sheet_id, DsaSheet.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if sheet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DSA sheet not found")

    items = await _load_sheet_items(db, sheet.id)
    summary = _to_summary(sheet, items)
    return DsaSheetDetailResponse(
        **summary.model_dump(),
        items=[DsaSheetItemResponse.model_validate(i) for i in items],
    )


@router.get("/{sheet_id}/reader", response_model=DsaSheetReaderResponse)
async def get_sheet_reader(
    sheet_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DsaSheetReaderResponse:
    sheet = (
        await db.execute(
            select(DsaSheet).where(DsaSheet.id == sheet_id, DsaSheet.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if sheet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DSA sheet not found")

    payload = await build_sheet_reader_payload(db, sheet)
    return DsaSheetReaderResponse(**payload)


@router.post(
    "/{sheet_id}/items",
    response_model=DsaSheetItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_sheet_item(
    sheet_id: str,
    payload: CreateSheetItemRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DsaSheetItemResponse:
    sheet = (
        await db.execute(
            select(DsaSheet).where(DsaSheet.id == sheet_id, DsaSheet.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if sheet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DSA sheet not found")

    clean_url: str | None = None
    if payload.problem_url and payload.problem_url.strip():
        try:
            clean_url = validate_public_http_url(payload.problem_url)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    existing = await _load_sheet_items(db, sheet.id)
    item = DsaSheetItem(
        sheet_id=sheet.id,
        title=payload.title.strip(),
        problem_url=clean_url,
        topic=payload.topic.strip() or "General",
        difficulty=payload.difficulty,
        platform=_detect_platform(clean_url),
        position=len(existing),
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return DsaSheetItemResponse.model_validate(item)


@router.patch("/{sheet_id}/items/{item_id}", response_model=DsaSheetItemResponse)
async def toggle_sheet_item(
    sheet_id: str,
    item_id: str,
    payload: UpdateSheetItemRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DsaSheetItemResponse:
    sheet = (
        await db.execute(
            select(DsaSheet).where(DsaSheet.id == sheet_id, DsaSheet.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if sheet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DSA sheet not found")

    item = (
        await db.execute(
            select(DsaSheetItem).where(
                DsaSheetItem.id == item_id,
                DsaSheetItem.sheet_id == sheet.id,
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sheet problem not found")

    item.completed = payload.completed
    item.completed_at = datetime.now(tz=UTC) if payload.completed else None
    await db.commit()
    await db.refresh(item)
    return DsaSheetItemResponse.model_validate(item)


@router.post("/{sheet_id}/sync-solved")
async def sync_sheet_solved(
    sheet_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    sheet = (
        await db.execute(
            select(DsaSheet).where(DsaSheet.id == sheet_id, DsaSheet.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if sheet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DSA sheet not found")

    matched = await auto_match_sheet_solved_items(db, current_user, sheet)
    return {"matched": matched}


@router.delete(
    "/{sheet_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def delete_sheet(
    sheet_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    sheet = (
        await db.execute(
            select(DsaSheet).where(DsaSheet.id == sheet_id, DsaSheet.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if sheet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DSA sheet not found")

    await db.delete(sheet)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
