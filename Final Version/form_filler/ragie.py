import json

import requests

from .config import (
    RAGIE_API_KEY,
    RAGIE_BASE_URL,
    RAGIE_RERANK,
    RAGIE_TOP_K,
    REQUEST_TIMEOUT_SECONDS,
)
from .utils import require_env


def ragie_search(query):
    require_env(RAGIE_API_KEY, "RAGIE_API_KEY")
    headers = {
        "accept": "application/json",
        "authorization": f"Bearer {RAGIE_API_KEY}",
    }
    payload = {
        "query": query,
        "top_k": RAGIE_TOP_K,
        "rerank": RAGIE_RERANK,
    }
    response = requests.post(
        f"{RAGIE_BASE_URL}/retrievals",
        headers=headers,
        json=payload,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()


def _extract_ragie_candidates(search_json):
    for key in ("scored_chunks", "results", "documents", "matches", "data", "chunks"):
        value = search_json.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    return []


def _extract_candidate_text(candidate):
    doc_name = candidate.get("document_name") or candidate.get("name") or ""
    score = candidate.get("score") or candidate.get("relevance") or candidate.get("similarity")

    text = candidate.get("text") or candidate.get("content")
    if not text and isinstance(candidate.get("chunk"), dict):
        text = candidate.get("chunk", {}).get("text") or candidate.get("chunk", {}).get(
            "content"
        )
    return str(doc_name), str(text or ""), score if isinstance(score, (int, float)) else None


def _truncate_text(text, max_chars):
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def build_ragie_context(search_json, max_chars=6000):
    candidates = _extract_ragie_candidates(search_json)
    if not candidates:
        return _truncate_text(json.dumps(search_json, ensure_ascii=False), max_chars)

    lines = []
    for idx, candidate in enumerate(candidates[:RAGIE_TOP_K], start=1):
        doc_name, text, score = _extract_candidate_text(candidate)
        score_part = f" (score={score:.3f})" if isinstance(score, (int, float)) else ""
        label = f"[{idx}] {doc_name}{score_part}".strip()
        snippet = _truncate_text(text, 1200)
        lines.append(f"{label}\n{snippet}".strip())

    return _truncate_text("\n\n".join(lines), max_chars)


def _normalize_line(line):
    return " ".join(str(line).split())


def _build_ragie_query(line_text, prev_lines=None, next_lines=None, max_chars=600):
    parts = []
    if prev_lines:
        for line in prev_lines[-2:]:
            normalized = _normalize_line(line)
            if normalized:
                parts.append(normalized)
    normalized_target = _normalize_line(line_text)
    if normalized_target:
        parts.append(normalized_target)
    if next_lines:
        for line in next_lines[:2]:
            normalized = _normalize_line(line)
            if normalized:
                parts.append(normalized)
    query = " | ".join(parts)
    return _truncate_text(query, max_chars)


def get_ragie_context(line_text, cache, *, prev_lines=None, next_lines=None):
    cache_key = (
        line_text,
        tuple(prev_lines or ()),
        tuple(next_lines or ()),
    )
    if cache_key in cache:
        return cache[cache_key]
    try:
        query = _build_ragie_query(line_text, prev_lines=prev_lines, next_lines=next_lines)
        res = ragie_search(query)
        context = build_ragie_context(res)
    except Exception as exc:  # pragma: no cover - network call
        print(f"Ragie retrieval failed: {exc}")
        context = ""
    cache[cache_key] = context
    return context
