# Gempur-MCP Quick Reference

## Installation

```bash
cd d:\Project\GempurMCP\mcp
pip install -e .
copy .env.example .env
python test_install.py
```

## Running

```bash
# CLI
gempur-mcp

# Python module
python -m gempur_mcp.server

# With MCP Inspector
mcp-inspector python -m gempur_mcp.server
```

## Tools Reference

### analyze_attack_surface
Analisis attack surface target
```json
{
  "target_id": "example.com"
}
```

### identify_test_candidates
Identifikasi kandidat test
```json
{
  "target_id": "example.com",
  "max_candidates": 10
}
```

### explain_recommendation
Penjelasan detail rekomendasi
```json
{
  "test_id": "test_001",
  "target_id": "example.com",
  "applicable_to": "https://example.com/api"
}
```

### generate_test_plan
Generate test plan terstruktur
```json
{
  "target_id": "example.com",
  "max_tests": 10
}
```

### validate_prerequisites
Validasi prerequisites
```json
{
  "test_id": "test_001",
  "target_id": "example.com"
}
```

### estimate_impact
Estimasi impact & risk
```json
{
  "test_id": "test_001",
  "impact_level": "high",
  "complexity": "medium"
}
```

### query_knowledge
Query knowledge database
```json
{
  "query_type": "test_cases",
  "search_term": "sql injection",
  "category": "injection"
}
```

### get_target_state
Get current target state
```json
{
  "target_id": "example.com",
  "include_hosts": true,
  "include_endpoints": true,
  "include_tests": false
}
```

### search_similar_cases
Search kasus serupa
```json
{
  "pattern": "authentication bypass",
  "technologies": "jwt,oauth",
  "max_results": 5
}
```

## Resources

- `knowledge://attack-patterns`
- `knowledge://test-cases`
- `knowledge://cve`
- `target://current-state`

## Configuration (.env)

```env
KNOWLEDGE_DB_PATH=../knowledge-db/knowledge.db
TARGET_DB_PATH=../target-db/targets.db
LOG_LEVEL=INFO
MCP_SERVER_NAME=gempur-mcp
REQUIRE_APPROVAL=true
MAX_RECOMMENDATIONS=10
```

## Claude Desktop Integration

```json
{
  "mcpServers": {
    "gempur-mcp": {
      "command": "python",
      "args": ["-m", "gempur_mcp.server"],
      "cwd": "d:\\Project\\GempurMCP\\mcp"
    }
  }
}
```

## Example Prompts for Claude

```
Analyze the attack surface for target "example.com"

Generate a test plan for "example.com" with max 10 tests

Explain why you recommend test "sqli_001" for the login endpoint

Query the knowledge base for cross-site scripting test cases

Get the current state of target "example.com" including endpoints
```

## Troubleshooting

**Import errors:**
```bash
pip install -e .
```

**Module not found:**
```bash
cd d:\Project\GempurMCP\mcp
python -m gempur_mcp.server
```

**Database errors:**
Check paths in `.env` file

## Development

```bash
# Format code
black src/

# Lint
ruff check src/

# Type check
mypy src/

# Run tests
pytest
```

## Documentation

- `README.md` - Overview
- `QUICKSTART.md` - Getting started
- `ARCHITECTURE.md` - Architecture details
- `DEVELOPMENT.md` - Developer guide
- `IMPLEMENTATION_SUMMARY.md` - What's built

## Support

- Check logs: Set `LOG_LEVEL=DEBUG` in `.env`
- GitHub Issues: Report bugs
- Read docs in `mcp/` folder
