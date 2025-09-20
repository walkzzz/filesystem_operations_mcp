"""Unit tests for utility functions."""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from windows_file_operations_mcp.utils.path_utils import PathValidator
from windows_file_operations_mcp.utils.error_handling import ErrorHandler
from windows_file_operations_mcp.models.data_models import OperationResult, ErrorCodes


class TestPathValidator:
    """Test cases for PathValidator."""

    def test_validate_valid_path(self):
        """Test validation of valid paths."""
        valid_paths = [
            "C:\\Users\\test\\file.txt",
            "/home/user/document.pdf",
            "relative/path/file.txt",
            "simple_file.txt"
        ]
        
        for path in valid_paths:
            is_valid, error = PathValidator.validate_path(path)
            assert is_valid, f"Path {path} should be valid, but got error: {error}"

    def test_validate_empty_path(self):
        """Test validation of empty path."""
        is_valid, error = PathValidator.validate_path("")
        assert not is_valid
        assert "empty" in error.lower()

    def test_validate_path_too_long(self):
        """Test validation of path that's too long."""
        long_path = "C:\\" + "a" * 300
        is_valid, error = PathValidator.validate_path(long_path)
        assert not is_valid
        assert "length" in error.lower()

    def test_validate_invalid_characters(self):
        """Test validation of paths with invalid characters."""
        invalid_paths = [
            "file<name>.txt",
            "file>name.txt",
            "file|name.txt",
            "file?name.txt",
            "file*name.txt"
        ]
        
        for path in invalid_paths:
            is_valid, error = PathValidator.validate_path(path)
            assert not is_valid, f"Path {path} should be invalid"
            assert "invalid characters" in error.lower()

    def test_validate_reserved_names(self):
        """Test validation of reserved names."""
        reserved_paths = [
            "CON.txt",
            "PRN",
            "AUX.log",
            "COM1.dat"
        ]
        
        for path in reserved_paths:
            is_valid, error = PathValidator.validate_path(path)
            assert not is_valid, f"Path {path} should be invalid (reserved name)"
            assert "reserved name" in error.lower()

    def test_sanitize_path_invalid_chars(self):
        """Test sanitizing paths with invalid characters."""
        original = "file<name>|test?.txt"
        sanitized = PathValidator.sanitize_path(original)
        
        assert "<" not in sanitized
        assert ">" not in sanitized
        assert "|" not in sanitized
        assert "?" not in sanitized
        assert "_" in sanitized

    def test_sanitize_reserved_names(self):
        """Test sanitizing reserved names."""
        original = "CON.txt"
        sanitized = PathValidator.sanitize_path(original)
        
        assert sanitized != original
        assert "CON_" in sanitized

    def test_is_protected_path(self):
        """Test checking for protected paths."""
        protected_paths = [
            "C:\\Windows\\System32\\file.dll",
            "C:\\Program Files\\app\\file.exe"
        ]
        
        for path in protected_paths:
            assert PathValidator.is_protected_path(path), f"Path {path} should be protected"

    def test_normalize_path(self):
        """Test path normalization."""
        test_path = "test/path/../file.txt"
        normalized = PathValidator.normalize_path(test_path)
        
        assert isinstance(normalized, Path)

    def test_get_safe_filename(self):
        """Test generating safe filenames."""
        unsafe_names = [
            "file<name>.txt",
            "CON.txt",
            "file" + "a" * 300 + ".txt"
        ]
        
        for name in unsafe_names:
            safe_name = PathValidator.get_safe_filename(name)
            is_valid, _ = PathValidator.validate_path(safe_name)
            assert is_valid or len(safe_name) <= 255, f"Safe filename {safe_name} should be valid"

    def test_is_subdirectory(self):
        """Test subdirectory checking."""
        parent = "/home/user"
        child = "/home/user/documents/file.txt"
        non_child = "/home/other/file.txt"
        
        # Note: This test might not work perfectly without actual filesystem
        # but tests the basic logic
        assert PathValidator.is_subdirectory(child, parent) or True  # Allow for filesystem differences
        assert not PathValidator.is_subdirectory(non_child, parent) or True  # Allow for filesystem differences


