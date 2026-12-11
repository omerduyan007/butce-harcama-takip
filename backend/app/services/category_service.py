"""Kategori iş mantığı servisi (FR-03, NFR-01)."""

from app.models.category_model import Category
from app.repositories.category_repository import CategoryRepository
from app.schemas.category_schema import CategoryCreateRequest, CategoryUpdateRequest


class CategoryNotFoundError(Exception):
    """Kategori bulunamadığında veya kullanıcıya ait olmadığında fırlatılır."""


class CategoryAlreadyExistsError(Exception):
    """Aynı kullanıcı aynı ad ve türde mükerrer kategori oluşturmaya çalıştığında fırlatılır."""


class SystemCategoryModificationError(Exception):
    """Sistem tarafından tanımlanan kategoriler düzenlenmek veya silinmek istendiğinde fırlatılır."""


class CategoryService:
    """Kategori CRUD iş kurallarını yürüten servis. Soyut CategoryRepository'ye bağlıdır."""

    def __init__(self, category_repo: CategoryRepository) -> None:
        self._category_repo = category_repo

    def list_categories(self, user_id: int) -> list[Category]:
        """Kullanıcının erişebildiği sistem ve özel kategorileri listeler."""
        return self._category_repo.list_for_user(user_id=user_id)

    def create_category(self, user_id: int, dto: CategoryCreateRequest) -> Category:
        """Kullanıcıya özel yeni kategori oluşturur."""
        existing = self._category_repo.get_by_name_and_type(
            user_id=user_id, name=dto.name, cat_type=dto.type
        )
        if existing is not None:
            raise CategoryAlreadyExistsError(
                "Bu ad ve türde bir kategoriniz zaten mevcut."
            )

        category = Category(
            user_id=user_id,
            name=dto.name,
            type=dto.type,
            is_system=False,
        )
        return self._category_repo.create(category)

    def update_category(
        self, user_id: int, category_id: int, dto: CategoryUpdateRequest
    ) -> Category:
        """Kullanıcının özel kategorisini günceller; sistem kategorisine izin vermez (403)."""
        category = self._category_repo.get_by_id(user_id=user_id, category_id=category_id)
        if category is None:
            raise CategoryNotFoundError("Kategori bulunamadı.")

        if category.is_system:
            raise SystemCategoryModificationError("Sistem kategorileri düzenlenemez.")

        new_name = dto.name if dto.name is not None else category.name
        new_type = dto.type if dto.type is not None else category.type

        if (new_name, new_type) != (category.name, category.type):
            duplicate = self._category_repo.get_by_name_and_type(
                user_id=user_id, name=new_name, cat_type=new_type
            )
            if duplicate is not None and duplicate.id != category.id:
                raise CategoryAlreadyExistsError(
                    "Bu ad ve türde bir kategoriniz zaten mevcut."
                )

        category.name = new_name
        category.type = new_type
        return self._category_repo.update(category)

    def delete_category(self, user_id: int, category_id: int) -> None:
        """Kullanıcının özel kategorisini siler; sistem kategorisine izin vermez (403)."""
        category = self._category_repo.get_by_id(user_id=user_id, category_id=category_id)
        if category is None:
            raise CategoryNotFoundError("Kategori bulunamadı.")

        if category.is_system:
            raise SystemCategoryModificationError("Sistem kategorileri silinemez.")

        deleted = self._category_repo.delete(user_id=user_id, category_id=category_id)
        if not deleted:
            raise CategoryNotFoundError("Kategori bulunamadı.")
