"""Unit tests for data models."""

import pytest
from datetime import datetime
from pathlib import Path

from windows_file_operations_mcp.models.data_models import (
    OperationResult,
    FileInfo,
    ProcessLockInfo,
    DirectoryTreeNode,
    DiskUsageInfo,
    WindowsACLInfo,
    OperationProgress,
    ErrorCodes
)


class TestOperationResult:
    """Test cases for OperationResult."""

    def test_success_result_creation(self):
        """Test creating a successful result."""
        result = OperationResult(
            success=True,
            message="Operation completed successfully",
            data={"key": "value"}
        )
        
        assert result.success is True
        assert result.message == "Operation completed successfully"
        assert result.data == {"key": "value"}
        assert result.error_code is None
        assert result.warnings == []

    def test_error_result_creation(self):
        """Test creating an error result."""
        result = OperationResult(
            success=False,
            message="Operation failed",
            error_code="TEST_ERROR",
            warnings=["Warning message"]
        )
        
        assert result.success is False
        assert result.message == "Operation failed"
        assert result.error_code == "TEST_ERROR"
        assert result.warnings == ["Warning message"]

    def test_to_dict_conversion(self):
        """Test converting result to dictionary."""
        result = OperationResult(
            success=True,
            message="Test message",
            data={"test": "data"},
            warnings=["test warning"]
        )
        
        result_dict = result.to_dict()
        
        assert result_dict["success"] is True
        assert result_dict["message"] == "Test message"
        assert result_dict["data"] == {"test": "data"}
        assert result_dict["error_code"] is None
        assert result_dict["warnings"] == ["test warning"]

    def test_string_representation(self):
        """Test string representation returns JSON."""
        result = OperationResult(success=True, message="Test")
        result_str = str(result)
        
        assert '"success": true' in result_str
        assert '"message": "Test"' in result_str


class TestFileInfo:
    """Test cases for FileInfo."""

    def test_file_info_creation(self):
        """Test creating FileInfo object."""
        now = datetime.now()
        file_info = FileInfo(
            path="/test/file.txt",
            size=1024,
            created=now,
            modified=now,
            accessed=now,
            permissions="rw-r--r--",
            owner="testuser",
            is_directory=False,
            is_symlink=False,
            attributes={"hidden": False}
        )
        
        assert file_info.path == "/test/file.txt"
        assert file_info.size == 1024
        assert file_info.permissions == "rw-r--r--"
        assert file_info.owner == "testuser"
        assert file_info.is_directory is False
        assert file_info.is_symlink is False
        assert file_info.attributes == {"hidden": False}

    def test_to_dict_conversion(self):
        """Test converting FileInfo to dictionary."""
        now = datetime.now()
        file_info = FileInfo(
            path="/test/file.txt",
            size=1024,
            created=now,
            modified=now,
            accessed=now,
            permissions="rw-r--r--",
            owner="testuser",
            is_directory=False,
            is_symlink=False
        )
        
        info_dict = file_info.to_dict()
        
        assert info_dict["path"] == "/test/file.txt"
        assert info_dict["size"] == 1024
        assert info_dict["permissions"] == "rw-r--r--"
        assert info_dict["owner"] == "testuser"
        assert info_dict["is_directory"] is False
        assert info_dict["is_symlink"] is False
        assert "created" in info_dict
        assert "modified" in info_dict
        assert "accessed" in info_dict


class TestProcessLockInfo:
    """Test cases for ProcessLockInfo."""

    def test_process_lock_info_creation(self):
        """Test creating ProcessLockInfo object."""
        lock_info = ProcessLockInfo(
            pid=1234,
            process_name="notepad.exe",
            file_path="/test/file.txt",
            lock_type="exclusive",
            user="testuser"
        )
        
        assert lock_info.pid == 1234
        assert lock_info.process_name == "notepad.exe"
        assert lock_info.file_path == "/test/file.txt"
        assert lock_info.lock_type == "exclusive"
        assert lock_info.user == "testuser"

    def test_to_dict_conversion(self):
        """Test converting ProcessLockInfo to dictionary."""
        lock_info = ProcessLockInfo(
            pid=1234,
            process_name="notepad.exe",
            file_path="/test/file.txt",
            lock_type="exclusive",
            user="testuser"
        )
        
        info_dict = lock_info.to_dict()
        
        assert info_dict["pid"] == 1234
        assert info_dict["process_name"] == "notepad.exe"
        assert info_dict["file_path"] == "/test/file.txt"
        assert info_dict["lock_type"] == "exclusive"
        assert info_dict["user"] == "testuser"


