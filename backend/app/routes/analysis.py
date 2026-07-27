"""
Chart analysis endpoint, running as a background job.

The OpenAI call can take 10-30+ seconds — holding a single HTTP request
open that long is fragile on mobile networks (proxy timeouts, backgrounded
apps killing the connection, etc). So POST /analyze does the fast synchronous
work (validate, check quality, compress, store image, create a `pending` row)
and returns immediately with a job id. The actual AI call runs in a
FastAPI BackgroundTask; the client polls GET /analyze/{id} until status
flips to "completed" or "failed".

NOTE: FastAPI BackgroundTasks run in-process after the response is sent.
That's sufficient for a single backend instance. If this scales to multiple
Railway instances, move this to a real task queue (Celery/RQ/arq + Redis)
so a job isn't lost if the instance that accepted the upload isn't the one
that would otherwise run the background task.
"""
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user_id
from app.config import settings
from app.database.session import AsyncSessionLocal, get_db
from app.schemas.analysis import Asset, AnalysisOut, AnalysisRequest, JobStatus, Strategy, Timeframe
from app.services import ai_service
from app.services.analysis_service import (
    create_pending_analysis,
    get_analysis,
    mark_completed,
    mark_failed,
)
from app.services.image_service import (
    ImageValidationError,
    check_quality,
    compress_and_resize,
    validate_upload,
)
from app.services.storage_service import save_chart_image
from app.utils.rate_limit import analyze_limiter

logger = logging.getLogger("tradevision.analysis")
router = APIRouter()


def _to_out(row) -> AnalysisOut:
    result = None
    if row.status == "completed":
        from app.schemas.analysis import AnalysisResult

        result = AnalysisResult(
            decision=row.decision,
            confidence=row.confidence,
            entry=row.entry,
            stop_loss=row.stop_loss,
            take_profit_1=row.take_profit_1,
            take_profit_2=row.take_profit_2,
            take_profit_3=row.take_profit_3,
            risk_reward=row.risk_reward,
            trend=row.trend,
            analysis=row.analysis_text,
            risks=row.risks,
        )
    return AnalysisOut(
        id=str(row.id),
        status=JobStatus(row.status),
        asset=row.asset,
        timeframe=row.timeframe,
        strategy=row.strategy,
        result=result,
        error_message=row.error_message,
        chart_image_url=row.chart_image_url,
        created_at=row.created_at,
        is_favorite=row.is_favorite,
    )


async def _run_analysis_job(analysis_id: str, processed_image: bytes, request: AnalysisRequest) -> None:
    """Runs after the response is sent — uses its own DB session, since the
    request-scoped one from `get_db` closes when the request finishes."""
    async with AsyncSessionLocal() as db:
        try:
            result = await ai_service.analyze_chart(processed_image, request)
            await mark_completed(db, analysis_id, result)
        except ai_service.AIAnalysisError as exc:
            logger.warning("Analysis job %s failed: %s", analysis_id, exc)
            await mark_failed(db, analysis_id, str(exc))
        except Exception:
            logger.exception("Analysis job %s failed unexpectedly", analysis_id)
            await mark_failed(db, analysis_id, "Analysis failed unexpectedly. Please try again.")


@router.post("/analyze", response_model=AnalysisOut, status_code=status.HTTP_202_ACCEPTED)
@analyze_limiter.limit(f"{settings.ANALYZE_RATE_LIMIT_PER_MINUTE}/minute")
async def analyze_chart(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    asset: Asset = Form(...),
    custom_asset: str | None = Form(default=None),
    timeframe: Timeframe = Form(...),
    strategy: Strategy = Form(...),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> AnalysisOut:
    raw = await file.read()

    try:
        validate_upload(file.content_type, len(raw))
        check_quality(raw)
    except ImageValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    if asset == Asset.CUSTOM and not custom_asset:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="custom_asset is required when asset is CUSTOM",
        )

    processed = compress_and_resize(raw)
    request = AnalysisRequest(
        asset=asset, custom_asset=custom_asset, timeframe=timeframe, strategy=strategy
    )

    chart_image_url = save_chart_image(processed, user_id)
    row = await create_pending_analysis(db, user_id, request, chart_image_url)
    if row is None:
        # Should be unreachable in practice — user_id here always comes from
        # a validated JWT with a real UUID subject — but fail cleanly rather
        # than crash on .id access if it ever does happen.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user session"
        )

    background_tasks.add_task(_run_analysis_job, str(row.id), processed, request)

    return _to_out(row)


@router.get("/{analysis_id}", response_model=AnalysisOut)
async def get_analysis_status(
    analysis_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> AnalysisOut:
    row = await get_analysis(db, user_id, analysis_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found")
    return _to_out(row)
