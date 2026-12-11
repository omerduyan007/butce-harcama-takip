"""Aylık bütçe CRUD ve gerçekleşme durumu uç noktaları (FR-04, NFR-01)."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.dependencies import get_budget_service, get_current_user
from app.models.user_model import User
from app.schemas.budget_schema import (
    BudgetCreateRequest,
    BudgetResponse,
    BudgetStatusItemResponse,
    BudgetUpdateRequest,
)
from app.services.budget_service import (
    BudgetNotFoundError,
    BudgetService,
    BudgetValidationError,
)
from app.services.category_service import CategoryNotFoundError
from app.services.transaction_factory import TransactionValidationError

router = APIRouter(prefix="/api/budgets", tags=["Bütçeler"])


@router.post(
    "",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Aylık bütçe limiti tanımla veya güncelle",
)
def upsert_budget(
    payload: BudgetCreateRequest,
    current_user: User = Depends(get_current_user),
    budget_service: BudgetService = Depends(get_budget_service),
) -> BudgetResponse:
    """Genel veya kategori bazlı aylık bütçe limitini oluşturur/günceller."""
    try:
        budget = budget_service.upsert_budget(user_id=current_user.id, dto=payload)
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (BudgetValidationError, TransactionValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    return BudgetResponse.model_validate(budget)


@router.get(
    "",
    response_model=list[BudgetResponse],
    status_code=status.HTTP_200_OK,
    summary="Kullanıcının bütçe limitlerini listele",
)
def list_budgets(
    month: str | None = Query(
        default=None, description="Opsiyonel YYYY-MM ay filtresi"
    ),
    current_user: User = Depends(get_current_user),
    budget_service: BudgetService = Depends(get_budget_service),
) -> list[BudgetResponse]:
    """Oturum açmış kullanıcının aylık bütçelerini listeler."""
    try:
        budgets = budget_service.list_budgets(user_id=current_user.id, month=month)
    except BudgetValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    return [BudgetResponse.model_validate(b) for b in budgets]


@router.get(
    "/status",
    response_model=list[BudgetStatusItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Aylık bütçe gerçekleşme durumunu getir",
)
def get_budget_status(
    month: str = Query(..., description="YYYY-MM formatında ay bilgisi"),
    current_user: User = Depends(get_current_user),
    budget_service: BudgetService = Depends(get_budget_service),
) -> list[BudgetStatusItemResponse]:
    """Belirtilen ay için harcanan, limit ve yüzde durumunu döner."""
    try:
        items = budget_service.get_monthly_status(user_id=current_user.id, month=month)
    except BudgetValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    return [BudgetStatusItemResponse(**item) for item in items]


@router.put(
    "/{budget_id}",
    response_model=BudgetResponse,
    status_code=status.HTTP_200_OK,
    summary="Bütçe limitini güncelle",
)
def update_budget(
    budget_id: int,
    payload: BudgetUpdateRequest,
    current_user: User = Depends(get_current_user),
    budget_service: BudgetService = Depends(get_budget_service),
) -> BudgetResponse:
    """Kullanıcıya ait bütçe limitini günceller; başkasının kaydı 404 döner."""
    try:
        budget = budget_service.update_budget(
            user_id=current_user.id, budget_id=budget_id, dto=payload
        )
    except BudgetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (BudgetValidationError, TransactionValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    return BudgetResponse.model_validate(budget)


@router.delete(
    "/{budget_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Bütçe limitini sil",
)
def delete_budget(
    budget_id: int,
    current_user: User = Depends(get_current_user),
    budget_service: BudgetService = Depends(get_budget_service),
) -> Response:
    """Kullanıcıya ait bütçe limitini siler; başkasının kaydı 404 döner."""
    try:
        budget_service.delete_budget(user_id=current_user.id, budget_id=budget_id)
    except BudgetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
