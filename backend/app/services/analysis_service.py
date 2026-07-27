"""Database-backed operations for saved chart analyses (async job model)."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analysis import Analysis
from app.schemas.analysis import AnalysisRequest, AnalysisResult
from app.utils.ids import safe_uuid


async def create_pending_analysis(
    db: AsyncSession, user_id: str, request: AnalysisRequest, chart_image_url: str
) -> Analysis | None:
    user_uuid = safe_uuid(user_id)
    if user_uuid is None:
        return None

    asset_label = request.custom_asset if request.asset.value == "CUSTOM" else request.asset.value
    row = Analysis(
        user_id=user_uuid,
        status="pending",
        asset=asset_label,
        timeframe=request.timeframe.value,
        strategy=request.strategy.value,
        chart_image_url=chart_image_url,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def mark_completed(db: AsyncSession, analysis_id: str, result: AnalysisResult) -> None:
    analysis_uuid = safe_uuid(analysis_id)
    if analysis_uuid is None:
        return
    row = await db.get(Analysis, analysis_uuid)
    if row is None:
        return
    row.status = "completed"
    row.decision = result.decision.value
    row.confidence = result.confidence
    row.entry = result.entry
    row.stop_loss = result.stop_loss
    row.take_profit_1 = result.take_profit_1
    row.take_profit_2 = result.take_profit_2
    row.take_profit_3 = result.take_profit_3
    row.risk_reward = result.risk_reward
    row.trend = result.trend
    row.analysis_text = result.analysis
    row.risks = result.risks
    row.raw_result = result.model_dump(mode="json")
    await db.commit()


async def mark_failed(db: AsyncSession, analysis_id: str, error_message: str) -> None:
    analysis_uuid = safe_uuid(analysis_id)
    if analysis_uuid is None:
        return
    row = await db.get(Analysis, analysis_uuid)
    if row is None:
        return
    row.status = "failed"
    row.error_message = error_message
    await db.commit()


async def list_analyses(
    db: AsyncSession,
    user_id: str,
    search: str | None = None,
    favorite_only: bool = False,
    asset: str | None = None,
    limit: int = 50,
) -> list[Analysis]:
    user_uuid = safe_uuid(user_id)
    if user_uuid is None:
        return []

    query = select(Analysis).where(Analysis.user_id == user_uuid)

    if favorite_only:
        query = query.where(Analysis.is_favorite.is_(True))
    if asset:
        query = query.where(Analysis.asset == asset)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            (Analysis.asset.ilike(pattern))
            | (Analysis.strategy.ilike(pattern))
            | (Analysis.trend.ilike(pattern))
        )

    query = query.order_by(Analysis.created_at.desc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_analysis(db: AsyncSession, user_id: str, analysis_id: str) -> Analysis | None:
    user_uuid = safe_uuid(user_id)
    analysis_uuid = safe_uuid(analysis_id)
    if user_uuid is None or analysis_uuid is None:
        return None

    result = await db.execute(
        select(Analysis).where(Analysis.id == analysis_uuid, Analysis.user_id == user_uuid)
    )
    return result.scalar_one_or_none()


async def delete_analysis(db: AsyncSession, analysis: Analysis) -> None:
    await db.delete(analysis)
    await db.commit()


async def toggle_favorite(db: AsyncSession, analysis: Analysis) -> Analysis:
    analysis.is_favorite = not analysis.is_favorite
    await db.commit()
    await db.refresh(analysis)
    return analysis
