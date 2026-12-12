"""FastAPI Dependency Injection (DI) tanımları ve JWT doğrulama bağımlılığı."""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user_model import User
from app.observers.anomaly_observer import AnomalyObserver
from app.observers.budget_alert_observer import BudgetAlertObserver
from app.observers.event_bus import DomainEventBus
from app.repositories.ai_usage_log_repository import (
    AIUsageLogRepository,
    SqlAlchemyAIUsageLogRepository,
)
from app.repositories.budget_repository import (
    BudgetRepository,
    SqlAlchemyBudgetRepository,
)
from app.repositories.category_repository import (
    CategoryRepository,
    SqlAlchemyCategoryRepository,
)
from app.repositories.transaction_repository import (
    SqlAlchemyTransactionRepository,
    TransactionRepository,
)
from app.repositories.user_repository import SqlAlchemyUserRepository, UserRepository
from app.services.ai.ai_provider_factory import AIProviderFactory
from app.services.ai.ai_service import AIService
from app.services.ai.llm_provider import LLMProvider
from app.services.analytics.anomaly_strategy import (
    AnomalyStrategy,
    ZScoreAnomalyStrategy,
)
from app.services.analytics.forecast_strategy import (
    ForecastStrategy,
    MovingAverageForecastStrategy,
)
from app.services.auth_service import AuthService, InvalidCredentialsError
from app.services.budget_service import BudgetService
from app.services.category_service import CategoryService
from app.services.report_service import ReportService
from app.services.transaction_service import TransactionService

_bearer_scheme = HTTPBearer(auto_error=False)


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    """UserRepository soyut arayüzü için SQLAlchemy gerçeklemesini enjekte eder."""
    return SqlAlchemyUserRepository(db)


def get_category_repository(db: Session = Depends(get_db)) -> CategoryRepository:
    """CategoryRepository soyut arayüzü için SQLAlchemy gerçeklemesini enjekte eder."""
    return SqlAlchemyCategoryRepository(db)


def get_transaction_repository(db: Session = Depends(get_db)) -> TransactionRepository:
    """TransactionRepository soyut arayüzü için SQLAlchemy gerçeklemesini enjekte eder."""
    return SqlAlchemyTransactionRepository(db)


def get_budget_repository(db: Session = Depends(get_db)) -> BudgetRepository:
    """BudgetRepository soyut arayüzü için SQLAlchemy gerçeklemesini enjekte eder."""
    return SqlAlchemyBudgetRepository(db)


def get_ai_usage_log_repository(db: Session = Depends(get_db)) -> AIUsageLogRepository:
    """AIUsageLogRepository soyut arayüzü için SQLAlchemy gerçeklemesini enjekte eder."""
    return SqlAlchemyAIUsageLogRepository(db)


def get_primary_llm_provider() -> LLMProvider:
    """Konfigürasyona göre ana LLM sağlayıcısını (Gemini veya RuleBased) döner."""
    return AIProviderFactory.create_primary(
        api_key=settings.gemini_api_key,
        model_name=settings.gemini_model,
        timeout_sec=settings.gemini_timeout_sec,
    )


def get_fallback_llm_provider() -> LLMProvider:
    """Kural tabanlı yedek sağlayıcıyı döner."""
    return AIProviderFactory.create_fallback()


def get_ai_service(
    primary_provider: LLMProvider = Depends(get_primary_llm_provider),
    fallback_provider: LLMProvider = Depends(get_fallback_llm_provider),
    user_repo: UserRepository = Depends(get_user_repository),
    category_repo: CategoryRepository = Depends(get_category_repository),
    log_repo: AIUsageLogRepository = Depends(get_ai_usage_log_repository),
) -> AIService:
    """AIService örneğini soyut sağlayıcı ve repository bağımlılıklarıyla oluşturur."""
    return AIService(
        primary_provider=primary_provider,
        fallback_provider=fallback_provider,
        user_repo=user_repo,
        category_repo=category_repo,
        log_repo=log_repo,
    )


def get_auth_service(
    user_repo: UserRepository = Depends(get_user_repository),
) -> AuthService:
    """AuthService örneğini soyut UserRepository bağımlılığıyla oluşturur."""
    return AuthService(user_repo=user_repo)


def get_category_service(
    category_repo: CategoryRepository = Depends(get_category_repository),
) -> CategoryService:
    """CategoryService örneğini soyut CategoryRepository bağımlılığıyla oluşturur."""
    return CategoryService(category_repo=category_repo)


def get_budget_service(
    budget_repo: BudgetRepository = Depends(get_budget_repository),
    tx_repo: TransactionRepository = Depends(get_transaction_repository),
    category_repo: CategoryRepository = Depends(get_category_repository),
) -> BudgetService:
    """BudgetService örneğini soyut repository bağımlılıklarıyla oluşturur."""
    return BudgetService(
        budget_repo=budget_repo,
        tx_repo=tx_repo,
        category_repo=category_repo,
    )


def get_forecast_strategy() -> ForecastStrategy:
    """Aylık harcama tahmini için aktif ForecastStrategy gerçeklemesini döner."""
    return MovingAverageForecastStrategy()


def get_anomaly_strategy() -> AnomalyStrategy:
    """Anomali tespiti için aktif AnomalyStrategy gerçeklemesini döner."""
    return ZScoreAnomalyStrategy()


def get_event_bus(
    budget_service: BudgetService = Depends(get_budget_service),
    anomaly_strategy: AnomalyStrategy = Depends(get_anomaly_strategy),
    tx_repo: TransactionRepository = Depends(get_transaction_repository),
) -> DomainEventBus:
    """DomainEventBus örneğini oluşturur ve aktif gözlemcileri (Observer) kaydeder."""
    bus = DomainEventBus()
    bus.subscribe(BudgetAlertObserver(budget_service=budget_service))
    bus.subscribe(AnomalyObserver(anomaly_strategy=anomaly_strategy, tx_repo=tx_repo))
    return bus


def get_report_service(
    tx_repo: TransactionRepository = Depends(get_transaction_repository),
    category_repo: CategoryRepository = Depends(get_category_repository),
    forecast_strategy: ForecastStrategy = Depends(get_forecast_strategy),
    anomaly_strategy: AnomalyStrategy = Depends(get_anomaly_strategy),
) -> ReportService:
    """ReportService örneğini soyut repository ve strateji bağımlılıklarıyla oluşturur."""
    return ReportService(
        tx_repo=tx_repo,
        category_repo=category_repo,
        forecast_strategy=forecast_strategy,
        anomaly_strategy=anomaly_strategy,
    )


def get_transaction_service(
    tx_repo: TransactionRepository = Depends(get_transaction_repository),
    category_repo: CategoryRepository = Depends(get_category_repository),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> TransactionService:
    """TransactionService örneğini soyut repository ve DomainEventBus bağımlılıklarıyla oluşturur."""
    return TransactionService(
        tx_repo=tx_repo,
        category_repo=category_repo,
        event_bus=event_bus,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    auth_service: AuthService = Depends(get_auth_service),
) -> User:
    """Bearer JWT belirtecini doğrular ve aktif kullanıcıyı döner."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Oturum belirteci eksik veya geçersiz.",
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz veya süresi dolmuş oturum belirteci.",
        ) from exc

    try:
        return auth_service.get_user_by_id(user_id)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz veya süresi dolmuş oturum belirteci.",
        ) from exc
