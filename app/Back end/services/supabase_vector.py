"""
Supabase (pgvector) Vector Store Integration
Uses Gemini text-embedding-004 (768-dim) + Supabase PostgREST RPC (/rest/v1/rpc/match_stories)
for semantic search over local Visakhapatnam community stories.
"""
from __future__ import annotations

import os
import urllib.parse
from typing import Any

import requests


def is_configured() -> bool:
    return bool(
        os.environ.get("SUPABASE_URL", "").strip()
        and os.environ.get("SUPABASE_KEY", "").strip()
        and os.environ.get("GEMINI_API_KEY", "").strip()
    )


def _supabase_headers() -> dict[str, str]:
    key = os.environ.get("SUPABASE_KEY", "").strip()
    return {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }


def _supabase_url(path: str) -> str:
    base = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    return f"{base}{path}"


def embed_text(text: str) -> list[float] | None:
    """Create a 768-dim embedding via Gemini text-embedding-004 REST API."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    clean = (text or "").strip()
    if not api_key or not clean:
        return None
    model = os.environ.get("GEMINI_EMBED_MODEL", "text-embedding-004").strip() or "text-embedding-004"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent?key={urllib.parse.quote(api_key)}"
    payload = {
        "model": f"models/{model}",
        "content": {"parts": [{"text": clean[:4000]}]},
    }
    try:
        resp = requests.post(url, json=payload, timeout=12)
        if resp.status_code >= 400:
            return None
        data = resp.json()
        values = ((data or {}).get("embedding") or {}).get("values")
        if isinstance(values, list) and values:
            return values
    except Exception:
        pass
    return None


def search_stories(query: str, match_threshold: float = 0.42, match_count: int = 3) -> list[dict[str, Any]]:
    """Semantic similarity search via Supabase pgvector RPC match_stories."""
    if not is_configured():
        return []
    embedding = embed_text(query)
    if not embedding:
        return []

    url = _supabase_url("/rest/v1/rpc/match_stories")
    payload = {
        "query_embedding": embedding,
        "match_threshold": match_threshold,
        "match_count": match_count,
    }
    try:
        resp = requests.post(url, headers=_supabase_headers(), json=payload, timeout=10)
        if resp.status_code >= 400:
            return []
        rows = resp.json()
        if not isinstance(rows, list):
            return []
        results = []
        for row in rows:
            results.append({
                "id": row.get("id", ""),
                "title": row.get("title", ""),
                "kind": row.get("kind", "oral"),
                "category": row.get("category", "oral"),
                "badgeLabel": row.get("badge_label", "Local Voice"),
                "location": row.get("location", ""),
                "duration": row.get("duration", ""),
                "image": row.get("image_url", ""),
                "summary": row.get("summary", ""),
                "speakerName": row.get("speaker_name", "Local Contributor"),
                "transcriptEn": row.get("transcript_en") or [],
                "transcriptTe": row.get("transcript_te") or [],
                "noteLabel": row.get("note_label", ""),
                "noteBody": row.get("note_body", ""),
                "routeCtaLabel": row.get("route_cta_label", "Open Route"),
                "routeCtaDur": row.get("route_cta_dur", "4h"),
                "similarity": float(row.get("similarity", 0.0)),
            })
        return results
    except Exception:
        return []


def upsert_story(story: dict[str, Any]) -> dict[str, Any]:
    """Embed and upsert a community story into Supabase pgvector."""
    if not is_configured():
        return {"ok": False, "configured": False}
    text_for_embed = " ".join([
        str(story.get("title", "")),
        str(story.get("location", "")),
        str(story.get("category", "")),
        str(story.get("summary", "")),
        str(story.get("noteBody", "")),
        " ".join(story.get("transcriptEn", []) if isinstance(story.get("transcriptEn"), list) else []),
    ])
    embedding = embed_text(text_for_embed)
    if not embedding:
        return {"ok": False, "configured": True, "error": "Embedding generation failed."}

    row = {
        "id": str(story.get("id", "")),
        "title": str(story.get("title", "")),
        "title_te": story.get("titleTe"),
        "kind": "verified" if story.get("kind") == "verified" else "oral",
        "category": str(story.get("category", "oral")),
        "badge_label": str(story.get("badgeLabel", "Oral Tradition")),
        "location": str(story.get("location", "")),
        "distance_label": str(story.get("distanceLabel", "")),
        "duration": str(story.get("duration", "")),
        "duration_sec": int(story.get("durationSec", 120) or 120),
        "lang_meta": str(story.get("langMeta", "")),
        "audio_dialect": str(story.get("audioDialect", "")),
        "image_url": str(story.get("image", "")) if not str(story.get("image", "")).startswith("data:") else "",
        "fallback_image": str(story.get("fallbackImage", "")),
        "image_alt": str(story.get("imageAlt", "")),
        "summary": str(story.get("summary", "")),
        "speaker_name": str(story.get("speakerName", "")),
        "speaker_initials": str(story.get("speakerInitials", "")),
        "speaker_role": str(story.get("speakerRole", "")),
        "transcript_en": story.get("transcriptEn") or [],
        "transcript_te": story.get("transcriptTe") or [],
        "note_label": str(story.get("noteLabel", "")),
        "note_body": str(story.get("noteBody", "")),
        "route_cta_label": str(story.get("routeCtaLabel", "Explore nearby routes")),
        "route_cta_dur": str(story.get("routeCtaDur", "4h")),
        "embedding": embedding,
    }
    url = _supabase_url("/rest/v1/stories?on_conflict=id")
    headers = {**_supabase_headers(), "Prefer": "resolution=merge-duplicates,return=minimal"}
    try:
        resp = requests.post(url, headers=headers, json=row, timeout=12)
        if resp.status_code >= 400:
            return {"ok": False, "configured": True, "error": f"Supabase HTTP {resp.status_code}: {resp.text[:200]}"}
        return {"ok": True, "configured": True, "id": row["id"]}
    except Exception as exc:
        return {"ok": False, "configured": True, "error": str(exc)}
