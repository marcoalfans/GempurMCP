"""MCP tools untuk target management & data import."""

from typing import Any, Dict
import json
import httpx
from datetime import datetime

from mcp.server import Server
from mcp.types import Tool, TextContent
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from ..config import settings
from ..db_init import populate_target_from_burp
from .db_utils import get_standalone_db_engines, verify_target_exists, get_database_stats


def _get_or_create_db_engine():
    """
    Get or create database engine for standalone tool execution.
    
    This allows tools to work without MCP server running,
    which is essential for Claude Desktop integration.
    
    Returns:
        SQLAlchemy engine connected to targets.db
    """
    _, target_engine = get_standalone_db_engines()
    return target_engine


async def register_target_tools(server: Server, target_db: Any = None) -> None:
    """Register target management tools ke MCP server."""
    
    # Helper function untuk auto-fetch dari Burp Suite MCP
    async def _fetch_from_burp_mcp(
        target: str,
        burp_mcp_url: str = "http://127.0.0.1:9876/mcp/v1"
    ) -> tuple[bool, Any]:
        """
        Auto-fetch scanner issues dari Burp Suite MCP.
        
        Args:
            target: Target hostname untuk difilter
            burp_mcp_url: URL Burp Suite MCP server
        
        Returns:
            (success, data) tuple
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Call Burp Suite MCP tool
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": "get_scanner_issues",
                        "arguments": {
                            "count": 100,
                            "offset": 0
                        }
                    }
                }
                
                response = await client.post(burp_mcp_url, json=payload)
                response.raise_for_status()
                
                result = response.json()
                
                if "error" in result:
                    return False, {"error": f"Burp MCP error: {result['error']}"}
                
                # Parse response
                burp_data = result.get("result", {})
                
                # Extract content from MCP response structure
                if isinstance(burp_data, dict) and "content" in burp_data:
                    content = burp_data["content"]
                    if isinstance(content, list) and len(content) > 0:
                        text_content = content[0].get("text", "[]")
                        scanner_issues = json.loads(text_content)
                    else:
                        scanner_issues = []
                else:
                    scanner_issues = burp_data
                
                # Filter by target hostname
                if target and isinstance(scanner_issues, list):
                    filtered_issues = [
                        issue for issue in scanner_issues
                        if target.lower() in issue.get("httpService", {}).get("host", "").lower()
                    ]
                    return True, filtered_issues
                
                return True, scanner_issues
                
        except httpx.ConnectError:
            return False, {
                "error": "CONNECTION_FAILED",
                "message": f"Cannot connect to Burp Suite MCP at {burp_mcp_url}",
                "suggestions": [
                    "Ensure Burp Suite is running",
                    "Verify Burp Suite MCP extension is enabled",
                    "Check the MCP server URL is correct",
                    "Default URL: http://127.0.0.1:9876/mcp/v1"
                ]
            }
        except httpx.TimeoutException:
            return False, {
                "error": "TIMEOUT",
                "message": "Burp Suite MCP request timed out",
                "suggestions": [
                    "Burp Suite may be processing large results",
                    "Try reducing the count parameter",
                    "Check Burp Suite responsiveness"
                ]
            }
        except json.JSONDecodeError as e:
            return False, {
                "error": "INVALID_RESPONSE",
                "message": f"Invalid JSON response from Burp Suite MCP: {str(e)}",
            }
        except Exception as e:
            return False, {
                "error": "UNKNOWN_ERROR",
                "message": f"Unexpected error fetching from Burp MCP: {str(e)}",
            }
    
    # Internal tool implementations
    async def _import_burp_data(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Import Burp Suite scanner results directly to targets database.
        Supports both auto-fetch mode and manual input mode.
        
        Args:
            target: Target hostname for auto-fetch (e.g., 'rdms.ptsmi.co.id')
            scanner_results: Manual scanner results (JSON string/dict/array) - optional
            burp_mcp_url: Burp Suite MCP server URL (default: http://127.0.0.1:9876/mcp/v1)
            target_override: Optional target name for display
        
        Returns:
            Import status and comprehensive summary
        """
        target = arguments.get("target")
        scanner_results_raw = arguments.get("scanner_results")
        burp_mcp_url = arguments.get("burp_mcp_url", "http://127.0.0.1:9876/mcp/v1")
        target_override = arguments.get("target_override")
        
        scanner_results = None
        auto_fetched = False
        
        # Mode 1: Auto-fetch from Burp Suite MCP
        if target and not scanner_results_raw:
            success, data = await _fetch_from_burp_mcp(target, burp_mcp_url)
            
            if not success:
                # Return detailed error
                error_info = data
                error_msg = f"""# ❌ Burp Suite MCP Auto-Fetch Failed

## Error: {error_info.get('error', 'UNKNOWN')}

{error_info.get('message', 'Unknown error occurred')}

## Troubleshooting Steps:
"""
                for suggestion in error_info.get('suggestions', []):
                    error_msg += f"- {suggestion}\n"
                
                error_msg += f"""
## Alternative: Manual Import Mode
If Burp Suite MCP is not available, you can manually provide scanner results:

```python
import_burp_data(
    scanner_results=[...],  # Burp scanner issues array
    target_override="{target}"
)
```

See documentation: docs/BURP_MCP_INTEGRATION.md
"""
                return [TextContent(type="text", text=error_msg)]
            
            scanner_results = data
            auto_fetched = True
            
            if not scanner_results or len(scanner_results) == 0:
                return [TextContent(type="text", text=f"""# ⚠️ No Scanner Issues Found

Auto-fetch from Burp Suite MCP succeeded, but no scanner issues found for target: **{target}**

## Possible Reasons:
- No scan has been performed on this target yet
- Scanner issues were not captured by Burp Suite
- Target hostname doesn't match (check exact hostname)

## Next Steps:
1. Perform active/passive scan in Burp Suite
2. Verify target hostname matches exactly
3. Check Burp Suite scanner results manually
""")]
        
        # Mode 2: Manual input
        elif scanner_results_raw:
            try:
                if isinstance(scanner_results_raw, str):
                    scanner_results = json.loads(scanner_results_raw)
                else:
                    scanner_results = scanner_results_raw
            except json.JSONDecodeError as e:
                return [TextContent(type="text", text=f"""# ❌ Invalid Input Format

**Error:** Invalid JSON format - {str(e)}

**Expected format:** Array of Burp scanner issues or valid JSON string

**Example:**
```json
[
  {{
    "issueType": "...",
    "severity": "...",
    "httpService": {{"host": "example.com", "port": 443, "protocol": "https"}},
    ...
  }}
]
```
""")]
        else:
            return [TextContent(type="text", text="""# ❌ Missing Required Parameter

You must provide either:

1. **Auto-fetch mode (recommended):**
   ```python
   import_burp_data(target="example.com")
   ```

2. **Manual input mode:**
   ```python
   import_burp_data(scanner_results=[...])
   ```

## Documentation
See: docs/BURP_MCP_INTEGRATION.md for detailed usage
""")]
        
        # Validate database - Use standalone mode if server not running
        db_engine = target_db if target_db else _get_or_create_db_engine()
        
        # Import to database
        try:
            populate_target_from_burp(db_engine, scanner_results)
            
            # VERIFY data was actually written
            from ..targets.models import Target, Host, Endpoint
            
            with Session(db_engine) as session:
                target_obj = session.query(Target).filter_by(target_id=target_name).first()
                if not target_obj:
                    return [TextContent(type="text", text=f"""# ❌ Import Failed - Data Not Saved

**Critical Error:** Data was not written to database.

**Database Path:** {settings.target_db_path}

**Debug Steps:**
1. Check database file permissions
2. Verify disk space available
3. Check logs for detailed errors
""")] 
                
                host_count = session.query(Host).filter_by(target_id=target_name).count()
                endpoint_count = session.query(Endpoint).filter_by(target_id=target_name).count()
            
            # Extract summary
            num_issues = len(scanner_results) if isinstance(scanner_results, list) else 1
            
            # Determine target name
            target_name = target_override or target
            if not target_name and scanner_results:
                first_issue = scanner_results[0] if isinstance(scanner_results, list) else scanner_results
                http_service = first_issue.get("httpService", {})
                target_name = http_service.get("host", "unknown")
            
            # Count severity breakdown
            severity_counts = {}
            if isinstance(scanner_results, list):
                for issue in scanner_results:
                    severity = issue.get("severity", "Unknown")
                    severity_counts[severity] = severity_counts.get(severity, 0) + 1
            
            severity_summary = "\n".join([
                f"- **{severity}**: {count} issue(s)"
                for severity, count in sorted(severity_counts.items(), reverse=True)
            ])
            
            mode_indicator = "🔄 Auto-fetched from Burp Suite MCP" if auto_fetched else "📥 Manually imported"
            mode_info = "(Server mode)" if target_db else "(Standalone mode)"
            
            result = f"""# ✅ Burp Suite Data Import Complete

{mode_indicator} {mode_info}

## Summary
- **Target:** {target_name}
- **Scanner Issues Processed:** {num_issues}
- **Database:** `{settings.target_db_path}`
- **Timestamp:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Data Verification ✅
- **Targets in DB:** 1
- **Hosts Discovered:** {host_count}
- **Endpoints Added:** {endpoint_count}

## Severity Breakdown
{severity_summary if severity_summary else "- No severity data available"}

## Next Steps
1. **Analyze Attack Surface:**
   ```python
   analyze_attack_surface(target_id="{target_name}")
   ```

2. **Identify Test Candidates:**
   ```python
   identify_test_candidates(target_id="{target_name}")
   ```

3. **Generate Test Plan:**
   ```python
   generate_test_plan(target_id="{target_name}")
   ```

## Verify Database
Run this command to verify data persistence:
```bash
python check_targets_db.py
```

---
*Data saved and verified in: `{settings.target_db_path}`*
"""
            return [TextContent(type="text", text=result)]
            
        except Exception as e:
            return [TextContent(type="text", text=f"""# ❌ Import Failed

**Error during database import:** {str(e)}

**Debug Information:**
- Database path: {settings.target_db_path}
- Number of issues: {num_issues if 'num_issues' in locals() else 'unknown'}

**Suggestions:**
- Check database file permissions
- Verify database schema is initialized
- Check logs for detailed error trace
""")]
    
    async def _list_targets(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        List all targets in the database.
        
        Args:
            status: Filter by status (active/inactive/all, default: all)
        
        Returns:
            List of targets with summary
        """
        from ..targets.models import Target
        
        status_filter = arguments.get("status", "all")
        
        # Use standalone mode if server not running
        db_engine = target_db if target_db else _get_or_create_db_engine()
        
        try:
            with Session(db_engine) as session:
                query = session.query(Target)
                
                if status_filter != "all":
                    query = query.filter(Target.status == status_filter)
                
                targets = query.all()
                
                if not targets:
                    return [TextContent(type="text", text="No targets found in database.")]
                
                result = f"# Targets in Database\n\nFound {len(targets)} target(s):\n\n"
                
                for target in targets:
                    # Count hosts and endpoints
                    num_hosts = len(target.hosts) if target.hosts else 0
                    num_endpoints = len(target.endpoints) if target.endpoints else 0
                    
                    result += f"""## {target.target_id}
- **Name:** {target.name}
- **Type:** {target.engagement_type}
- **Status:** {target.status}
- **Hosts:** {num_hosts}
- **Endpoints:** {num_endpoints}
- **Created:** {target.created_at.strftime('%Y-%m-%d %H:%M')}
- **Updated:** {target.updated_at.strftime('%Y-%m-%d %H:%M')}

"""
                
                return [TextContent(type="text", text=result)]
        except Exception as e:
            return [TextContent(type="text", text=f"Error listing targets: {str(e)}")]
    
    async def _delete_target(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Delete a target and all its associated data.
        
        Args:
            target_id: Target identifier to delete
            confirm: Must be True to confirm deletion
        
        Returns:
            Deletion status
        """
        from ..targets.models import Target, Host, Endpoint
        
        target_id = arguments.get("target_id")
        confirm = arguments.get("confirm", False)
        
        if not target_id:
            return [TextContent(type="text", text="Error: target_id required")]
        
        if not confirm:
            return [TextContent(type="text", text=f"Error: Set confirm=true to delete target '{target_id}'")]
        
        # Use standalone mode if server not running
        db_engine = target_db if target_db else _get_or_create_db_engine()
        
        try:
            with Session(db_engine) as session:
                target = session.query(Target).filter(Target.target_id == target_id).first()
                
                if not target:
                    return [TextContent(type="text", text=f"Error: Target '{target_id}' not found")]
                
                # Delete associated data
                session.query(Endpoint).filter(Endpoint.target_id == target_id).delete()
                session.query(Host).filter(Host.target_id == target_id).delete()
                session.delete(target)
                session.commit()
                
                result = f"""# Target Deleted

Successfully deleted target: **{target_id}**

All associated hosts and endpoints have been removed.
"""
                return [TextContent(type="text", text=result)]
        except Exception as e:
            return [TextContent(type="text", text=f"Error deleting target: {str(e)}")]
    
    # Return the tool handlers for external dispatcher
    return {
        "import_burp_data": _import_burp_data,
        "list_targets": _list_targets,
        "delete_target": _delete_target,
    }


def get_target_tool_definitions() -> list[Tool]:
    """Get tool definitions untuk target management tools."""
    return [
        Tool(
            name="import_burp_data",
            description=(
                "Import Burp Suite scanner results to Gempur database. "
                "Supports auto-fetch from Burp Suite MCP or manual input. "
                "Simply provide target hostname for automatic retrieval."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": (
                            "Target hostname for auto-fetch mode (e.g., 'rdms.ptsmi.co.id'). "
                            "Tool will automatically fetch scanner issues from Burp Suite MCP."
                        ),
                    },
                    "scanner_results": {
                        "type": ["string", "object", "array"],
                        "description": (
                            "Manual input mode: Burp scanner results (JSON string or object). "
                            "Only needed if auto-fetch is not available."
                        ),
                    },
                    "burp_mcp_url": {
                        "type": "string",
                        "description": "Burp Suite MCP server URL (default: http://127.0.0.1:9876/mcp/v1)",
                        "default": "http://127.0.0.1:9876/mcp/v1",
                    },
                    "target_override": {
                        "type": "string",
                        "description": "Optional target name for display purposes",
                    },
                },
                # No required fields - either target OR scanner_results should be provided
            },
        ),
        Tool(
            name="list_targets",
            description="List all targets in the database",
            inputSchema={
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["active", "inactive", "all"],
                        "description": "Filter by status",
                        "default": "all",
                    },
                },
            },
        ),
        Tool(
            name="delete_target",
            description="Delete a target and all its associated data (requires confirmation)",
            inputSchema={
                "type": "object",
                "properties": {
                    "target_id": {
                        "type": "string",
                        "description": "Target identifier to delete",
                    },
                    "confirm": {
                        "type": "boolean",
                        "description": "Must be true to confirm deletion",
                        "default": False,
                    },
                },
                "required": ["target_id", "confirm"],
            },
        ),
    ]
