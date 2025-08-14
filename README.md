# Deep Research MCP (sampling-only, single tool)

**Что это:** минималистичный MCP-сервер для «глубокого» ресёрча.  
- Весь LLM-инференс — **только через MCP sampling** (никаких SDK/ключей провайдеров).  
- Транспорт — **Streamable HTTP** (`/mcp`), health — `/health`.  
- Поиск — ваш **Perplexica API** (один полный URL).  
- Снаружи торчит **один тул**: `deep_research(...)`. Все подсказки/промпты — внутренние.  
- Жёсткий кап на генерацию: **≤ 3000 токенов** на вызов (дефолт 2500).

---

## Требования

- Python 3.10+
- `fastmcp>=0.3.0`, `httpx`, `readability-lxml`, `lxml`, `pydantic`, `pydantic-settings`

---

## Установка

```bash
uv sync
```

## Запуск
```bash
uv run deepresearch-mcp
```

## Переменные окружения
```
PERPLEXICA_API_URL=""
CHAT_MODEL_PROVIDER=""
CHAT_MODEL=""
EMBEDDING_MODEL_PROVIDER=""
EMBEDDING_MODEL=""
```