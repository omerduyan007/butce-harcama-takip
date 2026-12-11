"""Kullanıcı (User) repository arayüzü ve SQLAlchemy gerçeklemesi."""

from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.models.user_model import User


class UserRepository(ABC):
    """Kullanıcı veri erişim soyutlaması (03-class.md)."""

    @abstractmethod
    def get_by_id(self, user_id: int) -> User | None:
        """Kimliğe göre kullanıcıyı getirir."""

    @abstractmethod
    def get_by_email(self, email: str) -> User | None:
        """E-posta adresine göre kullanıcıyı getirir."""

    @abstractmethod
    def save(self, user: User) -> User:
        """Yeni veya güncellenmiş kullanıcıyı kalıcı olarak kaydeder."""


class SqlAlchemyUserRepository(UserRepository):
    """UserRepository arayüzünün SQLAlchemy ORM gerçeklemesi."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, user_id: int) -> User | None:
        return self._session.query(User).filter(User.id == user_id).first()

    def get_by_email(self, email: str) -> User | None:
        return self._session.query(User).filter(User.email == email).first()

    def save(self, user: User) -> User:
        self._session.add(user)
        self._session.commit()
        self._session.refresh(user)
        return user
