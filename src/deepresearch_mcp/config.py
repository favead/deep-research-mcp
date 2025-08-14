from __future__ import annotations
import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Server
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))
    deep_max_tokens: int = int(os.getenv("DEEP_MAX_TOKENS", "2500"))
    expose_internal_tools: bool = (
        os.getenv("EXPOSE_INTERNAL_TOOLS", "false").lower() == "true"
    )

    # ── Perplexica: один полный URL, без угадываний
    # пример: http://192.168.0.204:3001/api/search
    perplexica_api_url: str = os.getenv("WEBSEARCH__PERPLEXICA_API_URL", "").strip()

    # (опционально) авторизация в один заголовок "Key: Value"
    auth_header: str = os.getenv("WEBSEARCH__AUTH_HEADER", "").strip()

    # Таймаут (сек). Поддержим оба варианта имён, если у вас уже есть один из них.
    _timeout_str = (
        os.getenv("WEBSEARCH__TIMEOUT") or os.getenv("SEARCH_TIMEOUT") or "20"
    )
    search_timeout: float = float(_timeout_str)

    # Ровно как в вашем бэке (можно хранить в ENV)
    chat_model_provider: str = os.getenv("WEBSEARCH__CHAT_MODEL_PROVIDER", "").strip()
    chat_model: str = os.getenv("WEBSEARCH__CHAT_MODEL", "").strip()
    embedding_model_provider: str = os.getenv(
        "WEBSEARCH__EMBEDDING_MODEL_PROVIDER", ""
    ).strip()
    embedding_model: str = os.getenv("WEBSEARCH__EMBEDDING_MODEL", "").strip()

    # По умолчанию как в вашем примере
    focus_mode: str = os.getenv("PERPLEXICA_FOCUS_MODE", "webSearch")
    optimization_mode: str = os.getenv("PERPLEXICA_OPTIMIZATION_MODE", "speed")


load_dotenv()
settings = Settings()
print(settings)
