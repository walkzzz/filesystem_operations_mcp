"""Unit tests for file tools."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from windows_file_operations_mcp.tools.file_tools import FileTools
from windows_file_operations_mcp.utils.safety import SafetyManager
from windows_file_operations_mcp.models.data_models import OperationResult


class TestFileTools:
    """Test cases for FileTools."""

    @pytest.fixture
    def file_tools(self):
        """Create FileTools instance for testing."""
        safety_manager = SafetyManager()
        return FileTools(safety_manager)

    def test_file_tools_initialization(self, file_tools):
        """Test FileTools initializes correctly."""
        assert file_tools.file_ops is not None
        assert file_tools.safety_manager is not None

    def test_get_tools(self, file_tools):
        """Test getting all file tools."""
        tools = file_tools.get_tools()
        
        expected_tools = [
            "file_create", "file_delete", "file_copy", "file_move",
            "file_info", "file_touch", "file_compare", "file_set_attributes"
        ]
        
        assert len(tools) == len(expected_tools)
        for tool_name in expected_tools:
            assert tool_name in tools
            assert tools[tool_name].name == tool_name
            assert tools[tool_name].description is not None
            assert tools[tool_name].inputSchema is not None

    def test_get_handlers(self, file_tools):
        """Test getting all file handlers."""
        handlers = file_tools.get_handlers()
        
        expected_handlers = [
            "file_create", "file_delete", "file_copy", "file_move",
            "file_info", "file_touch", "file_compare", "file_set_attributes"
        ]
        
        assert len(handlers) == len(expected_handlers)
        for handler_name in expected_handlers:
            assert handler_name in handlers
            assert callable(handlers[handler_name])

    def test_file_create_tool_schema(self, file_tools):
        """Test file_create tool schema."""
        tool = file_tools._create_file_create_tool()
        
        assert tool.name == "file_create"
        assert "create" in tool.description.lower()
        
        schema = tool.inputSchema
        assert schema["type"] == "object"
        assert "path" in schema["required"]
        assert "path" in schema["properties"]
        assert "content" in schema["properties"]
        assert "mode" in schema["properties"]

    def test_file_delete_tool_schema(self, file_tools):
        """Test file_delete tool schema."""
        tool = file_tools._create_file_delete_tool()
        
        assert tool.name == "file_delete"
        assert "delete" in tool.description.lower()
        
        schema = tool.inputSchema
        assert "path" in schema["required"]
        assert "use_recycle_bin" in schema["properties"]
        assert "force" in schema["properties"]
        assert "confirm" in schema["properties"]

    def test_file_copy_tool_schema(self, file_tools):
        """Test file_copy tool schema."""
        tool = file_tools._create_file_copy_tool()
        
        assert tool.name == "file_copy"
        assert "copy" in tool.description.lower()
        
        schema = tool.inputSchema
        assert "source" in schema["required"]
        assert "destination" in schema["required"]
        assert "preserve_metadata" in schema["properties"]
        assert "overwrite" in schema["properties"]

    @pytest.mark.asyncio
    async def test_handle_file_create_success(self, file_tools):
        """Test successful file_create handler."""
        mock_result = OperationResult(success=True, message="File created")
        
        with patch.object(file_tools.file_ops, 'create_file', return_value=mock_result):
            result = await file_tools._handle_file_create({
                "path": "/test/file.txt",
                "content": "test content"
            })
            
            assert result["success"] is True
            assert result["message"] == "File created"

    @pytest.mark.asyncio
    async def test_handle_file_create_error(self, file_tools):
        """Test file_create handler with error."""
        with patch.object(file_tools.file_ops, 'create_file', side_effect=Exception("Test error")):
            result = await file_tools._handle_file_create({
                "path": "/test/file.txt"
            })
            
            assert result["success"] is False
            assert "Test error" in result["error"]
            assert result["tool"] == "file_create"

    @pytest.mark.asyncio
    async def test_handle_file_delete_success(self, file_tools):
        """Test successful file_delete handler."""
        mock_result = OperationResult(success=True, message="File deleted")
        
        with patch.object(file_tools.file_ops, 'delete_file', return_value=mock_result):
            result = await file_tools._handle_file_delete({
                "path": "/test/file.txt",
                "use_recycle_bin": True
            })
            
            assert result["success"] is True
            assert result["message"] == "File deleted"

    @pytest.mark.asyncio
    async def test_handle_file_copy_success(self, file_tools):
        """Test successful file_copy handler."""
        mock_result = OperationResult(success=True, message="File copied")
        
        with patch.object(file_tools.file_ops, 'copy_file', return_value=mock_result):
            result = await file_tools._handle_file_copy({
                "source": "/test/source.txt",
                "destination": "/test/dest.txt"
            })
            
            assert result["success"] is True
            assert result["message"] == "File copied"

    @pytest.mark.asyncio
    async def test_handle_file_move_success(self, file_tools):
        """Test successful file_move handler."""
        mock_result = OperationResult(success=True, message="File moved")
        
        with patch.object(file_tools.file_ops, 'move_file', return_value=mock_result):
            result = await file_tools._handle_file_move({
                "source": "/test/source.txt",
                "destination": "/test/dest.txt"
            })
            
            assert result["success"] is True
            assert result["message"] == "File moved"

    @pytest.mark.asyncio
    async def test_handle_file_info_success(self, file_tools):
        """Test successful file_info handler."""
        mock_result = OperationResult(success=True, message="File info retrieved")
        
        with patch.object(file_tools.file_ops, 'get_file_info', return_value=mock_result):
            result = await file_tools._handle_file_info({
                "path": "/test/file.txt"
            })
            
            assert result["success"] is True
            assert result["message"] == "File info retrieved"

    @pytest.mark.asyncio
    async def test_handle_file_touch_success(self, file_tools):
        """Test successful file_touch handler."""
        mock_result = OperationResult(success=True, message="File touched")
        
        with patch.object(file_tools.file_ops, 'touch_file', return_value=mock_result):
            result = await file_tools._handle_file_touch({
                "path": "/test/file.txt",
                "create_if_missing": True
            })
            
            assert result["success"] is True
            assert result["message"] == "File touched"

    @pytest.mark.asyncio
    async def test_handle_file_touch_with_times(self, file_tools):
        """Test file_touch handler with custom times."""
        mock_result = OperationResult(success=True, message="File touched")
        
        with patch.object(file_tools.file_ops, 'touch_file', return_value=mock_result) as mock_touch:
            result = await file_tools._handle_file_touch({
                "path": "/test/file.txt",
                "access_time": "2023-01-01T12:00:00",
                "modify_time": "2023-01-01T12:00:00"
            })
            
            assert result["success"] is True
            # Verify that datetime objects were passed
            mock_touch.assert_called_once()
            call_args = mock_touch.call_args
            assert isinstance(call_args.kwargs.get('access_time'), datetime)
            assert isinstance(call_args.kwargs.get('modify_time'), datetime)

    @pytest.mark.asyncio
    async def test_handle_file_compare_success(self, file_tools):
        """Test successful file_compare handler."""
        mock_result = OperationResult(success=True, message="Files compared")
        
        with patch.object(file_tools.file_ops, 'compare_files', return_value=mock_result):
            result = await file_tools._handle_file_compare({
                "file1": "/test/file1.txt",
                "file2": "/test/file2.txt",
                "compare_content": True
            })
            
            assert result["success"] is True
            assert result["message"] == "Files compared"

    @pytest.mark.asyncio
    async def test_handle_file_set_attributes_success(self, file_tools):
        """Test successful file_set_attributes handler."""
        mock_result = OperationResult(success=True, message="Attributes set")
        
        with patch.object(file_tools.file_ops, 'set_file_attributes', return_value=mock_result):
            result = await file_tools._handle_file_set_attributes({
                "path": "/test/file.txt",
                "hidden": True,
                "readonly": False
            })
            
            assert result["success"] is True
            assert result["message"] == "Attributes set"

    def test_file_touch_tool_datetime_schema(self, file_tools):
        """Test file_touch tool has proper datetime schema."""
        tool = file_tools._create_file_touch_tool()
        
        schema = tool.inputSchema
        assert "access_time" in schema["properties"]
        assert "modify_time" in schema["properties"]
        assert schema["properties"]["access_time"]["format"] == "date-time"
        assert schema["properties"]["modify_time"]["format"] == "date-time"

    def test_file_compare_tool_schema(self, file_tools):
        """Test file_compare tool schema."""
        tool = file_tools._create_file_compare_tool()
        
        assert tool.name == "file_compare"
        assert "compare" in tool.description.lower()
        
        schema = tool.inputSchema
        assert "file1" in schema["required"]
        assert "file2" in schema["required"]
        assert "compare_content" in schema["properties"]
        assert schema["properties"]["compare_content"]["default"] is True

    def test_file_set_attributes_tool_schema(self, file_tools):
        """Test file_set_attributes tool schema."""
        tool = file_tools._create_file_set_attributes_tool()
        
        assert tool.name == "file_set_attributes"
        assert "windows" in tool.description.lower()
        
        schema = tool.inputSchema
        assert "path" in schema["required"]
        assert "hidden" in schema["properties"]
        assert "readonly" in schema["properties"]
        assert "system" in schema["properties"]

    @pytest.mark.asyncio
    async def test_all_handlers_have_error_handling(self, file_tools):
        """Test that all handlers have proper error handling."""
        handlers = file_tools.get_handlers()
        
        for handler_name, handler_func in handlers.items():
            # Mock the underlying operation to raise an exception
            operation_method = getattr(file_tools.file_ops, handler_name.replace('_', '_').split('_', 1)[1] + ('_file' if 'file' not in handler_name else ''), None)
            
            if operation_method:
                with patch.object(file_tools.file_ops, operation_method.__name__, side_effect=Exception("Test error")):
                    # Call handler with minimal valid arguments
                    test_args = {"path": "/test/file.txt"}
                    if handler_name in ["file_copy", "file_move"]:
                        test_args["destination"] = "/test/dest.txt"
                    elif handler_name == "file_compare":
                        test_args = {"file1": "/test/file1.txt", "file2": "/test/file2.txt"}
                    
                    result = await handler_func(test_args)
                    
                    assert result["success"] is False
                    assert "error" in result
                    assert result["tool"] == handler_name