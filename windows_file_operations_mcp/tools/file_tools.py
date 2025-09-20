"""File operation MCP tools definitions and handlers."""

import logging
from typing import Any, Dict

from mcp.types import Tool

from ..modules.file_operations import FileOperationsModule
from ..utils.safety import SafetyManager

logger = logging.getLogger(__name__)


class FileTools:
    """File operation MCP tools."""

    def __init__(self, safety_manager: SafetyManager):
        """Initialize file tools.
        
        Args:
            safety_manager: Safety manager instance
        """
        self.file_ops = FileOperationsModule()
        self.safety_manager = safety_manager

    def get_tools(self) -> Dict[str, Tool]:
        """Get all file operation tools.
        
        Returns:
            Dictionary of tool name to Tool object
        """
        return {
            "file_create": self._create_file_create_tool(),
            "file_delete": self._create_file_delete_tool(),
            "file_copy": self._create_file_copy_tool(),
            "file_move": self._create_file_move_tool(),
            "file_info": self._create_file_info_tool(),
            "file_touch": self._create_file_touch_tool(),
            "file_compare": self._create_file_compare_tool(),
            "file_set_attributes": self._create_file_set_attributes_tool()
        }

    def get_handlers(self) -> Dict[str, callable]:
        """Get all file operation handlers.
        
        Returns:
            Dictionary of tool name to handler function
        """
        return {
            "file_create": self._handle_file_create,
            "file_delete": self._handle_file_delete,
            "file_copy": self._handle_file_copy,
            "file_move": self._handle_file_move,
            "file_info": self._handle_file_info,
            "file_touch": self._handle_file_touch,
            "file_compare": self._handle_file_compare,
            "file_set_attributes": self._handle_file_set_attributes
        }

    def _create_file_create_tool(self) -> Tool:
        """Create file_create tool definition."""
        return Tool(
            name="file_create",
            description="Create a new file with optional content",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path where the file will be created"
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write to the file",
                        "default": ""
                    },
                    "mode": {
                        "type": "integer",
                        "description": "File permissions mode (Unix-style)",
                        "default": 644
                    },
                    "parents": {
                        "type": "boolean",
                        "description": "Create parent directories if they don't exist",
                        "default": True
                    },
                    "exist_ok": {
                        "type": "boolean",
                        "description": "Don't raise error if file already exists",
                        "default": False
                    }
                },
                "required": ["path"]
            }
        )

    def _create_file_delete_tool(self) -> Tool:
        """Create file_delete tool definition."""
        return Tool(
            name="file_delete",
            description="Delete a file (permanently or to recycle bin)",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file to delete"
                    },
                    "use_recycle_bin": {
                        "type": "boolean",
                        "description": "Move to recycle bin instead of permanent deletion",
                        "default": True
                    },
                    "force": {
                        "type": "boolean",
                        "description": "Force deletion even if file is read-only",
                        "default": False
                    },
                    "confirm": {
                        "type": "boolean",
                        "description": "Confirm destructive operation",
                        "default": False
                    }
                },
                "required": ["path"]
            }
        )

    def _create_file_copy_tool(self) -> Tool:
        """Create file_copy tool definition."""
        return Tool(
            name="file_copy",
            description="Copy a file to another location",
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Source file path"
                    },
                    "destination": {
                        "type": "string",
                        "description": "Destination file path"
                    },
                    "preserve_metadata": {
                        "type": "boolean",
                        "description": "Preserve file metadata (timestamps, permissions)",
                        "default": True
                    },
                    "overwrite": {
                        "type": "boolean",
                        "description": "Overwrite destination if it exists",
                        "default": False
                    }
                },
                "required": ["source", "destination"]
            }
        )

    def _create_file_move_tool(self) -> Tool:
        """Create file_move tool definition."""
        return Tool(
            name="file_move",
            description="Move or rename a file",
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Source file path"
                    },
                    "destination": {
                        "type": "string",
                        "description": "Destination file path"
                    },
                    "overwrite": {
                        "type": "boolean",
                        "description": "Overwrite destination if it exists",
                        "default": False
                    },
                    "confirm": {
                        "type": "boolean",
                        "description": "Confirm destructive operation",
                        "default": False
                    }
                },
                "required": ["source", "destination"]
            }
        )

    def _create_file_info_tool(self) -> Tool:
        """Create file_info tool definition."""
        return Tool(
            name="file_info",
            description="Get comprehensive information about a file",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file"
                    }
                },
                "required": ["path"]
            }
        )

    def _create_file_touch_tool(self) -> Tool:
        """Create file_touch tool definition."""
        return Tool(
            name="file_touch",
            description="Update file timestamps or create empty file",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file"
                    },
                    "create_if_missing": {
                        "type": "boolean",
                        "description": "Create file if it doesn't exist",
                        "default": True
                    },
                    "access_time": {
                        "type": "string",
                        "description": "New access time (ISO format)",
                        "format": "date-time"
                    },
                    "modify_time": {
                        "type": "string",
                        "description": "New modification time (ISO format)",
                        "format": "date-time"
                    }
                },
                "required": ["path"]
            }
        )

    def _create_file_compare_tool(self) -> Tool:
        """Create file_compare tool definition."""
        return Tool(
            name="file_compare",
            description="Compare two files for equality",
            inputSchema={
                "type": "object",
                "properties": {
                    "file1": {
                        "type": "string",
                        "description": "First file path"
                    },
                    "file2": {
                        "type": "string",
                        "description": "Second file path"
                    },
                    "compare_content": {
                        "type": "boolean",
                        "description": "Compare file contents (not just metadata)",
                        "default": True
                    }
                },
                "required": ["file1", "file2"]
            }
        )

    def _create_file_set_attributes_tool(self) -> Tool:
        """Create file_set_attributes tool definition."""
        return Tool(
            name="file_set_attributes",
            description="Set Windows file attributes (Windows only)",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file"
                    },
                    "hidden": {
                        "type": "boolean",
                        "description": "Set hidden attribute"
                    },
                    "readonly": {
                        "type": "boolean",
                        "description": "Set read-only attribute"
                    },
                    "system": {
                        "type": "boolean",
                        "description": "Set system attribute"
                    }
                },
                "required": ["path"]
            }
        )

    # Handler methods
    async def _handle_file_create(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle file_create tool execution."""
        try:
            result = await self.file_ops.create_file(
                path=arguments["path"],
                content=arguments.get("content", ""),
                mode=arguments.get("mode", 0o644),
                parents=arguments.get("parents", True),
                exist_ok=arguments.get("exist_ok", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in file_create handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "file_create"
            }

    async def _handle_file_delete(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle file_delete tool execution."""
        try:
            result = await self.file_ops.delete_file(
                path=arguments["path"],
                use_recycle_bin=arguments.get("use_recycle_bin", True),
                force=arguments.get("force", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in file_delete handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "file_delete"
            }

    async def _handle_file_copy(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle file_copy tool execution."""
        try:
            result = await self.file_ops.copy_file(
                source=arguments["source"],
                destination=arguments["destination"],
                preserve_metadata=arguments.get("preserve_metadata", True),
                overwrite=arguments.get("overwrite", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in file_copy handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "file_copy"
            }

    async def _handle_file_move(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle file_move tool execution."""
        try:
            result = await self.file_ops.move_file(
                source=arguments["source"],
                destination=arguments["destination"],
                overwrite=arguments.get("overwrite", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in file_move handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "file_move"
            }

    async def _handle_file_info(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle file_info tool execution."""
        try:
            result = await self.file_ops.get_file_info(
                path=arguments["path"]
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in file_info handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "file_info"
            }

    async def _handle_file_touch(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle file_touch tool execution."""
        try:
            # Parse datetime strings if provided
            access_time = None
            modify_time = None
            
            if "access_time" in arguments:
                from datetime import datetime
                access_time = datetime.fromisoformat(arguments["access_time"])
            
            if "modify_time" in arguments:
                from datetime import datetime
                modify_time = datetime.fromisoformat(arguments["modify_time"])
            
            result = await self.file_ops.touch_file(
                path=arguments["path"],
                create_if_missing=arguments.get("create_if_missing", True),
                access_time=access_time,
                modify_time=modify_time
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in file_touch handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "file_touch"
            }

    async def _handle_file_compare(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle file_compare tool execution."""
        try:
            result = await self.file_ops.compare_files(
                file1=arguments["file1"],
                file2=arguments["file2"],
                compare_content=arguments.get("compare_content", True)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in file_compare handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "file_compare"
            }

    async def _handle_file_set_attributes(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle file_set_attributes tool execution."""
        try:
            result = await self.file_ops.set_file_attributes(
                path=arguments["path"],
                hidden=arguments.get("hidden"),
                readonly=arguments.get("readonly"),
                system=arguments.get("system")
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in file_set_attributes handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "file_set_attributes"
            }