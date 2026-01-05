# Gempur-MCP Usage Guide

## Quick Start

### Prerequisites
- Python 3.11+
- Burp Suite (optional, for Burp MCP integration)
- MCP SDK: `pip install mcp`

### Starting Gempur-MCP Server

```bash
cd D:\Project\GempurMCP\mcp
python -m gempur_mcp.server
```

Server will start and listen for MCP connections via stdio.

## Integration Scenarios

### 1. Via AI Assistant (Recommended)

Configure your AI assistant (Claude Desktop, etc.) with Gempur-MCP:

**User request:**
> "Scan rdms.ptsmi.co.id dan analyze attack surface-nya"

**AI automatically executes:**
1. Get scanner data from Burp MCP
2. Import to Gempur-MCP
3. Analyze attack surface
4. Generate test recommendations

### 2. Via Python Script

```python
import asyncio
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from pathlib import Path

async def analyze_target(target_id: str):
    server_params = StdioServerParameters(
        command="python",
        args=["-m", "gempur_mcp.server"],
        cwd=str(Path("D:/Project/GempurMCP/mcp"))
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # List targets
            result = await session.call_tool(
                "list_targets",
                arguments={"status": "all"}
            )
            print(result.content[0].text)
            
            # Analyze attack surface
            result = await session.call_tool(
                "analyze_attack_surface",
                arguments={"target_id": target_id}
            )
            print(result.content[0].text)

asyncio.run(analyze_target("rdms.ptsmi.co.id"))
```

### 3. Direct Tool Testing

Use the real integration script:

```bash
# Test Gempur-MCP connection
python examples/real_burp_gempur.py --test-gempur

# Full workflow (requires Burp MCP)
python examples/real_burp_gempur.py --target rdms.ptsmi.co.id
```

## Knowledge Database Setup

Gempur-MCP uses hybrid storage: **SQLite** for structured data + **FAISS** for semantic search (RAG).

### Import Knowledge Pack

```bash
# Install dependencies first (if not already)
pip install faiss-cpu sentence-transformers

# Import web-basic knowledge pack
python -m gempur_mcp.cli import-knowledge ../knowledge-db/packs/web-basic
```

**Output:**
```
📦 Importing knowledge pack: web-basic
   Version: 1.0.0
   Description: Basic web application security testing knowledge pack

   Importing 5 attack patterns...
   Importing 5 test cases...

✅ Knowledge pack imported successfully!
   Patterns: 5
   Tests: 5
   CVEs: 0
   Heuristics: 0

   Vector store: 10 embeddings
```

### Verify Knowledge Base

```bash
# Test semantic search
python mcp/test_semantic_search.py
```

**Example Output:**
```
Query: 'SQL injection in web applications'
  1. pattern:SQLI-001 (Score: 0.6764)
  2. test:SQLI-T001 (Score: 0.6686)
  3. test:XSS-T001 (Score: 0.4624)
```

## Available MCP Tools

### Target Management
- **`import_burp_data`** - Import Burp Suite scanner results
  ```json
  {
    "scanner_results": "<JSON or string>",
    "target_override": "optional-name"
  }
  ```

- **`list_targets`** - List all targets in database
  ```json
  {
    "status": "active|inactive|all"
  }
  ```

- **`delete_target`** - Delete a target
  ```json
  {
    "target_id": "rdms.ptsmi.co.id",
    "confirmation": "yes"
  }
  ```

### Analysis Tools
- **`analyze_attack_surface`** - Analyze target attack surface
  ```json
  {
    "target_id": "rdms.ptsmi.co.id"
  }
  ```

- **`identify_test_candidates`** - Get test recommendations
  ```json
  {
    "target_id": "rdms.ptsmi.co.id",
    "max_candidates": 10
  }
  ```

- **`explain_recommendation`** - Explain why test is recommended
  ```json
  {
    "test_id": "XSS-001",
    "target_id": "rdms.ptsmi.co.id",
    "applicable_to": "https://example.com/search"
  }
  ```

### Planning Tools
- **`generate_test_plan`** - Generate structured test plan
  ```json
  {
    "target_id": "rdms.ptsmi.co.id",
    "include_rationale": true
  }
  ```

- **`validate_prerequisites`** - Check test prerequisites
  ```json
  {
    "test_id": "SQLI-001",
    "target_id": "rdms.ptsmi.co.id"
  }
  ```

- **`estimate_impact`** - Estimate test execution impact
  ```json
  {
    "test_id": "DOS-001",
    "target_id": "rdms.ptsmi.co.id"
  }
  ```

