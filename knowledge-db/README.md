# Knowledge Database Directory

This directory contains **universal penetration testing knowledge** used for intelligent test selection and analysis.

## Contents

- `knowledge.db` - SQLite database with attack patterns, test cases, and CVEs (auto-generated)
- `knowledge_vectors.index` - FAISS vector index for semantic search (auto-generated)
- `packs/` - Knowledge packs organized by domain

## Knowledge Packs

### web-basic (included)
Contains fundamental web application security testing knowledge:

**Attack Patterns (5):**
- Reflected XSS
- SQL Injection
- CSRF
- IDOR (Insecure Direct Object References)
- Broken Access Control

**Test Cases (5):**
- XSS via query parameters
- SQL injection in query parameters
- CSRF on state-changing operations
- IDOR in resource access
- Vertical privilege escalation

Each test case includes:
- Prerequisites (required conditions)
- Validation steps
- Expected results
- Risk assessment

## Initialization

Generate the knowledge database:

```bash
cd mcp
python -m gempur_mcp.cli init-knowledge --pack web-basic
```

This will:
1. Create `knowledge.db` with imported knowledge
2. Generate vector embeddings for semantic search
3. Build FAISS index for RAG queries

## Vector Search

The system uses **sentence-transformers** (all-MiniLM-L6-v2) to create embeddings, enabling intelligent matching of:
- Scanner findings → Relevant test cases
- CVE descriptions → Attack patterns
- User queries → Knowledge base

## Creating Custom Packs

Add your own knowledge packs in `packs/your-pack-name/`:

```
packs/your-pack/
├── pack.json          # Metadata
├── patterns/          # Attack patterns (*.json)
└── tests/            # Test cases (*.json)
```

See existing `web-basic` pack for structure reference.

## Important

⚠️ **Database files are auto-generated** - don't edit them directly.

Edit JSON files in `packs/` and re-run `init-knowledge` to regenerate.
