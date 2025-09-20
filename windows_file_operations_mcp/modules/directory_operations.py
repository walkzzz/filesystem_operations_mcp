"""Directory operations module using pathlib and shutil."""

import logging
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Generator

from ..models.data_models import OperationResult, DirectoryTreeNode, ErrorCodes
from ..utils.error_handling import ErrorHandler
from ..utils.file_utils import get_file_info, calculate_directory_size
from ..utils.path_utils import PathValidator

logger = logging.getLogger(__name__)


class DirectoryOperationsModule:
    """Handles directory operations using pathlib and shutil."""

    def __init__(self) -> None:
        """Initialize the directory operations module."""
        logger.info("Directory operations module initialized")

    async def create_directory(
        self,
        path: Union[str, Path],
        parents: bool = True,
        exist_ok: bool = True,
        mode: int = 0o755
    ) -> OperationResult:
        """Create a directory using pathlib.
        
        Args:
            path: Path to the directory to create
            parents: Create parent directories if they don't exist
            exist_ok: Don't raise error if directory already exists
            mode: Directory permissions mode (Unix-like systems)
            
        Returns:
            OperationResult with creation details
        """
        try:
            dir_path = Path(path)
            
            # Validate path
            is_valid, validation_error = PathValidator.validate_path(dir_path)
            if not is_valid:
                return ErrorHandler.handle_validation_error(
                    validation_error, "path", str(dir_path)
                )
            
            # Check if directory already exists
            already_existed = dir_path.exists()
            
            if already_existed and not exist_ok:
                return ErrorHandler.create_error_result(
                    message=f"Directory already exists: {dir_path}",
                    error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                    data={"path": str(dir_path), "exists": True}
                )
            
            # Create the directory
            if not already_existed:
                dir_path.mkdir(parents=parents, exist_ok=exist_ok, mode=mode)
                logger.info(f"Created directory: {dir_path}")
                action = "created"
            else:
                logger.debug(f"Directory already exists: {dir_path}")
                action = "already_exists"
            
            # Get directory info
            dir_info = get_file_info(dir_path)
            
            return ErrorHandler.create_success_result(
                message=f"Directory {action}: {dir_path}",
                data={
                    "path": str(dir_path),
                    "action": action,
                    "created": not already_existed,
                    "parents": parents,
                    "exist_ok": exist_ok,
                    "directory_info": dir_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error creating directory {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "create directory", path)

    async def list_directory(
        self,
        path: Union[str, Path],
        pattern: str = "*",
        include_hidden: bool = False,
        include_directories: bool = True,
        include_files: bool = True,
        recursive: bool = False,
        max_depth: Optional[int] = None
    ) -> OperationResult:
        """List directory contents with glob pattern support.
        
        Args:
            path: Path to the directory to list
            pattern: Glob pattern to match files/directories
            include_hidden: Include hidden files and directories
            include_directories: Include directories in results
            include_files: Include files in results
            recursive: List contents recursively
            max_depth: Maximum recursion depth (None for unlimited)
            
        Returns:
            OperationResult with directory listing
        """
        try:
            dir_path = Path(path)
            
            # Check if directory exists
            if not dir_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"Directory not found: {dir_path}",
                    error_code=ErrorCodes.DIRECTORY_NOT_FOUND,
                    data={"path": str(dir_path), "exists": False}
                )
            
            if not dir_path.is_dir():
                return ErrorHandler.create_error_result(
                    message=f"Path is not a directory: {dir_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"path": str(dir_path), "is_directory": False}
                )
            
            # Collect directory contents
            items = []
            total_size = 0
            file_count = 0
            dir_count = 0
            
            # Choose glob method based on recursion
            if recursive:
                if max_depth is not None:
                    glob_items = self._glob_with_depth(dir_path, pattern, max_depth)
                else:
                    glob_items = dir_path.rglob(pattern)
            else:
                glob_items = dir_path.glob(pattern)
            
            for item in glob_items:
                # Skip hidden items if not requested
                if not include_hidden and item.name.startswith('.'):
                    continue
                
                # Filter by type
                is_dir = item.is_dir()
                is_file = item.is_file()
                
                if (is_dir and not include_directories) or (is_file and not include_files):
                    continue
                
                try:
                    item_info = get_file_info(item)
                    item_data = {
                        "name": item.name,
                        "path": str(item),
                        "relative_path": str(item.relative_to(dir_path)),
                        "is_directory": is_dir,
                        "is_file": is_file,
                        "size": item_info.size,
                        "modified": item_info.modified.isoformat(),
                        "created": item_info.created.isoformat(),
                        "permissions": item_info.permissions
                    }
                    
                    items.append(item_data)
                    
                    if is_file:
                        total_size += item_info.size
                        file_count += 1
                    elif is_dir:
                        dir_count += 1
                        
                except Exception as e:
                    logger.warning(f"Could not get info for {item}: {e}")
                    continue
            
            # Sort items by name
            items.sort(key=lambda x: (not x["is_directory"], x["name"].lower()))
            
            logger.debug(f"Listed directory {dir_path}: {len(items)} items")
            
            return ErrorHandler.create_success_result(
                message=f"Directory listing completed: {dir_path}",
                data={
                    "path": str(dir_path),
                    "pattern": pattern,
                    "recursive": recursive,
                    "max_depth": max_depth,
                    "total_items": len(items),
                    "file_count": file_count,
                    "directory_count": dir_count,
                    "total_size": total_size,
                    "items": items
                }
            )
            
        except Exception as e:
            logger.error(f"Error listing directory {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "list directory", path)

    async def get_directory_tree(
        self,
        path: Union[str, Path],
        max_depth: Optional[int] = None,
        include_files: bool = True,
        include_hidden: bool = False
    ) -> OperationResult:
        """Generate directory tree structure.
        
        Args:
            path: Root directory path
            max_depth: Maximum depth to traverse (None for unlimited)
            include_files: Include files in the tree
            include_hidden: Include hidden items
            
        Returns:
            OperationResult with directory tree
        """
        try:
            root_path = Path(path)
            
            # Check if directory exists
            if not root_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"Directory not found: {root_path}",
                    error_code=ErrorCodes.DIRECTORY_NOT_FOUND,
                    data={"path": str(root_path)}
                )
            
            if not root_path.is_dir():
                return ErrorHandler.create_error_result(
                    message=f"Path is not a directory: {root_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"path": str(root_path)}
                )
            
            # Build directory tree
            tree_root = await self._build_directory_tree(
                root_path, 
                max_depth, 
                include_files, 
                include_hidden,
                current_depth=0
            )
            
            # Calculate statistics
            stats = self._calculate_tree_stats(tree_root)
            
            logger.debug(f"Generated directory tree for {root_path}")
            
            return ErrorHandler.create_success_result(
                message=f"Directory tree generated: {root_path}",
                data={
                    "root_path": str(root_path),
                    "max_depth": max_depth,
                    "include_files": include_files,
                    "include_hidden": include_hidden,
                    "tree": tree_root.to_dict(),
                    "statistics": stats
                }
            )
            
        except Exception as e:
            logger.error(f"Error generating directory tree for {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "generate directory tree", path)

    async def _build_directory_tree(
        self,
        path: Path,
        max_depth: Optional[int],
        include_files: bool,
        include_hidden: bool,
        current_depth: int = 0
    ) -> DirectoryTreeNode:
        """Recursively build directory tree.
        
        Args:
            path: Current directory path
            max_depth: Maximum depth to traverse
            include_files: Include files in the tree
            include_hidden: Include hidden items
            current_depth: Current recursion depth
            
        Returns:
            DirectoryTreeNode for the current directory
        """
        # Get directory info
        try:
            dir_info = get_file_info(path)
            size = dir_info.size if not path.is_dir() else None
        except Exception:
            size = None
        
        # Create tree node
        node = DirectoryTreeNode(
            name=path.name,
            path=str(path),
            is_directory=path.is_dir(),
            size=size
        )
        
        # Stop recursion if max depth reached or not a directory
        if not path.is_dir() or (max_depth is not None and current_depth >= max_depth):
            return node
        
        # Add children
        try:
            for child_path in sorted(path.iterdir()):
                # Skip hidden items if not requested
                if not include_hidden and child_path.name.startswith('.'):
                    continue
                
                # Skip files if not requested
                if child_path.is_file() and not include_files:
                    continue
                
                # Recursively build child node
                child_node = await self._build_directory_tree(
                    child_path,
                    max_depth,
                    include_files,
                    include_hidden,
                    current_depth + 1
                )
                
                node.children.append(child_node)
                
        except PermissionError:
            logger.warning(f"Permission denied accessing {path}")
        except Exception as e:
            logger.warning(f"Error processing {path}: {e}")
        
        return node

    def _calculate_tree_stats(self, tree_root: DirectoryTreeNode) -> Dict[str, Any]:
        """Calculate statistics for directory tree.
        
        Args:
            tree_root: Root node of the tree
            
        Returns:
            Dictionary with tree statistics
        """
        stats = {
            "total_directories": 0,
            "total_files": 0,
            "total_size": 0,
            "max_depth": 0
        }
        
        def traverse(node: DirectoryTreeNode, depth: int = 0) -> None:
            stats["max_depth"] = max(stats["max_depth"], depth)
            
            if node.is_directory:
                stats["total_directories"] += 1
            else:
                stats["total_files"] += 1
                if node.size is not None:
                    stats["total_size"] += node.size
            
            for child in node.children:
                traverse(child, depth + 1)
        
        traverse(tree_root)
        return stats

    def _glob_with_depth(
        self, 
        path: Path, 
        pattern: str, 
        max_depth: int
    ) -> Generator[Path, None, None]:
        """Glob with maximum depth limit.
        
        Args:
            path: Root path to search
            pattern: Glob pattern
            max_depth: Maximum depth to search
            
        Yields:
            Path objects matching the pattern within depth limit
        """
        def _recursive_glob(current_path: Path, current_depth: int) -> Generator[Path, None, None]:
            if current_depth > max_depth:
                return
            
            try:
                for item in current_path.glob(pattern):
                    yield item
                
                if current_depth < max_depth:
                    for subdir in current_path.iterdir():
                        if subdir.is_dir():
                            yield from _recursive_glob(subdir, current_depth + 1)
                            
            except (PermissionError, OSError):
                pass  # Skip inaccessible directories
        
        yield from _recursive_glob(path, 0)

    async def get_directory_size(
        self,
        path: Union[str, Path],
        include_subdirectories: bool = True
    ) -> OperationResult:
        """Calculate total size of a directory.
        
        Args:
            path: Directory path
            include_subdirectories: Include subdirectories in calculation
            
        Returns:
            OperationResult with size information
        """
        try:
            dir_path = Path(path)
            
            # Check if directory exists
            if not dir_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"Directory not found: {dir_path}",
                    error_code=ErrorCodes.DIRECTORY_NOT_FOUND,
                    data={"path": str(dir_path)}
                )
            
            if not dir_path.is_dir():
                return ErrorHandler.create_error_result(
                    message=f"Path is not a directory: {dir_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"path": str(dir_path)}
                )
            
            start_time = time.time()
            
            if include_subdirectories:
                total_size = calculate_directory_size(dir_path)
            else:
                # Only count files in the immediate directory
                total_size = 0
                for item in dir_path.iterdir():
                    if item.is_file():
                        try:
                            total_size += item.stat().st_size
                        except (OSError, PermissionError):
                            continue
            
            calculation_time = time.time() - start_time
            
            # Count items
            file_count = 0
            dir_count = 0
            
            try:
                for item in dir_path.rglob('*') if include_subdirectories else dir_path.iterdir():
                    if item.is_file():
                        file_count += 1
                    elif item.is_dir():
                        dir_count += 1
            except Exception:
                pass  # Continue with size calculation even if counting fails
            
            logger.debug(f"Calculated directory size for {dir_path}: {total_size} bytes")
            
            return ErrorHandler.create_success_result(
                message=f"Directory size calculated: {dir_path}",
                data={
                    "path": str(dir_path),
                    "total_size": total_size,
                    "total_size_formatted": self._format_size(total_size),
                    "file_count": file_count,
                    "directory_count": dir_count,
                    "include_subdirectories": include_subdirectories,
                    "calculation_time": calculation_time
                }
            )
            
        except Exception as e:
            logger.error(f"Error calculating directory size for {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "calculate directory size", path)

    def _format_size(self, size_bytes: int) -> str:
        """Format size in human-readable format.
        
        Args:
            size_bytes: Size in bytes
            
        Returns:
            Formatted size string
        """
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB", "PB"]
        i = 0
        size = float(size_bytes)
        
        while size >= 1024.0 and i < len(size_names) - 1:
            size /= 1024.0
            i += 1
        
        return f"{size:.1f} {size_names[i]}"

    async def delete_directory(
        self,
        path: Union[str, Path],
        recursive: bool = False,
        use_recycle_bin: bool = True,
        force: bool = False
    ) -> OperationResult:
        """Delete a directory using shutil.rmtree or send2trash.
        
        Args:
            path: Path to the directory to delete
            recursive: Allow recursive deletion of non-empty directories
            use_recycle_bin: If True, move to recycle bin; if False, permanently delete
            force: Force deletion even if directory contains read-only files
            
        Returns:
            OperationResult with deletion details
        """
        try:
            dir_path = Path(path)
            
            # Check if directory exists
            if not dir_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"Directory not found: {dir_path}",
                    error_code=ErrorCodes.DIRECTORY_NOT_FOUND,
                    data={"path": str(dir_path), "exists": False}
                )
            
            if not dir_path.is_dir():
                return ErrorHandler.create_error_result(
                    message=f"Path is not a directory: {dir_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"path": str(dir_path), "is_directory": False}
                )
            
            # Get directory info before deletion
            dir_info = get_file_info(dir_path)
            
            # Check if directory is empty (if not recursive)
            if not recursive:
                try:
                    if any(dir_path.iterdir()):
                        return ErrorHandler.create_error_result(
                            message=f"Directory is not empty: {dir_path}",
                            error_code=ErrorCodes.DIRECTORY_NOT_EMPTY,
                            data={"path": str(dir_path), "recursive": recursive}
                        )
                except PermissionError:
                    return ErrorHandler.create_error_result(
                        message=f"Permission denied accessing directory: {dir_path}",
                        error_code=ErrorCodes.FILE_ACCESS_DENIED,
                        data={"path": str(dir_path)}
                    )
            
            # Calculate directory size and count before deletion
            total_size = 0
            file_count = 0
            dir_count = 0
            
            try:
                if recursive:
                    total_size = calculate_directory_size(dir_path)
                    for item in dir_path.rglob('*'):
                        if item.is_file():
                            file_count += 1
                        elif item.is_dir():
                            dir_count += 1
            except Exception:
                pass  # Continue with deletion even if counting fails
            
            # Handle read-only files if force is enabled
            if force and recursive:
                self._make_writable_recursive(dir_path)
            
            # Delete the directory
            start_time = time.time()
            
            if use_recycle_bin:
                import send2trash
                send2trash.send2trash(str(dir_path))
                deletion_method = "moved to recycle bin"
                logger.info(f"Moved directory to recycle bin: {dir_path}")
            else:
                if recursive:
                    shutil.rmtree(dir_path)
                else:
                    dir_path.rmdir()  # Only works for empty directories
                deletion_method = "permanently deleted"
                logger.info(f"Permanently deleted directory: {dir_path}")
            
            deletion_time = time.time() - start_time
            
            return ErrorHandler.create_success_result(
                message=f"Directory {deletion_method}: {dir_path}",
                data={
                    "path": str(dir_path),
                    "deletion_method": deletion_method,
                    "recursive": recursive,
                    "use_recycle_bin": use_recycle_bin,
                    "force": force,
                    "total_size": total_size,
                    "file_count": file_count,
                    "directory_count": dir_count,
                    "deletion_time": deletion_time,
                    "directory_info": dir_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error deleting directory {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "delete directory", path)

    async def copy_directory(
        self,
        source: Union[str, Path],
        destination: Union[str, Path],
        preserve_metadata: bool = True,
        overwrite: bool = False,
        ignore_patterns: Optional[List[str]] = None,
        progress_callback: Optional[callable] = None
    ) -> OperationResult:
        """Copy a directory tree using shutil.copytree.
        
        Args:
            source: Source directory path
            destination: Destination directory path
            preserve_metadata: Preserve file metadata (timestamps, permissions)
            overwrite: Overwrite destination if it exists
            ignore_patterns: List of glob patterns to ignore during copy
            progress_callback: Optional callback for progress updates
            
        Returns:
            OperationResult with copy details
        """
        try:
            src_path = Path(source)
            dst_path = Path(destination)
            
            # Validate source directory
            if not src_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"Source directory not found: {src_path}",
                    error_code=ErrorCodes.DIRECTORY_NOT_FOUND,
                    data={"source": str(src_path), "exists": False}
                )
            
            if not src_path.is_dir():
                return ErrorHandler.create_error_result(
                    message=f"Source is not a directory: {src_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"source": str(src_path), "is_directory": False}
                )
            
            # Check destination
            if dst_path.exists() and not overwrite:
                return ErrorHandler.create_error_result(
                    message=f"Destination already exists: {dst_path}",
                    error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                    data={"destination": str(dst_path), "overwrite": overwrite}
                )
            
            # Prevent copying to subdirectory of itself
            try:
                if PathValidator.is_subdirectory(dst_path, src_path):
                    return ErrorHandler.create_error_result(
                        message=f"Cannot copy directory to its own subdirectory: {dst_path}",
                        error_code=ErrorCodes.INVALID_PATH,
                        data={"source": str(src_path), "destination": str(dst_path)}
                    )
            except Exception:
                pass  # Continue if path resolution fails
            
            # Get source directory info
            src_info = get_file_info(src_path)
            src_size = calculate_directory_size(src_path)
            
            # Remove destination if overwrite is True
            if dst_path.exists() and overwrite:
                if dst_path.is_dir():
                    shutil.rmtree(dst_path)
                else:
                    dst_path.unlink()
            
            # Prepare ignore function
            ignore_func = None
            if ignore_patterns:
                ignore_func = shutil.ignore_patterns(*ignore_patterns)
            
            # Perform the copy operation
            start_time = time.time()
            
            if preserve_metadata:
                final_dst = shutil.copytree(
                    src_path, 
                    dst_path, 
                    ignore=ignore_func,
                    dirs_exist_ok=overwrite
                )
            else:
                # Copy without preserving metadata
                final_dst = shutil.copytree(
                    src_path, 
                    dst_path, 
                    ignore=ignore_func,
                    copy_function=shutil.copy,  # Use copy instead of copy2
                    dirs_exist_ok=overwrite
                )
            
            copy_time = time.time() - start_time
            
            # Get destination directory info
            final_dst_path = Path(final_dst)
            dst_info = get_file_info(final_dst_path)
            dst_size = calculate_directory_size(final_dst_path)
            
            # Count copied items
            file_count = 0
            dir_count = 0
            try:
                for item in final_dst_path.rglob('*'):
                    if item.is_file():
                        file_count += 1
                    elif item.is_dir():
                        dir_count += 1
            except Exception:
                pass
            
            logger.info(f"Copied directory from {src_path} to {final_dst_path}")
            
            return ErrorHandler.create_success_result(
                message=f"Directory copied successfully: {src_path} -> {final_dst_path}",
                data={
                    "source": str(src_path),
                    "destination": str(final_dst_path),
                    "source_size": src_size,
                    "destination_size": dst_size,
                    "file_count": file_count,
                    "directory_count": dir_count,
                    "copy_time": copy_time,
                    "preserve_metadata": preserve_metadata,
                    "overwrite": overwrite,
                    "ignore_patterns": ignore_patterns,
                    "source_info": src_info.to_dict(),
                    "destination_info": dst_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error copying directory from {source} to {destination}: {e}")
            return ErrorHandler.handle_file_system_error(e, "copy directory", source)

    def _make_writable_recursive(self, path: Path) -> None:
        """Recursively make files and directories writable.
        
        Args:
            path: Root path to make writable
        """
        try:
            # Make the directory itself writable
            if path.exists():
                path.chmod(path.stat().st_mode | stat.S_IWRITE)
            
            # Recursively make all contents writable
            for item in path.rglob('*'):
                try:
                    item.chmod(item.stat().st_mode | stat.S_IWRITE)
                except Exception as e:
                    logger.warning(f"Could not make {item} writable: {e}")
                    
        except Exception as e:
            logger.warning(f"Error making {path} writable: {e}")

    async def move_directory(
        self,
        source: Union[str, Path],
        destination: Union[str, Path],
        overwrite: bool = False
    ) -> OperationResult:
        """Move/rename a directory using shutil.move().
        
        Args:
            source: Source directory path
            destination: Destination directory path
            overwrite: Overwrite destination if it exists
            
        Returns:
            OperationResult with move details
        """
        try:
            src_path = Path(source)
            dst_path = Path(destination)
            
            # Validate source directory
            if not src_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"Source directory not found: {src_path}",
                    error_code=ErrorCodes.DIRECTORY_NOT_FOUND,
                    data={"source": str(src_path), "exists": False}
                )
            
            if not src_path.is_dir():
                return ErrorHandler.create_error_result(
                    message=f"Source is not a directory: {src_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"source": str(src_path), "is_directory": False}
                )
            
            # Check destination
            if dst_path.exists() and not overwrite:
                return ErrorHandler.create_error_result(
                    message=f"Destination already exists: {dst_path}",
                    error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                    data={"destination": str(dst_path), "overwrite": overwrite}
                )
            
            # Prevent moving to subdirectory of itself
            try:
                if PathValidator.is_subdirectory(dst_path, src_path):
                    return ErrorHandler.create_error_result(
                        message=f"Cannot move directory to its own subdirectory: {dst_path}",
                        error_code=ErrorCodes.INVALID_PATH,
                        data={"source": str(src_path), "destination": str(dst_path)}
                    )
            except Exception:
                pass  # Continue if path resolution fails
            
            # Get source directory info before move
            src_info = get_file_info(src_path)
            src_size = calculate_directory_size(src_path)
            
            # Remove destination if overwrite is True
            if dst_path.exists() and overwrite:
                if dst_path.is_dir():
                    shutil.rmtree(dst_path)
                else:
                    dst_path.unlink()
            
            # Perform the move operation
            start_time = time.time()
            final_dst = shutil.move(str(src_path), str(dst_path))
            move_time = time.time() - start_time
            
            # Get destination directory info
            final_dst_path = Path(final_dst)
            dst_info = get_file_info(final_dst_path)
            
            logger.info(f"Moved directory from {src_path} to {final_dst_path}")
            
            return ErrorHandler.create_success_result(
                message=f"Directory moved successfully: {src_path} -> {final_dst_path}",
                data={
                    "source": str(src_path),
                    "destination": str(final_dst_path),
                    "size": src_size,
                    "move_time": move_time,
                    "overwrite": overwrite,
                    "source_info": src_info.to_dict(),
                    "destination_info": dst_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error moving directory from {source} to {destination}: {e}")
            return ErrorHandler.handle_file_system_error(e, "move directory", source)

    async def compare_directories(
        self,
        dir1: Union[str, Path],
        dir2: Union[str, Path],
        compare_content: bool = True,
        ignore_patterns: Optional[List[str]] = None
    ) -> OperationResult:
        """Compare two directories for structural and content differences.
        
        Args:
            dir1: First directory path
            dir2: Second directory path
            compare_content: If True, compare file contents; if False, only structure
            ignore_patterns: List of glob patterns to ignore during comparison
            
        Returns:
            OperationResult with comparison details
        """
        try:
            path1 = Path(dir1)
            path2 = Path(dir2)
            
            # Check if both directories exist
            if not path1.exists():
                return ErrorHandler.create_error_result(
                    message=f"First directory not found: {path1}",
                    error_code=ErrorCodes.DIRECTORY_NOT_FOUND,
                    data={"dir1": str(path1)}
                )
            
            if not path2.exists():
                return ErrorHandler.create_error_result(
                    message=f"Second directory not found: {path2}",
                    error_code=ErrorCodes.DIRECTORY_NOT_FOUND,
                    data={"dir2": str(path2)}
                )
            
            # Get directory structures
            structure1 = await self._get_directory_structure(path1, ignore_patterns)
            structure2 = await self._get_directory_structure(path2, ignore_patterns)
            
            # Compare structures
            only_in_dir1 = structure1.keys() - structure2.keys()
            only_in_dir2 = structure2.keys() - structure1.keys()
            common_files = structure1.keys() & structure2.keys()
            
            # Compare common files
            different_files = []
            identical_files = []
            
            if compare_content:
                for rel_path in common_files:
                    file1 = path1 / rel_path
                    file2 = path2 / rel_path
                    
                    if file1.is_file() and file2.is_file():
                        # Compare file contents
                        try:
                            if await self._compare_file_contents(file1, file2):
                                identical_files.append(rel_path)
                            else:
                                different_files.append(rel_path)
                        except Exception:
                            different_files.append(rel_path)  # Assume different if can't compare
                    elif file1.is_dir() and file2.is_dir():
                        identical_files.append(rel_path)  # Directories are structurally identical
                    else:
                        different_files.append(rel_path)  # Different types
            else:
                # Only structural comparison
                identical_files = list(common_files)
            
            # Calculate statistics
            comparison_result = {
                "directories_identical": len(only_in_dir1) == 0 and len(only_in_dir2) == 0 and len(different_files) == 0,
                "total_items_dir1": len(structure1),
                "total_items_dir2": len(structure2),
                "common_items": len(common_files),
                "only_in_dir1": list(only_in_dir1),
                "only_in_dir2": list(only_in_dir2),
                "identical_files": identical_files,
                "different_files": different_files
            }
            
            logger.debug(f"Compared directories {path1} and {path2}")
            
            return ErrorHandler.create_success_result(
                message=f"Directory comparison completed: {path1} vs {path2}",
                data={
                    "dir1": str(path1),
                    "dir2": str(path2),
                    "compare_content": compare_content,
                    "ignore_patterns": ignore_patterns,
                    "comparison": comparison_result
                }
            )
            
        except Exception as e:
            logger.error(f"Error comparing directories {dir1} and {dir2}: {e}")
            return ErrorHandler.handle_file_system_error(e, "compare directories", dir1)

    async def _get_directory_structure(
        self, 
        path: Path, 
        ignore_patterns: Optional[List[str]] = None
    ) -> Dict[str, Dict[str, Any]]:
        """Get directory structure as a dictionary.
        
        Args:
            path: Directory path
            ignore_patterns: Patterns to ignore
            
        Returns:
            Dictionary mapping relative paths to file info
        """
        structure = {}
        
        try:
            for item in path.rglob('*'):
                rel_path = item.relative_to(path)
                
                # Check ignore patterns
                if ignore_patterns:
                    should_ignore = False
                    for pattern in ignore_patterns:
                        if item.match(pattern):
                            should_ignore = True
                            break
                    if should_ignore:
                        continue
                
                try:
                    item_info = get_file_info(item)
                    structure[str(rel_path)] = {
                        "is_directory": item.is_dir(),
                        "is_file": item.is_file(),
                        "size": item_info.size,
                        "modified": item_info.modified
                    }
                except Exception:
                    # Skip items we can't access
                    continue
                    
        except Exception as e:
            logger.warning(f"Error getting directory structure for {path}: {e}")
        
        return structure

    async def _compare_file_contents(self, file1: Path, file2: Path) -> bool:
        """Compare contents of two files.
        
        Args:
            file1: First file path
            file2: Second file path
            
        Returns:
            True if contents are identical
        """
        try:
            # Quick size check first
            if file1.stat().st_size != file2.stat().st_size:
                return False
            
            # Compare contents chunk by chunk
            chunk_size = 64 * 1024  # 64KB chunks
            with open(file1, 'rb') as f1, open(file2, 'rb') as f2:
                while True:
                    chunk1 = f1.read(chunk_size)
                    chunk2 = f2.read(chunk_size)
                    
                    if chunk1 != chunk2:
                        return False
                    
                    if not chunk1:  # End of both files
                        return True
                        
        except Exception:
            return False