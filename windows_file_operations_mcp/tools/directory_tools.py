"""Directory operation MCP tools definitions and handlers."""

import logging
from typing import Any, Dict

from mcp.types import Tool

from ..modules.directory_operations import DirectoryOperationsModule
from ..utils.safety import SafetyManager

logger = logging.getLogger(__name__)


class DirectoryTools:
    """Directory operation MCP tools."""

    def __init__(self, safety_manager: SafetyManager):
        """Initialize directory tools.
        
        Args:
            safety_manager: Safety manager instance
        """
        self.dir_ops = DirectoryOperationsModule()
        self.safety_manager = safety_manager

    def get_tools(self) -> Dict[str, Tool]:
        """Get all directory operation tools.
        
        Returns:
            Dictionary of tool name to Tool object
        """
        return {
            "dir_create": self._create_dir_create_tool(),
            "dir_delete": self._create_dir_delete_tool(),
            "dir_copy": self._create_dir_copy_tool(),
            "dir_move": self._create_dir_move_tool(),
            "dir_list": self._create_dir_list_tool(),
            "dir_tree": self._create_dir_tree_tool(),
            "dir_size": self._create_dir_size_tool(),
            "dir_compare": self._create_dir_compare_tool()
        }

    def get_handlers(self) -> Dict[str, callable]:
        """Get all directory operation handlers.
        
        Returns:
            Dictionary of tool name to handler function
        """
        return {
            "dir_create": self._handle_dir_create,
            "dir_delete": self._handle_dir_delete,
            "dir_copy": self._handle_dir_copy,
            "dir_move": self._handle_dir_move,
            "dir_list": self._handle_dir_list,
            "dir_tree": self._handle_dir_tree,
            "dir_size": self._handle_dir_size,
            "dir_compare": self._handle_dir_compare
        }

    def _create_dir_create_tool(self) -> Tool:
        """Create dir_create tool definition."""
        return Tool(
            name="dir_create",
            description="Create a new directory with optional parent creation",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path where the directory will be created"
                    },
                    "parents": {
                        "type": "boolean",
                        "description": "Create parent directories if they don't exist",
                        "default": True
                    },
                    "exist_ok": {
                        "type": "boolean",
                        "description": "Don't raise error if directory already exists",
                        "default": True
                    },
                    "mode": {
                        "type": "integer",
                        "description": "Directory permissions mode (Unix-style)",
                        "default": 755
                    }
                },
                "required": ["path"]
            }
        )

    def _create_dir_delete_tool(self) -> Tool:
        """Create dir_delete tool definition."""
        return Tool(
            name="dir_delete",
            description="Delete a directory (empty or recursively)",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the directory to delete"
                    },
                    "recursive": {
                        "type": "boolean",
                        "description": "Allow recursive deletion of non-empty directories",
                        "default": False
                    },
                    "use_recycle_bin": {
                        "type": "boolean",
                        "description": "Move to recycle bin instead of permanent deletion",
                        "default": True
                    },
                    "force": {
                        "type": "boolean",
                        "description": "Force deletion even if directory contains read-only files",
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

    def _create_dir_copy_tool(self) -> Tool:
        """Create dir_copy tool definition."""
        return Tool(
            name="dir_copy",
            description="Copy a directory tree to another location",
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Source directory path"
                    },
                    "destination": {
                        "type": "string",
                        "description": "Destination directory path"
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
                    },
                    "ignore_patterns": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of glob patterns to ignore during copy"
                    }
                },
                "required": ["source", "destination"]
            }
        )

    def _create_dir_move_tool(self) -> Tool:
        """Create dir_move tool definition."""
        return Tool(
            name="dir_move",
            description="Move or rename a directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Source directory path"
                    },
                    "destination": {
                        "type": "string",
                        "description": "Destination directory path"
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

    def _create_dir_list_tool(self) -> Tool:
        """Create dir_list tool definition."""
        return Tool(
            name="dir_list",
            description="List directory contents with filtering options",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the directory to list"
                    },
                    "pattern": {
                        "type": "string",
                        "description": "Glob pattern to match files/directories",
                        "default": "*"
                    },
                    "include_hidden": {
                        "type": "boolean",
                        "description": "Include hidden files and directories",
                        "default": False
                    },
                    "include_directories": {
                        "type": "boolean",
                        "description": "Include directories in results",
                        "default": True
                    },
                    "include_files": {
                        "type": "boolean",
                        "description": "Include files in results",
                        "default": True
                    },
                    "recursive": {
                        "type": "boolean",
                        "description": "List contents recursively",
                        "default": False
                    },
                    "max_depth": {
                        "type": "integer",
                        "description": "Maximum recursion depth (None for unlimited)",
                        "minimum": 1
                    }
                },
                "required": ["path"]
            }
        )

    def _create_dir_tree_tool(self) -> Tool:
        """Create dir_tree tool definition."""
        return Tool(
            name="dir_tree",
            description="Generate directory tree structure",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Root directory path"
                    },
                    "max_depth": {
                        "type": "integer",
                        "description": "Maximum depth to traverse (None for unlimited)",
                        "minimum": 1
                    },
                    "include_files": {
                        "type": "boolean",
                        "description": "Include files in the tree",
                        "default": True
                    },
                    "include_hidden": {
                        "type": "boolean",
                        "description": "Include hidden items",
                        "default": False
                    }
                },
                "required": ["path"]
            }
        )

    def _create_dir_size_tool(self) -> Tool:
        """Create dir_size tool definition."""
        return Tool(
            name="dir_size",
            description="Calculate total size of a directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory path"
                    },
                    "include_subdirectories": {
                        "type": "boolean",
                        "description": "Include subdirectories in calculation",
                        "default": True
                    }
                },
                "required": ["path"]
            }
        )

    def _create_dir_compare_tool(self) -> Tool:
        """Create dir_compare tool definition."""
        return Tool(
            name="dir_compare",
            description="Compare two directories for structural and content differences",
            inputSchema={
                "type": "object",
                "properties": {
                    "dir1": {
                        "type": "string",
                        "description": "First directory path"
                    },
                    "dir2": {
                        "type": "string",
                        "description": "Second directory path"
                    },
                    "compare_content": {
                        "type": "boolean",
                        "description": "Compare file contents (not just structure)",
                        "default": True
                    },
                    "ignore_patterns": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of glob patterns to ignore during comparison"
                    }
                },
                "required": ["dir1", "dir2"]
            }
        )

    # Handler methods
    async def _handle_dir_create(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dir_create tool execution."""
        try:
            result = await self.dir_ops.create_directory(
                path=arguments["path"],
                parents=arguments.get("parents", True),
                exist_ok=arguments.get("exist_ok", True),
                mode=arguments.get("mode", 0o755)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in dir_create handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "dir_create"
            }

    async def _handle_dir_delete(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dir_delete tool execution."""
        try:
            result = await self.dir_ops.delete_directory(
                path=arguments["path"],
                recursive=arguments.get("recursive", False),
                use_recycle_bin=arguments.get("use_recycle_bin", True),
                force=arguments.get("force", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in dir_delete handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "dir_delete"
            }

    async def _handle_dir_copy(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dir_copy tool execution."""
        try:
            result = await self.dir_ops.copy_directory(
                source=arguments["source"],
                destination=arguments["destination"],
                preserve_metadata=arguments.get("preserve_metadata", True),
                overwrite=arguments.get("overwrite", False),
                ignore_patterns=arguments.get("ignore_patterns")
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in dir_copy handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "dir_copy"
            }

    async def _handle_dir_move(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dir_move tool execution."""
        try:
            result = await self.dir_ops.move_directory(
                source=arguments["source"],
                destination=arguments["destination"],
                overwrite=arguments.get("overwrite", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in dir_move handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "dir_move"
            }

    async def _handle_dir_list(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dir_list tool execution."""
        try:
            result = await self.dir_ops.list_directory(
                path=arguments["path"],
                pattern=arguments.get("pattern", "*"),
                include_hidden=arguments.get("include_hidden", False),
                include_directories=arguments.get("include_directories", True),
                include_files=arguments.get("include_files", True),
                recursive=arguments.get("recursive", False),
                max_depth=arguments.get("max_depth")
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in dir_list handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "dir_list"
            }

    async def _handle_dir_tree(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dir_tree tool execution."""
        try:
            result = await self.dir_ops.get_directory_tree(
                path=arguments["path"],
                max_depth=arguments.get("max_depth"),
                include_files=arguments.get("include_files", True),
                include_hidden=arguments.get("include_hidden", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in dir_tree handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "dir_tree"
            }

    async def _handle_dir_size(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dir_size tool execution."""
        try:
            result = await self.dir_ops.get_directory_size(
                path=arguments["path"],
                include_subdirectories=arguments.get("include_subdirectories", True)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in dir_size handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "dir_size"
            }

    async def _handle_dir_compare(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle dir_compare tool execution."""
        try:
            result = await self.dir_ops.compare_directories(
                dir1=arguments["dir1"],
                dir2=arguments["dir2"],
                compare_content=arguments.get("compare_content", True),
                ignore_patterns=arguments.get("ignore_patterns")
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in dir_compare handler: {e}")
            return {
                "success": False,
                "error": str(e),
                "tool": "dir_compare"
            }