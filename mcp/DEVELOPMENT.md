# Development Guide - Gempur-MCP

## Setup Development Environment

### 1. Clone & Install

```bash
cd d:\Project\GempurMCP\mcp
pip install -e ".[dev]"
```

### 2. Setup Pre-commit Hooks (Optional)

```bash
pip install pre-commit
pre-commit install
```

## Project Structure

```
mcp/
├── src/gempur_mcp/          # Source code
│   ├── __init__.py
│   ├── server.py            # MCP server entry point
│   ├── config.py            # Configuration
│   ├── reasoning/           # Reasoning engine
│   │   ├── analyzer.py      # Attack surface analyzer
│   │   └── prioritizer.py   # Test plan generator
│   ├── knowledge/           # Knowledge DB
│   │   └── models.py
│   ├── targets/             # Target DB
│   │   └── models.py
│   └── tools/               # MCP tools
│       ├── analyze.py
│       ├── planning.py
│       └── query.py
├── tests/                   # Test files
├── pyproject.toml          # Project config
├── README.md
├── QUICKSTART.md
└── ARCHITECTURE.md
```

## Development Workflow

### 1. Adding a New Tool

Create in `src/gempur_mcp/tools/`:

```python
# tools/my_tool.py
from typing import Any, Dict
from mcp.server import Server
from mcp.types import Tool, TextContent

async def register_my_tools(server: Server) -> None:
    @server.call_tool()
    async def my_tool(arguments: Dict[str, Any]) -> list[TextContent]:
        # Implementation
        return [TextContent(type="text", text="Result")]

def get_my_tool_definitions() -> list[Tool]:
    return [
        Tool(
            name="my_tool",
            description="What it does",
            inputSchema={
                "type": "object",
                "properties": {
                    "param": {"type": "string"}
                },
                "required": ["param"],
            },
        )
    ]
```

Register in `server.py`:

```python
from .tools.my_tool import register_my_tools, get_my_tool_definitions

# In _register_tools():
await register_my_tools(self.server)

# In list_tools():
tool_defs = (
    # ... existing
    + get_my_tool_definitions()
)
```

### 2. Adding Database Models

In `knowledge/models.py` or `targets/models.py`:

```python
class MyModel(Base):
    __tablename__ = "my_table"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

### 3. Adding Reasoning Logic

In `reasoning/`:

```python
# reasoning/my_analyzer.py
class MyAnalyzer:
    def __init__(self, db):
        self.db = db
    
    async def analyze(self, data):
        # Logic here
        return result
```

Use in tools or server.

## Testing

### Run All Tests

```bash
pytest
```

### Run Specific Test

```bash
pytest tests/test_analyzer.py
```

### With Coverage

```bash
pytest --cov=gempur_mcp --cov-report=html
```

### Writing Tests

```python
# tests/test_my_feature.py
import pytest
from gempur_mcp.reasoning import MyAnalyzer

@pytest.mark.asyncio
async def test_my_analyzer():
    analyzer = MyAnalyzer(db=None)
    result = await analyzer.analyze({"test": "data"})
    assert result is not None
```

## Code Quality

### Formatting

```bash
black src/
```

### Linting

```bash
ruff check src/
ruff check src/ --fix  # Auto-fix
```

### Type Checking

```bash
mypy src/
```

## Debugging

### Local Testing

```python
# test_local.py
import asyncio
from gempur_mcp.server import GempurMCPServer

async def test():
    server = GempurMCPServer()
    await server.setup()
    # Test your code
    
asyncio.run(test())
```

### With MCP Inspector

```bash
mcp-inspector python -m gempur_mcp.server
```

Browser akan terbuka dengan UI untuk test tools.

### Logging

Set log level di `.env`:

```env
LOG_LEVEL=DEBUG
```

Atau programmatically:

```python
import logging
logging.getLogger("gempur-mcp").setLevel(logging.DEBUG)
```

## Database Development

### Creating Schemas

```bash
# TODO: Add migration tools
```

### Seeding Test Data

```python
# scripts/seed_knowledge.py
async def seed_knowledge_db():
    # Add test attack patterns
    # Add test cases
    # etc.
```

## Documentation

### Docstrings

Use Google-style docstrings:

```python
def my_function(param1: str, param2: int) -> bool:
    """
    Short description.
    
    Longer description if needed.
    
    Args:
        param1: Description of param1
        param2: Description of param2
        
    Returns:
        Description of return value
        
    Raises:
        ValueError: When something is wrong
    """
    pass
```

### Updating Docs

Update relevant files:
- `README.md` - Overview
- `QUICKSTART.md` - Usage
- `ARCHITECTURE.md` - Architecture
- `DEVELOPMENT.md` - This file

## Release Process

### 1. Version Bump

Update version in:
- `pyproject.toml`
- `src/gempur_mcp/__init__.py`
- `.env.example`

### 2. Update Changelog

Document changes in `CHANGELOG.md`.

### 3. Test

```bash
pytest
black src/
ruff check src/
mypy src/
```

### 4. Build

```bash
pip install build
python -m build
```

### 5. Tag

```bash
git tag v0.1.0
git push --tags
```

## Common Tasks

### Add New Attack Pattern to Knowledge DB

```python
pattern = AttackPattern(
    pattern_id="sqli_001",
    name="SQL Injection",
    category="injection",
    description="...",
    required_conditions={"has_database": True},
    complexity="medium",
    impact="high",
)
```

### Add New Test Case

```python
test = TestCase(
    test_id="test_sqli_001",
    name="Basic SQL Injection Test",
    pattern_id="sqli_001",
    description="...",
    objective="...",
    applies_when={"has_parameter": True},
    method="manual",
)
```

## Troubleshooting

### Import Errors

```bash
pip install -e .
```

### Database Errors

Check paths in `.env` and ensure directories exist.

### MCP Protocol Errors

Check server logs and ensure proper JSON-RPC format.

## Contributing

See `CONTRIBUTING.md` in root directory.

## Resources

- MCP Documentation: https://modelcontextprotocol.io/
- SQLAlchemy: https://www.sqlalchemy.org/
- Pydantic: https://docs.pydantic.dev/
