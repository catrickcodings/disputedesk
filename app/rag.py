"""RAG over policy docs: chunk by '## ' heading, embed with OpenAI, store/search in Chroma."""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import chromadb

from app.config import get_settings
from app.llm import get_client

POLICY_DIR = Path("data/policies")
COLLECTION = "policies"


@dataclass
class Chunk:
    id: str  # "dispute_policy.md#duplicate-charges", the citation id
    doc: str  # "dispute_policy.md"
    title: str  # "Card Dispute Policy"
    section: str  # "Duplicate charges"
    text: str  # section body


def slugify(heading: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")


def chunk_by_heading(markdown: str, doc: str) -> list[Chunk]:
    """One chunk per '## ' section. Keeps doc + heading as metadata, since citations need them."""
    title_match = re.search(r"^# +(.+)$", markdown, flags=re.MULTILINE)
    title = title_match.group(1).strip() if title_match else doc
    parts = re.split(r"^## +(.+)$", markdown, flags=re.MULTILINE)
    # parts = [preamble, heading1, body1, heading2, body2, ...]
    chunks = []
    for i in range(1, len(parts), 2):
        section, body = parts[i].strip(), parts[i + 1].strip()
        if body:
            chunks.append(Chunk(f"{doc}#{slugify(section)}", doc, title, section, body))
    return chunks


def load_all_chunks() -> list[Chunk]:
    chunks = []
    for path in sorted(POLICY_DIR.glob("*.md")):
        chunks += chunk_by_heading(path.read_text(), path.name)
    return chunks


def embed(texts: list[str]) -> list[list[float]]:
    resp = get_client().embeddings.create(model=get_settings().embedding_model, input=texts)
    return [d.embedding for d in resp.data]


@lru_cache
def get_collection():
    client = chromadb.PersistentClient(path=get_settings().chroma_dir)
    # cosine distance: 0 = same meaning, 2 = opposite
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def build_index() -> int:
    """(Re)build the policy index. Returns number of chunks stored."""
    col = get_collection()
    if col.count():
        col.delete(ids=col.get()["ids"])
    chunks = load_all_chunks()
    # Embed "title > section + body" so the heading words help matching.
    docs = [f"{c.title} > {c.section}\n\n{c.text}" for c in chunks]
    col.add(
        ids=[c.id for c in chunks],
        embeddings=embed(docs),
        documents=[c.text for c in chunks],
        metadatas=[{"doc": c.doc, "title": c.title, "section": c.section} for c in chunks],
    )
    return len(chunks)


def ensure_index() -> None:
    if get_collection().count() == 0:
        build_index()


def search_policy(query: str, k: int = 4) -> list[dict]:
    """Top-k policy chunks for a query, each with the id the agent must cite."""
    ensure_index()
    res = get_collection().query(query_embeddings=embed([query]), n_results=k)
    return [
        {
            "id": cid,
            "doc": meta["doc"],
            "section": meta["section"],
            "text": text,
            "score": round(1 - dist, 3),  # cosine similarity, higher = closer
        }
        for cid, text, meta, dist in zip(
            res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0], strict=True
        )
    ]


def all_chunk_ids() -> set[str]:
    """Every valid policy citation id (used by the guardrails)."""
    return {c.id for c in load_all_chunks()}
