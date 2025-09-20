"""Enhanced asynchronous file operations module with progress tracking and concurrent processing."""

import asyncio
import logging
import os
import shutil
import stat
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional, Union, Callable, List, AsyncGenerator
import hashlib

import aiofiles
import send2trash

from ..models.data_models import (
    AsyncOperationResult, 
    OperationResult, 
    FileInfo, 
    ErrorCodes,
    ProgressInfo,
    ConcurrencyConfig
)
from ..utils.error_handling import ErrorHandler
from ..utils.file_utils import get_file_info
from ..utils.path_utils import PathValidator

logger = logging.getLogger(__name__)


class AsyncFileOperations:
    """Enhanced asynchronous file operations with progress tracking and concurrent processing."""

    def __init__(self, concurrency_config: Optional[ConcurrencyConfig] = None) -> None:
        """Initialize the async file operations module."""
        self.concurrency_config = concurrency_config or ConcurrencyConfig()
        self._active_operations: Dict[str, asyncio.Task] = {}
        self._operation_progress: Dict[str, ProgressInfo] = {}
        self._semaphore = asyncio.Semaphore(self.concurrency_config.max_concurrent_file_operations)
        logger.info("Async file operations module initialized")

    async def create_file_async(
        self,
        path: Union[str, Path],
        content: str = "",
        mode: int = 0o644,
        parents: bool = True,
        exist_ok: bool = False,
        progress_callback: Optional[Callable[[ProgressInfo], None]] = None
    ) -> AsyncOperationResult:
        """Create a file asynchronously with progress tracking.
        
        Args:
            path: Path to the file to create
            content: Content to write to the file
            parents: Create parent directories if they don't exist
            exist_ok: Don't raise error if file already exists
            mode: File permissions mode
            progress_callback: Optional callback for progress updates
            
        Returns:
            AsyncOperationResult with creation details
        """
        operation_id = f"create_{int(time.time() * 1000)}"
        start_time = datetime.now()
        
        try:
            file_path = Path(path)
            
            # Create progress info
            progress = ProgressInfo(
                operation_id=operation_id,
                operation_type="create_file",
                current=0,
                total=1,
                status="running",
                message=f"Creating file: {file_path}",
                start_time=start_time,
                bytes_total=len(content.encode('utf-8'))
            )
            
            self._operation_progress[operation_id] = progress
            
            if progress_callback:
                await asyncio.get_event_loop().run_in_executor(None, progress_callback, progress)
            
            # Validate path
            is_valid, validation_error = PathValidator.validate_path(file_path)
            if not is_valid:
                return self._create_async_error_result(
                    operation_id, start_time,
                    ErrorHandler.handle_validation_error(validation_error, "path", str(file_path))
                )
            
            # Create parent directories if needed
            if parents and not file_path.parent.exists():
                await asyncio.get_event_loop().run_in_executor(
                    None, lambda: file_path.parent.mkdir(parents=True, exist_ok=True)
                )
                logger.debug(f"Created parent directories for {file_path}")
            
            # Check if file already exists
            if file_path.exists() and not exist_ok:
                return self._create_async_error_result(
                    operation_id, start_time,
                    ErrorHandler.create_error_result(
                        message=f"File already exists: {file_path}",
                        error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                        data={"path": str(file_path), "exists": True}
                    )
                )
            
            # Write file content asynchronously
            async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
                await f.write(content)
            
            # Update progress
            progress.current = 1
            progress.bytes_processed = len(content.encode('utf-8'))
            progress.status = "completed"
            progress.message = f"File created successfully: {file_path}"
            
            if progress_callback:
                await asyncio.get_event_loop().run_in_executor(None, progress_callback, progress)
            
            # Set file permissions on Unix-like systems
            if hasattr(os, 'chmod') and os.name != 'nt':
                await asyncio.get_event_loop().run_in_executor(None, file_path.chmod, mode)
            
            # Get file info for response
            file_info = await asyncio.get_event_loop().run_in_executor(None, get_file_info, file_path)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            logger.info(f"Created file asynchronously: {file_path}")
            
            result = AsyncOperationResult(
                success=True,
                message=f"File created successfully: {file_path}",
                operation_id=operation_id,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                data={
                    "path": str(file_path),
                    "size": len(content.encode('utf-8')),
                    "created": True,
                    "file_info": file_info.to_dict() if file_info else None
                }
            )
            
            self._cleanup_operation(operation_id)
            return result
            
        except asyncio.CancelledError:
            return self._create_cancelled_result(operation_id, start_time)
        except Exception as e:
            logger.error(f"Error creating file asynchronously {path}: {e}")
            return self._create_async_error_result(
                operation_id, start_time,
                ErrorHandler.handle_file_system_error(e, "create file", path)
            )

    async def copy_file_async(
        self,
        source: Union[str, Path],
        destination: Union[str, Path],
        preserve_metadata: bool = True,
        overwrite: bool = False,
        progress_callback: Optional[Callable[[ProgressInfo], None]] = None
    ) -> AsyncOperationResult:
        """Copy a file asynchronously with progress tracking.
        
        Args:
            source: Source file path
            destination: Destination file path
            preserve_metadata: Preserve file metadata (timestamps, permissions)
            overwrite: Overwrite destination if it exists
            progress_callback: Optional callback for progress updates
            
        Returns:
            AsyncOperationResult with copy details
        """
        operation_id = f"copy_{int(time.time() * 1000)}"
        start_time = datetime.now()
        
        async with self._semaphore:  # Limit concurrent operations
            try:
                src_path = Path(source)
                dst_path = Path(destination)
                
                # Validate source file
                if not src_path.exists():
                    return self._create_async_error_result(
                        operation_id, start_time,
                        ErrorHandler.create_error_result(
                            message=f"Source file not found: {src_path}",
                            error_code=ErrorCodes.FILE_NOT_FOUND,
                            data={"source": str(src_path), "exists": False}
                        )
                    )
                
                if not src_path.is_file():
                    return self._create_async_error_result(
                        operation_id, start_time,
                        ErrorHandler.create_error_result(
                            message=f"Source is not a file: {src_path}",
                            error_code=ErrorCodes.INVALID_PATH,
                            data={"source": str(src_path), "is_file": False}
                        )
                    )
                
                # Check destination
                if dst_path.exists() and not overwrite:
                    return self._create_async_error_result(
                        operation_id, start_time,
                        ErrorHandler.create_error_result(
                            message=f"Destination already exists: {dst_path}",
                            error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                            data={"destination": str(dst_path), "overwrite": overwrite}
                        )
                    )
                
                # Get source file info
                src_info = await asyncio.get_event_loop().run_in_executor(None, get_file_info, src_path)
                file_size = src_info.size if src_info else 0
                
                # Create progress info
                progress = ProgressInfo(
                    operation_id=operation_id,
                    operation_type="copy_file",
                    current=0,
                    total=file_size,
                    status="running",
                    message=f"Copying file: {src_path} -> {dst_path}",
                    start_time=start_time,
                    bytes_total=file_size
                )
                
                self._operation_progress[operation_id] = progress
                
                if progress_callback:
                    await asyncio.get_event_loop().run_in_executor(None, progress_callback, progress)
                
                # Create destination directory if needed
                await asyncio.get_event_loop().run_in_executor(
                    None, lambda: dst_path.parent.mkdir(parents=True, exist_ok=True)
                )
                
                # Perform async copy with progress
                await self._copy_file_with_progress(
                    src_path, dst_path, progress, progress_callback
                )
                
                # Preserve metadata if requested
                if preserve_metadata:
                    await asyncio.get_event_loop().run_in_executor(
                        None, shutil.copystat, src_path, dst_path
                    )
                
                # Get destination file info
                dst_info = await asyncio.get_event_loop().run_in_executor(None, get_file_info, dst_path)
                
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                
                progress.status = "completed"
                progress.message = f"File copied successfully: {src_path} -> {dst_path}"
                
                if progress_callback:
                    await asyncio.get_event_loop().run_in_executor(None, progress_callback, progress)
                
                logger.info(f"Copied file asynchronously from {src_path} to {dst_path}")
                
                result = AsyncOperationResult(
                    success=True,
                    message=f"File copied successfully: {src_path} -> {dst_path}",
                    operation_id=operation_id,
                    start_time=start_time,
                    end_time=end_time,
                    duration=duration,
                    data={
                        "source": str(src_path),
                        "destination": str(dst_path),
                        "size": file_size,
                        "preserve_metadata": preserve_metadata,
                        "overwrite": overwrite,
                        "source_info": src_info.to_dict() if src_info else None,
                        "destination_info": dst_info.to_dict() if dst_info else None
                    }
                )
                
                self._cleanup_operation(operation_id)
                return result
                
            except asyncio.CancelledError:
                return self._create_cancelled_result(operation_id, start_time)
            except Exception as e:
                logger.error(f"Error copying file asynchronously from {source} to {destination}: {e}")
                return self._create_async_error_result(
                    operation_id, start_time,
                    ErrorHandler.handle_file_system_error(e, "copy file", source)
                )

    async def _copy_file_with_progress(
        self,
        src_path: Path,
        dst_path: Path,
        progress: ProgressInfo,
        progress_callback: Optional[Callable[[ProgressInfo], None]] = None
    ) -> None:
        """Copy file with progress tracking using async file operations."""
        chunk_size = self.concurrency_config.chunk_size
        copied_bytes = 0
        
        async with aiofiles.open(src_path, 'rb') as src_file:
            async with aiofiles.open(dst_path, 'wb') as dst_file:
                while True:
                    chunk = await src_file.read(chunk_size)
                    if not chunk:
                        break
                    
                    await dst_file.write(chunk)
                    copied_bytes += len(chunk)
                    
                    # Update progress
                    progress.current = copied_bytes
                    progress.bytes_processed = copied_bytes
                    progress.last_update = datetime.now()
                    
                    # Calculate speed
                    if progress.start_time:
                        elapsed = (progress.last_update - progress.start_time).total_seconds()
                        if elapsed > 0:
                            progress.speed_bytes_per_second = copied_bytes / elapsed
                    
                    # Call progress callback
                    if progress_callback and copied_bytes % (chunk_size * 10) == 0:  # Update every 10 chunks
                        await asyncio.get_event_loop().run_in_executor(None, progress_callback, progress)

    async def delete_file_async(
        self,
        path: Union[str, Path],
        use_recycle_bin: bool = True,
        force: bool = False
    ) -> AsyncOperationResult:
        """Delete a file asynchronously.
        
        Args:
            path: Path to the file to delete
            use_recycle_bin: If True, move to recycle bin; if False, permanently delete
            force: Force deletion even if file is read-only
            
        Returns:
            AsyncOperationResult with deletion details
        """
        operation_id = f"delete_{int(time.time() * 1000)}"
        start_time = datetime.now()
        
        try:
            file_path = Path(path)
            
            # Check if file exists
            if not file_path.exists():
                return self._create_async_error_result(
                    operation_id, start_time,
                    ErrorHandler.create_error_result(
                        message=f"File not found: {file_path}",
                        error_code=ErrorCodes.FILE_NOT_FOUND,
                        data={"path": str(file_path), "exists": False}
                    )
                )
            
            # Check if it's actually a file
            if not file_path.is_file():
                return self._create_async_error_result(
                    operation_id, start_time,
                    ErrorHandler.create_error_result(
                        message=f"Path is not a file: {file_path}",
                        error_code=ErrorCodes.INVALID_PATH,
                        data={"path": str(file_path), "is_file": False}
                    )
                )
            
            # Get file info before deletion
            file_info = await asyncio.get_event_loop().run_in_executor(None, get_file_info, file_path)
            
            # Handle read-only files
            if force and os.name == 'nt':
                try:
                    # Remove read-only attribute on Windows
                    await asyncio.get_event_loop().run_in_executor(None, file_path.chmod, stat.S_IWRITE)
                except Exception as e:
                    logger.warning(f"Could not remove read-only attribute: {e}")
            
            # Delete the file
            if use_recycle_bin:
                await asyncio.get_event_loop().run_in_executor(None, send2trash.send2trash, str(file_path))
                deletion_method = "moved to recycle bin"
                logger.info(f"Moved file to recycle bin asynchronously: {file_path}")
            else:
                await asyncio.get_event_loop().run_in_executor(None, file_path.unlink)
                deletion_method = "permanently deleted"
                logger.info(f"Permanently deleted file asynchronously: {file_path}")
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result = AsyncOperationResult(
                success=True,
                message=f"File {deletion_method}: {file_path}",
                operation_id=operation_id,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                data={
                    "path": str(file_path),
                    "deletion_method": deletion_method,
                    "use_recycle_bin": use_recycle_bin,
                    "file_info": file_info.to_dict() if file_info else None
                }
            )
            
            return result
            
        except asyncio.CancelledError:
            return self._create_cancelled_result(operation_id, start_time)
        except Exception as e:
            logger.error(f"Error deleting file asynchronously {path}: {e}")
            return self._create_async_error_result(
                operation_id, start_time,
                ErrorHandler.handle_file_system_error(e, "delete file", path)
            )

    async def get_operation_progress(self, operation_id: str) -> Optional[ProgressInfo]:
        """Get progress information for a running operation.
        
        Args:
            operation_id: ID of the operation to check
            
        Returns:
            ProgressInfo if operation exists, None otherwise
        """
        return self._operation_progress.get(operation_id)

    async def cancel_operation(self, operation_id: str) -> bool:
        """Cancel a running operation.
        
        Args:
            operation_id: ID of the operation to cancel
            
        Returns:
            True if operation was cancelled, False if not found
        """
        if operation_id in self._active_operations:
            task = self._active_operations[operation_id]
            task.cancel()
            self._cleanup_operation(operation_id)
            return True
        return False

    def _create_async_error_result(
        self, 
        operation_id: str, 
        start_time: datetime, 
        base_result: OperationResult
    ) -> AsyncOperationResult:
        """Create an async error result from a base operation result."""
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        return AsyncOperationResult(
            success=False,
            message=base_result.message,
            operation_id=operation_id,
            start_time=start_time,
            end_time=end_time,
            duration=duration,
            data=base_result.data,
            error_code=base_result.error_code,
            warnings=base_result.warnings
        )

    def _create_cancelled_result(self, operation_id: str, start_time: datetime) -> AsyncOperationResult:
        """Create a result for a cancelled operation."""
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        return AsyncOperationResult(
            success=False,
            message="Operation was cancelled",
            operation_id=operation_id,
            start_time=start_time,
            end_time=end_time,
            duration=duration,
            cancelled=True,
            error_code=ErrorCodes.OPERATION_CANCELLED
        )

    def _cleanup_operation(self, operation_id: str) -> None:
        """Clean up operation tracking data."""
        self._active_operations.pop(operation_id, None)
        self._operation_progress.pop(operation_id, None)

    async def compute_file_hash_async(
        self,
        path: Union[str, Path],
        algorithm: str = "sha256",
        progress_callback: Optional[Callable[[ProgressInfo], None]] = None
    ) -> AsyncOperationResult:
        """Compute file hash asynchronously with progress tracking.
        
        Args:
            path: Path to the file
            algorithm: Hash algorithm (md5, sha1, sha256, etc.)
            progress_callback: Optional callback for progress updates
            
        Returns:
            AsyncOperationResult with hash information
        """
        operation_id = f"hash_{int(time.time() * 1000)}"
        start_time = datetime.now()
        
        try:
            file_path = Path(path)
            
            if not file_path.exists():
                return self._create_async_error_result(
                    operation_id, start_time,
                    ErrorHandler.create_error_result(
                        message=f"File not found: {file_path}",
                        error_code=ErrorCodes.FILE_NOT_FOUND,
                        data={"path": str(file_path)}
                    )
                )
            
            file_size = file_path.stat().st_size
            
            # Create progress info
            progress = ProgressInfo(
                operation_id=operation_id,
                operation_type="compute_hash",
                current=0,
                total=file_size,
                status="running",
                message=f"Computing {algorithm} hash for: {file_path}",
                start_time=start_time,
                bytes_total=file_size
            )
            
            self._operation_progress[operation_id] = progress
            
            if progress_callback:
                await asyncio.get_event_loop().run_in_executor(None, progress_callback, progress)
            
            # Compute hash
            hasher = hashlib.new(algorithm)
            processed_bytes = 0
            chunk_size = self.concurrency_config.chunk_size
            
            async with aiofiles.open(file_path, 'rb') as f:
                while True:
                    chunk = await f.read(chunk_size)
                    if not chunk:
                        break
                    
                    hasher.update(chunk)
                    processed_bytes += len(chunk)
                    
                    # Update progress
                    progress.current = processed_bytes
                    progress.bytes_processed = processed_bytes
                    progress.last_update = datetime.now()
                    
                    # Calculate speed
                    elapsed = (progress.last_update - progress.start_time).total_seconds()
                    if elapsed > 0:
                        progress.speed_bytes_per_second = processed_bytes / elapsed
                    
                    if progress_callback and processed_bytes % (chunk_size * 10) == 0:
                        await asyncio.get_event_loop().run_in_executor(None, progress_callback, progress)
            
            file_hash = hasher.hexdigest()
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            progress.status = "completed"
            progress.message = f"Hash computed successfully for: {file_path}"
            
            if progress_callback:
                await asyncio.get_event_loop().run_in_executor(None, progress_callback, progress)
            
            result = AsyncOperationResult(
                success=True,
                message=f"{algorithm} hash computed successfully",
                operation_id=operation_id,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                data={
                    "path": str(file_path),
                    "algorithm": algorithm,
                    "hash": file_hash,
                    "file_size": file_size
                }
            )
            
            self._cleanup_operation(operation_id)
            return result
            
        except asyncio.CancelledError:
            return self._create_cancelled_result(operation_id, start_time)
        except Exception as e:
            logger.error(f"Error computing hash for {path}: {e}")
            return self._create_async_error_result(
                operation_id, start_time,
                ErrorHandler.handle_file_system_error(e, "compute hash", path)
            )