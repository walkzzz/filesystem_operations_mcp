"""Data models for Windows file operations MCP server."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Union, Callable, AsyncGenerator
from pathlib import Path
from enum import Enum
import asyncio
import uuid


@dataclass
class OperationResult:
    """Common response structure for all operations."""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "success": self.success,
            "message": self.message,
            "data": self.data,
            "error_code": self.error_code,
            "warnings": self.warnings,
        }
    
    def __str__(self) -> str:
        """String representation for MCP responses."""
        import json
        return json.dumps(self.to_dict(), indent=2, default=str)


@dataclass
class FileInfo:
    """File information model."""
    path: str
    size: int
    created: datetime
    modified: datetime
    accessed: datetime
    permissions: str
    owner: str
    is_directory: bool
    is_symlink: bool
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "path": self.path,
            "size": self.size,
            "created": self.created.isoformat(),
            "modified": self.modified.isoformat(),
            "accessed": self.accessed.isoformat(),
            "permissions": self.permissions,
            "owner": self.owner,
            "is_directory": self.is_directory,
            "is_symlink": self.is_symlink,
            "attributes": self.attributes,
        }
    
    @classmethod
    def from_path(cls, path: Union[str, Path]) -> "FileInfo":
        """Create FileInfo from a file path."""
        from ..utils.file_utils import get_file_info
        return get_file_info(path)


@dataclass
class ProcessLockInfo:
    """Process lock information model."""
    pid: int
    process_name: str
    file_path: str
    lock_type: str
    user: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "pid": self.pid,
            "process_name": self.process_name,
            "file_path": self.file_path,
            "lock_type": self.lock_type,
            "user": self.user,
        }


@dataclass
class DirectoryTreeNode:
    """Directory tree node for tree traversal."""
    name: str
    path: str
    is_directory: bool
    size: Optional[int] = None
    children: List["DirectoryTreeNode"] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "path": self.path,
            "is_directory": self.is_directory,
            "size": self.size,
            "children": [child.to_dict() for child in self.children],
        }


@dataclass
class DiskUsageInfo:
    """Disk usage information model."""
    path: str
    total: int
    used: int
    free: int
    percent: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "path": self.path,
            "total": self.total,
            "used": self.used,
            "free": self.free,
            "percent": self.percent,
        }


@dataclass
class WindowsACLInfo:
    """Windows ACL information model."""
    path: str
    owner: str
    group: str
    permissions: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "path": self.path,
            "owner": self.owner,
            "group": self.group,
            "permissions": self.permissions,
        }


@dataclass
class OperationProgress:
    """Progress information for long-running operations."""
    operation_id: str
    operation_type: str
    current: int
    total: int
    status: str
    message: str
    start_time: datetime
    estimated_completion: Optional[datetime] = None
    
    @property
    def percent_complete(self) -> float:
        """Calculate percentage completion."""
        if self.total == 0:
            return 0.0
        return (self.current / self.total) * 100.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "operation_id": self.operation_id,
            "operation_type": self.operation_type,
            "current": self.current,
            "total": self.total,
            "percent_complete": self.percent_complete,
            "status": self.status,
            "message": self.message,
            "start_time": self.start_time.isoformat(),
            "estimated_completion": self.estimated_completion.isoformat() if self.estimated_completion else None,
        }


# Error code constants
class ErrorCodes:
    """Standard error codes for operations."""
    
    # General errors
    UNKNOWN_ERROR = "UNKNOWN_ERROR"
    INVALID_ARGUMENTS = "INVALID_ARGUMENTS"
    OPERATION_FAILED = "OPERATION_FAILED"
    
    # File system errors
    FILE_NOT_FOUND = "FILE_NOT_FOUND"
    FILE_ACCESS_DENIED = "FILE_ACCESS_DENIED"
    FILE_ALREADY_EXISTS = "FILE_ALREADY_EXISTS"
    DIRECTORY_NOT_FOUND = "DIRECTORY_NOT_FOUND"
    DIRECTORY_NOT_EMPTY = "DIRECTORY_NOT_EMPTY"
    INVALID_PATH = "INVALID_PATH"
    PATH_TOO_LONG = "PATH_TOO_LONG"
    DISK_FULL = "DISK_FULL"
    
    # Windows-specific errors
    ACL_ACCESS_DENIED = "ACL_ACCESS_DENIED"
    COMPRESSION_NOT_SUPPORTED = "COMPRESSION_NOT_SUPPORTED"
    ENCRYPTION_NOT_SUPPORTED = "ENCRYPTION_NOT_SUPPORTED"
    HANDLE_ACCESS_DENIED = "HANDLE_ACCESS_DENIED"
    
    # Process errors
    PROCESS_NOT_FOUND = "PROCESS_NOT_FOUND"
    PROCESS_ACCESS_DENIED = "PROCESS_ACCESS_DENIED"
    FILE_LOCKED = "FILE_LOCKED"
    
    # Safety errors
    SAFETY_CHECK_FAILED = "SAFETY_CHECK_FAILED"
    SYSTEM_FILE_PROTECTED = "SYSTEM_FILE_PROTECTED"
    DESTRUCTIVE_OPERATION_BLOCKED = "DESTRUCTIVE_OPERATION_BLOCKED"
    
    # Tool errors
    TOOL_NOT_FOUND = "TOOL_NOT_FOUND"
    TOOL_EXECUTION_ERROR = "TOOL_EXECUTION_ERROR"
    
    # Async operation errors
    OPERATION_CANCELLED = "OPERATION_CANCELLED"
    OPERATION_TIMEOUT = "OPERATION_TIMEOUT"
    CONCURRENT_LIMIT_EXCEEDED = "CONCURRENT_LIMIT_EXCEEDED"
    
    # Batch operation errors
    BATCH_OPERATION_FAILED = "BATCH_OPERATION_FAILED"
    PARTIAL_BATCH_FAILURE = "PARTIAL_BATCH_FAILURE"


@dataclass
class AsyncOperationResult(OperationResult):
    """Result for async operations with additional async-specific fields."""
    operation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    cancelled: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        base_dict = super().to_dict()
        base_dict.update({
            "operation_id": self.operation_id,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration": self.duration,
            "cancelled": self.cancelled,
        })
        return base_dict


@dataclass
class BatchOperationResult:
    """Result for batch operations."""
    operation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    total_operations: int = 0
    successful_operations: int = 0
    failed_operations: int = 0
    skipped_operations: int = 0
    results: List[OperationResult] = field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    overall_success: bool = True
    error_summary: List[str] = field(default_factory=list)
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate percentage."""
        if self.total_operations == 0:
            return 0.0
        return (self.successful_operations / self.total_operations) * 100.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "operation_id": self.operation_id,
            "total_operations": self.total_operations,
            "successful_operations": self.successful_operations,
            "failed_operations": self.failed_operations,
            "skipped_operations": self.skipped_operations,
            "success_rate": self.success_rate,
            "results": [result.to_dict() for result in self.results],
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration": self.duration,
            "overall_success": self.overall_success,
            "error_summary": self.error_summary,
        }


