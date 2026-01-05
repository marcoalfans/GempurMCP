"""MCP tools initialization."""

from .analyze import register_analysis_tools, get_analysis_tool_definitions
from .planning import register_planning_tools, get_planning_tool_definitions
from .query import register_query_tools, get_query_tool_definitions
from .targets import register_target_tools, get_target_tool_definitions
from .efficient import register_efficient_tools  # NEW: E2E efficient workflow

__all__ = [
    "register_analysis_tools",
    "get_analysis_tool_definitions",
    "register_planning_tools",
    "get_planning_tool_definitions",
    "register_query_tools",
    "get_query_tool_definitions",
    "register_target_tools",
    "get_target_tool_definitions",
    "register_efficient_tools",  # NEW
]

