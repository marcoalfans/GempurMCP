# Gempur-MCP

> **Gempur** (Indonesian): *Strategic pressure*, not blind attack

**Gempur-MCP** is a **knowledge-driven security testing copilot** based on **Model Context Protocol (MCP)** that helps security professionals perform penetration testing **intelligently, efficiently, and ethically** while maintaining **Human-In-The-Loop (HITL)** control.

---

## 🎯 Overview

Gempur-MCP addresses common challenges in modern penetration testing:

- **Repetitive reconnaissance** - No memory between test sessions
- **High false positives** - Testing based on assumptions rather than data  
- **Disconnected tools** - Recon and testing tools operate in silos
- **Aggressive automation** - Uncontrolled testing without human oversight

**Gempur-MCP empowers pentesters with intelligent analysis, not replacement.**

---

## ✨ Key Features

### 🔌 MCP-First Architecture
All components communicate via **Model Context Protocol (MCP)**, enabling LLMs to orchestrate between security tools:
- Burp Suite MCP (web application testing)
- Nmap, Subfinder
- Extensible tool integration

### 🧠 Knowledge-Driven Testing
Penetration testing knowledge stored in a **Global Knowledge Database**:
- Attack patterns & techniques
- Test cases with prerequisites  
- CVE database integration
- Semantic search via vector embeddings (FAISS + sentence-transformers)

### 💾 Stateful Penetration Testing
Each target maintains persistent state:
- No redundant reconnaissance
- Data-driven decision making
- Session continuity across engagements

### 🎯 Intelligence Over Automation
- **Burp Suite integration** - Import scanner findings for contextual analysis
- **Smart test selection** - RAG-based matching of tests to vulnerabilities
- **Human control** - AI recommends, humans decide and execute

---

## 🏗️ Architecture

```
┌─────────────────────┐
│  Human Pentester    │
└──────────┬──────────┘
           │
           v
┌─────────────────────────────────┐
│  LLM (MCP Orchestrator)         │
│  - Claude / GPT-4 / Gemini      │
└──────────┬──────────────────────┘
           │
           v
┌─────────────────────────────────┐
│      Gempur-MCP Server          │
│  ┌─────────────────────────┐   │
│  │ Knowledge & Reasoning   │   │
│  │ - Attack Surface Analysis│   │
│  │ - Test Prioritization   │   │
│  │ - RAG Vector Search     │   │
│  └─────────────────────────┘   │
│                                 │
│  ┌──────────┐  ┌──────────┐   │
│  │Knowledge │  │ Target   │   │
│  │   DB     │  │   DB     │   │
│  └──────────┘  └──────────┘   │
└──────────┬──────────────────────┘
           │
           v
┌──────────────────────────────────┐
│   External MCP Servers           │
│  ┌────────┐  ┌────────────────┐ │
│  │  Burp  │  │    nmap        │ │
│  │  MCP   │  │     MCP        │ │
│  └────────┘  └────────────────┘ │
└──────────────────────────────────┘
```

---

## 📦 Installation

### Prerequisites

- Python 3.11+
- Node.js 18+ (for MCP support)
- Burp Suite Professional (optional, for web testing)

### Setup

1. **Clone repository**
```bash
git clone https://github.com/marcoalfans/GempurMCP.git
cd GempurMCP
```

2. **Install Python dependencies**
```bash
cd mcp
pip install -e .
```

3. **Verify knowledge database**

The repository includes `knowledge-db/knowledge.db` with attack patterns. If missing:

```bash
python regenerate_knowledge.py
```

> **Note:** `knowledge.db` contains PUBLIC security knowledge (OWASP patterns, CVEs).  
> `target-db/*.db` contains SENSITIVE scan results and is gitignored.
> 
> See [DATABASE_POLICY.md](DATABASE_POLICY.md) for details.

4. **Configure MCP settings**

Add to your Claude Desktop `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "gempur-mcp": {
      "command": "python",
      "args": ["-m", "gempur_mcp.server"],
      "cwd": "/path/to/GempurMCP/mcp/src",
      "env": {
        "PYTHONPATH": "/path/to/GempurMCP/mcp/src"
      }
    }
  }
}
```