class OperationType(Enum):
    """Enum for different operation types."""
    CREATE = "create"
    DELETE = "delete"
    COPY = "copy"
    MOVE = "move"
    TOUCH = "touch"
    SET_ATTRIBUTES = "set_attributes"
    GET_INFO = "get_info"
    COMPARE = "compare"
    
    # Directory operations
    CREATE_DIR = "create_directory"
    DELETE_DIR = "delete_directory"
    COPY_DIR = "copy_directory"
    MOVE_DIR = "move_directory"
    LIST_DIR = "list_directory"
    
    # Windows-specific operations
    SET_ACL = "set_acl"
    GET_ACL = "get_acl"
    SET_COMPRESSION = "set_compression"
    SET_ENCRYPTION = "set_encryption"
    
    # Monitoring operations
    MONITOR_FILESYSTEM = "monitor_filesystem"
    GET_PROCESS_LOCKS = "get_process_locks"


@dataclass
class FileOperation:
    """Single file operation definition for batch processing."""
    operation_type: OperationType
    source_path: str
    target_path: Optional[str] = None
    options: Dict[str, Any] = field(default_factory=dict)
    operation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    priority: int = 0  # Higher number = higher priority
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "operation_id": self.operation_id,
            "operation_type": self.operation_type.value,
            "source_path": self.source_path,
            "target_path": self.target_path,
            "options": self.options,
            "priority": self.priority,
        }


