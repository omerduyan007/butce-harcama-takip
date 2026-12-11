"""Yapay zeka doğal dil ayrıştırma uç noktası (FR-05, NFR-06, NFR-07, NFR-08)."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_ai_service, get_current_user
from app.models.user_model import User
from app.schemas.ai_schema import (
    ParseTransactionPreviewResponse,
    ParseTransactionRequest,
)
from app.services.ai.ai_service import (
    AIDisabledError,
    AIService,
    AmountNotParsedError,
)

router = APIRouter(prefix="/api/ai", tags=["Yapay Zeka"])


@router.post(
    "/parse-transaction",
    response_model=ParseTransactionPreviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Doğal dille harcama metnini ayrıştır (önizleme)",
)
def parse_transaction(
    payload: ParseTransactionRequest,
    current_user: User = Depends(get_current_user),
    ai_service: AIService = Depends(get_ai_service),
) -> ParseTransactionPreviewResponse:
    """Serbest metni ayrıştırıp önizleme döner; veritabanına işlem yazmaz."""
    try:
        preview = ai_service.parse_transaction(
            user_id=current_user.id, text=payload.text
        )
    except AIDisabledError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except AmountNotParsedError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    return ParseTransactionPreviewResponse(**preview)
