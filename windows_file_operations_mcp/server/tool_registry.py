"""Tool registry for managing MCP tools and their execution."""

import json
import logging
from typing import Any, Dict, List, Optional, Callable, Awaitable

from mcp.types import Tool

from ..utils.safety import SafetyManager

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Registry for managing MCP tools and their execution."""

    def __init__(self, safety_manager: SafetyManager) -> None:
        """Initialize the tool registry."""
        self.safety_manager = safety_manager
        self._tools: Dict[str, Tool] = {}
        self._handlers: Dict[str, Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]] = {}
        logger.info("Tool registry initialized")

    def register_tool(
        self,
        tool: Tool,
        handler: Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]],
    ) -> None:
        """Register a tool with its handler."""
        if tool.name in self._tools:
            logger.warning(f"Tool {tool.name} is already registered, overwriting")
        
        self._tools[tool.name] = tool
        self._handlers[tool.name] = handler
        logger.debug(f"Registered tool: {tool.name}")

    def unregister_tool(self, tool_name: str) -> bool:
        """Unregister a tool."""
        if tool_name not in self._tools:
            logger.warning(f"Tool {tool_name} not found for unregistration")
            return False
        
        del self._tools[tool_name]
        del self._handlers[tool_name]
        logger.debug(f"Unregistered tool: {tool_name}")
        return True

    def get_all_tools(self) -> List[Tool]:
        """Get all registered tools."""
        return list(self._tools.values())

    def get_tool(self, tool_name: str) -> Optional[Tool]:
        """Get a specific tool by name."""
        return self._tools.get(tool_name)

    def has_tool(self, tool_name: str) -> bool:
        """Check if a tool is registered."""
        return tool_name in self._tools

    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool with the given arguments."""
        if tool_name not in self._tools:
            logger.error(f"Tool {tool_name} not found")
            return {
                "success": False,
                "error_code": "TOOL_NOT_FOUND",
                "message": f"Tool '{tool_name}' is not registered",
                "details": {
                    "tool_name": tool_name,
                    "available_tools": list(self._tools.keys()),
                }
            }

        tool = self._tools[tool_name]
        handler = self._handlers[tool_name]

        try:
            # Validate arguments against tool schema
            validated_args = self._validate_arguments(tool, arguments)
            
            # Apply safety checks
            safety_result = await self.safety_manager.validate_operation(
                tool_name, validated_args
            )
            if not safety_result["allowed"]:
                logger.warning(f"Safety check failed for tool {tool_name}: {safety_result['reason']}")
                return {
                    "success": False,
                    "error_code": "SAFETY_CHECK_FAILED",
                    "message": f"Operation blocked by safety check: {safety_result['reason']}",
                    "details": safety_result
                }

            # Execute the tool
            logger.info(f"Executing tool: {tool_name}")
            result = await handler(validated_args)
            
            # Ensure result has proper structure
            if not isinstance(result, dict):
                result = {"success": True, "data": result}
            
            logger.debug(f"Tool {tool_name} executed successfully")
            return result

        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {
                "success": False,
                "error_code": "EXECUTION_ERROR",
                "message": f"Tool execution failed: {str(e)}",
                "details": {
                    "tool_name": tool_name,
                    "arguments": arguments,
                    "error_type": type(e).__name__,
                }
            }

    def _validate_arguments(self, tool: Tool, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Validate arguments against tool schema."""
        # Basic validation - in a full implementation, this would use JSON schema validation
        if not hasattr(tool, 'inputSchema') or not tool.inputSchema:
            return arguments

        # For now, just return arguments as-is
        # TODO: Implement proper JSON schema validation
        return arguments

    async def cleanup(self) -> None:
        """Cleanup resources."""
        logger.info("Cleaning up tool registry")
        # Cleanup operations if needed
        pass

    def get_tool_info(self) -> Dict[str, Any]:
        """Get information about all registered tools."""
        return {
            "total_tools": len(self._tools),
            "tools": {
                name: {
                    "name": tool.name,
                    "description": tool.description,
                    "has_handler": name in self._handlers,
                }
                for name, tool in self._tools.items()
            }
        }