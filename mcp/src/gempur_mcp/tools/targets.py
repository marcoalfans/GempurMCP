"""MCP tools untuk target management & data import."""

from typing import Any, Dict
import json

from mcp.server import Server
from mcp.types import Tool, TextContent
from sqlalchemy.orm import Session

from ..config import settings
from ..db_init import populate_target_from_burp


async def register_target_tools(server: Server, target_db: Any = None) -> None:
    """Register target management tools ke MCP server."""
    
    # Internal tool implementations
    async def _import_burp_data(arguments: Dict[str, Any]) -> list[TextContent]:
        """
        Import Burp Suite scanner results directly to targets database.
        
        Args:
            scanner_results: JSON string or dict containing Burp scanner issues
            target_override: Optional target name to use instead of auto-detection
        
        Returns:
            Import status and summary
        """
        scanner_results_raw = arguments.get("scanner_results")
        target_override = arguments.get("target_override")
        
        if not scanner_results_raw:
            return [TextContent(type="text", text="Error: scanner_results required")]
        
        try:
            # Parse scanner results if string
            if isinstance(scanner_results_raw, str):
                scanner_results = json.loads(scanner_results_raw)
            else:
                scanner_results = scanner_results_raw
            
            if not target_db:
                return [TextContent(type="text", text="Error: Target database not initialized")]
            
            # Populate database
            populate_target_from_burp(target_db, scanner_results)
            
            # Extract summary
            num_issues = len(scanner_results) if isinstance(scanner_results, list) else 1
            
            # Try to get target name
            target_name = target_override
            if not target_name and scanner_results:
                first_issue = scanner_results[0] if isinstance(scanner_results, list) else scanner_results
                http_service = first_issue.get("httpService", {})
                target_name = http_service.get("host", "unknown")
            
            result = f"""# Burp Suite Data Import Complete

## Summary
- **Target:** {target_name}
- **Scanner Issues Processed:** {num_issues}
- **Status:** ✓ Successfully imported to targets.db

## Next Steps
1. Run `analyze_attack_surface` to analyze the imported target
2. Run `identify_test_candidates` to get test recommendations
3. Run `generate_test_plan` to create execution plan

## Data Location
Target data saved to: `{settings.target_db_path}`

---
*Import timestamp: {__import__('datetime').datetime.now().isoformat()}*
"""
            return [TextContent(type="text", text=result)]
        except json.JSONDecodeError as e:
            return [TextContent(type="text", text=f"Error: Invalid JSON format - {str(e)}")]
        except Exception as e:
            return [TextContent(type="text", text=f"Error importing Burp data: {str(e)}")]
    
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
        
        if not target_db:
            return [TextContent(type="text", text="Error: Target database not initialized")]
        
        try:
            with Session(target_db) as session:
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
        
        if not target_db:
            return [TextContent(type="text", text="Error: Target database not initialized")]
        
        try:
            with Session(target_db) as session:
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
            description="Import Burp Suite scanner results directly to targets database",
            inputSchema={
                "type": "object",
                "properties": {
                    "scanner_results": {
                        "type": ["string", "object", "array"],
                        "description": "Burp scanner results (JSON string or object)",
                    },
                    "target_override": {
                        "type": "string",
                        "description": "Optional target name override",
                    },
                },
                "required": ["scanner_results"],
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
