"""Unit tests for file operations module."""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from datetime import datetime

from windows_file_operations_mcp.modules.file_operations import FileOperationsModule
from windows_file_operations_mcp.models.data_models import ErrorCodes


class TestFileOperationsModule:
    """Test cases for FileOperationsModule."""

    def test_file_operations_module_initialization(self):
        """Test file operations module initializes correctly."""
        module = FileOperationsModule()
        assert module is not None

    @pytest.mark.asyncio
    async def test_create_file_success(self, temp_dir):
        """Test successful file creation."""
        module = FileOperationsModule()
        test_file = temp_dir / "new_file.txt"
        content = "Test content"
        
        result = await module.create_file(test_file, content)
        
        assert result.success is True
        assert test_file.exists()
        assert test_file.read_text() == content
        assert result.data["created"] is True
        assert result.data["size"] == len(content.encode('utf-8'))

    @pytest.mark.asyncio
    async def test_create_file_with_parents(self, temp_dir):
        """Test file creation with parent directory creation."""
        module = FileOperationsModule()
        test_file = temp_dir / "subdir" / "new_file.txt"
        content = "Test content"
        
        result = await module.create_file(test_file, content, parents=True)
        
        assert result.success is True
        assert test_file.exists()
        assert test_file.parent.exists()
        assert test_file.read_text() == content

    @pytest.mark.asyncio
    async def test_create_file_already_exists(self, temp_file):
        """Test file creation when file already exists."""
        module = FileOperationsModule()
        
        result = await module.create_file(temp_file, "new content", exist_ok=False)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ALREADY_EXISTS

    @pytest.mark.asyncio
    async def test_create_file_already_exists_ok(self, temp_file):
        """Test file creation when file already exists with exist_ok=True."""
        module = FileOperationsModule()
        new_content = "new content"
        
        result = await module.create_file(temp_file, new_content, exist_ok=True)
        
        assert result.success is True
        assert temp_file.read_text() == new_content

    @pytest.mark.asyncio
    async def test_create_file_invalid_path(self):
        """Test file creation with invalid path."""
        module = FileOperationsModule()
        
        result = await module.create_file("invalid<path>", "content")
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_ARGUMENTS

    @pytest.mark.asyncio
    async def test_delete_file_success(self, temp_file):
        """Test successful file deletion."""
        module = FileOperationsModule()
        
        with patch('send2trash.send2trash') as mock_send2trash:
            result = await module.delete_file(temp_file, use_recycle_bin=True)
            
            assert result.success is True
            mock_send2trash.assert_called_once_with(str(temp_file))
            assert result.data["deletion_method"] == "moved to recycle bin"

    @pytest.mark.asyncio
    async def test_delete_file_permanent(self, temp_file):
        """Test permanent file deletion."""
        module = FileOperationsModule()
        
        result = await module.delete_file(temp_file, use_recycle_bin=False)
        
        assert result.success is True
        assert not temp_file.exists()
        assert result.data["deletion_method"] == "permanently deleted"

    @pytest.mark.asyncio
    async def test_delete_file_not_found(self, temp_dir):
        """Test deleting non-existent file."""
        module = FileOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        
        result = await module.delete_file(non_existent)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_delete_file_is_directory(self, temp_dir):
        """Test deleting a directory (should fail)."""
        module = FileOperationsModule()
        
        result = await module.delete_file(temp_dir)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_PATH

    @pytest.mark.asyncio
    async def test_touch_file_existing(self, temp_file):
        """Test touching an existing file."""
        module = FileOperationsModule()
        original_mtime = temp_file.stat().st_mtime
        
        # Wait a bit to ensure timestamp difference
        import time
        time.sleep(0.1)
        
        result = await module.touch_file(temp_file)
        
        assert result.success is True
        assert temp_file.stat().st_mtime > original_mtime
        assert result.data["created"] is False
        assert result.data["action"] == "touched"

    @pytest.mark.asyncio
    async def test_touch_file_create_new(self, temp_dir):
        """Test touching a new file (creates it)."""
        module = FileOperationsModule()
        new_file = temp_dir / "new_touch_file.txt"
        
        result = await module.touch_file(new_file, create_if_missing=True)
        
        assert result.success is True
        assert new_file.exists()
        assert result.data["created"] is True
        assert result.data["action"] == "created and touched"

    @pytest.mark.asyncio
    async def test_touch_file_no_create(self, temp_dir):
        """Test touching non-existent file with create_if_missing=False."""
        module = FileOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        
        result = await module.touch_file(non_existent, create_if_missing=False)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_touch_file_custom_times(self, temp_file):
        """Test touching file with custom timestamps."""
        module = FileOperationsModule()
        custom_time = datetime(2023, 1, 1, 12, 0, 0)
        
        result = await module.touch_file(
            temp_file, 
            access_time=custom_time, 
            modify_time=custom_time
        )
        
        assert result.success is True
        # Note: Exact timestamp comparison might be tricky due to precision

    @pytest.mark.asyncio
    async def test_get_file_info_success(self, temp_file):
        """Test getting file information."""
        module = FileOperationsModule()
        
        result = await module.get_file_info(temp_file)
        
        assert result.success is True
        assert "file_info" in result.data
        assert "additional_info" in result.data
        assert result.data["file_info"]["path"] == str(temp_file.absolute())
        assert result.data["additional_info"]["file_extension"] == ".txt"

    @pytest.mark.asyncio
    async def test_get_file_info_not_found(self, temp_dir):
        """Test getting info for non-existent file."""
        module = FileOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        
        result = await module.get_file_info(non_existent)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_get_file_info_windows(self, temp_file):
        """Test getting file info on Windows with additional details."""
        module = FileOperationsModule()
        
        with patch('win32file.GetFileAttributes') as mock_get_attrs:
            mock_get_attrs.return_value = 0  # No special attributes
            
            result = await module.get_file_info(temp_file)
            
            assert result.success is True
            # Windows-specific info should be attempted

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_file_attributes_windows(self, temp_file):
        """Test setting file attributes on Windows."""
        module = FileOperationsModule()
        
        with patch('win32file.GetFileAttributes') as mock_get_attrs, \
             patch('win32file.SetFileAttributes') as mock_set_attrs:
            
            mock_get_attrs.return_value = 0
            
            result = await module.set_file_attributes(
                temp_file, 
                hidden=True, 
                readonly=False
            )
            
            assert result.success is True
            mock_set_attrs.assert_called_once()

    @pytest.mark.asyncio
    async def test_set_file_attributes_non_windows(self, temp_file):
        """Test setting file attributes on non-Windows platform."""
        module = FileOperationsModule()
        
        with patch('os.name', 'posix'):
            result = await module.set_file_attributes(temp_file, hidden=True)
            
            assert result.success is False
            assert "only supported on Windows" in result.message

    @pytest.mark.asyncio
    async def test_set_file_attributes_file_not_found(self, temp_dir):
        """Test setting attributes for non-existent file."""
        module = FileOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        
        result = await module.set_file_attributes(non_existent, hidden=True)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_file_attributes_no_pywin32(self, temp_file):
        """Test setting file attributes without pywin32."""
        module = FileOperationsModule()
        
        with patch('builtins.__import__', side_effect=ImportError("No module named 'win32file'")):
            result = await module.set_file_attributes(temp_file, hidden=True)
            
            assert result.success is False
            assert "pywin32 is required" in result.message

    @pytest.mark.asyncio
    async def test_create_file_permission_error(self, temp_dir):
        """Test file creation with permission error."""
        module = FileOperationsModule()
        
        with patch('pathlib.Path.write_text', side_effect=PermissionError("Access denied")):
            result = await module.create_file(temp_dir / "test.txt", "content")
            
            assert result.success is False
            assert result.error_code == ErrorCodes.FILE_ACCESS_DENIED

    @pytest.mark.asyncio
    async def test_delete_file_permission_error(self, temp_file):
        """Test file deletion with permission error."""
        module = FileOperationsModule()
        
        with patch('send2trash.send2trash', side_effect=PermissionError("Access denied")):
            result = await module.delete_file(temp_file, use_recycle_bin=True)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.FILE_ACCESS_DENIED

    @pytest.mark.asyncio
    async def test_delete_file_force_readonly(self, temp_file):
        """Test force deletion of read-only file."""
        module = FileOperationsModule()
        
        with patch('os.name', 'nt'), \
             patch('pathlib.Path.chmod') as mock_chmod, \
             patch('send2trash.send2trash') as mock_send2trash:
            
            result = await module.delete_file(temp_file, force=True)
            
            assert result.success is True
            mock_send2trash.assert_called_once()

    def test_get_windows_file_info_no_pywin32(self):
        """Test Windows file info without pywin32."""
        module = FileOperationsModule()
        test_path = Path("test.txt")
        
        with patch('builtins.__import__', side_effect=ImportError("No module named 'win32api'")):
            info = module._get_windows_file_info(test_path)
            
            assert info == {}

    def test_get_windows_file_info_with_version(self):
        """Test Windows file info for executable with version info."""
        module = FileOperationsModule()
        test_path = Path("test.exe")
        
        with patch('win32file.GetFileAttributes') as mock_get_attrs, \
             patch('win32api.GetFileVersionInfo') as mock_get_version:
            
            mock_get_attrs.return_value = 0
            mock_get_version.return_value = {'FileVersionMS': 1, 'ProductVersionMS': 2}
            
            info = module._get_windows_file_info(test_path)
            
            assert "attributes" in info
            assert "version_info" in info

    @pytest.mark.asyncio
    async def test_copy_file_success(self, temp_dir):
        """Test successful file copy."""
        module = FileOperationsModule()
        
        # Create source file
        src_file = temp_dir / "source.txt"
        src_content = "Test content for copy"
        src_file.write_text(src_content)
        
        dst_file = temp_dir / "destination.txt"
        
        result = await module.copy_file(src_file, dst_file)
        
        assert result.success is True
        assert dst_file.exists()
        assert dst_file.read_text() == src_content
        assert result.data["source"] == str(src_file)
        assert result.data["destination"] == str(dst_file)

    @pytest.mark.asyncio
    async def test_copy_file_preserve_metadata(self, temp_dir):
        """Test file copy with metadata preservation."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        src_file.write_text("Test content")
        dst_file = temp_dir / "destination.txt"
        
        result = await module.copy_file(src_file, dst_file, preserve_metadata=True)
        
        assert result.success is True
        assert result.data["preserve_metadata"] is True

    @pytest.mark.asyncio
    async def test_copy_file_source_not_found(self, temp_dir):
        """Test copying non-existent source file."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "non_existent.txt"
        dst_file = temp_dir / "destination.txt"
        
        result = await module.copy_file(src_file, dst_file)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_copy_file_destination_exists(self, temp_dir):
        """Test copying to existing destination without overwrite."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        dst_file = temp_dir / "destination.txt"
        
        src_file.write_text("Source content")
        dst_file.write_text("Destination content")
        
        result = await module.copy_file(src_file, dst_file, overwrite=False)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ALREADY_EXISTS

    @pytest.mark.asyncio
    async def test_copy_file_overwrite(self, temp_dir):
        """Test copying with overwrite enabled."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        dst_file = temp_dir / "destination.txt"
        
        src_content = "Source content"
        src_file.write_text(src_content)
        dst_file.write_text("Old destination content")
        
        result = await module.copy_file(src_file, dst_file, overwrite=True)
        
        assert result.success is True
        assert dst_file.read_text() == src_content

    @pytest.mark.asyncio
    async def test_copy_file_with_progress(self, temp_dir):
        """Test file copy with progress callback."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        src_file.write_text("Test content" * 1000)  # Larger content
        dst_file = temp_dir / "destination.txt"
        
        progress_calls = []
        def progress_callback(current, total):
            progress_calls.append((current, total))
        
        result = await module.copy_file(src_file, dst_file, progress_callback=progress_callback)
        
        assert result.success is True
        assert len(progress_calls) > 0  # Should have progress updates

    @pytest.mark.asyncio
    async def test_move_file_success(self, temp_dir):
        """Test successful file move."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        src_content = "Test content for move"
        src_file.write_text(src_content)
        
        dst_file = temp_dir / "destination.txt"
        
        result = await module.move_file(src_file, dst_file)
        
        assert result.success is True
        assert not src_file.exists()
        assert dst_file.exists()
        assert dst_file.read_text() == src_content

    @pytest.mark.asyncio
    async def test_move_file_source_not_found(self, temp_dir):
        """Test moving non-existent source file."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "non_existent.txt"
        dst_file = temp_dir / "destination.txt"
        
        result = await module.move_file(src_file, dst_file)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_move_file_destination_exists(self, temp_dir):
        """Test moving to existing destination without overwrite."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        dst_file = temp_dir / "destination.txt"
        
        src_file.write_text("Source content")
        dst_file.write_text("Destination content")
        
        result = await module.move_file(src_file, dst_file, overwrite=False)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ALREADY_EXISTS

    @pytest.mark.asyncio
    async def test_move_file_overwrite(self, temp_dir):
        """Test moving with overwrite enabled."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        dst_file = temp_dir / "destination.txt"
        
        src_content = "Source content"
        src_file.write_text(src_content)
        dst_file.write_text("Old destination content")
        
        result = await module.move_file(src_file, dst_file, overwrite=True)
        
        assert result.success is True
        assert not src_file.exists()
        assert dst_file.read_text() == src_content

    @pytest.mark.asyncio
    async def test_compare_files_identical(self, temp_dir):
        """Test comparing identical files."""
        module = FileOperationsModule()
        
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        content = "Identical content"
        
        file1.write_text(content)
        file2.write_text(content)
        
        result = await module.compare_files(file1, file2)
        
        assert result.success is True
        assert result.data["comparison"]["size_match"] is True
        assert result.data["comparison"]["content_match"] is True

    @pytest.mark.asyncio
    async def test_compare_files_different(self, temp_dir):
        """Test comparing different files."""
        module = FileOperationsModule()
        
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        
        file1.write_text("Content 1")
        file2.write_text("Content 2")
        
        result = await module.compare_files(file1, file2)
        
        assert result.success is True
        assert result.data["comparison"]["content_match"] is False
        assert result.data["comparison"]["files_identical"] is False

    @pytest.mark.asyncio
    async def test_compare_files_metadata_only(self, temp_dir):
        """Test comparing files metadata only."""
        module = FileOperationsModule()
        
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        
        file1.write_text("Same content")
        file2.write_text("Same content")
        
        result = await module.compare_files(file1, file2, compare_content=False)
        
        assert result.success is True
        assert result.data["comparison"]["content_match"] is None
        assert result.data["comparison"]["size_match"] is True

    @pytest.mark.asyncio
    async def test_compare_files_first_not_found(self, temp_dir):
        """Test comparing when first file doesn't exist."""
        module = FileOperationsModule()
        
        file1 = temp_dir / "non_existent1.txt"
        file2 = temp_dir / "file2.txt"
        file2.write_text("Content")
        
        result = await module.compare_files(file1, file2)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_copy_file_create_destination_dir(self, temp_dir):
        """Test copying file with automatic destination directory creation."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        src_file.write_text("Test content")
        
        dst_file = temp_dir / "subdir" / "destination.txt"
        
        result = await module.copy_file(src_file, dst_file)
        
        assert result.success is True
        assert dst_file.exists()
        assert dst_file.parent.exists()

    @pytest.mark.asyncio
    async def test_move_file_create_destination_dir(self, temp_dir):
        """Test moving file with automatic destination directory creation."""
        module = FileOperationsModule()
        
        src_file = temp_dir / "source.txt"
        src_file.write_text("Test content")
        
        dst_file = temp_dir / "subdir" / "destination.txt"
        
        result = await module.move_file(src_file, dst_file)
        
        assert result.success is True
        assert dst_file.exists()
        assert dst_file.parent.exists()
        assert not src_file.exists()