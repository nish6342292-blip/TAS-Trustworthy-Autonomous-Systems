from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TRACKING_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid"}
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for",
    "from", "how", "in", "into", "is", "it", "of", "on", "or", "that",
    "the", "their", "this", "to", "using", "was", "what", "when", "which",
    "with", "within", "why", "will", "about", "between", "identify", "compare",
    "research", "sources", "source", "credible", "real", "world", "case", "does",
    "run", "runs", "running", "race", "races", "5k", "event", "events",
    "studies", "study", "methods", "method", "strategies", "strategy",
}
PRIMARY_DOMAINS = (
    "gov", "gov.uk", "europa.eu", "nist.gov", "cisa.gov", "mitre.org",
    "arxiv.org", "acm.org", "ieee.org", "doi.org", "nature.com",
    "science.org", "who.int", "oecd.org",
)


def query_terms(text: str) -> set[str]:
    return {
        token for token in re.findall(r"[a-z0-9]{3,}", (text or "").casefold())
        if token not in STOP_WORDS
    }


def canonicalize_url(url: str) -> str:
    parsed = urlsplit((url or "").strip())
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only absolute HTTP(S) URLs are accepted.")
    host = parsed.hostname.encode("idna").decode("ascii").lower()
    port = parsed.port
    netloc = host if port is None or (parsed.scheme.lower(), port) in {
        ("http", 80), ("https", 443)
    } else f"{host}:{port}"
    query = [
        (key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key.casefold() not in TRACKING_KEYS
        and not key.casefold().startswith("utm_")
    ]
    return urlunsplit((
        parsed.scheme.lower(), netloc, parsed.path.rstrip("/") or "/",
        urlencode(query, doseq=True), ""
    ))


def validate_public_http_url(url: str) -> str:
    """Reject non-public destinations before every outbound fetch/redirect."""
    canonical = canonicalize_url(url)
    parsed = urlsplit(canonical)
    host = parsed.hostname or ""
    if host.casefold() in {"localhost", "localhost.localdomain"}:
        raise ValueError("Localhost destinations are blocked.")
    try:
        addresses = {ipaddress.ip_address(host)}
    except ValueError:
        try:
            addresses = {
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
            }
        except OSError as exc:
            raise ValueError("Source host could not be resolved.") from exc
    if not addresses:
        raise ValueError("Source host has no resolved address.")
    for address in addresses:
        if not address.is_global:
            raise ValueError("Private, local, reserved, and non-routable destinations are blocked.")
    return canonical


def score_relevance(question: str, title: str, snippet: str, content: str, url: str) -> dict:
    terms = query_terms(question)
    if not terms:
        return {"score": 0.0, "matched_terms": [], "reason": "The question has no searchable terms."}
    title_terms = query_terms(title)
    snippet_terms = query_terms(snippet)
    body_terms = query_terms((content or "")[:12000])
    matched_title = terms & title_terms
    matched_snippet = terms & snippet_terms
    matched_body = terms & body_terms
    weighted = (
        3.0 * len(matched_title) + 2.0 * len(matched_snippet)
        + 1.0 * len(matched_body)
    ) / (6.0 * len(terms))
    matched = sorted(matched_title | matched_snippet | matched_body)
    domain = (urlsplit(url).hostname or "").casefold()
    primary = any(domain == d or domain.endswith("." + d) for d in PRIMARY_DOMAINS)
    score = min(1.0, weighted + (0.08 if primary else 0.0))
    reasons = []
    if matched_title:
        reasons.append("question terms occur in title")
    if matched_snippet:
        reasons.append("question terms occur in search snippet")
    if matched_body:
        reasons.append("question terms occur in retrieved text")
    if primary:
        reasons.append("domain is on the primary-source preference list")
    if not reasons:
        reasons.append("no meaningful query-term overlap detected")
    return {
        "score": round(score, 4),
        "matched_terms": matched,
        "reason": "; ".join(reasons),
        "primary_source_preference": primary,
    }


def classify_source(url: str) -> str:
    host = (urlsplit(url).hostname or "").casefold()
    if host.endswith((".gov", ".gov.uk", ".gov.au")):
        return "government"
    if host.endswith((".edu", ".ac.uk")) or host in {"arxiv.org", "doi.org"}:
        return "academic_or_research"
    if any(host == d or host.endswith("." + d) for d in ("cisa.gov", "nist.gov", "mitre.org")):
        return "government_or_standards"
    if host in {"reuters.com", "apnews.com", "bbc.com", "theguardian.com"}:
        return "news"
    return "unknown"
