"""File utility functions for getting file information and handling operations."""

import os
import stat
import logging
from datetime import datetime
from pathlib import Path
from typing import Union, Optional, Dict, Any

from ..models.data_models import FileInfo

logger = logging.getLogger(__name__)


def get_file_info(path: Union[str, Path]) -> FileInfo:
    """Get comprehensive file information.
    
    Args:
        path: Path to the file or directory
        
    Returns:
        FileInfo object with file details
        
    Raises:
        OSError: If file doesn't exist or can't be accessed
    """
    path_obj = Path(path)
    
    try:
        stat_result = path_obj.stat()
        
        # Get basic file information
        size = stat_result.st_size
        created = datetime.fromtimestamp(stat_result.st_ctime)
        modified = datetime.fromtimestamp(stat_result.st_mtime)
        accessed = datetime.fromtimestamp(stat_result.st_atime)
        
        # Get permissions
        permissions = stat.filemode(stat_result.st_mode)
        
        # Get owner (simplified for cross-platform compatibility)
        try:
            import pwd
            owner = pwd.getpwuid(stat_result.st_uid).pw_name
        except (ImportError, KeyError):
            owner = str(stat_result.st_uid) if hasattr(stat_result, 'st_uid') else "unknown"
        
        # Check if it's a directory or symlink
        is_directory = path_obj.is_dir()
        is_symlink = path_obj.is_symlink()
        
        # Get Windows-specific attributes if available
        attributes = {}
        if os.name == 'nt':
            attributes.update(_get_windows_attributes(path_obj))
        
        return FileInfo(
            path=str(path_obj.absolute()),
            size=size,
            created=created,
            modified=modified,
            accessed=accessed,
            permissions=permissions,
            owner=owner,
            is_directory=is_directory,
            is_symlink=is_symlink,
            attributes=attributes
        )
        
    except OSError as e:
        logger.error(f"Error getting file info for {path}: {e}")
        raise


def _get_windows_attributes(path: Path) -> Dict[str, Any]:
    """Get Windows-specific file attributes.
    
    Args:
        path: Path to the file
        
    Returns:
        Dictionary of Windows attributes
    """
    attributes = {}
    
    try:
        import win32api
        import win32file
        
        # Get file attributes
        attrs = win32file.GetFileAttributes(str(path))
        
        attributes.update({
            'hidden': bool(attrs & win32file.FILE_ATTRIBUTE_HIDDEN),
            'system': bool(attrs & win32file.FILE_ATTRIBUTE_SYSTEM),
            'readonly': bool(attrs & win32file.FILE_ATTRIBUTE_READONLY),
            'archive': bool(attrs & win32file.FILE_ATTRIBUTE_ARCHIVE),
            'compressed': bool(attrs & win32file.FILE_ATTRIBUTE_COMPRESSED),
            'encrypted': bool(attrs & win32file.FILE_ATTRIBUTE_ENCRYPTED),
            'temporary': bool(attrs & win32file.FILE_ATTRIBUTE_TEMPORARY),
            'sparse': bool(attrs & win32file.FILE_ATTRIBUTE_SPARSE_FILE),
            'reparse_point': bool(attrs & win32file.FILE_ATTRIBUTE_REPARSE_POINT),
        })
        
    except ImportError:
        logger.debug("pywin32 not available, skipping Windows attributes")
    except Exception as e:
        logger.warning(f"Error getting Windows attributes for {path}: {e}")
    
    return attributes


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format.
    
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


def is_binary_file(path: Union[str, Path]) -> bool:
    """Check if a file is binary.
    
    Args:
        path: Path to the file
        
    Returns:
        True if file appears to be binary
    """
    try:
        with open(path, 'rb') as f:
            chunk = f.read(1024)
            return b'\0' in chunk
    except Exception:
        return True  # Assume binary if we can't read it


def get_file_type(path: Union[str, Path]) -> str:
    """Get file type based on extension and content.
    
    Args:
        path: Path to the file
        
    Returns:
        File type description
    """
    path_obj = Path(path)
    
    if path_obj.is_dir():
        return "Directory"
    
    if path_obj.is_symlink():
        return "Symbolic Link"
    
    suffix = path_obj.suffix.lower()
    
    # Common file type mappings
    type_mappings = {
        '.txt': 'Text File',
        '.py': 'Python Script',
        '.js': 'JavaScript File',
        '.html': 'HTML Document',
        '.css': 'CSS Stylesheet',
        '.json': 'JSON Data',
        '.xml': 'XML Document',
        '.csv': 'CSV Data',
        '.pdf': 'PDF Document',
        '.doc': 'Word Document',
        '.docx': 'Word Document',
        '.xls': 'Excel Spreadsheet',
        '.xlsx': 'Excel Spreadsheet',
        '.ppt': 'PowerPoint Presentation',
        '.pptx': 'PowerPoint Presentation',
        '.zip': 'ZIP Archive',
        '.rar': 'RAR Archive',
        '.7z': '7-Zip Archive',
        '.tar': 'TAR Archive',
        '.gz': 'GZIP Archive',
        '.jpg': 'JPEG Image',
        '.jpeg': 'JPEG Image',
        '.png': 'PNG Image',
        '.gif': 'GIF Image',
        '.bmp': 'Bitmap Image',
        '.svg': 'SVG Image',
        '.mp3': 'MP3 Audio',
        '.wav': 'WAV Audio',
        '.mp4': 'MP4 Video',
        '.avi': 'AVI Video',
        '.exe': 'Executable',
        '.dll': 'Dynamic Library',
        '.bat': 'Batch Script',
        '.cmd': 'Command Script',
        '.ps1': 'PowerShell Script',
    }
    
    if suffix in type_mappings:
        return type_mappings[suffix]
    
    # Check if it's a binary file
    try:
        if is_binary_file(path):
            return "Binary File"
        else:
            return "Text File"
    except Exception:
        return "Unknown File"


def calculate_directory_size(path: Union[str, Path]) -> int:
    """Calculate total size of a directory recursively.
    
    Args:
        path: Path to the directory
        
    Returns:
        Total size in bytes
    """
    total_size = 0
    path_obj = Path(path)
    
    try:
        for item in path_obj.rglob('*'):
            if item.is_file():
                try:
                    total_size += item.stat().st_size
                except (OSError, PermissionError):
                    # Skip files we can't access
                    continue
    except Exception as e:
        logger.warning(f"Error calculating directory size for {path}: {e}")
    
    return total_size


def get_available_space(path: Union[str, Path]) -> Optional[int]:
    """Get available disk space for a path.
    
    Args:
        path: Path to check
        
    Returns:
        Available space in bytes, or None if unavailable
    """
    try:
        if os.name == 'nt':
            import shutil
            return shutil.disk_usage(path).free
        else:
            statvfs = os.statvfs(path)
            return statvfs.f_frsize * statvfs.f_bavail
    except Exception as e:
        logger.warning(f"Error getting available space for {path}: {e}")
        return None