class TestDirectoryTreeNode:
    """Test cases for DirectoryTreeNode."""

    def test_directory_tree_node_creation(self):
        """Test creating DirectoryTreeNode object."""
        node = DirectoryTreeNode(
            name="test_dir",
            path="/test/test_dir",
            is_directory=True,
            size=None
        )
        
        assert node.name == "test_dir"
        assert node.path == "/test/test_dir"
        assert node.is_directory is True
        assert node.size is None
        assert node.children == []

    def test_directory_tree_with_children(self):
        """Test directory tree with child nodes."""
        child = DirectoryTreeNode(
            name="child.txt",
            path="/test/test_dir/child.txt",
            is_directory=False,
            size=100
        )
        
        parent = DirectoryTreeNode(
            name="test_dir",
            path="/test/test_dir",
            is_directory=True,
            children=[child]
        )
        
        assert len(parent.children) == 1
        assert parent.children[0].name == "child.txt"
        assert parent.children[0].size == 100

    def test_to_dict_conversion(self):
        """Test converting DirectoryTreeNode to dictionary."""
        child = DirectoryTreeNode(
            name="child.txt",
            path="/test/child.txt",
            is_directory=False,
            size=100
        )
        
        parent = DirectoryTreeNode(
            name="parent",
            path="/test",
            is_directory=True,
            children=[child]
        )
        
        tree_dict = parent.to_dict()
        
        assert tree_dict["name"] == "parent"
        assert tree_dict["path"] == "/test"
        assert tree_dict["is_directory"] is True
        assert len(tree_dict["children"]) == 1
        assert tree_dict["children"][0]["name"] == "child.txt"


class TestOperationProgress:
    """Test cases for OperationProgress."""

    def test_operation_progress_creation(self):
        """Test creating OperationProgress object."""
        start_time = datetime.now()
        progress = OperationProgress(
            operation_id="op_123",
            operation_type="file_copy",
            current=50,
            total=100,
            status="in_progress",
            message="Copying files...",
            start_time=start_time
        )
        
        assert progress.operation_id == "op_123"
        assert progress.operation_type == "file_copy"
        assert progress.current == 50
        assert progress.total == 100
        assert progress.status == "in_progress"
        assert progress.message == "Copying files..."
        assert progress.start_time == start_time

    def test_percent_complete_calculation(self):
        """Test percentage completion calculation."""
        progress = OperationProgress(
            operation_id="op_123",
            operation_type="test",
            current=25,
            total=100,
            status="in_progress",
            message="Test",
            start_time=datetime.now()
        )
        
        assert progress.percent_complete == 25.0

    def test_percent_complete_zero_total(self):
        """Test percentage completion with zero total."""
        progress = OperationProgress(
            operation_id="op_123",
            operation_type="test",
            current=10,
            total=0,
            status="in_progress",
            message="Test",
            start_time=datetime.now()
        )
        
        assert progress.percent_complete == 0.0


class TestErrorCodes:
    """Test cases for ErrorCodes constants."""

    def test_error_codes_exist(self):
        """Test that error code constants exist."""
        assert hasattr(ErrorCodes, 'UNKNOWN_ERROR')
        assert hasattr(ErrorCodes, 'FILE_NOT_FOUND')
        assert hasattr(ErrorCodes, 'FILE_ACCESS_DENIED')
        assert hasattr(ErrorCodes, 'SAFETY_CHECK_FAILED')
        assert hasattr(ErrorCodes, 'TOOL_NOT_FOUND')

    def test_error_codes_are_strings(self):
        """Test that error codes are string constants."""
        assert isinstance(ErrorCodes.UNKNOWN_ERROR, str)
        assert isinstance(ErrorCodes.FILE_NOT_FOUND, str)
        assert isinstance(ErrorCodes.OPERATION_FAILED, str)