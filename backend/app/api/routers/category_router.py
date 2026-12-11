"""Kategori CRUD uç noktaları (FR-03, NFR-01)."""

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.dependencies import get_category_service, get_current_user
from app.models.user_model import User
from app.schemas.category_schema import (
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
)
from app.services.category_service import (
    CategoryAlreadyExistsError,
    CategoryNotFoundError,
    CategoryService,
    SystemCategoryModificationError,
)

router = APIRouter(prefix="/api/categories", tags=["Kategoriler"])


@router.get(
    "",
    response_model=list[CategoryResponse],
    status_code=status.HTTP_200_OK,
    summary="Kullanıcının kategorilerini listele",
)
def list_categories(
    current_user: User = Depends(get_current_user),
    category_service: CategoryService = Depends(get_category_service),
) -> list[CategoryResponse]:
    """Sistem varsayılan ve kullanıcıya özel kategorileri listeler."""
    categories = category_service.list_categories(user_id=current_user.id)
    return [CategoryResponse.model_validate(cat) for cat in categories]


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Yeni özel kategori oluştur",
)
def create_category(
    payload: CategoryCreateRequest,
    current_user: User = Depends(get_current_user),
    category_service: CategoryService = Depends(get_category_service),
) -> CategoryResponse:
    """Oturum açmış kullanıcı için özel kategori oluşturur."""
    try:
        category = category_service.create_category(
            user_id=current_user.id, dto=payload
        )
    except CategoryAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return CategoryResponse.model_validate(category)


@router.put(
    "/{category_id}",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Özel kategoriyi güncelle",
)
def update_category(
    category_id: int,
    payload: CategoryUpdateRequest,
    current_user: User = Depends(get_current_user),
    category_service: CategoryService = Depends(get_category_service),
) -> CategoryResponse:
    """Kullanıcının özel kategorisini günceller; sistem kategorileri 403 döner."""
    try:
        category = category_service.update_category(
            user_id=current_user.id, category_id=category_id, dto=payload
        )
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except SystemCategoryModificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except CategoryAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return CategoryResponse.model_validate(category)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Özel kategoriyi sil",
)
def delete_category(
    category_id: int,
    current_user: User = Depends(get_current_user),
    category_service: CategoryService = Depends(get_category_service),
) -> Response:
    """Kullanıcının özel kategorisini siler; sistem kategorileri 403 döner."""
    try:
        category_service.delete_category(
            user_id=current_user.id, category_id=category_id
        )
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except SystemCategoryModificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
