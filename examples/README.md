# Examples

This directory contains usage examples and integration guides for Gempur-MCP.

## Quick Start Examples

### 1. Basic Burp Integration

```python
from gempur_mcp.tools.targets import import_burp_data
from gempur_mcp.tools.analyze import analyze_attack_surface
from gempur_mcp.tools.planning import identify_test_candidates, generate_test_plan

# Step 1: Import Burp scanner results
burp_data = [
    {
        "httpService": {"host": "example.com", "port": 443, "secure": True},
        "name": "TLS cookie without secure flag set",
        "severity": "Low",
        "confidence": "Certain",
        "detail": "Cookie session lacks Secure flag"
    }
]

result = import_burp_data({"scanner_results": burp_data})
print(f"Imported: {result}")

# Step 2: Analyze attack surface
analysis = analyze_attack_surface({"target_id": "example.com"})
print(f"Technologies: {analysis['technologies']}")

# Step 3: Get test recommendations
candidates = identify_test_candidates({
    "target_id": "example.com",
    "max_candidates": 10
})
print(f"Found {len(candidates['candidates'])} relevant tests")

# Step 4: Generate test plan
plan = generate_test_plan({
    "target_id": "example.com",
    "max_tests": 5
})
print(f"Test plan: {plan['plan_summary']}")
```

### 2. Knowledge Query

```python
from gempur_mcp.tools.query import query_knowledge

# Search for relevant attack patterns
results = query_knowledge({
    "query": "SQL injection in login forms",
    "type": "patterns",
    "max_results": 5
})

for pattern in results['results']:
    print(f"- {pattern['name']}: {pattern['description']}")
```

### 3. Test Validation

```python
from gempur_mcp.tools.planning import validate_prerequisites, estimate_impact

# Check if prerequisites are met
validation = validate_prerequisites({
    "test_id": "sqli-query-params",
    "target_id": "example.com"
})
print(f"Prerequisites met: {validation['all_met']}")

# Estimate test impact
impact = estimate_impact({
    "test_id": "sqli-query-params",
    "impact_level": "medium",
    "complexity": "low"
})
print(f"Risk level: {impact['risk_level']}")
```

## Integration Patterns

### Claude Desktop Integration

Configure `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "gempur-mcp": {
      "command": "python",
      "args": ["-m", "gempur_mcp.server"],
      "cwd": "/absolute/path/to/GempurMCP/mcp/src",
      "env": {
        "PYTHONPATH": "/absolute/path/to/GempurMCP/mcp/src"
      }
    }
  }
}
```

Then interact naturally:
```
You: Import these Burp findings and analyze the attack surface
[paste Burp JSON]

Claude: I'll import the Burp scanner results and analyze the target...
[uses gempur-mcp tools]
```

### VS Code Integration

Use Copilot with MCP support to:
1. Import scanner results
2. Get test recommendations
3. Explain attack patterns
4. Generate test plans

## Best Practices

1. **Always initialize knowledge database first**
   ```bash
   python -m gempur_mcp.cli init-knowledge --pack web-basic
   ```

2. **Import fresh scanner data for accurate recommendations**
   - Export Burp findings as JSON
   - Use recent scan results
   - Include all severity levels

3. **Review recommendations before testing**
   - Check prerequisites
   - Validate target authorization
   - Assess impact and risk

4. **Keep target data organized**
   - One target per `target_id`
   - Clear naming conventions
   - Regular cleanup of old data

## Contributing Examples

Have a useful integration or workflow? Please contribute:

1. Create example file in this directory
2. Document prerequisites and setup
3. Include expected output
4. Submit pull request

See [CONTRIBUTING.md](../CONTRIBUTING.md) for guidelines.
