from __future__ import annotations
import httpx
from typing import Any, Dict, List, Optional
from .config import settings


def _auth_header_pair(raw: str) -> Dict[str, str]:
    if not raw:
        return {}
    if ":" not in raw:
        return {}
    k, v = raw.split(":", 1)
    return {k.strip(): v.strip()}


async def internal_search(
    query: str, top_n: int = 6, history: Optional[List[Dict[str, Any]]] = None
) -> List[Dict[str, Any]]:
    """
    Перplexica: всегда POST на полный URL из WEBSEARCH__PERPLEXICA_API_URL.

    Тело запроса (как у вас на бэке):
      {
        "chatModel":      {"provider": ..., "model": ...},
        "embeddingModel": {"provider": ..., "model": ...},
        "optimizationMode": "speed",
        "focusMode": "webSearch",
        "query": <str>,
        "history": <list> (обычно history[:-1])
      }

    Выход: нормализуем в список [{title, url, snippet}] по sources[].metadata и pageContent.
    """
    if not settings.perplexica_api_url:
        return []

    headers = {"Content-Type": "application/json"}
    headers.update(_auth_header_pair(settings.auth_header))

    payload: Dict[str, Any] = {
        "optimizationMode": settings.optimization_mode,
        "focusMode": settings.focus_mode,
        "query": query,
        "history": history or [],
    }

    if settings.chat_model_provider and settings.chat_model:
        payload["chatModel"] = {
            "provider": settings.chat_model_provider,
            "model": settings.chat_model,
        }
    if settings.embedding_model_provider and settings.embedding_model:
        payload["embeddingModel"] = {
            "provider": settings.embedding_model_provider,
            "model": settings.embedding_model,
        }

    async with httpx.AsyncClient(
        timeout=settings.search_timeout, follow_redirects=True
    ) as client:
        r = await client.post(
            settings.perplexica_api_url, json=payload, headers=headers
        )
        r.raise_for_status()
        data = r.json()

    # Нормализация ответа
    out: List[Dict[str, Any]] = []

    # Основной путь: sources[] с metadata(url,title) + pageContent
    sources = data.get("sources")
    if isinstance(sources, list):
        for s in sources[:top_n]:
            md = s.get("metadata") or {}
            u = md.get("url")
            t = md.get("title") or u
            snippet = s.get("pageContent")
            if u:
                out.append({"title": t or u, "url": u, "snippet": snippet})

    # Fallback: results[] (на случай иных обвязок)
    if not out and isinstance(data, dict) and isinstance(data.get("results"), list):
        for it in data["results"][:top_n]:
            md = it.get("metadata") or {}
            u = md.get("url") or it.get("url")
            t = md.get("title") or it.get("title") or u
            snippet = it.get("pageContent") or it.get("snippet")
            if u:
                out.append({"title": t or u, "url": u, "snippet": snippet})

    return out