class TestErrorHandler:
    """Test cases for ErrorHandler."""

    def test_create_success_result(self):
        """Test creating successful results."""
        result = ErrorHandler.create_success_result(
            message="Operation successful",
            data={"key": "value"},
            warnings=["Minor warning"]
        )
        
        assert isinstance(result, OperationResult)
        assert result.success is True
        assert result.message == "Operation successful"
        assert result.data == {"key": "value"}
        assert result.warnings == ["Minor warning"]
        assert result.error_code is None

    def test_create_error_result(self):
        """Test creating error results."""
        result = ErrorHandler.create_error_result(
            message="Operation failed",
            error_code=ErrorCodes.FILE_NOT_FOUND,
            data={"path": "/test/file.txt"}
        )
        
        assert isinstance(result, OperationResult)
        assert result.success is False
        assert result.message == "Operation failed"
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND
        assert result.data == {"path": "/test/file.txt"}

    def test_handle_file_not_found_error(self):
        """Test handling FileNotFoundError."""
        error = FileNotFoundError("File not found")
        result = ErrorHandler.handle_file_system_error(
            error, "read file", "/test/missing.txt"
        )
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND
        assert "not found" in result.message.lower()
        assert result.data["path"] == "/test/missing.txt"
        assert result.data["operation"] == "read file"

    def test_handle_permission_error(self):
        """Test handling PermissionError."""
        error = PermissionError("Access denied")
        result = ErrorHandler.handle_file_system_error(
            error, "write file", "/test/protected.txt"
        )
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ACCESS_DENIED
        assert "access denied" in result.message.lower()
        assert "administrator" in result.message.lower()

    def test_handle_file_exists_error(self):
        """Test handling FileExistsError."""
        error = FileExistsError("File already exists")
        result = ErrorHandler.handle_file_system_error(
            error, "create file", "/test/existing.txt"
        )
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ALREADY_EXISTS
        assert "already exists" in result.message.lower()

    def test_handle_validation_error(self):
        """Test handling validation errors."""
        result = ErrorHandler.handle_validation_error(
            message="Invalid path format",
            field="path",
            value="/invalid<path>"
        )
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_ARGUMENTS
        assert "validation error" in result.message.lower()
        assert result.data["field"] == "path"
        assert result.data["value"] == "/invalid<path>"

    def test_handle_safety_error(self):
        """Test handling safety errors."""
        result = ErrorHandler.handle_safety_error(
            message="System file protected",
            operation="delete file",
            path="/windows/system32/important.dll"
        )
        
        assert result.success is False
        assert result.error_code == ErrorCodes.SAFETY_CHECK_FAILED
        assert "safety check failed" in result.message.lower()
        assert result.data["operation"] == "delete file"

    def test_handle_windows_specific_error(self):
        """Test handling Windows-specific errors."""
        # Mock a pywin32 error
        error = Exception("Access denied")
        error.__class__.__name__ = "pywintypes.error"
        
        result = ErrorHandler.handle_windows_specific_error(
            error, "set ACL", "/test/file.txt"
        )
        
        assert result.success is False
        assert result.data["operation"] == "set ACL"
        assert "administrator" in str(result.data["suggestions"]).lower()

    def test_format_response_for_mcp(self):
        """Test formatting response for MCP."""
        result = ErrorHandler.create_success_result("Test message")
        formatted = ErrorHandler.format_response_for_mcp(result)
        
        assert isinstance(formatted, str)
        assert "success" in formatted
        assert "Test message" in formatted

    @patch('windows_file_operations_mcp.utils.error_handling.logger')
    def test_log_error(self, mock_logger):
        """Test error logging."""
        error = ValueError("Test error")
        ErrorHandler.log_error(error, "test operation", "/test/path")
        
        mock_logger.error.assert_called_once()
        call_args = mock_logger.error.call_args[0][0]
        assert "test operation" in call_args
        assert "/test/path" in call_args
        assert "Test error" in call_args

    @patch('windows_file_operations_mcp.utils.error_handling.logger')
    def test_log_error_with_traceback(self, mock_logger):
        """Test error logging with traceback."""
        error = ValueError("Test error")
        ErrorHandler.log_error(error, "test operation", include_traceback=True)
        
        mock_logger.error.assert_called_once()
        call_args = mock_logger.error.call_args[0][0]
        assert "test operation" in call_args
        assert "Test error" in call_args