"""Kategori (Category) repository arayüzü ve SQLAlchemy gerçeklemesi."""

from abc import ABC, abstractmethod

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.category_model import Category


class CategoryRepository(ABC):
    """Kategori veri erişim soyutlaması (03-class.md)."""

    @abstractmethod
    def get_by_id(self, user_id: int, category_id: int) -> Category | None:
        """Kullanıcının erişebildiği (sistem veya kendi) kategoriyi getirir."""

    @abstractmethod
    def list_for_user(self, user_id: int) -> list[Category]:
        """Kullanıcının görebildiği sistem ve özel kategorileri listeler."""

    @abstractmethod
    def get_by_name_and_type(
        self, user_id: int, name: str, cat_type: str
    ) -> Category | None:
        """Kullanıcının aynı ad ve türde özel kategorisi olup olmadığını kontrol eder."""

    @abstractmethod
    def create(self, category: Category) -> Category:
        """Yeni kategori kaydı oluşturur."""

    @abstractmethod
    def update(self, category: Category) -> Category:
        """Mevcut kullanıcı kategorisini günceller."""

    @abstractmethod
    def delete(self, user_id: int, category_id: int) -> bool:
        """Kullanıcıya ait özel kategoriyi siler; sistem kategorilerini silmez."""

    @abstractmethod
    def save(self, category: Category) -> Category:
        """Kategoriyi veritabanına kaydeder."""

    @abstractmethod
    def delete_custom(self, user_id: int, category_id: int) -> bool:
        """Kullanıcıya ait özel kategoriyi siler; sistem kategorilerini silmez."""


class SqlAlchemyCategoryRepository(CategoryRepository):
    """CategoryRepository arayüzünün SQLAlchemy ORM gerçeklemesi."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, user_id: int, category_id: int) -> Category | None:
        return (
            self._session.query(Category)
            .filter(
                Category.id == category_id,
                or_(Category.user_id == user_id, Category.user_id.is_(None)),
            )
            .first()
        )

    def list_for_user(self, user_id: int) -> list[Category]:
        return (
            self._session.query(Category)
            .filter(or_(Category.user_id == user_id, Category.user_id.is_(None)))
            .order_by(Category.is_system.desc(), Category.name.asc())
            .all()
        )

    def get_by_name_and_type(
        self, user_id: int, name: str, cat_type: str
    ) -> Category | None:
        return (
            self._session.query(Category)
            .filter(
                Category.user_id == user_id,
                Category.name == name,
                Category.type == cat_type,
            )
            .first()
        )

    def create(self, category: Category) -> Category:
        return self.save(category)

    def update(self, category: Category) -> Category:
        return self.save(category)

    def delete(self, user_id: int, category_id: int) -> bool:
        return self.delete_custom(user_id=user_id, category_id=category_id)

    def save(self, category: Category) -> Category:
        self._session.add(category)
        self._session.commit()
        self._session.refresh(category)
        return category

    def delete_custom(self, user_id: int, category_id: int) -> bool:
        category = (
            self._session.query(Category)
            .filter(
                Category.id == category_id,
                Category.user_id == user_id,
                Category.is_system.is_(False),
            )
            .first()
        )
        if category is None:
            return False
        self._session.delete(category)
        self._session.commit()
        return True
