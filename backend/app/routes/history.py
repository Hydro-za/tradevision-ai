"""
Analysis history endpoints — backed by real Postgres queries.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user_id
from app.database.session import get_db
from app.routes.analysis import _to_out
from app.services.analysis_service import (
    delete_analysis as delete_analysis_row,
    get_analysis,
    list_analyses,
    toggle_favorite as toggle_favorite_row,
)

router = APIRouter()


@router.get("", status_code=status.HTTP_200_OK)
async def get_history(
    search: str | None = None,
    favorite_only: bool = False,
    asset: str | None = None,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict:
    rows = await list_analyses(db, user_id, search=search, favorite_only=favorite_only, asset=asset)
    return {"items": [_to_out(r) for r in rows]}


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_analysis(
    analysis_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    row = await get_analysis(db, user_id, analysis_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    await delete_analysis_row(db, row)


@router.patch("/{analysis_id}/favorite", status_code=status.HTTP_200_OK)
async def toggle_favorite(
    analysis_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict:
    row = await get_analysis(db, user_id, analysis_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    updated = await toggle_favorite_row(db, row)
    return {"id": str(updated.id), "is_favorite": updated.is_favorite}
