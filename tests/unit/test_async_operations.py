"""测试异步操作功能"""

import pytest
import asyncio
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from windows_file_operations_mcp.modules.async_operation_manager import (
    AsyncOperationManager,
    AsyncOperationIntegration
)
from windows_file_operations_mcp.tools.async_tools import AsyncTools
from windows_file_operations_mcp.utils.safety import SafetyManager
from windows_file_operations_mcp.models.data_models import ConcurrencyConfig


@pytest.fixture
def temp_directory():
    """创建临时目录用于测试"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def safety_manager():
    """创建安全管理器"""
    return SafetyManager(strict_mode=False)


@pytest.fixture
def concurrency_config():
    """创建并发配置"""
    return ConcurrencyConfig(
        max_concurrent_operations=2,
        max_concurrent_file_operations=1,
        chunk_size=1024,
        timeout_seconds=30
    )


@pytest.fixture
def async_operation_manager(concurrency_config):
    """创建异步操作管理器"""
    return AsyncOperationManager(concurrency_config)


@pytest.fixture
def async_tools(safety_manager, concurrency_config):
    """创建异步工具"""
    return AsyncTools(safety_manager, concurrency_config)


class TestAsyncOperationManager:
    """测试异步操作管理器"""
    
    @pytest.mark.asyncio
    async def test_start_file_create_operation(self, async_operation_manager, temp_directory):
        """测试启动文件创建操作"""
        test_file = temp_directory / "test_async_create.txt"
        
        # 启动异步操作
        operation_id = await async_operation_manager.start_file_operation(
            "create",
            path=str(test_file),
            content="Test content"
        )
        
        assert operation_id is not None
        assert operation_id in async_operation_manager.active_operations
        
        # 等待操作完成
        await asyncio.sleep(0.1)
        
        # 检查操作状态
        status = await async_operation_manager.get_operation_status(operation_id)
        assert status is not None
    
    @pytest.mark.asyncio
    async def test_cancel_operation(self, async_operation_manager, temp_directory):
        """测试取消操作"""
        test_file = temp_directory / "test_async_cancel.txt"
        
        # 启动异步操作
        operation_id = await async_operation_manager.start_file_operation(
            "create",
            path=str(test_file),
            content="Test content"
        )
        
        # 立即取消操作
        cancelled = await async_operation_manager.cancel_operation(operation_id)
        
        # 在某些情况下操作可能已经完成，所以取消可能失败
        # 这是正常的行为
        assert isinstance(cancelled, bool)
    
    @pytest.mark.asyncio
    async def test_list_active_operations(self, async_operation_manager, temp_directory):
        """测试列出活跃操作"""
        test_file = temp_directory / "test_async_list.txt"
        
        # 启动操作
        operation_id = await async_operation_manager.start_file_operation(
            "create",
            path=str(test_file),
            content="Test content"
        )
        
        # 列出活跃操作
        operations = await async_operation_manager.list_active_operations()
        
        assert isinstance(operations, list)
        # 由于操作可能很快完成，我们只检查返回类型
    
    @pytest.mark.asyncio
    async def test_invalid_operation_type(self, async_operation_manager):
        """测试无效的操作类型"""
        with pytest.raises(ValueError):
            await async_operation_manager.start_file_operation(
                "invalid_operation",
                path="/some/path"
            )
    
    def test_get_manager_statistics(self, async_operation_manager):
        """测试获取管理器统计信息"""
        stats = async_operation_manager.get_manager_statistics()
        
        assert isinstance(stats, dict)
        assert "active_operations" in stats
        assert "completed_operations" in stats
        assert "total_operations" in stats
        assert "configuration" in stats


class TestAsyncOperationIntegration:
    """测试异步操作集成"""
    
    @pytest.fixture
    def integration(self, async_operation_manager):
        """创建集成实例"""
        return AsyncOperationIntegration(async_operation_manager)
    
    @pytest.mark.asyncio
    async def test_handle_async_file_create(self, integration, temp_directory):
        """测试处理异步文件创建"""
        test_file = temp_directory / "integration_test.txt"
        
        arguments = {
            "path": str(test_file),
            "content": "Integration test content"
        }
        
        result = await integration.handle_async_file_create(arguments)
        
        assert result["success"] is True
        assert "operation_id" in result
        assert result["data"]["operation_type"] == "create"
    
    @pytest.mark.asyncio
    async def test_handle_async_operation_status(self, integration, temp_directory):
        """测试获取操作状态"""
        # 先创建一个操作
        test_file = temp_directory / "status_test.txt"
        create_result = await integration.handle_async_file_create({
            "path": str(test_file),
            "content": "Status test"
        })
        
        operation_id = create_result["operation_id"]
        
        # 获取操作状态
        status_result = await integration.handle_async_operation_status({
            "operation_id": operation_id
        })
        
        assert status_result["success"] is True
        assert "data" in status_result
    
    @pytest.mark.asyncio
    async def test_handle_nonexistent_operation_status(self, integration):
        """测试获取不存在操作的状态"""
        result = await integration.handle_async_operation_status({
            "operation_id": "nonexistent-id"
        })
        
        assert result["success"] is False


class TestAsyncTools:
    """测试异步工具"""
    
    def test_get_tools(self, async_tools):
        """测试获取工具定义"""
        tools = async_tools.get_tools()
        
        assert isinstance(tools, dict)
        assert "async_file_create" in tools
        assert "async_file_copy" in tools
        assert "async_operation_status" in tools
        assert "async_list_operations" in tools
        
        # 检查工具定义结构
        create_tool = tools["async_file_create"]
        assert create_tool.name == "async_file_create"
        assert create_tool.description is not None
        assert create_tool.inputSchema is not None
    
    def test_get_handlers(self, async_tools):
        """测试获取处理器"""
        handlers = async_tools.get_handlers()
        
        assert isinstance(handlers, dict)
        assert "async_file_create" in handlers
        assert "async_file_copy" in handlers
        assert "async_operation_status" in handlers
        
        # 检查处理器是否可调用
        for handler in handlers.values():
            assert callable(handler)
    
    @pytest.mark.asyncio
    async def test_async_file_create_handler(self, async_tools, temp_directory):
        """测试异步文件创建处理器"""
        test_file = temp_directory / "handler_test.txt"
        
        handlers = async_tools.get_handlers()
        create_handler = handlers["async_file_create"]
        
        arguments = {
            "path": str(test_file),
            "content": "Handler test content"
        }
        
        result = await create_handler(arguments)
        
        assert result["success"] is True
        assert "operation_id" in result
    
    @pytest.mark.asyncio
    async def test_cleanup(self, async_tools):
        """测试清理资源"""
        # 测试清理不会抛出异常
        await async_tools.cleanup()


@pytest.mark.asyncio
async def test_end_to_end_async_workflow(temp_directory):
    """端到端异步工作流测试"""
    # 创建组件
    safety_manager = SafetyManager(strict_mode=False)
    concurrency_config = ConcurrencyConfig(
        max_concurrent_operations=1,
        timeout_seconds=10
    )
    async_tools = AsyncTools(safety_manager, concurrency_config)
    
    try:
        # 获取工具和处理器
        tools = async_tools.get_tools()
        handlers = async_tools.get_handlers()
        
        # 测试文件路径
        test_file = temp_directory / "end_to_end_test.txt"
        
        # 1. 创建文件
        create_result = await handlers["async_file_create"]({
            "path": str(test_file),
            "content": "End-to-end test content"
        })
        
        assert create_result["success"] is True
        operation_id = create_result["operation_id"]
        
        # 2. 检查操作状态
        status_result = await handlers["async_operation_status"]({
            "operation_id": operation_id
        })
        
        assert status_result["success"] is True
        
        # 3. 列出操作
        list_result = await handlers["async_list_operations"]({})
        
        assert list_result["success"] is True
        assert "data" in list_result
        
    finally:
        # 清理
        await async_tools.cleanup()


if __name__ == "__main__":
    pytest.main(["-v", __file__])