"""Path validation and sanitization utilities."""

import os
import re
import logging
from pathlib import Path, PurePath
from typing import List, Optional, Tuple, Union

logger = logging.getLogger(__name__)


class PathValidator:
    """Validates and sanitizes file paths."""
    
    # Windows reserved names
    RESERVED_NAMES = {
        'CON', 'PRN', 'AUX', 'NUL',
        'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
        'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
    }
    
    # Windows invalid characters (excluding colon for drive letters)
    INVALID_CHARS = r'[<>"|?*\x00-\x1f]'
    
    # System directories to protect
    PROTECTED_DIRS = {
        r'C:\Windows',
        r'C:\Program Files',
        r'C:\Program Files (x86)',
        r'C:\System Volume Information',
        r'C:\$Recycle.Bin',
    }

    @classmethod
    def validate_path(cls, path: Union[str, Path]) -> Tuple[bool, Optional[str]]:
        """Validate a file path.
        
        Args:
            path: Path to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            path_str = str(path)
            
            # Check for empty path
            if not path_str.strip():
                return False, "Path cannot be empty"
            
            # Check path length (Windows MAX_PATH is 260 characters)
            if len(path_str) > 260:
                return False, "Path exceeds maximum length (260 characters)"
            
            # Check for invalid characters (special handling for Windows drive letters)
            # Allow colon only after a single letter at the beginning (drive letter)
            if len(path_str) >= 2 and path_str[1] == ':' and path_str[0].isalpha():
                # This is a Windows drive letter, check the rest of the path
                rest_of_path = path_str[2:]
                if re.search(cls.INVALID_CHARS, rest_of_path):
                    return False, "Path contains invalid characters"
            else:
                # No drive letter, check entire path including colon
                invalid_chars_with_colon = r'[<>:"|?*\x00-\x1f]'
                if re.search(invalid_chars_with_colon, path_str):
                    return False, "Path contains invalid characters"
            
            # Check for reserved names
            path_obj = Path(path_str)
            for part in path_obj.parts:
                name_without_ext = part.split('.')[0].upper()
                if name_without_ext in cls.RESERVED_NAMES:
                    return False, f"Path contains reserved name: {part}"
            
            # Check for trailing spaces or dots (not allowed in Windows)
            for part in path_obj.parts:
                if part.endswith(' ') or part.endswith('.'):
                    return False, f"Path component cannot end with space or dot: {part}"
            
            return True, None
            
        except Exception as e:
            return False, f"Path validation error: {str(e)}"

    @classmethod
    def sanitize_path(cls, path: Union[str, Path]) -> str:
        """Sanitize a file path by removing/replacing invalid characters.
        
        Args:
            path: Path to sanitize
            
        Returns:
            Sanitized path string
        """
        path_str = str(path)
        
        # Replace invalid characters with underscores
        sanitized = re.sub(cls.INVALID_CHARS, '_', path_str)
        
        # Handle reserved names by appending underscore
        path_obj = Path(sanitized)
        parts = []
        for part in path_obj.parts:
            name_without_ext = part.split('.')[0].upper()
            if name_without_ext in cls.RESERVED_NAMES:
                if '.' in part:
                    name, ext = part.rsplit('.', 1)
                    part = f"{name}_.{ext}"
                else:
                    part = f"{part}_"
            
            # Remove trailing spaces and dots
            part = part.rstrip(' .')
            if not part:  # If part becomes empty, use underscore
                part = "_"
            
            parts.append(part)
        
        return str(Path(*parts)) if parts else "_"

    @classmethod
    def is_protected_path(cls, path: Union[str, Path]) -> bool:
        """Check if a path is in a protected system directory.
        
        Args:
            path: Path to check
            
        Returns:
            True if path is protected
        """
        try:
            path_obj = Path(path).resolve()
            path_str = str(path_obj).upper()
            
            for protected_dir in cls.PROTECTED_DIRS:
                if path_str.startswith(protected_dir.upper()):
                    return True
            
            return False
            
        except Exception:
            # If we can't resolve the path, consider it protected for safety
            return True

    @classmethod
    def normalize_path(cls, path: Union[str, Path]) -> Path:
        """Normalize a path to a standard format.
        
        Args:
            path: Path to normalize
            
        Returns:
            Normalized Path object
        """
        try:
            return Path(path).resolve()
        except Exception:
            # If resolution fails, return as-is
            return Path(path)

    @classmethod
    def get_relative_path(cls, path: Union[str, Path], base: Union[str, Path]) -> Optional[Path]:
        """Get relative path from base directory.
        
        Args:
            path: Target path
            base: Base directory
            
        Returns:
            Relative path or None if not possible
        """
        try:
            path_obj = Path(path).resolve()
            base_obj = Path(base).resolve()
            return path_obj.relative_to(base_obj)
        except (ValueError, OSError):
            return None

    @classmethod
    def is_subdirectory(cls, path: Union[str, Path], parent: Union[str, Path]) -> bool:
        """Check if path is a subdirectory of parent.
        
        Args:
            path: Path to check
            parent: Parent directory
            
        Returns:
            True if path is subdirectory of parent
        """
        try:
            path_obj = Path(path).resolve()
            parent_obj = Path(parent).resolve()
            return str(path_obj).startswith(str(parent_obj) + os.sep)
        except Exception:
            return False

    @classmethod
    def split_path_safely(cls, path: Union[str, Path]) -> List[str]:
        """Split path into components safely.
        
        Args:
            path: Path to split
            
        Returns:
            List of path components
        """
        try:
            return list(Path(path).parts)
        except Exception:
            return [str(path)]

    @classmethod
    def get_safe_filename(cls, filename: str, max_length: int = 255) -> str:
        """Generate a safe filename.
        
        Args:
            filename: Original filename
            max_length: Maximum filename length
            
        Returns:
            Safe filename
        """
        # Remove invalid characters
        safe_name = re.sub(cls.INVALID_CHARS, '_', filename)
        
        # Handle reserved names
        name_without_ext = safe_name.split('.')[0].upper()
        if name_without_ext in cls.RESERVED_NAMES:
            if '.' in safe_name:
                name, ext = safe_name.rsplit('.', 1)
                safe_name = f"{name}_.{ext}"
            else:
                safe_name = f"{safe_name}_"
        
        # Remove trailing spaces and dots
        safe_name = safe_name.rstrip(' .')
        if not safe_name:
            safe_name = "file"
        
        # Truncate if too long
        if len(safe_name) > max_length:
            if '.' in safe_name:
                name, ext = safe_name.rsplit('.', 1)
                available_length = max_length - len(ext) - 1
                if available_length > 0:
                    safe_name = f"{name[:available_length]}.{ext}"
                else:
                    safe_name = safe_name[:max_length]
            else:
                safe_name = safe_name[:max_length]
        
        return safe_name