### Query Tools
- **`query_knowledge`** - Query knowledge database
  ```json
  {
    "query": "SQL injection patterns",
    "categories": ["attack-patterns", "test-cases"],
    "max_results": 5
  }
  ```

- **`get_target_state`** - Get target information
  ```json
  {
    "target_id": "rdms.ptsmi.co.id",
    "include_endpoints": true,
    "include_hosts": true,
    "include_tests": false
  }
  ```

- **`search_similar_cases`** - Find similar attack cases
  ```json
  {
    "pattern": "authentication bypass",
    "technologies": "Laravel,PHP",
    "max_results": 5
  }
  ```

## MCP Client Configuration

### For Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "gempur-mcp": {
      "command": "python",
      "args": ["-m", "gempur_mcp.server"],
      "cwd": "D:/Project/GempurMCP/mcp",
      "env": {
        "KNOWLEDGE_DB_PATH": "../knowledge-db/knowledge.db",
        "TARGET_DB_PATH": "../target-db/targets.db",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

### For Other MCP Clients

Generic configuration:

```json
{
  "mcpServers": {
    "gempur-mcp": {
      "command": "python",
      "args": ["-m", "gempur_mcp.server"],
      "cwd": "D:/Project/GempurMCP/mcp"
    },
    "burp-suite": {
      "command": "node",
      "args": ["/path/to/burp-mcp/index.js"],
      "env": {
        "BURP_URL": "http://127.0.0.1:9876"
      }
    }
  }
}
```

## Workflow Examples

### Example 1: Import and Analyze Burp Results

```python
async def import_and_analyze():
    # Import Burp data
    result = await session.call_tool(
        "import_burp_data",
        arguments={
            "scanner_results": json.dumps(burp_data)
        }
    )
    
    # Analyze
    result = await session.call_tool(
        "analyze_attack_surface",
        arguments={"target_id": "example.com"}
    )
    
    # Get recommendations
    result = await session.call_tool(
        "identify_test_candidates",
        arguments={
            "target_id": "example.com",
            "max_candidates": 10
        }
    )
```

### Example 2: Batch Analysis

```python
async def batch_analyze(targets):
    for target in targets:
        # Analyze each target
        result = await session.call_tool(
            "analyze_attack_surface",
            arguments={"target_id": target}
        )
        print(f"Analyzed {target}")
```

### Example 3: Query Knowledge Base

```python
async def query_knowledge():
    result = await session.call_tool(
        "query_knowledge",
        arguments={
            "query": "XSS DOM-based",
            "categories": ["attack-patterns", "test-cases"],
            "max_results": 5
        }
    )
```

## Troubleshooting

### Server won't start
```bash
# Check Python version
python --version  # Should be 3.11+

# Check dependencies
pip install -r requirements.txt

# Check logs
tail -f gempur-mcp.log
```

### Connection failed
```bash
# Verify server is running
ps aux | grep gempur_mcp

# Test manually
python -m gempur_mcp.server
```

### Import errors
- Ensure scanner_results is valid JSON
- Check database permissions
- Verify database paths in .env

### Analysis returns empty
- Verify target exists in database
- Check target has endpoints/hosts
- Populate knowledge database

## Configuration

### Environment Variables

Create `.env` in `mcp/` directory:

```bash
# Database paths
TARGET_DB_PATH=../target-db/targets.db
KNOWLEDGE_DB_PATH=../knowledge-db/knowledge.db

# Database credentials (for future PostgreSQL/MySQL)
GEMPUR_DB_USER=gempur_user
GEMPUR_DB_PASSWORD=change_me_in_production
GEMPUR_DB_HOST=localhost
GEMPUR_DB_PORT=5432

# Logging
LOG_LEVEL=INFO
LOG_FILE=gempur-mcp.log

# Recommendations
MAX_RECOMMENDATIONS=10
MIN_CONFIDENCE=0.7
```

### Database Setup

Databases are created automatically on first run. To reset:

```bash
# Backup first
cp target-db/targets.db target-db/targets.db.backup

# Delete and restart
rm target-db/targets.db knowledge-db/knowledge.db
python -m gempur_mcp.server
```

## Next Steps

1. **Configure MCP client** - Add Gempur-MCP to your MCP client
2. **Import data** - Import Burp scanner results
3. **Analyze** - Run attack surface analysis
4. **Get recommendations** - Generate test candidates
5. **Execute** - Run security tests

## Resources

- [Architecture Overview](architecture.md)
- [Burp MCP Integration](BURP_MCP_INTEGRATION.md)
- [API Reference](API.md)
- [Example Scripts](../examples/)

---

**Status:** Production Ready  
**Version:** 1.0.0  
**Last Updated:** 2026-01-05