@dataclass 
class FileSystemEvent:
    """File system monitoring event."""
    event_type: str  # created, modified, deleted, moved
    file_path: str
    timestamp: datetime = field(default_factory=datetime.now)
    file_size: Optional[int] = None
    checksum: Optional[str] = None
    user_context: Optional[str] = None
    process_info: Optional[Dict[str, Any]] = None
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "file_path": self.file_path,
            "timestamp": self.timestamp.isoformat(),
            "file_size": self.file_size,
            "checksum": self.checksum,
            "user_context": self.user_context,
            "process_info": self.process_info,
        }


@dataclass
class ProgressInfo:
    """Enhanced progress information with more detailed metrics."""
    operation_id: str
    operation_type: str
    current: int
    total: int
    status: str  # pending, running, completed, failed, cancelled
    message: str
    start_time: datetime
    last_update: datetime = field(default_factory=datetime.now)
    estimated_completion: Optional[datetime] = None
    bytes_processed: int = 0
    bytes_total: Optional[int] = None
    items_processed: int = 0
    items_total: Optional[int] = None
    current_item: Optional[str] = None
    speed_bytes_per_second: Optional[float] = None
    
    @property
    def percent_complete(self) -> float:
        """Calculate percentage completion."""
        if self.total == 0:
            return 0.0
        return (self.current / self.total) * 100.0
    
    @property
    def bytes_percent_complete(self) -> float:
        """Calculate percentage completion by bytes."""
        if not self.bytes_total or self.bytes_total == 0:
            return 0.0
        return (self.bytes_processed / self.bytes_total) * 100.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "operation_id": self.operation_id,
            "operation_type": self.operation_type,
            "current": self.current,
            "total": self.total,
            "percent_complete": self.percent_complete,
            "status": self.status,
            "message": self.message,
            "start_time": self.start_time.isoformat(),
            "last_update": self.last_update.isoformat(),
            "estimated_completion": self.estimated_completion.isoformat() if self.estimated_completion else None,
            "bytes_processed": self.bytes_processed,
            "bytes_total": self.bytes_total,
            "bytes_percent_complete": self.bytes_percent_complete,
            "items_processed": self.items_processed,
            "items_total": self.items_total,
            "current_item": self.current_item,
            "speed_bytes_per_second": self.speed_bytes_per_second,
        }


@dataclass
class ConcurrencyConfig:
    """Configuration for concurrent operations."""
    max_concurrent_operations: int = 5
    max_concurrent_file_operations: int = 3
    max_file_size_for_concurrent: int = 100 * 1024 * 1024  # 100MB
    chunk_size: int = 64 * 1024  # 64KB
    timeout_seconds: int = 300  # 5 minutes
    retry_attempts: int = 3
    retry_delay_seconds: float = 1.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "max_concurrent_operations": self.max_concurrent_operations,
            "max_concurrent_file_operations": self.max_concurrent_file_operations,
            "max_file_size_for_concurrent": self.max_file_size_for_concurrent,
            "chunk_size": self.chunk_size,
            "timeout_seconds": self.timeout_seconds,
            "retry_attempts": self.retry_attempts,
            "retry_delay_seconds": self.retry_delay_seconds,
        }