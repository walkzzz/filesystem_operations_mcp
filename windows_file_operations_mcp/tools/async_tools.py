"""异步操作工具 - MCP工具接口"""

import logging
from typing import Any, Dict, List, Callable, Awaitable

from mcp.types import Tool

from ..utils.safety import SafetyManager
from ..modules.async_operation_manager import AsyncOperationManager, AsyncOperationIntegration
from ..models.data_models import ConcurrencyConfig

logger = logging.getLogger(__name__)


class AsyncTools:
    """异步操作工具集合"""
    
    def __init__(self, safety_manager: SafetyManager, concurrency_config: ConcurrencyConfig = None):
        """初始化异步工具
        
        Args:
            safety_manager: 安全管理器
            concurrency_config: 并发配置
        """
        self.safety_manager = safety_manager
        self.operation_manager = AsyncOperationManager(concurrency_config)
        self.integration = AsyncOperationIntegration(self.operation_manager)
        logger.info("Async tools initialized")
    
    def get_tools(self) -> Dict[str, Tool]:
        """获取所有异步工具定义
        
        Returns:
            工具名称到Tool对象的映射
        """
        return {
            "async_file_create": Tool(
                name="async_file_create",
                description="异步创建文件，适用于大文件或批量操作",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "要创建的文件路径"
                        },
                        "content": {
                            "type": "string",
                            "description": "文件内容",
                            "default": ""
                        },
                        "mode": {
                            "type": "integer",
                            "description": "文件权限模式",
                            "default": 644
                        },
                        "parents": {
                            "type": "boolean",
                            "description": "是否创建父目录",
                            "default": True
                        },
                        "exist_ok": {
                            "type": "boolean",
                            "description": "文件存在时是否允许",
                            "default": False
                        }
                    },
                    "required": ["path"]
                }
            ),
            
            "async_file_copy": Tool(
                name="async_file_copy",
                description="异步复制文件，支持进度跟踪",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "source": {
                            "type": "string",
                            "description": "源文件路径"
                        },
                        "destination": {
                            "type": "string",
                            "description": "目标文件路径"
                        },
                        "preserve_metadata": {
                            "type": "boolean",
                            "description": "是否保留元数据",
                            "default": True
                        },
                        "overwrite": {
                            "type": "boolean",
                            "description": "是否覆盖已存在文件",
                            "default": False
                        }
                    },
                    "required": ["source", "destination"]
                }
            ),
            
            "async_file_delete": Tool(
                name="async_file_delete",
                description="异步删除文件",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "要删除的文件路径"
                        },
                        "use_recycle_bin": {
                            "type": "boolean",
                            "description": "是否使用回收站",
                            "default": True
                        },
                        "force": {
                            "type": "boolean",
                            "description": "是否强制删除只读文件",
                            "default": False
                        }
                    },
                    "required": ["path"]
                }
            ),
            
            "async_file_hash": Tool(
                name="async_file_hash",
                description="异步计算文件哈希值，支持大文件",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "文件路径"
                        },
                        "algorithm": {
                            "type": "string",
                            "description": "哈希算法",
                            "default": "sha256",
                            "enum": ["md5", "sha1", "sha256", "sha512"]
                        }
                    },
                    "required": ["path"]
                }
            ),
            
            "async_operation_status": Tool(
                name="async_operation_status",
                description="获取异步操作状态和进度",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "operation_id": {
                            "type": "string",
                            "description": "操作ID"
                        }
                    },
                    "required": ["operation_id"]
                }
            ),
            
            "async_operation_cancel": Tool(
                name="async_operation_cancel", 
                description="取消正在进行的异步操作",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "operation_id": {
                            "type": "string",
                            "description": "要取消的操作ID"
                        }
                    },
                    "required": ["operation_id"]
                }
            ),
            
            "async_list_operations": Tool(
                name="async_list_operations",
                description="列出所有活跃的异步操作",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False
                }
            )
        }
    
    def get_handlers(self) -> Dict[str, Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]]:
        """获取所有工具处理器
        
        Returns:
            工具名称到处理器函数的映射
        """
        return {
            "async_file_create": self.integration.handle_async_file_create,
            "async_file_copy": self.integration.handle_async_file_copy,
            "async_file_delete": self._handle_async_file_delete,
            "async_file_hash": self._handle_async_file_hash,
            "async_operation_status": self.integration.handle_async_operation_status,
            "async_operation_cancel": self.integration.handle_async_operation_cancel,
            "async_list_operations": self.integration.handle_list_operations
        }
    
    async def _handle_async_file_delete(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """处理异步文件删除"""
        try:
            operation_id = await self.operation_manager.start_file_operation(
                "delete",
                path=arguments["path"],
                use_recycle_bin=arguments.get("use_recycle_bin", True),
                force=arguments.get("force", False)
            )
            
            return {
                "success": True,
                "operation_id": operation_id,
                "message": f"Async file deletion started",
                "data": {
                    "path": arguments["path"],
                    "operation_type": "delete"
                }
            }
            
        except Exception as e:
            logger.error(f"Async file delete failed: {e}")
            from ..utils.error_handling import ErrorHandler
            return ErrorHandler.handle_file_system_error(e, "async delete file", arguments.get("path"))
    
    async def _handle_async_file_hash(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """处理异步文件哈希计算"""
        try:
            operation_id = await self.operation_manager.start_file_operation(
                "hash",
                path=arguments["path"],
                algorithm=arguments.get("algorithm", "sha256")
            )
            
            return {
                "success": True,
                "operation_id": operation_id,
                "message": f"Async hash computation started",
                "data": {
                    "path": arguments["path"],
                    "algorithm": arguments.get("algorithm", "sha256"),
                    "operation_type": "hash"
                }
            }
            
        except Exception as e:
            logger.error(f"Async file hash failed: {e}")
            from ..utils.error_handling import ErrorHandler
            return ErrorHandler.handle_file_system_error(e, "async compute hash", arguments.get("path"))
    
    async def cleanup(self) -> None:
        """清理资源"""
        logger.info("Cleaning up async tools")
        await self.operation_manager.cleanup()