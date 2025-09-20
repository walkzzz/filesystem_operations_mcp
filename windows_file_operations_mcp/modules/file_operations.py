"""File operations module using pathlib, os, and send2trash."""

import logging
import os
import shutil
import stat
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union, Callable

import send2trash

from ..models.data_models import OperationResult, FileInfo, ErrorCodes
from ..utils.error_handling import ErrorHandler
from ..utils.file_utils import get_file_info
from ..utils.path_utils import PathValidator

logger = logging.getLogger(__name__)


class FileOperationsModule:
    """Handles basic file operations using pathlib, os, and send2trash."""

    def __init__(self) -> None:
        """Initialize the file operations module."""
        logger.info("File operations module initialized")

    async def create_file(
        self,
        path: Union[str, Path],
        content: str = "",
        mode: int = 0o644,
        parents: bool = True,
        exist_ok: bool = False
    ) -> OperationResult:
        """Create a file using pathlib.
        
        Args:
            path: Path to the file to create
            content: Content to write to the file
            mode: File permissions mode
            parents: Create parent directories if they don't exist
            exist_ok: Don't raise error if file already exists
            
        Returns:
            OperationResult with creation details
        """
        try:
            file_path = Path(path)
            
            # Validate path
            is_valid, validation_error = PathValidator.validate_path(file_path)
            if not is_valid:
                return ErrorHandler.handle_validation_error(
                    validation_error, "path", str(file_path)
                )
            
            # Create parent directories if needed
            if parents and not file_path.parent.exists():
                file_path.parent.mkdir(parents=True, exist_ok=True)
                logger.debug(f"Created parent directories for {file_path}")
            
            # Check if file already exists
            if file_path.exists() and not exist_ok:
                return ErrorHandler.create_error_result(
                    message=f"File already exists: {file_path}",
                    error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                    data={"path": str(file_path), "exists": True}
                )
            
            # Create the file
            file_path.write_text(content, encoding='utf-8')
            
            # Set file permissions on Unix-like systems
            if hasattr(os, 'chmod') and os.name != 'nt':
                file_path.chmod(mode)
            
            # Get file info for response
            file_info = get_file_info(file_path)
            
            logger.info(f"Created file: {file_path}")
            return ErrorHandler.create_success_result(
                message=f"File created successfully: {file_path}",
                data={
                    "path": str(file_path),
                    "size": len(content.encode('utf-8')),
                    "created": True,
                    "file_info": file_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error creating file {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "create file", path)

    async def delete_file(
        self,
        path: Union[str, Path],
        use_recycle_bin: bool = True,
        force: bool = False
    ) -> OperationResult:
        """Delete a file using os.remove or send2trash.
        
        Args:
            path: Path to the file to delete
            use_recycle_bin: If True, move to recycle bin; if False, permanently delete
            force: Force deletion even if file is read-only
            
        Returns:
            OperationResult with deletion details
        """
        try:
            file_path = Path(path)
            
            # Check if file exists
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path), "exists": False}
                )
            
            # Check if it's actually a file
            if not file_path.is_file():
                return ErrorHandler.create_error_result(
                    message=f"Path is not a file: {file_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"path": str(file_path), "is_file": False}
                )
            
            # Get file info before deletion
            file_info = get_file_info(file_path)
            
            # Handle read-only files
            if force and os.name == 'nt':
                try:
                    # Remove read-only attribute on Windows
                    file_path.chmod(stat.S_IWRITE)
                except Exception as e:
                    logger.warning(f"Could not remove read-only attribute: {e}")
            
            # Delete the file
            if use_recycle_bin:
                send2trash.send2trash(str(file_path))
                deletion_method = "moved to recycle bin"
                logger.info(f"Moved file to recycle bin: {file_path}")
            else:
                file_path.unlink()
                deletion_method = "permanently deleted"
                logger.info(f"Permanently deleted file: {file_path}")
            
            return ErrorHandler.create_success_result(
                message=f"File {deletion_method}: {file_path}",
                data={
                    "path": str(file_path),
                    "deletion_method": deletion_method,
                    "use_recycle_bin": use_recycle_bin,
                    "file_info": file_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error deleting file {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "delete file", path)

    async def touch_file(
        self,
        path: Union[str, Path],
        create_if_missing: bool = True,
        access_time: Optional[datetime] = None,
        modify_time: Optional[datetime] = None
    ) -> OperationResult:
        """Update file timestamps using pathlib.touch().
        
        Args:
            path: Path to the file
            create_if_missing: Create file if it doesn't exist
            access_time: New access time (None for current time)
            modify_time: New modification time (None for current time)
            
        Returns:
            OperationResult with touch details
        """
        try:
            file_path = Path(path)
            
            # Validate path
            is_valid, validation_error = PathValidator.validate_path(file_path)
            if not is_valid:
                return ErrorHandler.handle_validation_error(
                    validation_error, "path", str(file_path)
                )
            
            file_existed = file_path.exists()
            
            # Touch the file (creates if missing and create_if_missing is True)
            if create_if_missing or file_existed:
                file_path.touch(exist_ok=True)
                
                # Set custom timestamps if provided
                if access_time is not None or modify_time is not None:
                    current_stat = file_path.stat()
                    atime = access_time.timestamp() if access_time else current_stat.st_atime
                    mtime = modify_time.timestamp() if modify_time else current_stat.st_mtime
                    
                    os.utime(file_path, (atime, mtime))
            elif not file_existed:
                return ErrorHandler.create_error_result(
                    message=f"File not found and create_if_missing is False: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path), "create_if_missing": create_if_missing}
                )
            
            # Get updated file info
            file_info = get_file_info(file_path)
            
            action = "created and touched" if not file_existed else "touched"
            logger.info(f"File {action}: {file_path}")
            
            return ErrorHandler.create_success_result(
                message=f"File {action}: {file_path}",
                data={
                    "path": str(file_path),
                    "action": action,
                    "created": not file_existed,
                    "file_info": file_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error touching file {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "touch file", path)

    async def get_file_info(self, path: Union[str, Path]) -> OperationResult:
        """Get comprehensive file metadata using pathlib.stat().
        
        Args:
            path: Path to the file
            
        Returns:
            OperationResult with file information
        """
        try:
            file_path = Path(path)
            
            # Check if file exists
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path), "exists": False}
                )
            
            # Get file information
            file_info = get_file_info(file_path)
            
            # Additional information
            additional_info = {
                "absolute_path": str(file_path.absolute()),
                "parent_directory": str(file_path.parent),
                "file_extension": file_path.suffix,
                "file_stem": file_path.stem,
                "is_absolute": file_path.is_absolute(),
            }
            
            # Add Windows-specific information if available
            if os.name == 'nt':
                try:
                    additional_info.update(self._get_windows_file_info(file_path))
                except Exception as e:
                    logger.warning(f"Could not get Windows-specific info: {e}")
            
            logger.debug(f"Retrieved file info for: {file_path}")
            
            return ErrorHandler.create_success_result(
                message=f"File information retrieved: {file_path}",
                data={
                    "file_info": file_info.to_dict(),
                    "additional_info": additional_info
                }
            )
            
        except Exception as e:
            logger.error(f"Error getting file info for {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "get file info", path)

    def _get_windows_file_info(self, path: Path) -> Dict[str, Any]:
        """Get Windows-specific file information.
        
        Args:
            path: Path to the file
            
        Returns:
            Dictionary with Windows-specific information
        """
        windows_info = {}
        
        try:
            import win32api
            import win32file
            import win32security
            
            # Get file attributes
            attrs = win32file.GetFileAttributes(str(path))
            windows_info["attributes"] = {
                "hidden": bool(attrs & win32file.FILE_ATTRIBUTE_HIDDEN),
                "system": bool(attrs & win32file.FILE_ATTRIBUTE_SYSTEM),
                "readonly": bool(attrs & win32file.FILE_ATTRIBUTE_READONLY),
                "archive": bool(attrs & win32file.FILE_ATTRIBUTE_ARCHIVE),
                "compressed": bool(attrs & win32file.FILE_ATTRIBUTE_COMPRESSED),
                "encrypted": bool(attrs & win32file.FILE_ATTRIBUTE_ENCRYPTED),
            }
            
            # Get file version info for executables
            if path.suffix.lower() in ['.exe', '.dll']:
                try:
                    version_info = win32api.GetFileVersionInfo(str(path), '\\')
                    windows_info["version_info"] = {
                        "file_version": version_info.get('FileVersionMS', 0),
                        "product_version": version_info.get('ProductVersionMS', 0),
                    }
                except Exception:
                    pass  # Version info not available
            
        except ImportError:
            logger.debug("pywin32 not available for Windows-specific file info")
        except Exception as e:
            logger.warning(f"Error getting Windows file info: {e}")
        
        return windows_info

    async def set_file_attributes(
        self,
        path: Union[str, Path],
        hidden: Optional[bool] = None,
        readonly: Optional[bool] = None,
        system: Optional[bool] = None
    ) -> OperationResult:
        """Set Windows file attributes.
        
        Args:
            path: Path to the file
            hidden: Set hidden attribute
            readonly: Set read-only attribute
            system: Set system attribute
            
        Returns:
            OperationResult with attribute change details
        """
        try:
            file_path = Path(path)
            
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path)}
                )
            
            if os.name != 'nt':
                return ErrorHandler.create_error_result(
                    message="File attributes are only supported on Windows",
                    error_code=ErrorCodes.OPERATION_FAILED,
                    data={"platform": os.name}
                )
            
            try:
                import win32file
                
                # Get current attributes
                current_attrs = win32file.GetFileAttributes(str(file_path))
                new_attrs = current_attrs
                
                # Modify attributes based on parameters
                if hidden is not None:
                    if hidden:
                        new_attrs |= win32file.FILE_ATTRIBUTE_HIDDEN
                    else:
                        new_attrs &= ~win32file.FILE_ATTRIBUTE_HIDDEN
                
                if readonly is not None:
                    if readonly:
                        new_attrs |= win32file.FILE_ATTRIBUTE_READONLY
                    else:
                        new_attrs &= ~win32file.FILE_ATTRIBUTE_READONLY
                
                if system is not None:
                    if system:
                        new_attrs |= win32file.FILE_ATTRIBUTE_SYSTEM
                    else:
                        new_attrs &= ~win32file.FILE_ATTRIBUTE_SYSTEM
                
                # Set new attributes
                win32file.SetFileAttributes(str(file_path), new_attrs)
                
                logger.info(f"Set file attributes for: {file_path}")
                
                return ErrorHandler.create_success_result(
                    message=f"File attributes updated: {file_path}",
                    data={
                        "path": str(file_path),
                        "attributes_set": {
                            "hidden": hidden,
                            "readonly": readonly,
                            "system": system
                        }
                    }
                )
                
            except ImportError:
                return ErrorHandler.create_error_result(
                    message="pywin32 is required for Windows file attributes",
                    error_code=ErrorCodes.OPERATION_FAILED
                )
                
        except Exception as e:
            logger.error(f"Error setting file attributes for {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "set file attributes", path)

    async def copy_file(
        self,
        source: Union[str, Path],
        destination: Union[str, Path],
        preserve_metadata: bool = True,
        overwrite: bool = False,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> OperationResult:
        """Copy a file using shutil with metadata preservation options.
        
        Args:
            source: Source file path
            destination: Destination file path
            preserve_metadata: Preserve file metadata (timestamps, permissions)
            overwrite: Overwrite destination if it exists
            progress_callback: Optional callback for progress tracking (current, total)
            
        Returns:
            OperationResult with copy details
        """
        try:
            src_path = Path(source)
            dst_path = Path(destination)
            
            # Validate source file
            if not src_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"Source file not found: {src_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"source": str(src_path), "exists": False}
                )
            
            if not src_path.is_file():
                return ErrorHandler.create_error_result(
                    message=f"Source is not a file: {src_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"source": str(src_path), "is_file": False}
                )
            
            # Check destination
            if dst_path.exists() and not overwrite:
                return ErrorHandler.create_error_result(
                    message=f"Destination already exists: {dst_path}",
                    error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                    data={"destination": str(dst_path), "overwrite": overwrite}
                )
            
            # Create destination directory if needed
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Get source file info
            src_info = get_file_info(src_path)
            start_time = time.time()
            
            # Perform the copy operation
            if progress_callback:
                # Copy with progress tracking for large files
                await self._copy_with_progress(src_path, dst_path, progress_callback)
            else:
                # Simple copy
                if preserve_metadata:
                    shutil.copy2(src_path, dst_path)  # Preserves metadata
                else:
                    shutil.copy(src_path, dst_path)   # Basic copy
            
            copy_time = time.time() - start_time
            
            # Get destination file info
            dst_info = get_file_info(dst_path)
            
            logger.info(f"Copied file from {src_path} to {dst_path}")
            
            return ErrorHandler.create_success_result(
                message=f"File copied successfully: {src_path} -> {dst_path}",
                data={
                    "source": str(src_path),
                    "destination": str(dst_path),
                    "size": src_info.size,
                    "copy_time": copy_time,
                    "preserve_metadata": preserve_metadata,
                    "overwrite": overwrite,
                    "source_info": src_info.to_dict(),
                    "destination_info": dst_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error copying file from {source} to {destination}: {e}")
            return ErrorHandler.handle_file_system_error(e, "copy file", source)

    async def move_file(
        self,
        source: Union[str, Path],
        destination: Union[str, Path],
        overwrite: bool = False
    ) -> OperationResult:
        """Move/rename a file using shutil.move().
        
        Args:
            source: Source file path
            destination: Destination file path
            overwrite: Overwrite destination if it exists
            
        Returns:
            OperationResult with move details
        """
        try:
            src_path = Path(source)
            dst_path = Path(destination)
            
            # Validate source file
            if not src_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"Source file not found: {src_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"source": str(src_path), "exists": False}
                )
            
            if not src_path.is_file():
                return ErrorHandler.create_error_result(
                    message=f"Source is not a file: {src_path}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"source": str(src_path), "is_file": False}
                )
            
            # Check destination
            if dst_path.exists() and not overwrite:
                return ErrorHandler.create_error_result(
                    message=f"Destination already exists: {dst_path}",
                    error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                    data={"destination": str(dst_path), "overwrite": overwrite}
                )
            
            # Get source file info before move
            src_info = get_file_info(src_path)
            
            # Create destination directory if needed
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Remove destination if overwrite is True
            if dst_path.exists() and overwrite:
                dst_path.unlink()
            
            # Perform the move operation
            start_time = time.time()
            final_dst = shutil.move(str(src_path), str(dst_path))
            move_time = time.time() - start_time
            
            # Get destination file info
            final_dst_path = Path(final_dst)
            dst_info = get_file_info(final_dst_path)
            
            logger.info(f"Moved file from {src_path} to {final_dst_path}")
            
            return ErrorHandler.create_success_result(
                message=f"File moved successfully: {src_path} -> {final_dst_path}",
                data={
                    "source": str(src_path),
                    "destination": str(final_dst_path),
                    "size": src_info.size,
                    "move_time": move_time,
                    "overwrite": overwrite,
                    "source_info": src_info.to_dict(),
                    "destination_info": dst_info.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error moving file from {source} to {destination}: {e}")
            return ErrorHandler.handle_file_system_error(e, "move file", source)

    async def _copy_with_progress(
        self,
        src_path: Path,
        dst_path: Path,
        progress_callback: Callable[[int, int], None],
        chunk_size: int = 64 * 1024  # 64KB chunks
    ) -> None:
        """Copy file with progress tracking.
        
        Args:
            src_path: Source file path
            dst_path: Destination file path
            progress_callback: Callback function for progress updates
            chunk_size: Size of chunks to copy at a time
        """
        total_size = src_path.stat().st_size
        copied_size = 0
        
        with open(src_path, 'rb') as src_file, open(dst_path, 'wb') as dst_file:
            while True:
                chunk = src_file.read(chunk_size)
                if not chunk:
                    break
                
                dst_file.write(chunk)
                copied_size += len(chunk)
                
                # Call progress callback
                progress_callback(copied_size, total_size)
        
        # Copy metadata if needed
        shutil.copystat(src_path, dst_path)

    async def compare_files(
        self,
        file1: Union[str, Path],
        file2: Union[str, Path],
        compare_content: bool = True
    ) -> OperationResult:
        """Compare two files for equality.
        
        Args:
            file1: First file path
            file2: Second file path
            compare_content: If True, compare file contents; if False, only metadata
            
        Returns:
            OperationResult with comparison details
        """
        try:
            path1 = Path(file1)
            path2 = Path(file2)
            
            # Check if both files exist
            if not path1.exists():
                return ErrorHandler.create_error_result(
                    message=f"First file not found: {path1}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"file1": str(path1)}
                )
            
            if not path2.exists():
                return ErrorHandler.create_error_result(
                    message=f"Second file not found: {path2}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"file2": str(path2)}
                )
            
            # Get file information
            info1 = get_file_info(path1)
            info2 = get_file_info(path2)
            
            # Compare metadata
            size_match = info1.size == info2.size
            mtime_match = info1.modified == info2.modified
            
            comparison_result = {
                "files_identical": False,
                "size_match": size_match,
                "mtime_match": mtime_match,
                "content_match": None
            }
            
            # Compare content if requested and sizes match
            if compare_content:
                if size_match:
                    content_match = await self._compare_file_contents(path1, path2)
                    comparison_result["content_match"] = content_match
                    comparison_result["files_identical"] = content_match and mtime_match
                else:
                    comparison_result["content_match"] = False
                    comparison_result["files_identical"] = False
            else:
                comparison_result["files_identical"] = size_match and mtime_match
            
            logger.debug(f"Compared files {path1} and {path2}")
            
            return ErrorHandler.create_success_result(
                message=f"File comparison completed: {path1} vs {path2}",
                data={
                    "file1": str(path1),
                    "file2": str(path2),
                    "comparison": comparison_result,
                    "file1_info": info1.to_dict(),
                    "file2_info": info2.to_dict()
                }
            )
            
        except Exception as e:
            logger.error(f"Error comparing files {file1} and {file2}: {e}")
            return ErrorHandler.handle_file_system_error(e, "compare files", file1)

    async def _compare_file_contents(
        self,
        path1: Path,
        path2: Path,
        chunk_size: int = 64 * 1024
    ) -> bool:
        """Compare file contents chunk by chunk.
        
        Args:
            path1: First file path
            path2: Second file path
            chunk_size: Size of chunks to compare
            
        Returns:
            True if contents are identical
        """
        try:
            with open(path1, 'rb') as file1, open(path2, 'rb') as file2:
                while True:
                    chunk1 = file1.read(chunk_size)
                    chunk2 = file2.read(chunk_size)
                    
                    if chunk1 != chunk2:
                        return False
                    
                    if not chunk1:  # End of both files
                        return True
                        
        except Exception as e:
            logger.error(f"Error comparing file contents: {e}")
            return False