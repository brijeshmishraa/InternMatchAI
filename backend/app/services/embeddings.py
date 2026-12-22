"""
Embedding service — Phase 1 semantic matching.

Uses Google Gemini's FREE embedding API (`gemini-embedding-001`) to turn text
into 384-dim vectors stored in pgvector columns and compared with cosine
similarity. This needs no local model / torch / AI microservice, so it runs on
any free host. Vectors are L2-normalized so cosine == dot product.
"""

import math
from typing import List, Optional

import httpx
from loguru import logger

from app.config import settings

EMBEDDING_DIM = 384
_MODEL = "gemini-embedding-001"
_BATCH_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{_MODEL}"
    ":batchEmbedContents"
)
_CHUNK = 100  # max texts per batch request


def _l2_normalize(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


async def embed_texts(texts: List[str]) -> List[List[float]]:
    """Return L2-normalized embedding vectors for the given texts.

    Returns an empty list on failure (callers degrade gracefully).
    """
    if not texts:
        return []
    if not settings.GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY not set — cannot generate embeddings.")
        return []

    # Keep count aligned with input; guard empty strings & cap length.
    payload_texts = [((t or "").strip()[:8000] or "n/a") for t in texts]
    headers = {"x-goog-api-key": settings.GEMINI_API_KEY}
    out: List[List[float]] = []

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            for i in range(0, len(payload_texts), _CHUNK):
                chunk = payload_texts[i : i + _CHUNK]
                body = {
                    "requests": [
                        {
                            "model": f"models/{_MODEL}",
                            "content": {"parts": [{"text": t}]},
                            "outputDimensionality": EMBEDDING_DIM,
                        }
                        for t in chunk
                    ]
                }
                resp = await client.post(_BATCH_URL, headers=headers, json=body)
                resp.raise_for_status()
                data = resp.json()
                for e in data.get("embeddings", []):
                    out.append(_l2_normalize(e.get("values", [])))
        return out
    except Exception as exc:  # noqa: BLE001 – degrade gracefully
        logger.error(f"Gemini embedding call failed: {exc}")
        return []


async def embed_one(text: str) -> Optional[List[float]]:
    """Embed a single text; returns None on failure."""
    text = (text or "").strip()
    if not text:
        return None
    vectors = await embed_texts([text])
    return vectors[0] if vectors else None


def internship_to_text(internship) -> str:
    """Build a rich text representation of an internship for embedding.

    Skills are included when the `internship_skills` relationship is loaded.
    """
    parts: List[str] = [internship.title or "", internship.company or ""]
    if internship.sector:
        parts.append(str(internship.sector))
    if internship.ministry:
        parts.append(str(internship.ministry))
    if internship.description:
        parts.append(str(internship.description))
    try:
        skills = [
            link.skill.name
            for link in getattr(internship, "internship_skills", [])
            if getattr(link, "skill", None)
        ]
        if skills:
            parts.append("Required skills: " + ", ".join(skills))
    except Exception:  # noqa: BLE001 – relationship may not be loaded
        pass
    return " | ".join(p for p in parts if p)
