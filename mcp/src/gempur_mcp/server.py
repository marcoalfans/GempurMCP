"""Gempur-MCP Server - Main entry point."""

import asyncio
import logging
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server

from .config import settings
from .db_init import get_or_create_databases
from .reasoning import AttackSurfaceAnalyzer, TestPlanGenerator
from .knowledge.vector_store import VectorStore
from .tools import (
    register_analysis_tools,
    get_analysis_tool_definitions,
    register_planning_tools,
    get_planning_tool_definitions,
    register_query_tools,
    get_query_tool_definitions,
    register_target_tools,
    get_target_tool_definitions,
)

# Setup logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("gempur-mcp")


class GempurMCPServer:
    """Gempur-MCP Server implementation."""

    def __init__(self):
        """Initialize Gempur-MCP server."""
        self.server = Server(settings.mcp_server_name)
        
        # Database connections (placeholder)
        self.knowledge_db: Any = None
        self.target_db: Any = None
        
        # Reasoning components
        self.analyzer: AttackSurfaceAnalyzer | None = None
        self.plan_generator: TestPlanGenerator | None = None
        
        logger.info(
            f"Initializing {settings.mcp_server_name} v{settings.mcp_server_version}"
        )

    async def setup(self) -> None:
        """Setup server components."""
        logger.info("Setting up Gempur-MCP server...")
        
        # Initialize database connections
        logger.info("Initializing databases...")
        self.knowledge_db, self.target_db = get_or_create_databases(
            knowledge_db_path=settings.knowledge_db_path,
            target_db_path=settings.target_db_path
        )
        logger.info("Databases initialized successfully")
        
        # Initialize vector store for semantic search
        logger.info("Loading vector store...")
        vector_index_path = settings.knowledge_db_path.parent / "knowledge_vectors.index"
        vector_store = None
        try:
            import sys
            import io
            # Force UTF-8 for print statements
            if sys.stdout.encoding != 'utf-8':
                sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
            
            vector_store = VectorStore(index_path=vector_index_path)
            logger.info(f"Vector store loaded: {vector_store.get_stats()['total_vectors']} embeddings")
        except Exception as e:
            logger.error(f"Vector store initialization failed: {e}", exc_info=True)
            vector_store = None
        
        # Initialize reasoning components
        self.analyzer = AttackSurfaceAnalyzer(
            knowledge_db=self.knowledge_db,
            target_db=self.target_db,
            vector_store=vector_store,
        )
        self.plan_generator = TestPlanGenerator(analyzer=self.analyzer)
        
        # Register tools
        await self._register_tools()
        
        # Register resources
        await self._register_resources()
        
        logger.info("Gempur-MCP server setup complete")

    async def _register_tools(self) -> None:
        """Register all MCP tools."""
        logger.info("Registering MCP tools...")
        
        # Collect all tool handlers from different modules
        tool_handlers = {}
        
        # Register analysis tools
        analysis_handlers = await register_analysis_tools(self.server, self.analyzer)
        tool_handlers.update(analysis_handlers)
        
        # Register planning tools
        planning_handlers = await register_planning_tools(self.server, self.plan_generator)
        tool_handlers.update(planning_handlers)
        
        # Register query tools
        query_handlers = await register_query_tools(
            self.server,
            knowledge_db=self.knowledge_db,
            target_db=self.target_db,
        )
        tool_handlers.update(query_handlers)
        
        # Register target management tools
        target_handlers = await register_target_tools(
            self.server,
            target_db=self.target_db,
        )
        tool_handlers.update(target_handlers)
        
        # Single dispatcher for all tool calls
        @self.server.call_tool()
        async def handle_tool_call(tool_name: str, arguments: dict[str, Any]) -> list:
            """Dispatch tool calls to appropriate handler."""
            handler = tool_handlers.get(tool_name)
            if handler:
                return await handler(arguments)
            else:
                from mcp.types import TextContent
                return [TextContent(type="text", text=f"Unknown tool: {tool_name}")]
        
        # List all registered tools
        tool_defs = (
            get_analysis_tool_definitions()
            + get_planning_tool_definitions()
            + get_query_tool_definitions()
            + get_target_tool_definitions()
        )
        
        @self.server.list_tools()
        async def list_tools():
            return tool_defs
        
        logger.info(f"Registered {len(tool_defs)} tools")

    async def _register_resources(self) -> None:
        """Register MCP resources."""
        logger.info("Registering MCP resources...")
        
        from mcp.types import Resource, TextContent
        
        @self.server.list_resources()
        async def list_resources():
            """List available resources."""
            return [
                Resource(
                    uri="knowledge://attack-patterns",
                    name="Attack Patterns Database",
                    mimeType="application/json",
                    description="Global attack pattern taxonomy & knowledge",
                ),
                Resource(
                    uri="knowledge://test-cases",
                    name="Test Cases Database",
                    mimeType="application/json",
                    description="Test case templates & methodologies",
                ),
                Resource(
                    uri="knowledge://cve",
                    name="CVE Knowledge Base",
                    mimeType="application/json",
                    description="CVE contextual information & detection methods",
                ),
                Resource(
                    uri="target://current-state",
                    name="Current Target State",
                    mimeType="application/json",
                    description="Current state of active target",
                ),
            ]
        
        @self.server.read_resource()
        async def read_resource(uri: str):
            """Read resource content."""
            if uri == "knowledge://attack-patterns":
                return TextContent(
                    type="text",
                    text="Attack patterns database (not yet populated)",
                )
            elif uri == "knowledge://test-cases":
                return TextContent(
                    type="text",
                    text="Test cases database (not yet populated)",
                )
            elif uri == "knowledge://cve":
                return TextContent(
                    type="text",
                    text="CVE knowledge base (not yet populated)",
                )
            elif uri == "target://current-state":
                return TextContent(
                    type="text",
                    text="Target state (no active target)",
                )
            else:
                raise ValueError(f"Unknown resource: {uri}")
        
        logger.info("Resources registered")

    async def run(self) -> None:
        """Run the MCP server."""
        logger.info("Starting Gempur-MCP server...")
        
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options(),
            )


async def main() -> None:
    """Main entry point."""
    server = GempurMCPServer()
    await server.setup()
    await server.run()


def cli_main() -> None:
    """CLI entry point."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    cli_main()
