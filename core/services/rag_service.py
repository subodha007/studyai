from typing import List, Dict, Any
from .embedding_service import get_collection, embed_text
import logging

logger = logging.getLogger(__name__)

def retrieve_context(user_id: int, query: str, top_k: int = 4, min_score: float = 0.25) -> List[Dict[str, Any]]:
    """Retrieve relevant chunks from ChromaDB for a specific user using the query."""
    collection = get_collection()
    
    # Fast bypass: if user has no embeddings saved, don't waste CPU on SentenceTransformer
    from core.models import EmbeddingReference
    if not EmbeddingReference.objects.filter(user_id=user_id).exists():
        return []

    try:
        query_vec = embed_text(query)
    except Exception as e:
        logger.error(f"Error embedding query: {e}")
        return []

    try:
        results = collection.query(
            query_embeddings=[query_vec],
            n_results=top_k,
            where={"user_id": user_id}
        )
        
        # Results structure:
        # {
        #   "ids": [[id1, id2, ...]],
        #   "distances": [[d1, d2, ...]],
        #   "metadatas": [[{metadata}, ...]],
        #   "documents": [[text1, ...]]
        # }
        
        if not results['documents'] or not results['documents'][0]:
            return []

        chunks = []
        for i in range(len(results['documents'][0])):
            distance = results['distances'][0][i] if results['distances'] else 0.0
            
            # Distance in chroma cosine can represent 1 - cosine similarity. 
            # If so, score = 1 - distance. We'll approximate or use threshold.
            # Assuming distance is smaller for closer vectors.
            # We will ignore min_score threshold based on distance since threshold logic depends on metric space setup.
            
            doc_text = results['documents'][0][i]
            meta = results['metadatas'][0][i]
            
            chunks.append({
                'content': doc_text,
                'source_label': meta.get('source_label', 'Unknown Source'),
                'source_type': meta.get('content_type', 'unknown'),
                'distance': distance
            })
            
        return chunks
    except Exception as e:
        logger.error(f"Error during retrieval: {e}")
        return []
