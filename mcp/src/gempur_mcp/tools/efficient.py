"""
Efficient E2E tool untuk Burp → Gempur workflow.

Tool ini menggabungkan:
1. Import scanner results
2. Extract attack surface
3. Semantic search dengan knowledge DB
4. Return candidates langsung

Eliminasi redundant DB reads!
"""

from typing import Any, Dict
from mcp.server import Server
from mcp.types import Tool, TextContent
from sqlalchemy.orm import Session
import json

from ..config import settings
from ..db_init import populate_target_from_burp
from ..reasoning import AttackSurfaceAnalyzer


async def register_efficient_tools(
    server: Server, 
    analyzer: AttackSurfaceAnalyzer,
    target_db: Any = None
) -> None:
    """Register efficient E2E workflow tools."""
    
    async def _import_and_analyze_e2e(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        EFFICIENT: Import Burp data + Analyze + Get test candidates sekaligus!
        
        Menggabungkan 3 step menjadi 1:
        - import_burp_data()
        - analyze_attack_surface()
        - identify_test_candidates()
        
        Args:
            scanner_results: Burp scanner issues (JSON or dict)
            target_override: Optional target name
            max_candidates: Max test candidates to return
        
        Returns:
            Complete analysis dengan test candidates
        """
        scanner_results_raw = arguments.get("scanner_results")
        target_override = arguments.get("target_override")
        max_candidates = arguments.get("max_candidates", 10)
        
        if not scanner_results_raw:
            return [TextContent(type="text", text="Error: scanner_results required")]
        
        if not target_db:
            return [TextContent(type="text", text="Error: Target database not initialized")]
        
        try:
            # Parse scanner results
            if isinstance(scanner_results_raw, str):
                scanner_results = json.loads(scanner_results_raw)
            else:
                scanner_results = scanner_results_raw
            
            # STEP 1: Import to DB (with scanner metadata)
            populate_target_from_burp(target_db, scanner_results)
            
            # Get target ID
            target_id = target_override
            if not target_id and scanner_results:
                first_issue = scanner_results[0] if isinstance(scanner_results, list) else scanner_results
                http_service = first_issue.get("httpService", {})
                target_id = http_service.get("host", "unknown")
            
            # STEP 2 & 3: Analyze + Get Candidates (in one transaction!)
            attack_surface = await analyzer.analyze_target(target_id)
            candidates = await analyzer.identify_test_candidates(attack_surface)
            
            # Limit candidates
            limited_candidates = candidates[:max_candidates]
            
            # Build comprehensive result
            result = f"""# 🎯 E2E Analysis Complete - {target_id}

## 📊 Import Summary
- **Scanner Issues:** {len(scanner_results) if isinstance(scanner_results, list) else 1}
- **Endpoints Discovered:** {len(attack_surface.endpoints)}
- **Technologies:** {', '.join(attack_surface.technologies) if attack_surface.technologies else 'None'}

## 🔍 Attack Surface
- **Hosts:** {len(attack_surface.hosts)}
- **Auth Mechanisms:** {', '.join(attack_surface.auth_mechanisms) if attack_surface.auth_mechanisms else 'None detected'}
- **Patterns Detected:** {', '.join(attack_surface.patterns_detected) if attack_surface.patterns_detected else 'None'}
- **Parameters:** {len(attack_surface.parameters)}

## 🎲 Test Candidates (Top {len(limited_candidates)}/{len(candidates)})

"""
            
            for i, candidate in enumerate(limited_candidates, 1):
                result += f"""### {i}. {candidate.test_name}
- **Priority:** {candidate.priority}/10 | **Confidence:** {candidate.confidence:.0%}
- **Target:** {candidate.applicable_to}
- **Impact:** {candidate.impact} | **Complexity:** {candidate.complexity}
- **Rationale:** {candidate.rationale}

"""
            
            result += f"""
## 📈 Semantic Search Performance
- **Query Built From:** Scanner issues + Patterns + Technologies
- **Knowledge DB Matches:** {len(candidates)}
- **Vector Store:** Active with {attack_surface.__dict__.get('scanner_metadata', {}).get('issues', []).__len__() if attack_surface.__dict__.get('scanner_metadata') else 0} scanner issues

## ✅ Next Steps
1. Review test candidates above
2. Run `generate_test_plan` untuk organized execution plan
3. Run `explain_recommendation` untuk detail per test

---
*Analysis completed in single transaction - No redundant DB reads!*
*Timestamp: {attack_surface.analysis_timestamp.isoformat()}*
"""
            
            return [TextContent(type="text", text=result)]
            
        except json.JSONDecodeError as e:
            return [TextContent(type="text", text=f"Error: Invalid JSON - {str(e)}")]
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            return [TextContent(
                type="text", 
                text=f"Error in E2E workflow: {str(e)}\\n\\nTraceback:\\n{error_detail}"
            )]
    
    # Register tool
    server.list_tools_handler(
        lambda: [
            Tool(
                name="import_and_analyze_e2e",
                description="""EFFICIENT: Import Burp scanner results, analyze attack surface, 
and get test candidates in ONE operation! Eliminates redundant DB reads.

Use this instead of calling import_burp_data + analyze_attack_surface + identify_test_candidates separately.

This tool:
1. Imports Burp scanner results to database
2. Extracts attack surface characteristics
3. Performs semantic search against knowledge DB
4. Returns prioritized test candidates

Perfect for: Quick Burp-to-Gempur workflow with immediate actionable results.""",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "scanner_results": {
                            "type": ["string", "array", "object"],
                            "description": "Burp Suite scanner results (JSON string, array, or object)"
                        },
                        "target_override": {
                            "type": "string",
                            "description": "Optional: Override target name (default: auto-detect from scanner results)"
                        },
                        "max_candidates": {
                            "type": "integer",
                            "description": "Maximum test candidates to return (default: 10)",
                            "default": 10
                        }
                    },
                    "required": ["scanner_results"]
                }
            )
        ]
    )
    
    server.call_tool_handler(_import_and_analyze_e2e)
