"""Windows-specific and monitoring MCP tools definitions and handlers."""

import logging
from typing import Any, Dict

from mcp.types import Tool

from ..modules.windows_operations import WindowsOperationsModule
from ..modules.process_monitor import ProcessMonitorModule
from ..utils.safety import SafetyManager

logger = logging.getLogger(__name__)


class WindowsTools:
    """Windows-specific and monitoring MCP tools."""

    def __init__(self, safety_manager: SafetyManager):
        """Initialize Windows tools.
        
        Args:
            safety_manager: Safety manager instance
        """
        self.win_ops = WindowsOperationsModule()
        self.proc_monitor = ProcessMonitorModule()
        self.safety_manager = safety_manager

    def get_tools(self) -> Dict[str, Tool]:
        """Get all Windows-specific and monitoring tools.
        
        Returns:
            Dictionary of tool name to Tool object
        """
        return {
            # Windows ACL tools
            "win_acl_get": self._create_win_acl_get_tool(),
            "win_acl_set": self._create_win_acl_set_tool(),
            "win_acl_add_permission": self._create_win_acl_add_permission_tool(),
            "win_acl_remove_permission": self._create_win_acl_remove_permission_tool(),
            
            # Windows compression/encryption tools
            "win_compress": self._create_win_compress_tool(),
            "win_encrypt": self._create_win_encrypt_tool(),
            "win_compression_info": self._create_win_compression_info_tool(),
            "win_filesystem_info": self._create_win_filesystem_info_tool(),
            
            # Windows handle/link tools
            "win_handle_info": self._create_win_handle_info_tool(),
            "win_create_symlink": self._create_win_create_symlink_tool(),
            "win_create_hardlink": self._create_win_create_hardlink_tool(),
            "win_link_info": self._create_win_link_info_tool(),
            
            # Process monitoring tools
            "proc_file_locks": self._create_proc_file_locks_tool(),
            "proc_file_usage": self._create_proc_file_usage_tool(),
            "sys_file_usage": self._create_sys_file_usage_tool(),
            "sys_disk_usage": self._create_sys_disk_usage_tool(),
            "sys_performance": self._create_sys_performance_tool(),
            "sys_resource_conflicts": self._create_sys_resource_conflicts_tool()
        }

    def get_handlers(self) -> Dict[str, callable]:
        """Get all Windows-specific and monitoring handlers.
        
        Returns:
            Dictionary of tool name to handler function
        """
        return {
            # Windows ACL handlers
            "win_acl_get": self._handle_win_acl_get,
            "win_acl_set": self._handle_win_acl_set,
            "win_acl_add_permission": self._handle_win_acl_add_permission,
            "win_acl_remove_permission": self._handle_win_acl_remove_permission,
            
            # Windows compression/encryption handlers
            "win_compress": self._handle_win_compress,
            "win_encrypt": self._handle_win_encrypt,
            "win_compression_info": self._handle_win_compression_info,
            "win_filesystem_info": self._handle_win_filesystem_info,
            
            # Windows handle/link handlers
            "win_handle_info": self._handle_win_handle_info,
            "win_create_symlink": self._handle_win_create_symlink,
            "win_create_hardlink": self._handle_win_create_hardlink,
            "win_link_info": self._handle_win_link_info,
            
            # Process monitoring handlers
            "proc_file_locks": self._handle_proc_file_locks,
            "proc_file_usage": self._handle_proc_file_usage,
            "sys_file_usage": self._handle_sys_file_usage,
            "sys_disk_usage": self._handle_sys_disk_usage,
            "sys_performance": self._handle_sys_performance,
            "sys_resource_conflicts": self._handle_sys_resource_conflicts
        }

    # Windows ACL tool definitions
    def _create_win_acl_get_tool(self) -> Tool:
        """Create win_acl_get tool definition."""
        return Tool(
            name="win_acl_get",
            description="Read Windows ACL permissions for a file or directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file or directory"
                    }
                },
                "required": ["path"]
            }
        )

    def _create_win_acl_set_tool(self) -> Tool:
        """Create win_acl_set tool definition."""
        return Tool(
            name="win_acl_set",
            description="Modify Windows ACL permissions for a file or directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file or directory"
                    },
                    "acl_data": {
                        "type": "object",
                        "description": "ACL data to set",
                        "properties": {
                            "permissions": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "account": {"type": "string"},
                                        "ace_type": {"type": "string"},
                                        "permissions": {"type": "object"}
                                    }
                                }
                            }
                        }
                    },
                    "backup_current": {
                        "type": "boolean",
                        "description": "Backup current ACL before modification",
                        "default": True
                    },
                    "confirm": {
                        "type": "boolean",
                        "description": "Confirm destructive operation",
                        "default": False
                    }
                },
                "required": ["path", "acl_data"]
            }
        )

    def _create_win_acl_add_permission_tool(self) -> Tool:
        """Create win_acl_add_permission tool definition."""
        return Tool(
            name="win_acl_add_permission",
            description="Add a permission entry to Windows ACL",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file or directory"
                    },
                    "account": {
                        "type": "string",
                        "description": "Account name to grant permissions to"
                    },
                    "permissions": {
                        "type": "object",
                        "description": "Permissions to grant",
                        "properties": {
                            "full_control": {"type": "boolean"},
                            "modify": {"type": "boolean"},
                            "read_execute": {"type": "boolean"},
                            "read": {"type": "boolean"},
                            "write": {"type": "boolean"}
                        }
                    },
                    "ace_type": {
                        "type": "string",
                        "description": "Type of ACE (ACCESS_ALLOWED or ACCESS_DENIED)",
                        "default": "ACCESS_ALLOWED"
                    }
                },
                "required": ["path", "account", "permissions"]
            }
        )

    def _create_win_acl_remove_permission_tool(self) -> Tool:
        """Create win_acl_remove_permission tool definition."""
        return Tool(
            name="win_acl_remove_permission",
            description="Remove all permission entries for an account from Windows ACL",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file or directory"
                    },
                    "account": {
                        "type": "string",
                        "description": "Account name to remove permissions for"
                    }
                },
                "required": ["path", "account"]
            }
        )

    # Windows compression/encryption tool definitions
    def _create_win_compress_tool(self) -> Tool:
        """Create win_compress tool definition."""
        return Tool(
            name="win_compress",
            description="Enable or disable NTFS compression for a file or directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file or directory"
                    },
                    "enable": {
                        "type": "boolean",
                        "description": "True to enable compression, False to disable",
                        "default": True
                    }
                },
                "required": ["path"]
            }
        )

    def _create_win_encrypt_tool(self) -> Tool:
        """Create win_encrypt tool definition."""
        return Tool(
            name="win_encrypt",
            description="Enable or disable EFS encryption for a file or directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file or directory"
                    },
                    "enable": {
                        "type": "boolean",
                        "description": "True to enable encryption, False to disable",
                        "default": True
                    }
                },
                "required": ["path"]
            }
        )

    def _create_win_compression_info_tool(self) -> Tool:
        """Create win_compression_info tool definition."""
        return Tool(
            name="win_compression_info",
            description="Get detailed compression information for a file or directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to check compression for"
                    }
                },
                "required": ["path"]
            }
        )

    def _create_win_filesystem_info_tool(self) -> Tool:
        """Create win_filesystem_info tool definition."""
        return Tool(
            name="win_filesystem_info",
            description="Get file system information and capabilities",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to check file system for"
                    }
                },
                "required": ["path"]
            }
        )

    # Windows handle/link tool definitions
    def _create_win_handle_info_tool(self) -> Tool:
        """Create win_handle_info tool definition."""
        return Tool(
            name="win_handle_info",
            description="Get low-level file handle information",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file or directory"
                    }
                },
                "required": ["path"]
            }
        )

    def _create_win_create_symlink_tool(self) -> Tool:
        """Create win_create_symlink tool definition."""
        return Tool(
            name="win_create_symlink",
            description="Create a symbolic link",
            inputSchema={
                "type": "object",
                "properties": {
                    "link_path": {
                        "type": "string",
                        "description": "Path where the symbolic link will be created"
                    },
                    "target_path": {
                        "type": "string",
                        "description": "Path that the symbolic link will point to"
                    },
                    "target_is_directory": {
                        "type": "boolean",
                        "description": "True if target is a directory",
                        "default": False
                    }
                },
                "required": ["link_path", "target_path"]
            }
        )

    def _create_win_create_hardlink_tool(self) -> Tool:
        """Create win_create_hardlink tool definition."""
        return Tool(
            name="win_create_hardlink",
            description="Create a hard link to an existing file",
            inputSchema={
                "type": "object",
                "properties": {
                    "link_path": {
                        "type": "string",
                        "description": "Path where the hard link will be created"
                    },
                    "target_path": {
                        "type": "string",
                        "description": "Path to the existing file to link to"
                    }
                },
                "required": ["link_path", "target_path"]
            }
        )

    def _create_win_link_info_tool(self) -> Tool:
        """Create win_link_info tool definition."""
        return Tool(
            name="win_link_info",
            description="Get information about symbolic or hard links",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to check for link information"
                    }
                },
                "required": ["path"]
            }
        )

    # Process monitoring tool definitions
    def _create_proc_file_locks_tool(self) -> Tool:
        """Create proc_file_locks tool definition."""
        return Tool(
            name="proc_file_locks",
            description="Find processes holding file locks",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to check for locks"
                    },
                    "include_descendants": {
                        "type": "boolean",
                        "description": "Include child processes in search",
                        "default": True
                    }
                },
                "required": ["path"]
            }
        )

    def _create_proc_file_usage_tool(self) -> Tool:
        """Create proc_file_usage tool definition."""
        return Tool(
            name="proc_file_usage",
            description="Get file usage information for a specific process",
            inputSchema={
                "type": "object",
                "properties": {
                    "pid": {
                        "type": "integer",
                        "description": "Process ID to analyze"
                    },
                    "include_memory_maps": {
                        "type": "boolean",
                        "description": "Include memory-mapped files",
                        "default": False
                    }
                },
                "required": ["pid"]
            }
        )

    def _create_sys_file_usage_tool(self) -> Tool:
        """Create sys_file_usage tool definition."""
        return Tool(
            name="sys_file_usage",
            description="Get system-wide file usage statistics",
            inputSchema={
                "type": "object",
                "properties": {
                    "top_processes": {
                        "type": "integer",
                        "description": "Number of top processes to include",
                        "default": 10,
                        "minimum": 1,
                        "maximum": 100
                    }
                }
            }
        )

    def _create_sys_disk_usage_tool(self) -> Tool:
        """Create sys_disk_usage tool definition."""
        return Tool(
            name="sys_disk_usage",
            description="Get disk usage statistics",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to check disk usage for (defaults to current directory)"
                    }
                }
            }
        )

    def _create_sys_performance_tool(self) -> Tool:
        """Create sys_performance tool definition."""
        return Tool(
            name="sys_performance",
            description="Get system performance metrics",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )

    def _create_sys_resource_conflicts_tool(self) -> Tool:
        """Create sys_resource_conflicts tool definition."""
        return Tool(
            name="sys_resource_conflicts",
            description="Find potential resource conflicts for file operations",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to check for conflicts"
                    },
                    "check_disk_space": {
                        "type": "boolean",
                        "description": "Check available disk space",
                        "default": True
                    },
                    "check_file_locks": {
                        "type": "boolean",
                        "description": "Check for file locks",
                        "default": True
                    },
                    "min_free_space_mb": {
                        "type": "integer",
                        "description": "Minimum free space required in MB",
                        "default": 100,
                        "minimum": 1
                    }
                },
                "required": ["path"]
            }
        )

    # Handler methods would go here (abbreviated for space)
    async def _handle_win_acl_get(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_acl_get tool execution."""
        try:
            result = await self.win_ops.get_acl(path=arguments["path"])
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_acl_get handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_acl_get"}

    async def _handle_win_acl_set(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_acl_set tool execution."""
        try:
            result = await self.win_ops.set_acl(
                path=arguments["path"],
                acl_data=arguments["acl_data"],
                backup_current=arguments.get("backup_current", True)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_acl_set handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_acl_set"}

    async def _handle_win_acl_add_permission(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_acl_add_permission tool execution."""
        try:
            result = await self.win_ops.add_permission(
                path=arguments["path"],
                account=arguments["account"],
                permissions=arguments["permissions"],
                ace_type=arguments.get("ace_type", "ACCESS_ALLOWED")
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_acl_add_permission handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_acl_add_permission"}

    async def _handle_win_acl_remove_permission(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_acl_remove_permission tool execution."""
        try:
            result = await self.win_ops.remove_permission(
                path=arguments["path"],
                account=arguments["account"]
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_acl_remove_permission handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_acl_remove_permission"}

    async def _handle_win_compress(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_compress tool execution."""
        try:
            result = await self.win_ops.set_compression(
                path=arguments["path"],
                enable=arguments.get("enable", True)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_compress handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_compress"}

    async def _handle_win_encrypt(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_encrypt tool execution."""
        try:
            result = await self.win_ops.set_encryption(
                path=arguments["path"],
                enable=arguments.get("enable", True)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_encrypt handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_encrypt"}

    async def _handle_win_compression_info(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_compression_info tool execution."""
        try:
            result = await self.win_ops.get_compression_info(path=arguments["path"])
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_compression_info handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_compression_info"}

    async def _handle_win_filesystem_info(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_filesystem_info tool execution."""
        try:
            result = await self.win_ops.get_file_system_info(path=arguments["path"])
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_filesystem_info handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_filesystem_info"}

    async def _handle_win_handle_info(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_handle_info tool execution."""
        try:
            result = await self.win_ops.get_handle_info(path=arguments["path"])
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_handle_info handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_handle_info"}

    async def _handle_win_create_symlink(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_create_symlink tool execution."""
        try:
            result = await self.win_ops.create_symbolic_link(
                link_path=arguments["link_path"],
                target_path=arguments["target_path"],
                target_is_directory=arguments.get("target_is_directory", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_create_symlink handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_create_symlink"}

    async def _handle_win_create_hardlink(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_create_hardlink tool execution."""
        try:
            result = await self.win_ops.create_hard_link(
                link_path=arguments["link_path"],
                target_path=arguments["target_path"]
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_create_hardlink handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_create_hardlink"}

    async def _handle_win_link_info(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle win_link_info tool execution."""
        try:
            result = await self.win_ops.get_link_info(path=arguments["path"])
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in win_link_info handler: {e}")
            return {"success": False, "error": str(e), "tool": "win_link_info"}

    async def _handle_proc_file_locks(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle proc_file_locks tool execution."""
        try:
            result = await self.proc_monitor.find_file_locks(
                path=arguments["path"],
                include_descendants=arguments.get("include_descendants", True)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in proc_file_locks handler: {e}")
            return {"success": False, "error": str(e), "tool": "proc_file_locks"}

    async def _handle_proc_file_usage(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle proc_file_usage tool execution."""
        try:
            result = await self.proc_monitor.get_process_file_usage(
                pid=arguments["pid"],
                include_memory_maps=arguments.get("include_memory_maps", False)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in proc_file_usage handler: {e}")
            return {"success": False, "error": str(e), "tool": "proc_file_usage"}

    async def _handle_sys_file_usage(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle sys_file_usage tool execution."""
        try:
            result = await self.proc_monitor.get_system_file_usage(
                top_processes=arguments.get("top_processes", 10)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in sys_file_usage handler: {e}")
            return {"success": False, "error": str(e), "tool": "sys_file_usage"}

    async def _handle_sys_disk_usage(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle sys_disk_usage tool execution."""
        try:
            result = await self.proc_monitor.get_disk_usage(
                path=arguments.get("path")
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in sys_disk_usage handler: {e}")
            return {"success": False, "error": str(e), "tool": "sys_disk_usage"}

    async def _handle_sys_performance(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle sys_performance tool execution."""
        try:
            result = await self.proc_monitor.get_system_performance()
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in sys_performance handler: {e}")
            return {"success": False, "error": str(e), "tool": "sys_performance"}

    async def _handle_sys_resource_conflicts(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Handle sys_resource_conflicts tool execution."""
        try:
            result = await self.proc_monitor.find_resource_conflicts(
                path=arguments["path"],
                check_disk_space=arguments.get("check_disk_space", True),
                check_file_locks=arguments.get("check_file_locks", True),
                min_free_space_mb=arguments.get("min_free_space_mb", 100)
            )
            return result.to_dict()
        except Exception as e:
            logger.error(f"Error in sys_resource_conflicts handler: {e}")
            return {"success": False, "error": str(e), "tool": "sys_resource_conflicts"}