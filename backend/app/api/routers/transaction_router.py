"""Gelir/Gider işlemi CRUD uç noktaları (FR-02, NFR-01)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.dependencies import get_current_user, get_transaction_service
from app.models.user_model import User
from app.schemas.transaction_schema import (
    TransactionCreateRequest,
    TransactionResponse,
    TransactionType,
    TransactionUpdateRequest,
)
from app.services.category_service import CategoryNotFoundError
from app.services.transaction_factory import TransactionValidationError
from app.services.transaction_service import (
    CategoryTypeMismatchError,
    TransactionNotFoundError,
    TransactionService,
)

router = APIRouter(prefix="/api/transactions", tags=["İşlemler"])


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Yeni gelir veya gider işlemi oluştur",
)
def create_transaction(
    payload: TransactionCreateRequest,
    current_user: User = Depends(get_current_user),
    tx_service: TransactionService = Depends(get_transaction_service),
) -> TransactionResponse:
    """Yeni gelir/gider işlemi ekler; kategori türü uyuşmazlığında 422 döner."""
    try:
        transaction, alerts = tx_service.create_transaction(
            user=current_user, dto=payload
        )
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (CategoryTypeMismatchError, TransactionValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    return TransactionResponse.model_validate(transaction).model_copy(
        update={"alerts": alerts}
    )


@router.get(
    "",
    response_model=list[TransactionResponse],
    status_code=status.HTTP_200_OK,
    summary="Kullanıcının işlemlerini listele",
)
def list_transactions(
    start_date: date | None = Query(default=None, description="Başlangıç tarihi (dahil)"),
    end_date: date | None = Query(default=None, description="Bitiş tarihi (dahil)"),
    category_id: int | None = Query(default=None, description="Kategori kimliği filtresi"),
    type: TransactionType | None = Query(
        default=None, description="İşlem türü filtresi (INCOME veya EXPENSE)"
    ),
    current_user: User = Depends(get_current_user),
    tx_service: TransactionService = Depends(get_transaction_service),
) -> list[TransactionResponse]:
    """Oturum açmış kullanıcının işlemlerini filtreleyerek listeler."""
    transactions = tx_service.list_transactions(
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
        tx_type=type,
    )
    return [TransactionResponse.model_validate(tx) for tx in transactions]


@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse,
    status_code=status.HTTP_200_OK,
    summary="Tek işlem detayını getir",
)
def get_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    tx_service: TransactionService = Depends(get_transaction_service),
) -> TransactionResponse:
    """Kullanıcıya ait işlemin detayını döner; başkasının kaydı 404 döner."""
    try:
        transaction = tx_service.get_transaction(
            user_id=current_user.id, transaction_id=transaction_id
        )
    except TransactionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return TransactionResponse.model_validate(transaction)


@router.put(
    "/{transaction_id}",
    response_model=TransactionResponse,
    status_code=status.HTTP_200_OK,
    summary="İşlemi güncelle",
)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdateRequest,
    current_user: User = Depends(get_current_user),
    tx_service: TransactionService = Depends(get_transaction_service),
) -> TransactionResponse:
    """Kullanıcıya ait işlemi günceller."""
    try:
        transaction, alerts = tx_service.update_transaction(
            user=current_user, transaction_id=transaction_id, dto=payload
        )
    except (TransactionNotFoundError, CategoryNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (CategoryTypeMismatchError, TransactionValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    return TransactionResponse.model_validate(transaction).model_copy(
        update={"alerts": alerts}
    )


@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="İşlemi sil",
)
def delete_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    tx_service: TransactionService = Depends(get_transaction_service),
) -> Response:
    """Kullanıcıya ait işlemi siler; başkasının kaydı 404 döner."""
    try:
        tx_service.delete_transaction(
            user_id=current_user.id, transaction_id=transaction_id
        )
    except TransactionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