---

## 🚀 Quick Start

### 1. Import Burp Scan Results

```python
from gempur_mcp.tools import import_burp_data

# Import scanner results
result = import_burp_data({
    "scanner_results": burp_scanner_json
})
```

### 2. Analyze Attack Surface

```python
from gempur_mcp.tools import analyze_attack_surface

# Analyze target
analysis = analyze_attack_surface({
    "target_id": "example.com"
})
```

### 3. Identify Test Candidates

```python
from gempur_mcp.tools import identify_test_candidates

# Get recommended tests
candidates = identify_test_candidates({
    "target_id": "example.com",
    "max_candidates": 10
})
```

### 4. Generate Test Plan

```python
from gempur_mcp.tools import generate_test_plan

# Create prioritized plan
plan = generate_test_plan({
    "target_id": "example.com",
    "max_tests": 5
})
```

---

## 📚 Documentation

- [Architecture Overview](docs/architecture.md)
- [Burp MCP Integration](docs/BURP_MCP_INTEGRATION.md)
- [Usage Guide](docs/USAGE.md)
- [Contributing](CONTRIBUTING.md)

---

## 🗂️ Project Structure

```
GempurMCP/
├── mcp/                          # Main MCP server
│   ├── src/
│   │   └── gempur_mcp/
│   │       ├── server.py         # MCP server entry point
│   │       ├── knowledge/        # Knowledge DB & RAG
│   │       ├── reasoning/        # Analysis & prioritization
│   │       ├── targets/          # Target state management
│   │       └── tools/            # MCP tool implementations
│   └── pyproject.toml
├── knowledge-db/                 # Knowledge packs
│   └── packs/
│       └── web-basic/            # Web testing knowledge
├── target-db/                    # Target databases (gitignored)
├── docs/                         # Documentation
└── examples/                     # Usage examples
```

---

## 🔧 Available MCP Tools

### Target Management
- `list_targets` - List all tracked targets
- `get_target_state` - Get detailed target information
- `delete_target` - Remove target and data

### Analysis & Planning
- `import_burp_data` - Import Burp Suite scanner results
- `analyze_attack_surface` - Analyze target characteristics
- `identify_test_candidates` - Get recommended tests (RAG-based)
- `generate_test_plan` - Create prioritized test plan

### Knowledge Query
- `query_knowledge` - Search attack patterns, tests, CVEs

### Validation
- `validate_prerequisites` - Check test prerequisites
- `estimate_impact` - Assess test impact & risk
- `explain_recommendation` - Detailed test explanation

---

## 🧪 Testing

Knowledge database includes:
- **5 Attack Patterns** (XSS, SQLi, CSRF, IDOR, Broken Access Control)
- **5 Test Cases** with prerequisites & validation steps
- **Vector embeddings** for semantic search (FAISS)

### Example Workflow

```python
# 1. Import Burp Suite scan (auto-fetch mode)
import_burp_data(target="example.com")

# 2. Analyze attack surface
analyze_attack_surface(target_id="example.com")

# 3. Get test recommendations
identify_test_candidates(target_id="example.com", max_candidates=10)

# 4. Generate prioritized test plan
generate_test_plan(target_id="example.com", max_tests=5)
```

See [Burp MCP Integration](docs/BURP_MCP_INTEGRATION.md) for detailed usage.

---

## 🤝 Contributing

Contributions welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## 📄 License

MIT License - See [LICENSE](LICENSE) for details

---

## ⚠️ Disclaimer

**For authorized security testing only.** Users are responsible for:
- Obtaining proper authorization before testing
- Compliance with applicable laws and regulations  
- Ethical use of security testing tools

Unauthorized testing of systems you don't own or have permission to test is **illegal**.

---

## 🙏 Acknowledgments

- [Model Context Protocol](https://modelcontextprotocol.io) by Anthropic
- [Burp Suite](https://portswigger.net/burp) by PortSwigger
- Security community for knowledge sharing

---

**Made with ❤️ for ethical security testing**
