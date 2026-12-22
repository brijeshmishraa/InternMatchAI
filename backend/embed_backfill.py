"""
One-off backfill: generate semantic embeddings (Gemini, 384-dim, normalized)
for internships and resumes that don't have one yet (Phase 1).

Self-contained (raw asyncpg + Gemini REST) — no app imports, no torch. Set
DATABASE_URL and GEMINI_API_KEY in the environment and run:

    docker compose exec -e DATABASE_URL=<prod-url> -e GEMINI_API_KEY=<key> \
        backend python embed_backfill.py

Idempotent: only rows with a NULL embedding are processed, so it can be re-run
(e.g. if Gemini's free-tier daily limit is hit part-way through).
"""

import asyncio
import math
import os
import re

import asyncpg
import httpx

BATCH = 100  # Gemini batchEmbedContents size
SLEEP_BETWEEN = 1.0  # seconds, to respect free-tier rate limits
MODEL = "gemini-embedding-001"
BATCH_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}"
    ":batchEmbedContents"
)
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]


def _l2(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def _db_url() -> tuple[str, bool]:
    raw = os.environ["DATABASE_URL"]
    raw = raw.replace("postgresql+asyncpg://", "postgresql://").replace("+asyncpg", "")
    use_ssl = ("sslmode=require" in raw) or ("render.com" in raw)
    raw = re.sub(r"[?&]sslmode=[^&]*", "", raw)
    return raw, use_ssl


async def embed_texts(client: httpx.AsyncClient, texts: list[str]) -> list[list[float]]:
    body = {
        "requests": [
            {
                "model": f"models/{MODEL}",
                "content": {
                    "parts": [{"text": ((t or "n/a").strip()[:8000] or "n/a")}]
                },
                "outputDimensionality": 384,
            }
            for t in texts
        ]
    }
    for attempt in range(5):
        resp = await client.post(
            BATCH_URL, headers={"x-goog-api-key": GEMINI_API_KEY}, json=body
        )
        if resp.status_code == 429:
            wait = 30 * (attempt + 1)
            print(f"  rate limited (429) — sleeping {wait}s...")
            await asyncio.sleep(wait)
            continue
        resp.raise_for_status()
        return [_l2(e.get("values", [])) for e in resp.json().get("embeddings", [])]
    return []


def vec_literal(vec: list[float]) -> str:
    return "[" + ",".join(str(x) for x in vec) + "]"


async def backfill_internships(conn, client) -> None:
    rows = await conn.fetch("""
        SELECT i.id, i.title, i.company, i.sector, i.ministry, i.description,
               COALESCE(array_agg(s.name) FILTER (WHERE s.name IS NOT NULL),
                        '{}') AS skills
        FROM internships i
        LEFT JOIN internship_skills isk ON isk.internship_id = i.id
        LEFT JOIN skills s ON s.id = isk.skill_id
        WHERE i.embedding IS NULL
        GROUP BY i.id
        """)
    print(f"[internships] to embed: {len(rows)}")
    for i in range(0, len(rows), BATCH):
        chunk = rows[i : i + BATCH]
        texts = []
        for r in chunk:
            parts = [r["title"] or "", r["company"] or ""]
            for f in ("sector", "ministry", "description"):
                if r[f]:
                    parts.append(r[f])
            if r["skills"]:
                parts.append("Required skills: " + ", ".join(r["skills"]))
            texts.append(" | ".join(p for p in parts if p))
        vectors = await embed_texts(client, texts)
        if len(vectors) != len(chunk):
            print(f"  batch {i}: embed failed (got {len(vectors)}) — skipping")
            continue
        await conn.executemany(
            "UPDATE internships SET embedding = $1::vector WHERE id = $2",
            [(vec_literal(v), r["id"]) for r, v in zip(chunk, vectors)],
        )
        print(f"  embedded {min(i + BATCH, len(rows))}/{len(rows)}")
        await asyncio.sleep(SLEEP_BETWEEN)


async def backfill_resumes(conn, client) -> None:
    rows = await conn.fetch(
        "SELECT id, extracted_text FROM resumes "
        "WHERE embedding IS NULL AND extracted_text IS NOT NULL"
    )
    print(f"[resumes] to embed: {len(rows)}")
    for i in range(0, len(rows), BATCH):
        chunk = rows[i : i + BATCH]
        texts = [r["extracted_text"] or "" for r in chunk]
        vectors = await embed_texts(client, texts)
        if len(vectors) != len(chunk):
            print(f"  batch {i}: embed failed — skipping")
            continue
        await conn.executemany(
            "UPDATE resumes SET embedding = $1::vector WHERE id = $2",
            [(vec_literal(v), r["id"]) for r, v in zip(chunk, vectors)],
        )
        print(f"  embedded {min(i + BATCH, len(rows))}/{len(rows)}")
        await asyncio.sleep(SLEEP_BETWEEN)


async def main() -> None:
    url, use_ssl = _db_url()
    conn = await asyncpg.connect(url, ssl=use_ssl or None)
    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            await backfill_internships(conn, client)
            await backfill_resumes(conn, client)
    finally:
        await conn.close()
    print("Backfill complete.")


if __name__ == "__main__":
    asyncio.run(main())
