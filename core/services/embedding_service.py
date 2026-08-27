import os
import uuid
import logging
from typing import List, Tuple

from django.conf import settings
from core.models import EmbeddingReference
import chromadb

logger = logging.getLogger(__name__)

# --- Model setup ---
_model = None

def _get_model():
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("SentenceTransformer model loaded.")
        except ImportError:
            logger.error("sentence-transformers is not installed.")
            raise
    return _model

# --- ChromaDB setup ---
_chroma_client = None

def get_chroma_client():
    global _chroma_client
    if _chroma_client is None:
        db_path = os.path.join(settings.BASE_DIR, 'chroma_db')
        # Connects to persistent chroma db (cached globally)
        _chroma_client = chromadb.PersistentClient(path=db_path)
    return _chroma_client

def get_collection():
    client = get_chroma_client()
    return client.get_or_create_collection(
        name="studyai_collection",
        metadata={"hnsw:space": "cosine"}
    )

def embed_text(text: str) -> List[float]:
    """Generate embedding for text using sentence-transformers."""
    model = _get_model()
    # Normalize guarantees cosine similarity is dot product
    vec = model.encode(text, normalize_embeddings=True)
    return vec.tolist()

CHUNK_SIZE = 400
CHUNK_OVERLAP = 80

def split_into_chunks(text: str) -> List[str]:
    """Chunking text (~300-500 chars)."""
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunks.append(text[start:end].strip())
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return [c for c in chunks if len(c) > 20]

def store_document(user_id: int, content_id: int, content_type: str, source_label: str, text: str) -> int:
    """Chunks text, embeds it, stores in ChromaDB & links in DB mapping."""
    collection = get_collection()
    
    # 1. Clear existing chunks for this specific document
    existing_refs = EmbeddingReference.objects.filter(
        user_id=user_id,
        content_id=content_id,
        content_type=content_type
    )
    if existing_refs.exists():
        old_ids = list(existing_refs.values_list('vector_id', flat=True))
        try:
            collection.delete(ids=old_ids)
        except Exception as e:
            logger.warning(f"Chroma delete error: {e}")
        existing_refs.delete()

    chunks = split_into_chunks(text)
    if not chunks:
        return 0

    new_ids = [str(uuid.uuid4()) for _ in chunks]
    embeddings = []
    metadatas = []
    documents = []

    for i, chunk in enumerate(chunks):
        try:
            vec = embed_text(chunk)
            embeddings.append(vec)
            documents.append(chunk)
            metadatas.append({
                "user_id": user_id,
                "content_id": content_id,
                "content_type": content_type,
                "source_label": source_label
            })
        except Exception as e:
            logger.error(f"Error embedding chunk: {e}")
            
    if not embeddings:
        return 0

    # 2. Store in Chroma
    try:
        collection.add(
            ids=new_ids[:len(embeddings)],
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents
        )
    except Exception as e:
        logger.error(f"Could not add to ChromaDB: {e}")
        return 0

    # 3. Create EmbeddingReference models for linkage
    refs = []
    for vid in new_ids[:len(embeddings)]:
        refs.append(EmbeddingReference(
            user_id=user_id,
            content_id=content_id,
            content_type=content_type,
            vector_id=vid
        ))
    EmbeddingReference.objects.bulk_create(refs)

    return len(refs)
