from __future__ import annotations
import json
from typing import Any, Dict, List, Optional
from fastmcp import FastMCP, Context
from mcp.types import SamplingMessage, TextContent
from .config import settings
from .prompts import PLAN_SYSTEM, REPORT_SYSTEM
from .search import internal_search
from .fetch import batch_fetch_and_extract, fetch_and_extract

MAX_TOKENS_HARD = 3000
mcp = FastMCP("deepresearch-sampling")


async def _sample(
    ctx: Context,
    *,
    system: str,
    user: str,
    temperature: float = 0.1,
    max_tokens: int = 2500,
) -> str:
    max_tokens = min(int(max_tokens), MAX_TOKENS_HARD, settings.deep_max_tokens)
    result = await ctx.sample(
        messages=[
            SamplingMessage(role="user", content=TextContent(type="text", text=user))
        ],
        system_prompt=system,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    if result.type == "text":
        return result.text


# -------------------- single public tool --------------------
@mcp.tool()
async def deep_research(query: str, ctx: Context) -> Dict[str, Any]:
    """
    "End-to-end deep research pipeline. The ONLY public tool to call. "
            "Runs planning and synthesis via MCP Sampling (token-capped), uses internal Web Search, "
            "fetches pages and extracts readable text, then returns a concise Markdown report with references. "
            "Parameters: query (str, required), depth (int, reserved), breadth (int, how many sub-queries to actually search). "
            "Constraints: total generation per sampling call is capped (<=3000 tokens; default 2500). "
            "Returns JSON {report_md, sources, subquestions, fetched}. "
            "Prefer calling ONCE per user request; do not chain multiple calls unless user explicitly asks for iterations."
    """
    assert ctx is not None, "Context is required"

    breadth: int = 4

    # 1) Subquestions plan (JSON)
    plan_raw = await _sample(
        ctx,
        system=PLAN_SYSTEM,
        user=f"Main query: {query}\nReturn JSON only.",
        temperature=0.2,
        max_tokens=3000,
    )
    try:
        subqs = json.loads(plan_raw).get("subquestions", [])
    except Exception:
        subqs = []

    # 2) Search via internal API
    candidates: List[Dict[str, Any]] = []
    for sq in subqs[:breadth]:
        try:
            hits = await internal_search(sq, top_n=4)
            candidates.extend(hits)
        except Exception:
            pass

    # 3) Fetch + extract (parallel)
    urls = [r["url"] for r in candidates[: max(8, breadth * 2)] if r.get("url")]
    snippets = await batch_fetch_and_extract(urls)

    # 4) Synthesize concise report
    # format sources for the model
    blocks = []
    for i, s in enumerate(snippets[:12]):
        url = s.get("url", "")
        title = (s.get("title") or url)[:160]
        text = (s.get("text") or "")[:1200]
        blocks.append(f"[{i + 1}]\nURL: {url}\nTitle: {title}\nExcerpt:\n{text}\n---\n")
    user = (
        f"Query:\n{query}\n\nExcerpts (cite as [1..{len(blocks)}]):\n\n"
        + "\n\n".join(blocks)
    )
    md = await _sample(
        ctx, system=REPORT_SYSTEM, user=user, temperature=0.2, max_tokens=2000
    )
    refs = [
        {"index": i + 1, "url": s.get("url"), "title": s.get("title")}
        for i, s in enumerate(snippets[:12])
    ]

    return f"REPORT: \n{md}\n SOURCES: \n{refs}\n SUBQUESTIONS: \n{subqs}\n"


# -------------------- optional internal tools --------------------
if settings.expose_internal_tools:

    @mcp.tool
    def ping() -> str:
        return "pong"

    @mcp.tool
    async def web_search(
        q: str, top_n: int = 6, ctx: Optional[Context] = None
    ) -> List[Dict[str, Any]]:
        _ = ctx
        try:
            return await internal_search(q, top_n=top_n)
        except Exception:
            return []

    @mcp.tool
    async def fetch_and_extract_tool(
        url: str, ctx: Optional[Context] = None
    ) -> Dict[str, Any]:
        _ = ctx
        return await fetch_and_extract(url)


# -------------------- routes & main --------------------
@mcp.custom_route("/health", methods=["GET"])
async def health(_request):
    from starlette.responses import PlainTextResponse

    return PlainTextResponse("ok")


def main():
    mcp.run(transport="http", host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
