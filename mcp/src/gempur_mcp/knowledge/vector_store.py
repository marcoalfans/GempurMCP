"""Vector store untuk semantic search menggunakan FAISS."""

import logging
import pickle
from pathlib import Path
from typing import List, Dict, Any, Tuple
import numpy as np

try:
    import faiss
    from sentence_transformers import SentenceTransformer
except ImportError:
    faiss = None
    SentenceTransformer = None

logger = logging.getLogger(__name__)


class VectorStore:
    """FAISS-based vector store untuk semantic search."""
    
    def __init__(self, index_path: Path, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize vector store.
        
        Args:
            index_path: Path untuk menyimpan FAISS index
            model_name: Sentence transformer model name
        """
        if faiss is None or SentenceTransformer is None:
            raise ImportError(
                "FAISS and sentence-transformers required. "
                "Install: pip install faiss-cpu sentence-transformers"
            )
        
        self.index_path = index_path
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self.dimension = self.model.get_sentence_embedding_dimension()
        
        # FAISS index
        self.index = None
        self.id_map = []  # Map FAISS index to document IDs
        
        # Metadata storage
        self.metadata_path = index_path.parent / f"{index_path.stem}_metadata.pkl"
        self.metadata = {}
        
        # Load existing index if available
        self._load_index()
    
    def _load_index(self):
        """Load existing FAISS index dari disk."""
        if self.index_path.exists():
            try:
                self.index = faiss.read_index(str(self.index_path))
                
                if self.metadata_path.exists():
                    with open(self.metadata_path, 'rb') as f:
                        data = pickle.load(f)
                        self.id_map = data['id_map']
                        self.metadata = data['metadata']
                
                logger.info(f"Loaded FAISS index: {self.index.ntotal} vectors")
            except Exception as e:
                logger.warning(f"Failed to load index: {e}")
                self._create_new_index()
        else:
            self._create_new_index()
    
    def _create_new_index(self):
        """Create new FAISS index."""
        # IndexFlatL2 untuk exact search (good untuk < 1M vectors)
        # Bisa diganti dengan IndexIVFFlat untuk > 1M vectors
        self.index = faiss.IndexFlatL2(self.dimension)
        self.id_map = []
        self.metadata = {}
        logger.info(f"Created new FAISS index (dim={self.dimension})")
    
    def add_documents(
        self,
        documents: List[Dict[str, Any]],
        text_field: str = "text",
        id_field: str = "id"
    ):
        """
        Add documents ke vector store.
        
        Args:
            documents: List of dicts dengan text dan metadata
            text_field: Field name untuk text yang di-embed
            id_field: Field name untuk unique ID
        """
        if not documents:
            return
        
        # Extract texts dan IDs
        texts = [doc[text_field] for doc in documents]
        doc_ids = [doc[id_field] for doc in documents]
        
        # Generate embeddings
        logger.info(f"Generating embeddings for {len(texts)} documents...")
        embeddings = self.model.encode(texts, show_progress_bar=False)
        
        # Add ke FAISS index
        embeddings_np = np.array(embeddings).astype('float32')
        self.index.add(embeddings_np)
        
        # Update ID map dan metadata
        for doc_id, doc in zip(doc_ids, documents):
            self.id_map.append(doc_id)
            self.metadata[doc_id] = {
                k: v for k, v in doc.items()
                if k not in [text_field]  # Don't duplicate text
            }
        
        print(f"[OK] Added {len(documents)} documents (total: {self.index.ntotal})")
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        return_scores: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Semantic search query.
        
        Args:
            query: Query text
            top_k: Number of results
            return_scores: Include similarity scores
            
        Returns:
            List of matching documents dengan metadata
        """
        if self.index is None or self.index.ntotal == 0:
            return []
        
        # Generate query embedding
        query_embedding = self.model.encode([query])[0]
        query_np = np.array([query_embedding]).astype('float32')
        
        # Search
        distances, indices = self.index.search(query_np, min(top_k, self.index.ntotal))
        
        # Build results
        results = []
        for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
            if idx == -1:  # No more results
                break
            
            doc_id = self.id_map[idx]
            result = {
                'id': doc_id,
                'rank': i + 1,
                **self.metadata.get(doc_id, {})
            }
            
            if return_scores:
                # Convert L2 distance ke similarity score (0-1)
                # Smaller distance = higher similarity
                result['similarity_score'] = 1.0 / (1.0 + distance)
            
            results.append(result)
        
        return results
    
    def search_by_embedding(
        self,
        embedding: np.ndarray,
        top_k: int = 5
    ) -> List[Tuple[str, float]]:
        """
        Search menggunakan pre-computed embedding.
        
        Args:
            embedding: Embedding vector
            top_k: Number of results
            
        Returns:
            List of (doc_id, distance) tuples
        """
        if self.index is None or self.index.ntotal == 0:
            return []
        
        embedding_np = np.array([embedding]).astype('float32')
        distances, indices = self.index.search(embedding_np, min(top_k, self.index.ntotal))
        
        results = []
        for distance, idx in zip(distances[0], indices[0]):
            if idx == -1:
                break
            results.append((self.id_map[idx], float(distance)))
        
        return results
    
    def save(self):
        """Save FAISS index dan metadata ke disk."""
        # Save FAISS index
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))
        
        # Save metadata
        with open(self.metadata_path, 'wb') as f:
            pickle.dump({
                'id_map': self.id_map,
                'metadata': self.metadata,
            }, f)
        
        logger.info(f"Saved {self.index.ntotal} vectors to {self.index_path}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics tentang vector store."""
        return {
            'total_vectors': self.index.ntotal if self.index else 0,
            'dimension': self.dimension,
            'model': self.model_name,
            'index_path': str(self.index_path),
        }
    
    def clear(self):
        """Clear semua data dari vector store."""
        self._create_new_index()
        if self.index_path.exists():
            self.index_path.unlink()
        if self.metadata_path.exists():
            self.metadata_path.unlink()
