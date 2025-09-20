"""Core MCP server implementation for Windows file operations."""

import asyncio
import logging
import time
from datetime import datetime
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
from ..tools.async_tools import AsyncTools
from ..models.data_models import ErrorCodes, ConcurrencyConfig

logger = logging.getLogger(__name__)


class WindowsFileOperationsMCPServer:
    """Main MCP server class implementing the protocol for Windows file operations."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """Initialize the MCP server.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.server = Server("windows-file-operations-mcp")
        self.safety_manager = SafetyManager(
            strict_mode=self.config.get("strict_mode", True)
        )
        self.tool_registry = ToolRegistry(self.safety_manager)
        
        # 初始化并发配置
        concurrency_config = ConcurrencyConfig(
            max_concurrent_operations=self.config.get("max_concurrent_operations", 5),
            max_concurrent_file_operations=self.config.get("max_concurrent_file_operations", 3),
            chunk_size=self.config.get("chunk_size", 64 * 1024),
            timeout_seconds=self.config.get("timeout_seconds", 300)
        )
        
        # 初始化异步工具（在注册工具之前）
        self.async_tools = AsyncTools(self.safety_manager, concurrency_config)
        
        self.startup_time = datetime.now()
        self.request_count = 0
        self.error_count = 0
        self.last_activity = datetime.now()
        
        # Performance metrics
        self.performance_metrics = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "average_response_time": 0.0,
            "total_response_time": 0.0,
            "uptime_seconds": 0
        }
        
        self._register_all_tools()
        self._setup_handlers()
        logger.info("Windows File Operations MCP Server initialized")

    def _setup_handlers(self) -> None:
        """Set up MCP protocol handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """Handle list_tools requests."""
            logger.debug("Handling list_tools request")
            self._update_activity()
            return self.tool_registry.get_all_tools()

        @self.server.call_tool()
        async def handle_call_tool(
            name: str, arguments: Optional[Dict[str, Any]] = None
        ) -> List[TextContent | ImageContent | EmbeddedResource]:
            """Handle call_tool requests."""
            start_time = time.time()
            self.request_count += 1
            self.performance_metrics["total_requests"] += 1
            self._update_activity()
            
            logger.info(f"Handling call_tool request: {name} with args: {arguments}")
            
            try:
                # Execute tool through registry
                result = await self.tool_registry.execute_tool(name, arguments or {})
                
                # Update performance metrics
                response_time = time.time() - start_time
                self._update_performance_metrics(response_time, success=result.get("success", False))
                
                # Format result for MCP response
                if isinstance(result, dict):
                    result_text = self._format_result_for_mcp(result)
                else:
                    result_text = str(result)
                
                return [TextContent(type="text", text=result_text)]
                
            except Exception as e:
                # Update error metrics
                response_time = time.time() - start_time
                self.error_count += 1
                self.performance_metrics["failed_requests"] += 1
                self._update_performance_metrics(response_time, success=False)
                
                logger.error(f"Error executing tool {name}: {e}")
                error_result = {
                    "success": False,
                    "error_code": ErrorCodes.TOOL_EXECUTION_ERROR,
                    "message": f"Failed to execute tool '{name}': {str(e)}",
                    "details": {
                        "tool_name": name,
                        "arguments": arguments,
                        "error_type": type(e).__name__,
                        "request_id": self.request_count
                    }
                }
                return [TextContent(type="text", text=self._format_result_for_mcp(error_result))]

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
        
        # Cleanup operations
        try:
            await self.tool_registry.cleanup()
            await self.async_tools.cleanup()
            logger.info("MCP server cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

    def get_tool_count(self) -> int:
        """Get the number of registered tools."""
        return len(self.tool_registry.get_all_tools())

    def get_tool_names(self) -> List[str]:
        """Get list of all registered tool names."""
        return [tool.name for tool in self.tool_registry.get_all_tools()]
    
    def _update_activity(self) -> None:
        """Update last activity timestamp."""
        self.last_activity = datetime.now()
    
    def _update_performance_metrics(self, response_time: float, success: bool) -> None:
        """Update performance metrics.
        
        Args:
            response_time: Response time in seconds
            success: Whether the request was successful
        """
        self.performance_metrics["total_response_time"] += response_time
        
        if success:
            self.performance_metrics["successful_requests"] += 1
        else:
            self.performance_metrics["failed_requests"] += 1
        
        # Calculate average response time
        total_requests = self.performance_metrics["total_requests"]
        if total_requests > 0:
            self.performance_metrics["average_response_time"] = (
                self.performance_metrics["total_response_time"] / total_requests
            )
    
    def _format_result_for_mcp(self, result: Dict[str, Any]) -> str:
        """Format result for MCP response.
        
        Args:
            result: Result dictionary to format
            
        Returns:
            Formatted JSON string
        """
        import json
        try:
            return json.dumps(result, indent=2, default=str, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"Failed to serialize result: {e}")
            return str(result)
    
    def get_server_statistics(self) -> Dict[str, Any]:
        """Get comprehensive server statistics.
        
        Returns:
            Dictionary containing server statistics
        """
        uptime = (datetime.now() - self.startup_time).total_seconds()
        self.performance_metrics["uptime_seconds"] = uptime
        
        return {
            "server_info": {
                "name": "Windows File Operations MCP Server",
                "version": "0.1.0",
                "startup_time": self.startup_time.isoformat(),
                "uptime_seconds": uptime,
                "last_activity": self.last_activity.isoformat()
            },
            "tool_registry": {
                "total_tools": self.get_tool_count(),
                "tool_names": self.get_tool_names()
            },
            "safety_manager": self.safety_manager.get_safety_status(),
            "performance_metrics": self.performance_metrics.copy(),
            "request_statistics": {
                "total_requests": self.request_count,
                "error_count": self.error_count,
                "success_rate": (
                    (self.request_count - self.error_count) / max(self.request_count, 1) * 100
                )
            }
        }
    
    def configure_safety(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Configure safety manager settings.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            Updated safety status
        """
        try:
            if "strict_mode" in config:
                self.safety_manager.set_strict_mode(config["strict_mode"])
            
            if "blocked_paths" in config:
                self.safety_manager.clear_blocked_paths()
                for path in config["blocked_paths"]:
                    self.safety_manager.add_blocked_path(path)
            
            if "allowed_paths" in config:
                self.safety_manager.clear_allowed_paths()
                for path in config["allowed_paths"]:
                    self.safety_manager.add_allowed_path(path)
            
            logger.info("Safety configuration updated")
            return {
                "success": True,
                "message": "Safety configuration updated successfully",
                "current_status": self.safety_manager.get_safety_status()
            }
            
        except Exception as e:
            logger.error(f"Failed to configure safety: {e}")
            return {
                "success": False,
                "error_code": ErrorCodes.OPERATION_FAILED,
                "message": f"Failed to configure safety: {str(e)}"
            }
    
    async def validate_batch_operations(self, operations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate a batch of operations for safety.
        
        Args:
            operations: List of operations to validate
            
        Returns:
            Validation result
        """
        try:
            return await self.safety_manager.validate_batch_operations(operations)
        except Exception as e:
            logger.error(f"Batch validation failed: {e}")
            return {
                "allowed": False,
                "reason": f"Batch validation error: {str(e)}",
                "error_code": ErrorCodes.SAFETY_CHECK_FAILED
            }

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
        
        # Register async operation tools
        async_tool_defs = self.async_tools.get_tools()
        async_handlers = self.async_tools.get_handlers()
        for tool_name, tool_def in async_tool_defs.items():
            self.tool_registry.register_tool(tool_def, async_handlers[tool_name])
        
        logger.info(f"Registered {self.get_tool_count()} MCP tools")