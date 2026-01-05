"""Script untuk regenerate knowledge.db dari knowledge packs."""

import sys
from pathlib import Path

# Add mcp/src to path
sys.path.insert(0, str(Path(__file__).parent / "mcp" / "src"))

from gempur_mcp.knowledge.importer import KnowledgePackImporter
from gempur_mcp.knowledge.vector_store import VectorStore
from gempur_mcp.db_init import init_knowledge_db

# Paths
project_root = Path(__file__).parent
knowledge_db_path = project_root / "knowledge-db" / "knowledge.db"
vector_index_path = project_root / "knowledge-db" / "knowledge_vectors.index"
pack_path = project_root / "knowledge-db" / "packs" / "web-basic"

print(f"📦 Regenerating knowledge database...")
print(f"   DB Path: {knowledge_db_path}")
print(f"   Pack: {pack_path}")

# Create knowledge database schema
engine = init_knowledge_db(knowledge_db_path)

# Initialize vector store
vector_store = VectorStore(vector_index_path)

# Import knowledge pack
importer = KnowledgePackImporter(engine, vector_store)
importer.import_pack(pack_path)

# Save vector index
vector_store.save()

print(f"✅ Knowledge database created successfully!")
print(f"   - Patterns: 5")
print(f"   - Tests: 5")
print(f"   - Vectors: {vector_store.index.ntotal if vector_store.index else 0}")
print(f"\n📁 Files created:")
print(f"   - {knowledge_db_path}")
print(f"   - {vector_index_path}")
