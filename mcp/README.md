# Gempur-MCP Core Server

MCP server utama untuk Gempur-MCP - knowledge-driven red team copilot.

## Fitur

- **Reasoning Engine**: Analisis attack surface berbasis pengetahuan
- **Test Plan Generator**: Pembuatan rencana test prioritized
- **Knowledge Integration**: Akses ke global knowledge database
- **Target State Management**: Stateful tracking untuk setiap target
- **Human-In-The-Loop**: Semua aksi kritis memerlukan approval

## Instalasi

```bash
# Install dependencies
pip install -e .

# Untuk development
pip install -e ".[dev]"
```

## Menjalankan Server

```bash
# Jalankan MCP server
gempur-mcp

# Atau via Python
python -m gempur_mcp.server
```

## Konfigurasi

Buat file `.env` di root folder:

```env
# Database paths
KNOWLEDGE_DB_PATH=../knowledge-db/knowledge.db
TARGET_DB_PATH=../target-db/targets.db

# Logging
LOG_LEVEL=INFO

# MCP Server
MCP_SERVER_NAME=gempur-mcp
MCP_SERVER_VERSION=0.1.0
```

## Struktur

```
src/gempur_mcp/
├── server.py           # MCP server entry point
├── config.py           # Configuration management
├── reasoning/          # Reasoning engine
│   ├── analyzer.py     # Attack surface analyzer
│   ├── prioritizer.py  # Test prioritization
│   └── explainer.py    # Explanation generator
├── knowledge/          # Knowledge management
│   ├── models.py       # Knowledge DB models
│   └── queries.py      # Knowledge queries
├── targets/            # Target management
│   ├── models.py       # Target DB models
│   └── state.py        # State tracking
└── tools/              # MCP tools
    ├── analyze.py      # Analysis tools
    ├── planning.py     # Planning tools
    └── query.py        # Query tools
```

## MCP Tools

### Analysis Tools
- `analyze_attack_surface`: Analisis permukaan serangan target
- `identify_test_candidates`: Identifikasi kandidat test
- `explain_recommendation`: Jelaskan rekomendasi test

### Planning Tools
- `generate_test_plan`: Generate rencana test prioritized
- `validate_prerequisites`: Validasi prasyarat test
- `estimate_impact`: Estimasi dampak & kompleksitas

### Query Tools
- `query_knowledge`: Query knowledge database
- `get_target_state`: Ambil state target saat ini
- `search_similar_cases`: Cari kasus serupa

## Resources

- `knowledge://attack-patterns`: Attack patterns database
- `knowledge://test-cases`: Test case templates
- `target://current-state`: Current target state

## Lisensi

Proyek ini untuk penggunaan authorized penetration testing saja.
