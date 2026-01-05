# Gempur-MCP Quick Start Guide

Panduan cepat untuk menjalankan Gempur-MCP server.

## Instalasi

### 1. Install Dependencies

```bash
cd mcp
pip install -e .
```

Untuk development:
```bash
pip install -e ".[dev]"
```

### 2. Konfigurasi

Salin file example dan sesuaikan:
```bash
copy .env.example .env
```

Edit `.env` sesuai kebutuhan (path database, log level, dll).

### 3. Setup Database (Coming Soon)

Database akan di-setup secara otomatis saat pertama kali running.

## Menjalankan Server

### Via Command Line

```bash
gempur-mcp
```

### Via Python Module

```bash
python -m gempur_mcp.server
```

### Testing dengan MCP Inspector

Install MCP Inspector:
```bash
npm install -g @modelcontextprotocol/inspector
```

Jalankan inspector:
```bash
mcp-inspector python -m gempur_mcp.server
```

## Menggunakan dengan Claude Desktop

Tambahkan ke config Claude Desktop (`claude_desktop_config.json`):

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

Restart Claude Desktop.

## Tools yang Tersedia

### Analysis Tools

1. **analyze_attack_surface**
   - Analisis attack surface target
   - Input: `target_id`
   - Output: Attack surface characteristics

2. **identify_test_candidates**
   - Identifikasi kandidat test
   - Input: `target_id`, `max_candidates`
   - Output: Prioritized test candidates

3. **explain_recommendation**
   - Penjelasan detail rekomendasi
   - Input: `test_id`, `target_id`
   - Output: Detailed explanation

### Planning Tools

4. **generate_test_plan**
   - Generate test plan terstruktur
   - Input: `target_id`, `max_tests`
   - Output: Phased test plan

5. **validate_prerequisites**
   - Validasi prerequisites test
   - Input: `test_id`, `target_id`
   - Output: Validation results

6. **estimate_impact**
   - Estimasi impact & risk
   - Input: `test_id`, `impact_level`, `complexity`
   - Output: Impact assessment

### Query Tools

7. **query_knowledge**
   - Query knowledge database
   - Input: `query_type`, `search_term`, `category`
   - Output: Knowledge results

8. **get_target_state**
   - Get current target state
   - Input: `target_id`
   - Output: Target information

9. **search_similar_cases**
   - Search kasus serupa
   - Input: `pattern`, `technologies`
   - Output: Similar cases

## Resources yang Tersedia

- `knowledge://attack-patterns` - Attack patterns taxonomy
- `knowledge://test-cases` - Test case templates
- `knowledge://cve` - CVE knowledge base
- `target://current-state` - Current target state

## Contoh Penggunaan

### 1. Analisis Target

```
Analyze attack surface for target "example.com"
```

Claude akan memanggil: `analyze_attack_surface(target_id="example.com")`

### 2. Generate Test Plan

```
Generate a test plan for target "example.com" with maximum 10 tests
```

Claude akan memanggil: `generate_test_plan(target_id="example.com", max_tests=10)`

### 3. Query Knowledge Base

```
Query knowledge database for SQL injection test cases
```

Claude akan memanggil: `query_knowledge(query_type="test_cases", search_term="sql injection")`

## Next Steps

1. **Populate Knowledge Database**
   - Tambahkan attack patterns
   - Tambahkan test cases
   - Tambahkan CVE information

2. **Integrate dengan Tool MCP Lain**
   - Setup Burp Suite MCP
   - Setup Nmap MCP
   - Setup Subfinder MCP

3. **Develop Data Connectors**
   - Implementasi database queries
   - Implementasi data persistence

## Troubleshooting

### Import Error

Pastikan package sudah terinstall:
```bash
pip install -e .
```

### Database Error

Periksa path database di `.env`:
```
KNOWLEDGE_DB_PATH=../knowledge-db/knowledge.db
TARGET_DB_PATH=../target-db/targets.db
```

### MCP Connection Error

Pastikan server berjalan dan Claude Desktop sudah dikonfigurasi dengan benar.

## Development

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black src/
ruff check src/
```

### Type Checking

```bash
mypy src/
```

## Support

- GitHub Issues: Report bugs atau request features
- Documentation: Lihat folder `docs/`
- Contributing: Baca `CONTRIBUTING.md`
