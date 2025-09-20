"""Core MCP server implementation for Windows file operations."""

import asyncio
import logging
from typing import Any, Dict, List, Optional, Sequence

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)

from ..utils.safety import SafetyManager
from .tool_registry import ToolRegistry
from ..tools.file_tools import FileTools
from ..tools.directory_tools import DirectoryTools
from ..tools.windows_tools import WindowsTools

logger = logging.getLogger(__name__)


class WindowsFileOperationsMCPServer:
    """Main MCP server class implementing the protocol for Windows file operations."""

    def __init__(self) -> None:
        """Initialize the MCP server."""
        self.server = Server("windows-file-operations-mcp")
        self.safety_manager = SafetyManager()
        self.tool_registry = ToolRegistry(self.safety_manager)
        self._register_all_tools()
        self._setup_handlers()
        logger.info("Windows File Operations MCP Server initialized")

    def _setup_handlers(self) -> None:
        """Set up MCP protocol handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """Handle list_tools requests."""
            logger.debug("Handling list_tools request")
            return self.tool_registry.get_all_tools()

        @self.server.call_tool()
        async def handle_call_tool(
            name: str, arguments: Optional[Dict[str, Any]] = None
        ) -> List[TextContent | ImageContent | EmbeddedResource]:
            """Handle call_tool requests."""
            logger.debug(f"Handling call_tool request: {name} with args: {arguments}")
            
            try:
                result = await self.tool_registry.execute_tool(name, arguments or {})
                return [TextContent(type="text", text=str(result))]
            except Exception as e:
                logger.error(f"Error executing tool {name}: {e}")
                error_result = {
                    "success": False,
                    "error_code": "TOOL_EXECUTION_ERROR",
                    "message": f"Failed to execute tool '{name}': {str(e)}",
                    "details": {
                        "tool_name": name,
                        "arguments": arguments,
                        "error_type": type(e).__name__,
                    }
                }
                return [TextContent(type="text", text=str(error_result))]

    async def start(self, host: str = "localhost", port: int = 8000) -> None:
        """Start the MCP server."""
        logger.info(f"Starting MCP server on {host}:{port}")
        
        # For MCP, we typically use stdio transport
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="windows-file-operations-mcp",
                    server_version="0.1.0",
                    capabilities=self.server.get_capabilities(),
                ),
            )

    async def stop(self) -> None:
        """Stop the MCP server."""
        logger.info("Stopping MCP server")
        # Cleanup operations if needed
        await self.tool_registry.cleanup()

    def get_tool_count(self) -> int:
        """Get the number of registered tools."""
        return len(self.tool_registry.get_all_tools())

    def get_tool_names(self) -> List[str]:
        """Get list of all registered tool names."""
        return [tool.name for tool in self.tool_registry.get_all_tools()]

    def _register_all_tools(self) -> None:
        """Register all available tools."""
        logger.info("Registering all MCP tools...")
        
        # Initialize tool modules
        file_tools = FileTools(self.safety_manager)
        directory_tools = DirectoryTools(self.safety_manager)
        windows_tools = WindowsTools(self.safety_manager)
        
        # Register file operation tools
        file_tool_defs = file_tools.get_tools()
        file_handlers = file_tools.get_handlers()
        for tool_name, tool_def in file_tool_defs.items():
            self.tool_registry.register_tool(tool_def, file_handlers[tool_name])
        
        # Register directory operation tools
        dir_tool_defs = directory_tools.get_tools()
        dir_handlers = directory_tools.get_handlers()
        for tool_name, tool_def in dir_tool_defs.items():
            self.tool_registry.register_tool(tool_def, dir_handlers[tool_name])
        
        # Register Windows-specific and monitoring tools
        win_tool_defs = windows_tools.get_tools()
        win_handlers = windows_tools.get_handlers()
        for tool_name, tool_def in win_tool_defs.items():
            self.tool_registry.register_tool(tool_def, win_handlers[tool_name])
        
        logger.info(f"Registered {self.get_tool_count()} MCP tools")