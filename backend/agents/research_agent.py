from __future__ import annotations

import asyncio
import hashlib
import io
import re
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS
from pypdf import PdfReader

from backend.services.research_quality import (
    canonicalize_url,
    classify_source,
    score_relevance,
    validate_public_http_url,
)


class ResearchAgent:
    """Search, safely retrieve, deduplicate, and rank public research sources."""

    SEARCH_PROVIDERS = ("google", "brave", "yandex")
    MAX_CANDIDATES = 15
    MAX_FETCHED = 8
    MAX_BYTES = 4 * 1024 * 1024
    MAX_REDIRECTS = 3
    MIN_RELEVANCE = 0.12

    def __init__(self):
        self.name = "TAS Research Agent"
        self.status = "ready"

    def search_web(self, question: str) -> list[dict[str, Any]]:
        errors: list[str] = []
        for attempt in range(2):
            for provider in self.SEARCH_PROVIDERS:
                try:
                    with DDGS() as search:
                        results = list(search.text(question, max_results=8, backend=provider))
                    normalized = []
                    for item in results:
                        href = str(item.get("href") or "").strip()
                        try:
                            canonical = canonicalize_url(href)
                        except ValueError:
                            continue
                        normalized.append({
                            **dict(item),
                            "href": href,
                            "canonical_url": canonical,
                            "_provider": provider,
                        })
                    if normalized:
                        return normalized
                    errors.append(f"{provider}: no usable results")
                except Exception as exc:
                    errors.append(f"{provider}: {type(exc).__name__}: {str(exc)[:140]}")
            if attempt == 0:
                time.sleep(0.5)
        raise RuntimeError("All search providers failed. " + " | ".join(errors[-6:]))

    async def _download(self, url: str) -> tuple[bytes, str, int, str]:
        current = validate_public_http_url(url)
        headers = {
            "User-Agent": "TAS-ResearchBot/1.0 (+source provenance; contact: project maintainers)",
            "Accept": "text/html,application/pdf,text/plain;q=0.9,*/*;q=0.2",
        }
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(18.0, connect=6.0),
            follow_redirects=False,
            trust_env=False,
            headers=headers,
        ) as client:
            for redirect_count in range(self.MAX_REDIRECTS + 1):
                async with client.stream("GET", current) as response:
                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location or redirect_count >= self.MAX_REDIRECTS:
                            raise ValueError("Redirect limit reached or Location header missing.")
                        current = validate_public_http_url(urljoin(current, location))
                        continue
                    response.raise_for_status()
                    content_type = response.headers.get("content-type", "").lower()
                    chunks: list[bytes] = []
                    size = 0
                    async for chunk in response.aiter_bytes():
                        size += len(chunk)
                        if size > self.MAX_BYTES:
                            raise ValueError("Source exceeds the 4 MiB retrieval limit.")
                        chunks.append(chunk)
                    return b"".join(chunks), content_type, response.status_code, str(response.url)
        raise ValueError("Could not retrieve source after redirects.")

    async def fetch_source(self, url: str) -> dict[str, Any]:
        canonical = ""
        result: dict[str, Any] = {
            "url": url,
            "retrieval_status": "failed",
            "content": "",
            "title": "",
            "error": None,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            canonical = validate_public_http_url(url)
            raw, content_type, status_code, final_url = await self._download(canonical)
            result["http_status"] = status_code
            result["content_type"] = content_type
            parsed = urlsplit(final_url)
            if "pdf" in content_type or raw[:4] == b"%PDF":
                reader = PdfReader(io.BytesIO(raw))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
                result["title"] = parsed.path.rsplit("/", 1)[-1] or "PDF document"
            elif "html" in content_type or "text/plain" in content_type or not content_type:
                soup = BeautifulSoup(raw, "html.parser")
                title_tag = soup.find("title")
                result["title"] = title_tag.get_text(" ", strip=True) if title_tag else (parsed.hostname or "Web source")
                for element in soup(["script", "style", "nav", "footer", "header", "aside", "noscript", "svg", "form"]):
                    element.decompose()
                text = soup.get_text(" ", strip=True)
            else:
                result["retrieval_status"] = "unsupported_content"
                result["error"] = f"Unsupported content type: {content_type[:100]}"
                return result
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) < 5:
                result["error"] = "No readable source text was extracted."
                return result
            result.update({
                "content": text[:10000],
                "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "retrieval_status": "success",
                "final_url": final_url,
                "canonical_url": canonicalize_url(final_url),
                "source_type": classify_source(final_url),
            })
        except Exception as exc:
            result["error"] = f"{type(exc).__name__}: {str(exc)[:220]}"
        return result

    async def investigate(self, question: str) -> dict[str, Any]:
        question = (question or "").strip()
        if len(question) < 5:
            raise ValueError("Research question must contain at least five characters.")

        if not score_relevance(question, "", "", "", "")["matched_terms"]:
            return {
                "status": "insufficient_query_specificity",
                "question": question,
                "search_result_count": 0,
                "source_count": 0,
                "retrieved_source_count": 0,
                "sources": [],
                "findings": [],
                "errors": [],
                "quality_notice": (
                    "This query contains only broad or generic terms. Add a specific subject, "
                    "entity, technology, location, date, or measurable question before searching."
                ),
            }

        errors: list[str] = []
        try:
            raw_results = await asyncio.to_thread(self.search_web, question)
        except Exception as exc:
            raw_results = []
            errors.append(f"Search failed: {type(exc).__name__}: {str(exc)[:220]}")

        candidates: dict[str, dict[str, Any]] = {}
        for item in raw_results:
            url = str(item.get("href") or "").strip()
            try:
                canonical = canonicalize_url(url)
            except ValueError:
                continue
            if canonical in candidates:
                continue
            snippet = str(item.get("body") or item.get("snippet") or "")[:1200]
            title = str(item.get("title") or "")[:500]
            preliminary = score_relevance(question, title, snippet, "", url)
            candidates[canonical] = {
                "title": title,
                "url": url,
                "canonical_url": canonical,
                "snippet": snippet,
                "provider": str(item.get("_provider") or "unknown"),
                "relevance": preliminary,
            }

        ranked = sorted(
            candidates.values(),
            key=lambda source: (source["relevance"]["score"], source["relevance"].get("primary_source_preference", False)),
            reverse=True,
        )
        selected = ranked[:self.MAX_CANDIDATES]
        retrieved = await asyncio.gather(*(self.fetch_source(item["url"]) for item in selected[:self.MAX_FETCHED]))

        sources: list[dict[str, Any]] = []
        seen_content: set[str] = set()
        for index, (item, fetched) in enumerate(zip(selected, retrieved), start=1):
            content = fetched.get("content") or ""
            if fetched.get("content_sha256") in seen_content and content:
                continue
            if fetched.get("content_sha256"):
                seen_content.add(fetched["content_sha256"])
            final_url = fetched.get("final_url") or item["url"]
            relevance = score_relevance(
                question,
                fetched.get("title") or item["title"],
                item["snippet"],
                content,
                final_url,
            )
            source = {
                "source_id": f"SRC-{index:03d}",
                "title": fetched.get("title") or item["title"] or "Untitled source",
                "url": item["url"],
                "canonical_url": fetched.get("canonical_url") or item["canonical_url"],
                "snippet": item["snippet"],
                "provider": item["provider"],
                "relevance": relevance,
                "relevance_score": relevance["score"],
                "relevance_reason": relevance["reason"],
                **fetched,
            }
            source["source_type"] = fetched.get("source_type") or classify_source(item["url"])
            if relevance["score"] < self.MIN_RELEVANCE:
                source["retrieval_status"] = "filtered_low_relevance"
                source["error"] = "Retrieved candidate did not meet the minimum query-relevance threshold."
            elif source["retrieval_status"] == "failed":
                errors.append(f"Could not retrieve {source['url']}: {source.get('error') or 'unknown error'}")
            sources.append(source)

        sources.sort(key=lambda source: source.get("relevance_score", 0), reverse=True)
        successful = [source for source in sources if source["retrieval_status"] == "success"]
        findings = [
            {
                "source_id": source["source_id"],
                "source_title": source["title"],
                "source_url": source["url"],
                "finding": source["content"][:1500],
                "relevance_score": source["relevance_score"],
            }
            for source in successful
        ]
        return {
            "status": "completed" if sources else "no_sources_found",
            "question": question,
            "search_result_count": len(raw_results),
            "source_count": len(sources),
            "retrieved_source_count": len(successful),
            "sources": sources,
            "findings": findings,
            "errors": errors,
            "quality_notice": "Relevance and source-type labels are heuristics, not proof of credibility or truth.",
        }


research_agent = ResearchAgent()
