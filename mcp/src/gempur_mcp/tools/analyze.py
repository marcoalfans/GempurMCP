"""MCP tools untuk analysis."""

from typing import Any, Dict

from mcp.server import Server
from mcp.types import Tool, TextContent

from ..reasoning import AttackSurfaceAnalyzer, TestCandidate
from ..config import settings
from .db_utils import get_standalone_db_engines, verify_target_exists


async def register_analysis_tools(server: Server, analyzer: AttackSurfaceAnalyzer) -> None:
    """Register analysis tools ke MCP server."""
    
    # Internal tool implementations
    async def _analyze_attack_surface(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Analisis attack surface untuk target.
        
        Args:
            target_id: Target identifier untuk dianalisis
        
        Returns:
            Attack surface analysis results
        """
        target_id = arguments.get("target_id")
        if not target_id:
            return [TextContent(type="text", text="Error: target_id required")]
        
        try:
            # Use standalone mode if analyzer not initialized
            if not analyzer:
                knowledge_db, target_db = get_standalone_db_engines()
                
                # Verify target exists
                if not verify_target_exists(target_id, target_db):
                    return [TextContent(type="text", text=f"""# ⚠️ Target Not Found

**Target ID:** {target_id}

**Error:** Target does not exist in database.

## Troubleshooting:
1. Import target data first using `import_burp_data()`
2. List available targets using `list_targets()`
3. Verify target_id spelling

## Available Commands:
```python
# Import from Burp Suite
import_burp_data(scanner_results=[...], target_override="{target_id}")

# List targets
list_targets()
```
""")]
                
                temp_analyzer = AttackSurfaceAnalyzer(
                    knowledge_db=knowledge_db,
                    target_db=target_db,
                    vector_store=None
                )
                attack_surface = await temp_analyzer.analyze_target(target_id)
            else:
                attack_surface = await analyzer.analyze_target(target_id)
            
            result = f"""# Attack Surface Analysis - {attack_surface.target_id}

## Summary
- **Endpoints:** {len(attack_surface.endpoints)}
- **Hosts:** {len(attack_surface.hosts)}
- **Technologies:** {len(attack_surface.technologies)}
- **Auth Mechanisms:** {len(attack_surface.auth_mechanisms)}
- **Parameters:** {len(attack_surface.parameters)}

## Technologies Detected
{', '.join(attack_surface.technologies) if attack_surface.technologies else 'None detected'}

## Authentication
{', '.join(attack_surface.auth_mechanisms) if attack_surface.auth_mechanisms else 'No authentication detected'}

## Patterns Detected
{chr(10).join(f'- {p}' for p in attack_surface.patterns_detected) if attack_surface.patterns_detected else '- No patterns detected'}

## Analysis Timestamp
{attack_surface.analysis_timestamp.isoformat()}
"""
            return [TextContent(type="text", text=result)]
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            return [TextContent(type="text", text=f"Error analyzing attack surface: {str(e)}\n\nTraceback:\n{error_detail}")]

    async def _identify_test_candidates(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Identifikasi kandidat test untuk target.
        
        Args:
            target_id: Target identifier
            max_candidates: Maximum jumlah kandidat (default: 10)
        
        Returns:
            List of test candidates
        """
        target_id = arguments.get("target_id")
        max_candidates = arguments.get("max_candidates", settings.max_recommendations)
        
        if not target_id:
            return [TextContent(type="text", text="Error: target_id required")]
        
        try:
            # Analyze attack surface first
            if not analyzer:
                knowledge_db, target_db = get_standalone_db_engines()
                
                # Verify target exists
                if not verify_target_exists(target_id, target_db):
                    return [TextContent(type="text", text=f"Error: Target '{target_id}' not found in database. Import data first.")]
                
                temp_analyzer = AttackSurfaceAnalyzer(
                    knowledge_db=knowledge_db,
                    target_db=target_db,
                    vector_store=None
                )
                attack_surface = await temp_analyzer.analyze_target(target_id)
            else:
                attack_surface = await analyzer.analyze_target(target_id)
            
            # Identify candidates
            candidates = await analyzer.identify_test_candidates(attack_surface)
            
            # Limit results
            limited = candidates[:max_candidates]
            
            result = f"""# Test Candidates - {target_id}

Found {len(candidates)} potential tests, showing top {len(limited)}:

"""
            for i, candidate in enumerate(limited, 1):
                result += f"""
## {i}. {candidate.test_name}
- **Priority:** {candidate.priority}/10
- **Confidence:** {candidate.confidence:.0%}
- **Impact:** {candidate.impact}
- **Complexity:** {candidate.complexity}
- **Target:** {candidate.applicable_to}
- **Rationale:** {candidate.rationale}

"""
            return [TextContent(type="text", text=result)]
        except Exception as e:
            return [TextContent(type="text", text=f"Error identifying candidates: {str(e)}")]

    async def _explain_recommendation(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Jelaskan rekomendasi test secara detail.
        
        Args:
            test_id: Test identifier
            target_id: Target identifier
            applicable_to: URL/host dimana test applicable
        
        Returns:
            Detailed explanation
        """
        test_id = arguments.get("test_id")
        target_id = arguments.get("target_id")
        applicable_to = arguments.get("applicable_to", "")
        
        if not test_id:
            return [TextContent(type="text", text="Error: test_id required")]
        
        try:
            # Create dummy candidate for explanation
            # TODO: Get actual candidate from storage
            candidate = TestCandidate(
                test_id=test_id,
                test_name="Test Name",
                pattern_id="pattern_001",
                applicable_to=applicable_to,
                rationale="Based on detected patterns",
                confidence=0.85,
                priority=8,
                prerequisites=[],
                complexity="medium",
                impact="high",
            )
            
            explanation = await analyzer.explain_recommendation(candidate)
            return [TextContent(type="text", text=explanation)]
        except Exception as e:
            return [TextContent(type="text", text=f"Error generating explanation: {str(e)}")]
    
    # Return the tool handlers for external dispatcher
    return {
        "analyze_attack_surface": _analyze_attack_surface,
        "identify_test_candidates": _identify_test_candidates,
        "explain_recommendation": _explain_recommendation,
    }


def get_analysis_tool_definitions() -> list[Tool]:
    """Get tool definitions untuk analysis tools."""
    return [
        Tool(
            name="analyze_attack_surface",
            description="Analisis attack surface untuk target dan identifikasi characteristics",
            inputSchema={
                "type": "object",
                "properties": {
                    "target_id": {
                        "type": "string",
                        "description": "Target identifier untuk dianalisis",
                    }
                },
                "required": ["target_id"],
            },
        ),
        Tool(
            name="identify_test_candidates",
            description="Identifikasi kandidat test berdasarkan attack surface analysis",
            inputSchema={
                "type": "object",
                "properties": {
                    "target_id": {
                        "type": "string",
                        "description": "Target identifier",
                    },
                    "max_candidates": {
                        "type": "integer",
                        "description": "Maximum jumlah kandidat (default: 10)",
                        "default": 10,
                    },
                },
                "required": ["target_id"],
            },
        ),
        Tool(
            name="explain_recommendation",
            description="Generate penjelasan detail untuk rekomendasi test",
            inputSchema={
                "type": "object",
                "properties": {
                    "test_id": {
                        "type": "string",
                        "description": "Test identifier",
                    },
                    "target_id": {
                        "type": "string",
                        "description": "Target identifier",
                    },
                    "applicable_to": {
                        "type": "string",
                        "description": "URL/host dimana test applicable",
                    },
                },
                "required": ["test_id"],
            },
        ),
    ]
