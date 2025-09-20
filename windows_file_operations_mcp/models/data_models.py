"""Data models for Windows file operations MCP server."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from pathlib import Path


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