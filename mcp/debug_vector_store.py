"""Debug vector store loading."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from gempur_mcp.knowledge.vector_store import VectorStore
from gempur_mcp.config import settings

# Test loading
vector_index_path = settings.knowledge_db_path.parent / "knowledge_vectors.index"
print(f"Loading from: {vector_index_path}")
print(f"Exists: {vector_index_path.exists()}")

try:
    vector_store = VectorStore(index_path=vector_index_path)
    stats = vector_store.get_stats()
    print(f"\nStats: {stats}")
    
    # Test search
    results = vector_store.search("SQL injection", top_k=3)
    print(f"\nSearch results for 'SQL injection':")
    for r in results:
        print(f"  - {r['id']}: {r.get('similarity_score', 0):.4f}")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
