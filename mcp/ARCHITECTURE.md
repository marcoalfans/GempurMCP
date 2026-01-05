# Gempur-MCP Architecture

## Overview

Gempur-MCP Core adalah MCP server yang menyediakan knowledge-driven reasoning engine untuk penetration testing.

## Component Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    MCP Client (LLM)                     │
│                 (Claude, GPT, etc.)                     │
└────────────────────┬────────────────────────────────────┘
                     │ MCP Protocol
                     │
┌────────────────────▼────────────────────────────────────┐
│              Gempur-MCP Server                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │           MCP Tools (9 tools)                    │  │
│  │  • analyze_attack_surface                        │  │
│  │  • identify_test_candidates                      │  │
│  │  • explain_recommendation                        │  │
│  │  • generate_test_plan                            │  │
│  │  • validate_prerequisites                        │  │
│  │  • estimate_impact                               │  │
│  │  • query_knowledge                               │  │
│  │  • get_target_state                              │  │
│  │  • search_similar_cases                          │  │
│  └──────────────────────────────────────────────────┘  │
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │         Reasoning Engine                         │  │
│  │  ┌───────────────────────────────────────────┐   │  │
│  │  │   AttackSurfaceAnalyzer                   │   │  │
│  │  │   • Technology detection                  │   │  │
│  │  │   • Pattern recognition                   │   │  │
│  │  │   • Test candidate identification         │   │  │
│  │  │   • Confidence scoring                    │   │  │
│  │  └───────────────────────────────────────────┘   │  │
│  │                                                   │  │
│  │  ┌───────────────────────────────────────────┐   │  │
│  │  │   TestPlanGenerator                       │   │  │
│  │  │   • Test prioritization                   │   │  │
│  │  │   • Phase organization                    │   │  │
│  │  │   • Duration estimation                   │   │  │
│  │  │   • Impact assessment                     │   │  │
│  │  └───────────────────────────────────────────┘   │  │
│  └──────────────────────────────────────────────────┘  │
│                                                          │
│  ┌──────────────────────────────────────────────────┐  │
│  │         Database Layer                           │  │
│  │  ┌──────────────────┐  ┌──────────────────────┐  │  │
│  │  │  Knowledge DB    │  │    Target DB         │  │  │
│  │  │  • Attack        │  │  • Hosts             │  │  │
│  │  │    Patterns      │  │  • Endpoints         │  │  │
│  │  │  • Test Cases    │  │  • Test Results      │  │  │
│  │  │  • CVE Info      │  │  • Recon Sessions    │  │  │
│  │  │  • Heuristics    │  │                      │  │  │
│  │  └──────────────────┘  └──────────────────────┘  │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Attack Surface Analysis

```
LLM Request
    ↓
analyze_attack_surface(target_id)
    ↓
AttackSurfaceAnalyzer
    ↓
Query Target DB (endpoints, hosts, parameters)
    ↓
Extract technologies & patterns
    ↓
Return AttackSurface object
    ↓
Format as markdown
    ↓
Return to LLM
```

### 2. Test Candidate Identification

```
LLM Request
    ↓
identify_test_candidates(target_id)
    ↓
AttackSurfaceAnalyzer.analyze_target()
    ↓
Query Knowledge DB (applicable test cases)
    ↓
Evaluate applicability for each test case
    ↓
Calculate confidence & priority scores
    ↓
Return list of TestCandidate objects
    ↓
Format as markdown
    ↓
Return to LLM
```

### 3. Test Plan Generation

```
LLM Request
    ↓
generate_test_plan(target_id, max_tests)
    ↓
Get test candidates from analyzer
    ↓
TestPlanGenerator.prioritize_candidates()
    ↓
TestPlanGenerator.organize_into_phases()
    ↓
Calculate duration estimates
    ↓
Return TestPlan object
    ↓
Format as markdown with phases
    ↓
Return to LLM
```

## Key Design Patterns

### 1. Separation of Concerns

- **Tools layer**: MCP protocol handling & formatting
- **Reasoning layer**: Business logic & analysis
- **Database layer**: Data persistence & queries

### 2. Stateless Tools

Semua tools stateless - state disimpan di database.

### 3. Read-Only by Default

Server hanya membaca data. Execution dilakukan oleh external tools (Burp MCP, dll).

### 4. Human-In-The-Loop

Semua rekomendasi memerlukan approval. Tidak ada autonomous execution.

### 5. Knowledge-Driven

Keputusan berdasarkan knowledge database, bukan hardcoded logic.

## Extensibility Points

### 1. Adding New Tools

```python
# In tools/custom.py
@server.call_tool()
async def my_custom_tool(arguments: Dict[str, Any]):
    # Implementation
    pass
```

### 2. Adding New Database Models

```python
# In knowledge/models.py or targets/models.py
class MyModel(Base):
    __tablename__ = "my_table"
    # Fields...
```

### 3. Adding New Reasoning Logic

```python
# In reasoning/custom_analyzer.py
class CustomAnalyzer:
    async def analyze(self, data):
        # Custom logic
        pass
```

## Security Considerations

1. **No Autonomous Execution**: Server tidak pernah execute tests secara otomatis
2. **Approval Required**: Semua actions memerlukan human approval
3. **Audit Trail**: Semua operations logged
4. **Scoped Access**: Database access limited per target
5. **Read-Only Operations**: Server hanya read dari target DB

## Performance Considerations

1. **Async Operations**: Semua DB operations async
2. **Query Optimization**: Indexed queries untuk performance
3. **Caching**: Results di-cache untuk reduce DB hits
4. **Pagination**: Large results di-paginate
5. **Resource Limits**: Max recommendations & results limited

## Future Enhancements

1. **Real-time State Updates**: WebSocket untuk real-time updates
2. **Advanced ML**: Machine learning untuk better prioritization
3. **Integration dengan Tool MCP**: Direct integration dengan Burp, Nmap, dll
4. **Collaborative Features**: Multi-user support
5. **Custom Heuristics**: User-defined reasoning rules
