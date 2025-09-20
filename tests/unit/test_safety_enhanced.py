"""测试安全管理器增强功能"""

import pytest
from unittest.mock import Mock, patch
from pathlib import Path

from windows_file_operations_mcp.utils.safety import SafetyManager
from windows_file_operations_mcp.models.data_models import ErrorCodes


class TestSafetyManagerEnhancements:
    """测试安全管理器的新功能"""
    
    @pytest.fixture
    def safety_manager(self):
        """创建安全管理器实例"""
        return SafetyManager(strict_mode=True)
    
    def test_set_strict_mode(self, safety_manager):
        """测试设置严格模式"""
        # 初始状态
        assert safety_manager.strict_mode is True
        
        # 关闭严格模式
        safety_manager.set_strict_mode(False)
        assert safety_manager.strict_mode is False
        
        # 开启严格模式
        safety_manager.set_strict_mode(True)
        assert safety_manager.strict_mode is True
    
    def test_is_operation_destructive(self, safety_manager):
        """测试判断操作是否具有破坏性"""
        # 破坏性操作
        assert safety_manager.is_operation_destructive("file_delete") is True
        assert safety_manager.is_operation_destructive("dir_delete") is True
        assert safety_manager.is_operation_destructive("file_move") is True
        
        # 非破坏性操作
        assert safety_manager.is_operation_destructive("file_info") is False
        assert safety_manager.is_operation_destructive("dir_list") is False
        assert safety_manager.is_operation_destructive("unknown_operation") is False
    
    def test_is_operation_privileged(self, safety_manager):
        """测试判断操作是否需要特权"""
        # 特权操作
        assert safety_manager.is_operation_privileged("win_acl_get") is True
        assert safety_manager.is_operation_privileged("win_acl_set") is True
        assert safety_manager.is_operation_privileged("proc_file_locks") is True
        
        # 非特权操作
        assert safety_manager.is_operation_privileged("file_create") is False
        assert safety_manager.is_operation_privileged("dir_list") is False
    
    def test_blocked_paths_management(self, safety_manager):
        """测试阻止路径管理"""
        test_path = "C:\\test\\blocked"
        
        # 添加阻止路径
        safety_manager.add_blocked_path(test_path)
        blocked_paths = safety_manager.get_blocked_paths()
        assert test_path in blocked_paths or str(Path(test_path)) in blocked_paths
        
        # 移除阻止路径
        removed = safety_manager.remove_blocked_path(test_path)
        assert removed is True
        blocked_paths = safety_manager.get_blocked_paths()
        assert test_path not in blocked_paths
    
    def test_allowed_paths_management(self, safety_manager):
        """测试允许路径管理"""
        test_path = "C:\\test\\allowed"
        
        # 添加允许路径
        safety_manager.add_allowed_path(test_path)
        allowed_paths = safety_manager.get_allowed_paths()
        assert test_path in allowed_paths or str(Path(test_path)) in allowed_paths
        
        # 移除允许路径
        removed = safety_manager.remove_allowed_path(test_path)
        assert removed is True
        allowed_paths = safety_manager.get_allowed_paths()
        assert test_path not in allowed_paths
    
    def test_clear_paths(self, safety_manager):
        """测试清除路径"""
        # 添加一些路径
        safety_manager.add_blocked_path("C:\\test1")
        safety_manager.add_blocked_path("C:\\test2")
        safety_manager.add_allowed_path("C:\\allowed1")
        safety_manager.add_allowed_path("C:\\allowed2")
        
        # 清除阻止路径
        count = safety_manager.clear_blocked_paths()
        assert count == 2
        assert len(safety_manager.get_blocked_paths()) == 0
        
        # 清除允许路径
        count = safety_manager.clear_allowed_paths()
        assert count == 2
        assert len(safety_manager.get_allowed_paths()) == 0
    
    @pytest.mark.asyncio
    async def test_validate_batch_operations(self, safety_manager):
        """测试批量操作验证"""
        operations = [
            {
                "tool_name": "file_create",
                "arguments": {"path": "C:\\test\\file1.txt", "content": "test"}
            },
            {
                "tool_name": "file_delete",
                "arguments": {"path": "C:\\test\\file2.txt", "confirm": True}
            },
            {
                "tool_name": "dir_list",
                "arguments": {"path": "C:\\test"}
            }
        ]
        
        with patch.object(safety_manager, 'validate_operation') as mock_validate:
            # 模拟所有操作都通过验证
            mock_validate.return_value = {"allowed": True}
            
            result = await safety_manager.validate_batch_operations(operations)
            
            assert result["allowed"] is True
            assert result["total_operations"] == 3
            assert result["valid_operations"] == 3
            assert result["invalid_operations"] == 0
            assert "overall_risk_level" in result
            assert "recommendations" in result
    
    @pytest.mark.asyncio
    async def test_validate_batch_operations_with_failures(self, safety_manager):
        """测试批量操作验证（包含失败情况）"""
        operations = [
            {
                "tool_name": "file_delete",
                "arguments": {"path": "C:\\Windows\\System32\\important.dll"}
            }
        ]
        
        with patch.object(safety_manager, 'validate_operation') as mock_validate:
            # 模拟操作被阻止
            mock_validate.return_value = {
                "allowed": False,
                "reason": "System file protected"
            }
            
            result = await safety_manager.validate_batch_operations(operations)
            
            assert result["allowed"] is False
            assert result["total_operations"] == 1
            assert result["valid_operations"] == 0
            assert result["invalid_operations"] == 1


if __name__ == "__main__":
    pytest.main(["-v", __file__])