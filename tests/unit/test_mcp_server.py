"""Unit tests for the MCP server core functionality."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from windows_file_operations_mcp.server.mcp_server import WindowsFileOperationsMCPServer
from windows_file_operations_mcp.server.tool_registry import ToolRegistry
from windows_file_operations_mcp.utils.safety import SafetyManager


class TestWindowsFileOperationsMCPServer:
    """Test cases for WindowsFileOperationsMCPServer."""

    def test_server_initialization(self):
        """Test server initializes correctly."""
        server = WindowsFileOperationsMCPServer()
        
        assert server.server is not None
        assert server.safety_manager is not None
        assert server.tool_registry is not None
        assert isinstance(server.safety_manager, SafetyManager)
        assert isinstance(server.tool_registry, ToolRegistry)

    def test_get_tool_count(self):
        """Test getting tool count."""
        server = WindowsFileOperationsMCPServer()
        
        # Initially should have 0 tools
        assert server.get_tool_count() == 0

    def test_get_tool_names(self):
        """Test getting tool names."""
        server = WindowsFileOperationsMCPServer()
        
        # Initially should have empty list
        assert server.get_tool_names() == []

    @pytest.mark.asyncio
    async def test_stop_server(self):
        """Test server stop functionality."""
        server = WindowsFileOperationsMCPServer()
        
        with patch.object(server.tool_registry, 'cleanup', new_callable=AsyncMock) as mock_cleanup:
            await server.stop()
            mock_cleanup.assert_called_once()


class TestToolRegistry:
    """Test cases for ToolRegistry."""

    def test_registry_initialization(self):
        """Test registry initializes correctly."""
        safety_manager = SafetyManager()
        registry = ToolRegistry(safety_manager)
        
        assert registry.safety_manager is safety_manager
        assert len(registry.get_all_tools()) == 0

    def test_has_tool_empty_registry(self):
        """Test has_tool with empty registry."""
        safety_manager = SafetyManager()
        registry = ToolRegistry(safety_manager)
        
        assert not registry.has_tool("nonexistent_tool")

    def test_get_tool_empty_registry(self):
        """Test get_tool with empty registry."""
        safety_manager = SafetyManager()
        registry = ToolRegistry(safety_manager)
        
        assert registry.get_tool("nonexistent_tool") is None

    @pytest.mark.asyncio
    async def test_execute_nonexistent_tool(self):
        """Test executing a tool that doesn't exist."""
        safety_manager = SafetyManager()
        registry = ToolRegistry(safety_manager)
        
        result = await registry.execute_tool("nonexistent_tool", {})
        
        assert result["success"] is False
        assert result["error_code"] == "TOOL_NOT_FOUND"
        assert "nonexistent_tool" in result["message"]

    def test_get_tool_info_empty_registry(self):
        """Test getting tool info from empty registry."""
        safety_manager = SafetyManager()
        registry = ToolRegistry(safety_manager)
        
        info = registry.get_tool_info()
        
        assert info["total_tools"] == 0
        assert info["tools"] == {}

    @pytest.mark.asyncio
    async def test_cleanup(self):
        """Test registry cleanup."""
        safety_manager = SafetyManager()
        registry = ToolRegistry(safety_manager)
        
        # Should not raise any exceptions
        await registry.cleanup()


class TestSafetyManager:
    """Test cases for SafetyManager."""

    def test_safety_manager_initialization(self):
        """Test safety manager initializes correctly."""
        safety_manager = SafetyManager()
        assert safety_manager is not None

    @pytest.mark.asyncio
    async def test_validate_operation_basic(self):
        """Test basic operation validation."""
        safety_manager = SafetyManager()
        
        result = await safety_manager.validate_operation("test_tool", {"arg": "value"})
        
        assert result["allowed"] is True
        assert "reason" in result
        assert result["tool_name"] == "test_tool"
        assert result["arguments"] == {"arg": "value"}