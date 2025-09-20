"""异步操作管理器 - 管理长时间运行的文件操作"""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable
from concurrent.futures import ThreadPoolExecutor

from ..models.data_models import (
    AsyncOperationResult,
    ProgressInfo,
    ConcurrencyConfig,
    ErrorCodes
)
from ..modules.async_file_operations import AsyncFileOperations
from ..utils.error_handling import ErrorHandler

logger = logging.getLogger(__name__)


class AsyncOperationManager:
    """管理异步文件操作的生命周期和状态"""
    
    def __init__(self, concurrency_config: Optional[ConcurrencyConfig] = None):
        """初始化异步操作管理器
        
        Args:
            concurrency_config: 并发配置
        """
        self.config = concurrency_config or ConcurrencyConfig()
        self.async_file_ops = AsyncFileOperations(self.config)
        
        # 操作跟踪
        self.active_operations: Dict[str, asyncio.Task] = {}
        self.operation_results: Dict[str, AsyncOperationResult] = {}
        self.progress_callbacks: Dict[str, List[Callable[[ProgressInfo], None]]] = {}
        
        # 线程池用于CPU密集型操作
        self.thread_pool = ThreadPoolExecutor(
            max_workers=self.config.max_concurrent_operations
        )
        
        logger.info("Async operation manager initialized")
    
    async def start_file_operation(
        self,
        operation_type: str,
        **kwargs
    ) -> str:
        """启动异步文件操作
        
        Args:
            operation_type: 操作类型 (create, copy, delete, etc.)
            **kwargs: 操作参数
            
        Returns:
            操作ID
        """
        operation_id = str(uuid.uuid4())
        
        try:
            # 根据操作类型创建任务
            if operation_type == "create":
                task = asyncio.create_task(
                    self.async_file_ops.create_file_async(**kwargs)
                )
            elif operation_type == "copy":
                task = asyncio.create_task(
                    self.async_file_ops.copy_file_async(**kwargs)
                )
            elif operation_type == "delete":
                task = asyncio.create_task(
                    self.async_file_ops.delete_file_async(**kwargs)
                )
            elif operation_type == "hash":
                task = asyncio.create_task(
                    self.async_file_ops.compute_file_hash_async(**kwargs)
                )
            else:
                raise ValueError(f"Unsupported operation type: {operation_type}")
            
            # 注册任务
            self.active_operations[operation_id] = task
            
            # 设置完成回调
            task.add_done_callback(
                lambda t: self._on_operation_complete(operation_id, t)
            )
            
            logger.info(f"Started async operation {operation_id}: {operation_type}")
            return operation_id
            
        except Exception as e:
            logger.error(f"Failed to start operation {operation_type}: {e}")
            raise
    
    async def get_operation_status(self, operation_id: str) -> Optional[Dict[str, Any]]:
        """获取操作状态
        
        Args:
            operation_id: 操作ID
            
        Returns:
            操作状态信息，如果操作不存在返回None
        """
        # 检查活跃操作
        if operation_id in self.active_operations:
            task = self.active_operations[operation_id]
            progress = await self.async_file_ops.get_operation_progress(operation_id)
            
            return {
                "operation_id": operation_id,
                "status": "running" if not task.done() else "completed",
                "progress": progress.to_dict() if progress else None,
                "completed": task.done(),
                "cancelled": task.cancelled(),
                "exception": str(task.exception()) if task.done() and task.exception() else None
            }
        
        # 检查已完成操作
        if operation_id in self.operation_results:
            result = self.operation_results[operation_id]
            return {
                "operation_id": operation_id,
                "status": "completed",
                "result": result.to_dict(),
                "completed": True,
                "cancelled": result.cancelled
            }
        
        return None
    
    async def cancel_operation(self, operation_id: str) -> bool:
        """取消操作
        
        Args:
            operation_id: 操作ID
            
        Returns:
            是否成功取消
        """
        if operation_id in self.active_operations:
            task = self.active_operations[operation_id]
            
            # 尝试通过异步文件操作模块取消
            cancelled_by_module = await self.async_file_ops.cancel_operation(operation_id)
            
            # 取消asyncio任务
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
            
            logger.info(f"Cancelled operation {operation_id}")
            return True
        
        return False
    
    async def list_active_operations(self) -> List[Dict[str, Any]]:
        """列出所有活跃操作
        
        Returns:
            活跃操作列表
        """
        operations = []
        
        for operation_id, task in self.active_operations.items():
            progress = await self.async_file_ops.get_operation_progress(operation_id)
            
            operations.append({
                "operation_id": operation_id,
                "status": "running" if not task.done() else "completed",
                "progress": progress.to_dict() if progress else None,
                "start_time": progress.start_time.isoformat() if progress and progress.start_time else None
            })
        
        return operations
    
    def register_progress_callback(
        self,
        operation_id: str,
        callback: Callable[[ProgressInfo], None]
    ) -> None:
        """注册进度回调
        
        Args:
            operation_id: 操作ID
            callback: 进度回调函数
        """
        if operation_id not in self.progress_callbacks:
            self.progress_callbacks[operation_id] = []
        
        self.progress_callbacks[operation_id].append(callback)
    
    def _on_operation_complete(self, operation_id: str, task: asyncio.Task) -> None:
        """操作完成回调
        
        Args:
            operation_id: 操作ID
            task: 完成的任务
        """
        try:
            if task.cancelled():
                logger.info(f"Operation {operation_id} was cancelled")
            elif task.exception():
                logger.error(f"Operation {operation_id} failed: {task.exception()}")
            else:
                result = task.result()
                if isinstance(result, AsyncOperationResult):
                    self.operation_results[operation_id] = result
                logger.info(f"Operation {operation_id} completed successfully")
            
            # 清理
            self.active_operations.pop(operation_id, None)
            self.progress_callbacks.pop(operation_id, None)
            
        except Exception as e:
            logger.error(f"Error in operation completion callback: {e}")
    
    async def cleanup(self) -> None:
        """清理资源"""
        logger.info("Cleaning up async operation manager")
        
        # 取消所有活跃操作
        for operation_id in list(self.active_operations.keys()):
            await self.cancel_operation(operation_id)
        
        # 关闭线程池
        self.thread_pool.shutdown(wait=True)
        
        # 清理异步文件操作模块
        # await self.async_file_ops.cleanup()  # 如果模块有cleanup方法
    
    def get_manager_statistics(self) -> Dict[str, Any]:
        """获取管理器统计信息
        
        Returns:
            统计信息字典
        """
        return {
            "active_operations": len(self.active_operations),
            "completed_operations": len(self.operation_results),
            "total_operations": len(self.active_operations) + len(self.operation_results),
            "thread_pool_threads": self.thread_pool._threads if hasattr(self.thread_pool, '_threads') else 0,
            "configuration": self.config.to_dict()
        }


