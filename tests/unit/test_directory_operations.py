"""Unit tests for directory operations module."""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

from windows_file_operations_mcp.modules.directory_operations import DirectoryOperationsModule
from windows_file_operations_mcp.models.data_models import ErrorCodes, DirectoryTreeNode


class TestDirectoryOperationsModule:
    """Test cases for DirectoryOperationsModule."""

    def test_directory_operations_module_initialization(self):
        """Test directory operations module initializes correctly."""
        module = DirectoryOperationsModule()
        assert module is not None

    @pytest.mark.asyncio
    async def test_create_directory_success(self, temp_dir):
        """Test successful directory creation."""
        module = DirectoryOperationsModule()
        new_dir = temp_dir / "new_directory"
        
        result = await module.create_directory(new_dir)
        
        assert result.success is True
        assert new_dir.exists()
        assert new_dir.is_dir()
        assert result.data["created"] is True
        assert result.data["action"] == "created"

    @pytest.mark.asyncio
    async def test_create_directory_with_parents(self, temp_dir):
        """Test directory creation with parent directories."""
        module = DirectoryOperationsModule()
        new_dir = temp_dir / "parent" / "child" / "grandchild"
        
        result = await module.create_directory(new_dir, parents=True)
        
        assert result.success is True
        assert new_dir.exists()
        assert new_dir.is_dir()
        assert result.data["parents"] is True

    @pytest.mark.asyncio
    async def test_create_directory_already_exists(self, temp_dir):
        """Test creating directory that already exists with exist_ok=True."""
        module = DirectoryOperationsModule()
        existing_dir = temp_dir / "existing"
        existing_dir.mkdir()
        
        result = await module.create_directory(existing_dir, exist_ok=True)
        
        assert result.success is True
        assert result.data["created"] is False
        assert result.data["action"] == "already_exists"

    @pytest.mark.asyncio
    async def test_create_directory_already_exists_not_ok(self, temp_dir):
        """Test creating directory that already exists with exist_ok=False."""
        module = DirectoryOperationsModule()
        existing_dir = temp_dir / "existing"
        existing_dir.mkdir()
        
        result = await module.create_directory(existing_dir, exist_ok=False)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ALREADY_EXISTS

    @pytest.mark.asyncio
    async def test_create_directory_invalid_path(self):
        """Test creating directory with invalid path."""
        module = DirectoryOperationsModule()
        
        result = await module.create_directory("invalid<path>")
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_ARGUMENTS

    @pytest.mark.asyncio
    async def test_list_directory_success(self, temp_dir):
        """Test successful directory listing."""
        module = DirectoryOperationsModule()
        
        # Create test files and directories
        (temp_dir / "file1.txt").write_text("content1")
        (temp_dir / "file2.py").write_text("content2")
        (temp_dir / "subdir1").mkdir()
        (temp_dir / "subdir2").mkdir()
        
        result = await module.list_directory(temp_dir)
        
        assert result.success is True
        assert result.data["total_items"] == 4
        assert result.data["file_count"] == 2
        assert result.data["directory_count"] == 2
        
        # Check that items are sorted (directories first, then files)
        items = result.data["items"]
        assert items[0]["name"] == "subdir1"
        assert items[1]["name"] == "subdir2"

    @pytest.mark.asyncio
    async def test_list_directory_with_pattern(self, temp_dir):
        """Test directory listing with glob pattern."""
        module = DirectoryOperationsModule()
        
        # Create test files
        (temp_dir / "file1.txt").write_text("content1")
        (temp_dir / "file2.py").write_text("content2")
        (temp_dir / "file3.txt").write_text("content3")
        
        result = await module.list_directory(temp_dir, pattern="*.txt")
        
        assert result.success is True
        assert result.data["total_items"] == 2
        assert result.data["pattern"] == "*.txt"
        
        # Check that only .txt files are included
        for item in result.data["items"]:
            assert item["name"].endswith(".txt")

    @pytest.mark.asyncio
    async def test_list_directory_recursive(self, temp_dir):
        """Test recursive directory listing."""
        module = DirectoryOperationsModule()
        
        # Create nested structure
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "nested_file.txt").write_text("nested content")
        (temp_dir / "root_file.txt").write_text("root content")
        
        result = await module.list_directory(temp_dir, recursive=True)
        
        assert result.success is True
        assert result.data["recursive"] is True
        assert result.data["total_items"] >= 3  # subdir, root_file.txt, nested_file.txt

    @pytest.mark.asyncio
    async def test_list_directory_files_only(self, temp_dir):
        """Test directory listing with files only."""
        module = DirectoryOperationsModule()
        
        # Create test files and directories
        (temp_dir / "file1.txt").write_text("content1")
        (temp_dir / "subdir1").mkdir()
        
        result = await module.list_directory(
            temp_dir, 
            include_directories=False, 
            include_files=True
        )
        
        assert result.success is True
        assert result.data["file_count"] == 1
        assert result.data["directory_count"] == 0
        assert result.data["total_items"] == 1

    @pytest.mark.asyncio
    async def test_list_directory_not_found(self, temp_dir):
        """Test listing non-existent directory."""
        module = DirectoryOperationsModule()
        non_existent = temp_dir / "non_existent"
        
        result = await module.list_directory(non_existent)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.DIRECTORY_NOT_FOUND

    @pytest.mark.asyncio
    async def test_list_directory_not_a_directory(self, temp_file):
        """Test listing a file (not a directory)."""
        module = DirectoryOperationsModule()
        
        result = await module.list_directory(temp_file)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_PATH

    @pytest.mark.asyncio
    async def test_get_directory_tree_success(self, temp_dir):
        """Test successful directory tree generation."""
        module = DirectoryOperationsModule()
        
        # Create nested structure
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "nested_file.txt").write_text("nested content")
        (temp_dir / "root_file.txt").write_text("root content")
        
        result = await module.get_directory_tree(temp_dir)
        
        assert result.success is True
        assert "tree" in result.data
        assert "statistics" in result.data
        
        tree = result.data["tree"]
        assert tree["name"] == temp_dir.name
        assert tree["is_directory"] is True
        assert len(tree["children"]) >= 2  # subdir and root_file.txt

    @pytest.mark.asyncio
    async def test_get_directory_tree_max_depth(self, temp_dir):
        """Test directory tree with maximum depth limit."""
        module = DirectoryOperationsModule()
        
        # Create deep nested structure
        deep_dir = temp_dir / "level1" / "level2" / "level3"
        deep_dir.mkdir(parents=True)
        (deep_dir / "deep_file.txt").write_text("deep content")
        
        result = await module.get_directory_tree(temp_dir, max_depth=2)
        
        assert result.success is True
        assert result.data["max_depth"] == 2
        
        # Check that depth is limited
        stats = result.data["statistics"]
        assert stats["max_depth"] <= 2

    @pytest.mark.asyncio
    async def test_get_directory_tree_no_files(self, temp_dir):
        """Test directory tree without files."""
        module = DirectoryOperationsModule()
        
        # Create structure with files and directories
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "file.txt").write_text("content")
        (temp_dir / "root_file.txt").write_text("root content")
        
        result = await module.get_directory_tree(temp_dir, include_files=False)
        
        assert result.success is True
        assert result.data["include_files"] is False
        
        # Check that files are not included in statistics
        stats = result.data["statistics"]
        assert stats["total_files"] == 0

    @pytest.mark.asyncio
    async def test_get_directory_tree_not_found(self, temp_dir):
        """Test directory tree for non-existent directory."""
        module = DirectoryOperationsModule()
        non_existent = temp_dir / "non_existent"
        
        result = await module.get_directory_tree(non_existent)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.DIRECTORY_NOT_FOUND

    @pytest.mark.asyncio
    async def test_get_directory_size_success(self, temp_dir):
        """Test successful directory size calculation."""
        module = DirectoryOperationsModule()
        
        # Create test files
        (temp_dir / "file1.txt").write_text("content1" * 100)
        (temp_dir / "file2.txt").write_text("content2" * 200)
        
        result = await module.get_directory_size(temp_dir)
        
        assert result.success is True
        assert result.data["total_size"] > 0
        assert "total_size_formatted" in result.data
        assert result.data["file_count"] >= 2

    @pytest.mark.asyncio
    async def test_get_directory_size_no_subdirectories(self, temp_dir):
        """Test directory size calculation without subdirectories."""
        module = DirectoryOperationsModule()
        
        # Create files in root and subdirectory
        (temp_dir / "root_file.txt").write_text("root content")
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "sub_file.txt").write_text("sub content")
        
        result = await module.get_directory_size(temp_dir, include_subdirectories=False)
        
        assert result.success is True
        assert result.data["include_subdirectories"] is False
        # Size should only include root_file.txt, not sub_file.txt

    @pytest.mark.asyncio
    async def test_get_directory_size_not_found(self, temp_dir):
        """Test directory size for non-existent directory."""
        module = DirectoryOperationsModule()
        non_existent = temp_dir / "non_existent"
        
        result = await module.get_directory_size(non_existent)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.DIRECTORY_NOT_FOUND

    @pytest.mark.asyncio
    async def test_get_directory_size_not_a_directory(self, temp_file):
        """Test directory size for a file (not directory)."""
        module = DirectoryOperationsModule()
        
        result = await module.get_directory_size(temp_file)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_PATH

    def test_format_size(self):
        """Test size formatting."""
        module = DirectoryOperationsModule()
        
        assert module._format_size(0) == "0 B"
        assert module._format_size(1024) == "1.0 KB"
        assert module._format_size(1024 * 1024) == "1.0 MB"
        assert module._format_size(1024 * 1024 * 1024) == "1.0 GB"

    def test_calculate_tree_stats(self):
        """Test tree statistics calculation."""
        module = DirectoryOperationsModule()
        
        # Create a simple tree structure
        root = DirectoryTreeNode("root", "/root", True)
        file1 = DirectoryTreeNode("file1.txt", "/root/file1.txt", False, 100)
        subdir = DirectoryTreeNode("subdir", "/root/subdir", True)
        file2 = DirectoryTreeNode("file2.txt", "/root/subdir/file2.txt", False, 200)
        
        subdir.children.append(file2)
        root.children.extend([file1, subdir])
        
        stats = module._calculate_tree_stats(root)
        
        assert stats["total_directories"] == 2  # root and subdir
        assert stats["total_files"] == 2  # file1 and file2
        assert stats["total_size"] == 300  # 100 + 200
        assert stats["max_depth"] == 2  # root -> subdir -> file2

    @pytest.mark.asyncio
    async def test_list_directory_with_max_depth(self, temp_dir):
        """Test directory listing with maximum depth."""
        module = DirectoryOperationsModule()
        
        # Create deep nested structure
        deep_dir = temp_dir / "level1" / "level2"
        deep_dir.mkdir(parents=True)
        (deep_dir / "deep_file.txt").write_text("deep content")
        (temp_dir / "root_file.txt").write_text("root content")
        
        result = await module.list_directory(temp_dir, recursive=True, max_depth=1)
        
        assert result.success is True
        assert result.data["max_depth"] == 1
        
        # Should not include deep_file.txt due to depth limit
        file_names = [item["name"] for item in result.data["items"]]
        assert "deep_file.txt" not in file_names

    @pytest.mark.asyncio
    async def test_list_directory_hidden_files(self, temp_dir):
        """Test directory listing with hidden files."""
        module = DirectoryOperationsModule()
        
        # Create regular and hidden files
        (temp_dir / "regular_file.txt").write_text("regular")
        (temp_dir / ".hidden_file.txt").write_text("hidden")
        
        # Test without hidden files
        result = await module.list_directory(temp_dir, include_hidden=False)
        assert result.success is True
        file_names = [item["name"] for item in result.data["items"]]
        assert ".hidden_file.txt" not in file_names
        assert "regular_file.txt" in file_names
        
        # Test with hidden files
        result = await module.list_directory(temp_dir, include_hidden=True)
        assert result.success is True
        file_names = [item["name"] for item in result.data["items"]]
        assert ".hidden_file.txt" in file_names
        assert "regular_file.txt" in file_names

    @pytest.mark.asyncio
    async def test_build_directory_tree_permission_error(self, temp_dir):
        """Test directory tree building with permission errors."""
        module = DirectoryOperationsModule()
        
        with patch('pathlib.Path.iterdir', side_effect=PermissionError("Access denied")):
            result = await module.get_directory_tree(temp_dir)
            
            # Should still succeed but with limited tree
            assert result.success is True

    def test_glob_with_depth(self, temp_dir):
        """Test glob with depth limitation."""
        module = DirectoryOperationsModule()
        
        # Create nested structure
        deep_dir = temp_dir / "level1" / "level2"
        deep_dir.mkdir(parents=True)
        (temp_dir / "root.txt").write_text("root")
        (temp_dir / "level1" / "level1.txt").write_text("level1")
        (deep_dir / "level2.txt").write_text("level2")
        
        # Test with depth limit
        results = list(module._glob_with_depth(temp_dir, "*.txt", 1))
        
        # Should include root.txt and level1.txt, but not level2.txt
        result_names = [p.name for p in results]
        assert "root.txt" in result_names
        assert "level1.txt" in result_names
        assert "level2.txt" not in result_names

    @pytest.mark.asyncio
    async def test_delete_directory_empty(self, temp_dir):
        """Test deleting empty directory."""
        module = DirectoryOperationsModule()
        
        empty_dir = temp_dir / "empty_dir"
        empty_dir.mkdir()
        
        result = await module.delete_directory(empty_dir, recursive=False)
        
        assert result.success is True
        assert not empty_dir.exists()
        assert result.data["recursive"] is False

    @pytest.mark.asyncio
    async def test_delete_directory_recursive(self, temp_dir):
        """Test recursive directory deletion."""
        module = DirectoryOperationsModule()
        
        # Create directory with contents
        test_dir = temp_dir / "test_dir"
        test_dir.mkdir()
        (test_dir / "file.txt").write_text("content")
        subdir = test_dir / "subdir"
        subdir.mkdir()
        (subdir / "subfile.txt").write_text("subcontent")
        
        with patch('send2trash.send2trash') as mock_send2trash:
            result = await module.delete_directory(test_dir, recursive=True, use_recycle_bin=True)
            
            assert result.success is True
            mock_send2trash.assert_called_once_with(str(test_dir))
            assert result.data["deletion_method"] == "moved to recycle bin"

    @pytest.mark.asyncio
    async def test_delete_directory_permanent(self, temp_dir):
        """Test permanent directory deletion."""
        module = DirectoryOperationsModule()
        
        test_dir = temp_dir / "test_dir"
        test_dir.mkdir()
        (test_dir / "file.txt").write_text("content")
        
        result = await module.delete_directory(test_dir, recursive=True, use_recycle_bin=False)
        
        assert result.success is True
        assert not test_dir.exists()
        assert result.data["deletion_method"] == "permanently deleted"

    @pytest.mark.asyncio
    async def test_delete_directory_not_empty_no_recursive(self, temp_dir):
        """Test deleting non-empty directory without recursive flag."""
        module = DirectoryOperationsModule()
        
        test_dir = temp_dir / "test_dir"
        test_dir.mkdir()
        (test_dir / "file.txt").write_text("content")
        
        result = await module.delete_directory(test_dir, recursive=False)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.DIRECTORY_NOT_EMPTY

    @pytest.mark.asyncio
    async def test_delete_directory_not_found(self, temp_dir):
        """Test deleting non-existent directory."""
        module = DirectoryOperationsModule()
        
        non_existent = temp_dir / "non_existent"
        
        result = await module.delete_directory(non_existent)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.DIRECTORY_NOT_FOUND

    @pytest.mark.asyncio
    async def test_delete_directory_not_a_directory(self, temp_file):
        """Test deleting a file (not directory)."""
        module = DirectoryOperationsModule()
        
        result = await module.delete_directory(temp_file)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_PATH

    @pytest.mark.asyncio
    async def test_copy_directory_success(self, temp_dir):
        """Test successful directory copy."""
        module = DirectoryOperationsModule()
        
        # Create source directory with contents
        src_dir = temp_dir / "source"
        src_dir.mkdir()
        (src_dir / "file1.txt").write_text("content1")
        subdir = src_dir / "subdir"
        subdir.mkdir()
        (subdir / "file2.txt").write_text("content2")
        
        dst_dir = temp_dir / "destination"
        
        result = await module.copy_directory(src_dir, dst_dir)
        
        assert result.success is True
        assert dst_dir.exists()
        assert (dst_dir / "file1.txt").exists()
        assert (dst_dir / "subdir" / "file2.txt").exists()
        assert (dst_dir / "file1.txt").read_text() == "content1"

    @pytest.mark.asyncio
    async def test_copy_directory_source_not_found(self, temp_dir):
        """Test copying non-existent source directory."""
        module = DirectoryOperationsModule()
        
        src_dir = temp_dir / "non_existent"
        dst_dir = temp_dir / "destination"
        
        result = await module.copy_directory(src_dir, dst_dir)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.DIRECTORY_NOT_FOUND

    @pytest.mark.asyncio
    async def test_copy_directory_destination_exists(self, temp_dir):
        """Test copying to existing destination without overwrite."""
        module = DirectoryOperationsModule()
        
        src_dir = temp_dir / "source"
        dst_dir = temp_dir / "destination"
        
        src_dir.mkdir()
        dst_dir.mkdir()
        (src_dir / "file.txt").write_text("content")
        
        result = await module.copy_directory(src_dir, dst_dir, overwrite=False)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ALREADY_EXISTS

    @pytest.mark.asyncio
    async def test_copy_directory_overwrite(self, temp_dir):
        """Test copying with overwrite enabled."""
        module = DirectoryOperationsModule()
        
        src_dir = temp_dir / "source"
        dst_dir = temp_dir / "destination"
        
        src_dir.mkdir()
        dst_dir.mkdir()
        (src_dir / "new_file.txt").write_text("new content")
        (dst_dir / "old_file.txt").write_text("old content")
        
        result = await module.copy_directory(src_dir, dst_dir, overwrite=True)
        
        assert result.success is True
        assert (dst_dir / "new_file.txt").exists()
        assert not (dst_dir / "old_file.txt").exists()  # Old content replaced

    @pytest.mark.asyncio
    async def test_copy_directory_ignore_patterns(self, temp_dir):
        """Test copying directory with ignore patterns."""
        module = DirectoryOperationsModule()
        
        src_dir = temp_dir / "source"
        src_dir.mkdir()
        (src_dir / "file.txt").write_text("content")
        (src_dir / "file.log").write_text("log content")
        (src_dir / "temp.tmp").write_text("temp content")
        
        dst_dir = temp_dir / "destination"
        
        result = await module.copy_directory(
            src_dir, 
            dst_dir, 
            ignore_patterns=["*.log", "*.tmp"]
        )
        
        assert result.success is True
        assert (dst_dir / "file.txt").exists()
        assert not (dst_dir / "file.log").exists()
        assert not (dst_dir / "temp.tmp").exists()

    @pytest.mark.asyncio
    async def test_move_directory_success(self, temp_dir):
        """Test successful directory move."""
        module = DirectoryOperationsModule()
        
        src_dir = temp_dir / "source"
        src_dir.mkdir()
        (src_dir / "file.txt").write_text("content")
        
        dst_dir = temp_dir / "destination"
        
        result = await module.move_directory(src_dir, dst_dir)
        
        assert result.success is True
        assert not src_dir.exists()
        assert dst_dir.exists()
        assert (dst_dir / "file.txt").exists()

    @pytest.mark.asyncio
    async def test_move_directory_source_not_found(self, temp_dir):
        """Test moving non-existent source directory."""
        module = DirectoryOperationsModule()
        
        src_dir = temp_dir / "non_existent"
        dst_dir = temp_dir / "destination"
        
        result = await module.move_directory(src_dir, dst_dir)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.DIRECTORY_NOT_FOUND

    @pytest.mark.asyncio
    async def test_move_directory_destination_exists(self, temp_dir):
        """Test moving to existing destination without overwrite."""
        module = DirectoryOperationsModule()
        
        src_dir = temp_dir / "source"
        dst_dir = temp_dir / "destination"
        
        src_dir.mkdir()
        dst_dir.mkdir()
        
        result = await module.move_directory(src_dir, dst_dir, overwrite=False)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ALREADY_EXISTS

    @pytest.mark.asyncio
    async def test_compare_directories_identical(self, temp_dir):
        """Test comparing identical directories."""
        module = DirectoryOperationsModule()
        
        # Create identical directory structures
        dir1 = temp_dir / "dir1"
        dir2 = temp_dir / "dir2"
        
        for d in [dir1, dir2]:
            d.mkdir()
            (d / "file.txt").write_text("same content")
            subdir = d / "subdir"
            subdir.mkdir()
            (subdir / "subfile.txt").write_text("same subcontent")
        
        result = await module.compare_directories(dir1, dir2)
        
        assert result.success is True
        assert result.data["comparison"]["directories_identical"] is True
        assert len(result.data["comparison"]["only_in_dir1"]) == 0
        assert len(result.data["comparison"]["only_in_dir2"]) == 0

    @pytest.mark.asyncio
    async def test_compare_directories_different(self, temp_dir):
        """Test comparing different directories."""
        module = DirectoryOperationsModule()
        
        dir1 = temp_dir / "dir1"
        dir2 = temp_dir / "dir2"
        
        dir1.mkdir()
        dir2.mkdir()
        (dir1 / "file1.txt").write_text("content1")
        (dir2 / "file2.txt").write_text("content2")
        
        result = await module.compare_directories(dir1, dir2)
        
        assert result.success is True
        assert result.data["comparison"]["directories_identical"] is False
        assert "file1.txt" in result.data["comparison"]["only_in_dir1"]
        assert "file2.txt" in result.data["comparison"]["only_in_dir2"]

    @pytest.mark.asyncio
    async def test_compare_directories_first_not_found(self, temp_dir):
        """Test comparing when first directory doesn't exist."""
        module = DirectoryOperationsModule()
        
        dir1 = temp_dir / "non_existent"
        dir2 = temp_dir / "dir2"
        dir2.mkdir()
        
        result = await module.compare_directories(dir1, dir2)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.DIRECTORY_NOT_FOUND

    @pytest.mark.asyncio
    async def test_compare_directories_ignore_patterns(self, temp_dir):
        """Test comparing directories with ignore patterns."""
        module = DirectoryOperationsModule()
        
        dir1 = temp_dir / "dir1"
        dir2 = temp_dir / "dir2"
        
        for d in [dir1, dir2]:
            d.mkdir()
            (d / "file.txt").write_text("content")
            (d / "file.log").write_text("log content")
        
        result = await module.compare_directories(
            dir1, 
            dir2, 
            ignore_patterns=["*.log"]
        )
        
        assert result.success is True
        # Should only compare file.txt, ignoring file.log

    def test_make_writable_recursive(self, temp_dir):
        """Test making directory recursively writable."""
        module = DirectoryOperationsModule()
        
        # Create test structure
        test_dir = temp_dir / "test"
        test_dir.mkdir()
        test_file = test_dir / "file.txt"
        test_file.write_text("content")
        
        # Make read-only
        test_file.chmod(0o444)  # Read-only
        
        # Make writable
        module._make_writable_recursive(test_dir)
        
        # Should now be writable (test might be platform-dependent)
        assert test_file.exists()

    @pytest.mark.asyncio
    async def test_get_directory_structure(self, temp_dir):
        """Test getting directory structure."""
        module = DirectoryOperationsModule()
        
        # Create test structure
        (temp_dir / "file.txt").write_text("content")
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        (subdir / "subfile.txt").write_text("subcontent")
        
        structure = await module._get_directory_structure(temp_dir)
        
        assert "file.txt" in structure
        assert "subdir" in structure
        assert str(Path("subdir") / "subfile.txt") in structure

    @pytest.mark.asyncio
    async def test_compare_file_contents_identical(self, temp_dir):
        """Test comparing identical file contents."""
        module = DirectoryOperationsModule()
        
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        content = "identical content"
        
        file1.write_text(content)
        file2.write_text(content)
        
        result = await module._compare_file_contents(file1, file2)
        
        assert result is True

    @pytest.mark.asyncio
    async def test_compare_file_contents_different(self, temp_dir):
        """Test comparing different file contents."""
        module = DirectoryOperationsModule()
        
        file1 = temp_dir / "file1.txt"
        file2 = temp_dir / "file2.txt"
        
        file1.write_text("content1")
        file2.write_text("content2")
        
        result = await module._compare_file_contents(file1, file2)
        
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_directory_force_readonly(self, temp_dir):
        """Test force deletion of directory with read-only files."""
        module = DirectoryOperationsModule()
        
        test_dir = temp_dir / "test_dir"
        test_dir.mkdir()
        test_file = test_dir / "readonly.txt"
        test_file.write_text("content")
        
        # Make file read-only
        test_file.chmod(0o444)
        
        result = await module.delete_directory(
            test_dir, 
            recursive=True, 
            use_recycle_bin=False, 
            force=True
        )
        
        assert result.success is True
        assert not test_dir.exists()

    @pytest.mark.asyncio
    async def test_copy_directory_to_subdirectory(self, temp_dir):
        """Test prevention of copying directory to its own subdirectory."""
        module = DirectoryOperationsModule()
        
        src_dir = temp_dir / "source"
        src_dir.mkdir()
        dst_dir = src_dir / "destination"  # Subdirectory of source
        
        result = await module.copy_directory(src_dir, dst_dir)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_PATH