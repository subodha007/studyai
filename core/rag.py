"""
core/rag.py
-----------
Lightweight RAG engine for StudyAI.

Flow:
  1. index_user_document()  — chunk text → embed → save to DocumentChunk
  2. retrieve_context()     — embed query → cosine similarity → return top-K chunks
  3. build_rag_prompt()     — wrap retrieved chunks + query into a structured prompt
"""

import json
import logging
import textwrap
from typing import List, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
#  Lazy-load the embedding model (downloaded once, ~80 MB)                   #
# --------------------------------------------------------------------------- #
_model = None

def _get_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("RAG: sentence-transformers model loaded.")
        except ImportError:
            logger.error(
                "RAG: sentence-transformers is not installed. "
                "Run: pip install sentence-transformers"
            )
            raise
    return _model


# --------------------------------------------------------------------------- #
#  Embedding                                                                  #
# --------------------------------------------------------------------------- #

def embed_text(text: str) -> List[float]:
    """Return a unit-normalised embedding vector for `text`."""
    model = _get_model()
    vec = model.encode(text, normalize_embeddings=True)
    return vec.tolist()


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    denom = (np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0:
        return 0.0
    return float(np.dot(va, vb) / denom)


# --------------------------------------------------------------------------- #
#  Chunking                                                                   #
# --------------------------------------------------------------------------- #

CHUNK_SIZE = 400      # characters per chunk
CHUNK_OVERLAP = 80    # overlap between consecutive chunks


def _split_into_chunks(text: str) -> List[str]:
    """Split `text` into overlapping chunks."""
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunks.append(text[start:end].strip())
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return [c for c in chunks if len(c) > 20]   # drop tiny trailing chunks


# --------------------------------------------------------------------------- #
#  Indexing                                                                   #
# --------------------------------------------------------------------------- #

def index_document(user, source_type: str, source_id: int,
                   source_label: str, text: str) -> int:
    """
    Index a single document for a user.
    Deletes old chunks for this (source_type, source_id) first, then
    creates new chunks with embeddings.

    Returns the number of chunks created.
    """
    from core.models import DocumentChunk   # local import to avoid circular

    # Remove stale chunks for this document
    DocumentChunk.objects.filter(
        user=user,
        source_type=source_type,
        source_id=source_id
    ).delete()

    chunks = _split_into_chunks(text)
    if not chunks:
        return 0

    created = 0
    for chunk_text in chunks:
        try:
            vec = embed_text(chunk_text)
            DocumentChunk.objects.create(
                user=user,
                source_type=source_type,
                source_id=source_id,
                source_label=source_label,
                content=chunk_text,
                embedding=json.dumps(vec),
            )
            created += 1
        except Exception as exc:
            logger.warning(f"RAG: failed to embed chunk — {exc}")

    logger.info(f"RAG: indexed {created} chunks for {source_type}:{source_id}")
    return created


def index_all_user_documents(user) -> dict:
    """
    Re-index ALL of a user's notes, topics, and subjects.
    Returns a summary dict.
    """
    from core.models import Topic, JournalEntry, Subject

    stats = {'topics': 0, 'notes': 0, 'subjects': 0, 'chunks': 0}

    # --- Topics ---
    for topic in Topic.objects.filter(user=user):
        n = index_document(
            user=user,
            source_type='topic',
            source_id=topic.id,
            source_label=f"Topic: {topic.title}",
            text=topic.title,
        )
        stats['topics'] += 1
        stats['chunks'] += n

    # --- Journal Entries ---
    for entry in JournalEntry.objects.filter(topic__user=user):
        full_text = f"{entry.title}\n{entry.content}"
        if entry.content_after_image:
            full_text += f"\n{entry.content_after_image}"
        n = index_document(
            user=user,
            source_type='note',
            source_id=entry.id,
            source_label=f"Note: {entry.title or 'Untitled'} (Topic: {entry.topic.title})",
            text=full_text,
        )
        stats['notes'] += 1
        stats['chunks'] += n

    # --- Subjects ---
    for subject in Subject.objects.filter(user=user):
        n = index_document(
            user=user,
            source_type='subject',
            source_id=subject.id,
            source_label=f"Subject: {subject.name}",
            text=subject.name,
        )
        stats['subjects'] += 1
        stats['chunks'] += n

    return stats


# --------------------------------------------------------------------------- #
#  Retrieval                                                                  #
# --------------------------------------------------------------------------- #

def retrieve_context(user, query: str, top_k: int = 4,
                     min_score: float = 0.25) -> List[dict]:
    """
    Find the most relevant DocumentChunks for `query`.

    Returns a list of dicts:
      {'content': str, 'source_label': str, 'score': float}
    sorted by descending relevance.  Only chunks above `min_score` are included.
    """
    from core.models import DocumentChunk

    chunks = DocumentChunk.objects.filter(user=user)
    if not chunks.exists():
        return []

    try:
        query_vec = embed_text(query)
    except Exception as exc:
        logger.error(f"RAG: failed to embed query — {exc}")
        return []

    scored: List[Tuple[float, dict]] = []
    for chunk in chunks:
        try:
            chunk_vec = json.loads(chunk.embedding)
            score = _cosine_similarity(query_vec, chunk_vec)
            if score >= min_score:
                scored.append((score, {
                    'content': chunk.content,
                    'source_label': chunk.source_label,
                    'source_type': chunk.source_type,
                    'score': round(score, 3),
                }))
        except Exception:
            continue

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:top_k]]


# --------------------------------------------------------------------------- #
#  Prompt Building                                                            #
# --------------------------------------------------------------------------- #

def build_rag_prompt(query: str, context_chunks: List[dict]) -> Tuple[str, str]:
    """
    Build a (system_prompt, user_message) tuple for the Groq API.

    If no relevant chunks found, returns a generic system prompt.
    """
    if not context_chunks:
        system = (
            "You are StudyAI Tutor, a helpful and encouraging AI study assistant. "
            "Answer the student's question clearly and concisely."
        )
        return system, query

    # Format retrieved chunks
    context_text = ""
    for i, chunk in enumerate(context_chunks, 1):
        context_text += (
            f"\n[Source {i}: {chunk['source_label']}]\n"
            f"{chunk['content']}\n"
        )

    system = textwrap.dedent(f"""
        You are StudyAI Tutor, a helpful AI study assistant with access to the student's personal notes.

        STUDENT NOTES (retrieved from their study materials):
        {context_text}

        INSTRUCTIONS:
        - Answer based on the student's notes above when relevant.
        - If the notes directly answer the question, reference them (e.g. "According to your notes on X...").
        - If the notes are not relevant, answer from your general knowledge and say so.
        - Keep answers clear, well-structured, and encouraging.
        - Do NOT make up content that isn't in the notes or your training data.
    """).strip()

    return system, query