class AsyncOperationIntegration:
    """异步操作与MCP服务器的集成接口"""
    
    def __init__(self, operation_manager: AsyncOperationManager):
        """初始化集成接口
        
        Args:
            operation_manager: 异步操作管理器
        """
        self.operation_manager = operation_manager
        logger.info("Async operation integration initialized")
    
    async def handle_async_file_create(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """处理异步文件创建请求"""
        try:
            operation_id = await self.operation_manager.start_file_operation(
                "create",
                path=arguments["path"],
                content=arguments.get("content", ""),
                mode=arguments.get("mode", 0o644),
                parents=arguments.get("parents", True),
                exist_ok=arguments.get("exist_ok", False)
            )
            
            return {
                "success": True,
                "operation_id": operation_id,
                "message": f"Async file creation started",
                "data": {
                    "path": arguments["path"],
                    "operation_type": "create"
                }
            }
            
        except Exception as e:
            logger.error(f"Async file create failed: {e}")
            return ErrorHandler.handle_file_system_error(e, "async create file", arguments.get("path"))
    
    async def handle_async_file_copy(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """处理异步文件复制请求"""
        try:
            operation_id = await self.operation_manager.start_file_operation(
                "copy",
                source=arguments["source"],
                destination=arguments["destination"],
                preserve_metadata=arguments.get("preserve_metadata", True),
                overwrite=arguments.get("overwrite", False)
            )
            
            return {
                "success": True,
                "operation_id": operation_id,
                "message": f"Async file copy started",
                "data": {
                    "source": arguments["source"],
                    "destination": arguments["destination"],
                    "operation_type": "copy"
                }
            }
            
        except Exception as e:
            logger.error(f"Async file copy failed: {e}")
            return ErrorHandler.handle_file_system_error(e, "async copy file", arguments.get("source"))
    
    async def handle_async_operation_status(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """获取异步操作状态"""
        try:
            operation_id = arguments["operation_id"]
            status = await self.operation_manager.get_operation_status(operation_id)
            
            if status is None:
                return {
                    "success": False,
                    "error_code": ErrorCodes.OPERATION_NOT_FOUND,
                    "message": f"Operation {operation_id} not found"
                }
            
            return {
                "success": True,
                "data": status
            }
            
        except Exception as e:
            logger.error(f"Get operation status failed: {e}")
            return {
                "success": False,
                "error_code": ErrorCodes.OPERATION_FAILED,
                "message": f"Failed to get operation status: {str(e)}"
            }
    
    async def handle_async_operation_cancel(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """取消异步操作"""
        try:
            operation_id = arguments["operation_id"]
            cancelled = await self.operation_manager.cancel_operation(operation_id)
            
            return {
                "success": cancelled,
                "message": f"Operation {operation_id} {'cancelled' if cancelled else 'not found or already completed'}",
                "data": {
                    "operation_id": operation_id,
                    "cancelled": cancelled
                }
            }
            
        except Exception as e:
            logger.error(f"Cancel operation failed: {e}")
            return {
                "success": False,
                "error_code": ErrorCodes.OPERATION_FAILED,
                "message": f"Failed to cancel operation: {str(e)}"
            }
    
    async def handle_list_operations(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """列出所有操作"""
        try:
            active_operations = await self.operation_manager.list_active_operations()
            statistics = self.operation_manager.get_manager_statistics()
            
            return {
                "success": True,
                "data": {
                    "active_operations": active_operations,
                    "statistics": statistics
                }
            }
            
        except Exception as e:
            logger.error(f"List operations failed: {e}")
            return {
                "success": False,
                "error_code": ErrorCodes.OPERATION_FAILED,
                "message": f"Failed to list operations: {str(e)}"
            }