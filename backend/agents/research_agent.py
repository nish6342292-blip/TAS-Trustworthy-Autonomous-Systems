import asyncio
import io
import re
import time
from typing import Any
from urllib.parse import urljoin, urlparse, urlunparse

import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS
from pypdf import PdfReader


class ResearchAgent:
    """Searches the web and retrieves source material for TAS investigations."""

    SEARCH_PROVIDERS = {
        "google": "https://www.google.com",
        "brave": "https://search.brave.com",
        "yandex": "https://yandex.com",
    }

    def __init__(self):
        self.name = "TAS Research Agent"
        self.status = "ready"

    def search_web(self, question: str) -> list[dict[str, Any]]:
        errors: list[str] = []

        for attempt in range(2):
            for provider, base_url in self.SEARCH_PROVIDERS.items():
                try:
                    with DDGS() as search:
                        results = list(
                            search.text(
                                question,
                                max_results=5,
                                backend=provider,
                            )
                        )

                    normalized = []

                    for item in results:
                        result = dict(item)
                        href = str(result.get("href") or "").strip()

                        if href.startswith("/"):
                            href = urljoin(base_url, href)

                        parsed = urlparse(href)

                        if provider == "google" and parsed.netloc.lower().endswith("google.com") and parsed.path.startswith("/go/v1/"):
                            continue

                        if parsed.scheme not in ("http", "https") or not parsed.netloc:
                            continue

                        result["href"] = href
                        result["_provider"] = provider
                        normalized.append(result)

                    if normalized:
                        return normalized

                    errors.append(f"{provider}: no usable results")

                except Exception as error:
                    errors.append(
                        f"{provider}: {type(error).__name__}: {str(error)[:160]}"
                    )

            if attempt == 0:
                time.sleep(1)

        raise RuntimeError(
            "All search providers failed. " + " | ".join(errors[-9:])
        )

    async def fetch_source(self, url: str) -> dict[str, Any]:
        result: dict[str, Any] = {
            "url": url,
            "retrieval_status": "failed",
            "content": "",
            "title": "",
            "error": None,
        }

        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            result["error"] = "Invalid source URL"
            return result

        try:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
                )
            }

            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=20,
                headers=headers,
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

            content_type = response.headers.get("content-type", "").lower()

            if "pdf" in content_type or response.content[:4] == b"%PDF":
                reader = PdfReader(io.BytesIO(response.content))
                text = "\n".join(
                    page.extract_text() or "" for page in reader.pages
                )
                result["title"] = parsed.path.rsplit("/", 1)[-1] or "PDF document"
            elif "html" in content_type or "text" in content_type:
                soup = BeautifulSoup(response.text, "html.parser")

                title_tag = soup.find("title")
                result["title"] = (
                    title_tag.get_text(" ", strip=True)
                    if title_tag
                    else parsed.netloc
                )

                for element in soup(
                    ["script", "style", "nav", "footer", "header",
                     "aside", "noscript", "svg"]
                ):
                    element.decompose()

                text = soup.get_text(" ", strip=True)
            else:
                result["retrieval_status"] = "unsupported_content"
                result["error"] = f"Unsupported content type: {content_type}"
                return result

            text = re.sub(r"\s+", " ", text).strip()

            if not text:
                result["error"] = "No readable text found"
                return result

            result["content"] = text[:10000]
            result["retrieval_status"] = "success"
            result["final_url"] = str(response.url)

        except Exception as error:
            result["error"] = f"{type(error).__name__}: {str(error)[:250]}"

        return result

    async def investigate(self, question: str) -> dict[str, Any]:
        if not question or not question.strip():
            raise ValueError("Research question cannot be empty")

        errors: list[str] = []
        search_results: list[dict[str, Any]] = []

        try:
            search_results = await asyncio.to_thread(
                self.search_web, question.strip()
            )
        except Exception as error:
            errors.append(f"Search failed: {str(error)}")

        unique_results: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for item in search_results:
            url = str(item.get("href") or "").strip()
            parsed = urlparse(url)

            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                continue

            if parsed.netloc.lower().endswith("bing.com"):
                continue

            canonical = urlunparse(
                (
                    parsed.scheme.lower(),
                    parsed.netloc.lower(),
                    parsed.path.rstrip("/"),
                    "",
                    parsed.query,
                    "",
                )
            )

            if canonical in seen_urls:
                continue

            seen_urls.add(canonical)
            item["href"] = url
            unique_results.append(item)

            if len(unique_results) >= 5:
                break

        if search_results and not unique_results:
            errors.append("Search returned results, but none had usable URLs.")

        retrieved = await asyncio.gather(
            *(self.fetch_source(item["href"]) for item in unique_results)
        )

        sources = []

        for item, fetched in zip(unique_results, retrieved):
            source = {
                "title": item.get("title") or fetched.get("title") or "Untitled source",
                "url": item["href"],
                "snippet": item.get("body") or item.get("snippet") or "",
                "provider": item.get("_provider", "unknown"),
                **fetched,
            }
            sources.append(source)

            if source["retrieval_status"] != "success":
                errors.append(
                    f"Could not retrieve {source['url']}: "
                    f"{source.get('error') or source['retrieval_status']}"
                )

        findings = [
            {
                "source_title": source["title"],
                "source_url": source["url"],
                "finding": source["content"][:1500],
            }
            for source in sources
            if source["retrieval_status"] == "success"
        ]

        successful_count = sum(
            1 for source in sources
            if source["retrieval_status"] == "success"
        )

        return {
            "status": "completed" if sources else "no_sources_found",
            "question": question,
            "search_result_count": len(search_results),
            "source_count": len(sources),
            "retrieved_source_count": successful_count,
            "sources": sources,
            "findings": findings,
            "errors": errors,
        }


research_agent = ResearchAgent()

