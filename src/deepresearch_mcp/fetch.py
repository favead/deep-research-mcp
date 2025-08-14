from __future__ import annotations
import asyncio
import re
from typing import Dict, Any, List
import httpx
from readability import Document

HTTP_TIMEOUT = 15.0
CONCURRENCY = 6


async def http_get_text(url: str, timeout: float = HTTP_TIMEOUT) -> str:
    async with httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=True,
        headers={"User-Agent": "DeepResearchMCP/0.1 (+https://example.local)"},
    ) as client:
        r = await client.get(url)
        r.raise_for_status()
        return r.text


def _strip_html_to_text(html: str) -> str:
    html = html.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    return re.sub(r"<[^>]+>", "", html)


async def extract_readable(html: str, url: str) -> Dict[str, Any]:
    doc = Document(html)
    title = doc.short_title()
    body_html = doc.summary(html_partial=True)
    text = _strip_html_to_text(body_html).strip()
    return {"url": url, "title": title, "text": text}


async def fetch_and_extract(url: str) -> Dict[str, Any]:
    html = await http_get_text(url)
    return await extract_readable(html, url)


async def batch_fetch_and_extract(urls: List[str]) -> List[Dict[str, Any]]:
    sem = asyncio.Semaphore(CONCURRENCY)
    results: List[Dict[str, Any]] = []

    async def _worker(u: str):
        try:
            async with sem:
                page = await fetch_and_extract(u)
                results.append(page)
        except Exception:
            pass

    await asyncio.gather(*[_worker(u) for u in urls])
    return results
