"""Safety manager for validating and protecting file operations."""

import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Union

from .path_utils import PathValidator
from ..models.data_models import ErrorCodes

logger = logging.getLogger(__name__)


class SafetyManager:
    """Manages safety checks and validation for file operations."""

    # Critical system directories that should never be modified
    CRITICAL_SYSTEM_PATHS = {
        r'C:\Windows\System32',
        r'C:\Windows\SysWOW64',
        r'C:\Windows\Boot',
        r'C:\Windows\Fonts',
        r'C:\Windows\inf',
        r'C:\Windows\Logs',
        r'C:\Windows\Panther',
        r'C:\Windows\PolicyDefinitions',
        r'C:\Windows\security',
        r'C:\Windows\ServiceProfiles',
        r'C:\Windows\servicing',
        r'C:\Windows\SystemApps',
        r'C:\Windows\WinSxS',
        r'C:\System Volume Information',
        r'C:\$Recycle.Bin',
        r'C:\Recovery',
        r'C:\ProgramData\Microsoft\Windows\Start Menu',
    }

    # System file extensions that require extra caution
    SYSTEM_FILE_EXTENSIONS = {
        '.sys', '.dll', '.exe', '.msi', '.cab', '.inf', '.cat', '.p7b', '.p7s'
    }

    # Operations that are considered destructive
    DESTRUCTIVE_OPERATIONS = {
        'file_delete', 'dir_delete', 'file_move', 'dir_copy', 'win_acl_set',
        'win_compress', 'win_encrypt'
    }

    # Operations that require elevated privileges
    PRIVILEGED_OPERATIONS = {
        'win_acl_get', 'win_acl_set', 'win_compress', 'win_encrypt', 
        'win_handle_info', 'proc_file_locks'
    }

    def __init__(self, strict_mode: bool = True) -> None:
        """Initialize the safety manager.
        
        Args:
            strict_mode: If True, applies stricter safety checks
        """
        self.strict_mode = strict_mode
        self.blocked_paths: Set[str] = set()
        self.allowed_paths: Set[str] = set()
        logger.info(f"Safety manager initialized (strict_mode={strict_mode})")

    async def validate_operation(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Validate an operation for safety.
        
        Args:
            tool_name: Name of the tool being executed
            arguments: Arguments passed to the tool
            
        Returns:
            Dict with 'allowed' boolean, 'reason' string, and additional details
        """
        logger.debug(f"Validating operation: {tool_name} with args: {arguments}")
        
        try:
            # Basic argument validation
            validation_result = self._validate_arguments(tool_name, arguments)
            if not validation_result["valid"]:
                return {
                    "allowed": False,
                    "reason": f"Invalid arguments: {validation_result['error']}",
                    "error_code": ErrorCodes.INVALID_ARGUMENTS,
                    "tool_name": tool_name,
                    "arguments": arguments
                }

            # Path safety checks
            paths_to_check = self._extract_paths_from_arguments(arguments)
            for path in paths_to_check:
                path_check = await self._validate_path_safety(path, tool_name)
                if not path_check["safe"]:
                    return {
                        "allowed": False,
                        "reason": path_check["reason"],
                        "error_code": path_check.get("error_code", ErrorCodes.SAFETY_CHECK_FAILED),
                        "tool_name": tool_name,
                        "path": str(path),
                        "arguments": arguments
                    }

            # Operation-specific safety checks
            operation_check = await self._validate_operation_safety(tool_name, arguments)
            if not operation_check["safe"]:
                return {
                    "allowed": False,
                    "reason": operation_check["reason"],
                    "error_code": operation_check.get("error_code", ErrorCodes.SAFETY_CHECK_FAILED),
                    "tool_name": tool_name,
                    "arguments": arguments
                }

            # Privilege checks
            privilege_check = self._check_privileges(tool_name)
            if not privilege_check["sufficient"]:
                return {
                    "allowed": False,
                    "reason": privilege_check["reason"],
                    "error_code": ErrorCodes.FILE_ACCESS_DENIED,
                    "tool_name": tool_name,
                    "arguments": arguments,
                    "suggestions": ["Run as administrator", "Check user permissions"]
                }

            logger.debug(f"Operation {tool_name} passed all safety checks")
            return {
                "allowed": True,
                "reason": "All safety checks passed",
                "tool_name": tool_name,
                "arguments": arguments
            }

        except Exception as e:
            logger.error(f"Error during safety validation: {e}")
            return {
                "allowed": False,
                "reason": f"Safety validation error: {str(e)}",
                "error_code": ErrorCodes.SAFETY_CHECK_FAILED,
                "tool_name": tool_name,
                "arguments": arguments
            }

    def _validate_arguments(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Validate tool arguments.
        
        Args:
            tool_name: Name of the tool
            arguments: Tool arguments
            
        Returns:
            Dict with validation result
        """
        if not isinstance(arguments, dict):
            return {"valid": False, "error": "Arguments must be a dictionary"}

        # Tool-specific argument validation
        if tool_name in ['file_create', 'file_delete', 'file_copy', 'file_move', 'file_info', 'file_touch']:
            if 'path' not in arguments:
                return {"valid": False, "error": "Missing required 'path' argument"}
            
            if tool_name in ['file_copy', 'file_move'] and 'destination' not in arguments:
                return {"valid": False, "error": "Missing required 'destination' argument"}

        elif tool_name in ['dir_create', 'dir_delete', 'dir_copy', 'dir_list', 'dir_tree']:
            if 'path' not in arguments:
                return {"valid": False, "error": "Missing required 'path' argument"}
            
            if tool_name == 'dir_copy' and 'destination' not in arguments:
                return {"valid": False, "error": "Missing required 'destination' argument"}

        elif tool_name in ['win_acl_get', 'win_acl_set', 'win_compress', 'win_encrypt']:
            if 'path' not in arguments:
                return {"valid": False, "error": "Missing required 'path' argument"}

        elif tool_name in ['proc_file_locks', 'proc_file_usage']:
            if tool_name == 'proc_file_locks' and 'path' not in arguments:
                return {"valid": False, "error": "Missing required 'path' argument"}
            elif tool_name == 'proc_file_usage' and 'pid' not in arguments:
                return {"valid": False, "error": "Missing required 'pid' argument"}

        return {"valid": True}

    def _extract_paths_from_arguments(self, arguments: Dict[str, Any]) -> List[Path]:
        """Extract file paths from arguments.
        
        Args:
            arguments: Tool arguments
            
        Returns:
            List of Path objects to validate
        """
        paths = []
        
        # Common path argument names
        path_keys = ['path', 'source', 'destination', 'src', 'dst', 'target']
        
        for key in path_keys:
            if key in arguments and arguments[key]:
                try:
                    paths.append(Path(arguments[key]))
                except Exception as e:
                    logger.warning(f"Invalid path in argument {key}: {e}")
        
        return paths

    async def _validate_path_safety(self, path: Path, operation: str) -> Dict[str, Any]:
        """Validate path safety for an operation.
        
        Args:
            path: Path to validate
            operation: Operation being performed
            
        Returns:
            Dict with safety validation result
        """
        path_str = str(path.resolve()) if path.exists() else str(path)
        
        # Check if path is explicitly blocked
        if path_str in self.blocked_paths:
            return {
                "safe": False,
                "reason": f"Path is explicitly blocked: {path_str}",
                "error_code": ErrorCodes.SYSTEM_FILE_PROTECTED
            }

        # Check if path is explicitly allowed (overrides other checks)
        if path_str in self.allowed_paths:
            return {"safe": True, "reason": "Path is explicitly allowed"}

        # Validate path format
        is_valid, validation_error = PathValidator.validate_path(path)
        if not is_valid:
            return {
                "safe": False,
                "reason": f"Invalid path format: {validation_error}",
                "error_code": ErrorCodes.INVALID_PATH
            }

        # Check for protected system paths
        if PathValidator.is_protected_path(path):
            if operation in self.DESTRUCTIVE_OPERATIONS:
                return {
                    "safe": False,
                    "reason": f"Cannot perform destructive operation on protected system path: {path_str}",
                    "error_code": ErrorCodes.SYSTEM_FILE_PROTECTED
                }

        # Check critical system directories
        path_upper = path_str.upper()
        for critical_path in self.CRITICAL_SYSTEM_PATHS:
            if path_upper.startswith(critical_path.upper()):
                if operation in self.DESTRUCTIVE_OPERATIONS:
                    return {
                        "safe": False,
                        "reason": f"Cannot modify critical system directory: {path_str}",
                        "error_code": ErrorCodes.SYSTEM_FILE_PROTECTED
                    }

        # Check system file extensions
        if path.suffix.lower() in self.SYSTEM_FILE_EXTENSIONS:
            if operation in self.DESTRUCTIVE_OPERATIONS and self.strict_mode:
                return {
                    "safe": False,
                    "reason": f"Cannot modify system file: {path_str}",
                    "error_code": ErrorCodes.SYSTEM_FILE_PROTECTED
                }

        return {"safe": True, "reason": "Path safety checks passed"}

    async def _validate_operation_safety(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Validate operation-specific safety requirements.
        
        Args:
            tool_name: Name of the tool
            arguments: Tool arguments
            
        Returns:
            Dict with safety validation result
        """
        # Check for destructive operations
        if tool_name in self.DESTRUCTIVE_OPERATIONS:
            # Require confirmation for destructive operations in strict mode
            if self.strict_mode and not arguments.get('confirm', False):
                return {
                    "safe": False,
                    "reason": f"Destructive operation '{tool_name}' requires confirmation",
                    "error_code": ErrorCodes.DESTRUCTIVE_OPERATION_BLOCKED
                }

        # Specific operation checks
        if tool_name == 'dir_delete':
            path = arguments.get('path')
            if path and not arguments.get('recursive', False):
                # Check if directory is empty for non-recursive delete
                try:
                    path_obj = Path(path)
                    if path_obj.exists() and path_obj.is_dir():
                        if any(path_obj.iterdir()):
                            return {
                                "safe": False,
                                "reason": "Directory is not empty and recursive flag is not set",
                                "error_code": ErrorCodes.DIRECTORY_NOT_EMPTY
                            }
                except Exception:
                    pass  # Let the actual operation handle the error

        elif tool_name in ['file_copy', 'dir_copy']:
            src = arguments.get('path') or arguments.get('source')
            dst = arguments.get('destination')
            if src and dst:
                try:
                    src_path = Path(src).resolve()
                    dst_path = Path(dst).resolve()
                    
                    # Prevent copying to subdirectory of itself
                    if PathValidator.is_subdirectory(dst_path, src_path):
                        return {
                            "safe": False,
                            "reason": "Cannot copy directory to its own subdirectory",
                            "error_code": ErrorCodes.INVALID_PATH
                        }
                except Exception:
                    pass  # Let the actual operation handle path resolution errors

        return {"safe": True, "reason": "Operation safety checks passed"}

    def _check_privileges(self, tool_name: str) -> Dict[str, Any]:
        """Check if current user has sufficient privileges for the operation.
        
        Args:
            tool_name: Name of the tool
            
        Returns:
            Dict with privilege check result
        """
        if tool_name not in self.PRIVILEGED_OPERATIONS:
            return {"sufficient": True, "reason": "No special privileges required"}

        # Check if running as administrator on Windows
        if os.name == 'nt':
            try:
                import ctypes
                is_admin = ctypes.windll.shell32.IsUserAnAdmin()
                if not is_admin:
                    return {
                        "sufficient": False,
                        "reason": f"Operation '{tool_name}' requires administrator privileges"
                    }
            except Exception:
                logger.warning("Could not check administrator privileges")
                # Continue anyway - let the operation fail if needed

        return {"sufficient": True, "reason": "Privilege checks passed"}

    def add_blocked_path(self, path: Union[str, Path]) -> None:
        """Add a path to the blocked list.
        
        Args:
            path: Path to block
        """
        path_str = str(Path(path).resolve()) if Path(path).exists() else str(path)
        self.blocked_paths.add(path_str)
        logger.info(f"Added blocked path: {path_str}")

    def remove_blocked_path(self, path: Union[str, Path]) -> bool:
        """Remove a path from the blocked list.
        
        Args:
            path: Path to unblock
            
        Returns:
            True if path was removed, False if not found
        """
        path_str = str(Path(path).resolve()) if Path(path).exists() else str(path)
        if path_str in self.blocked_paths:
            self.blocked_paths.remove(path_str)
            logger.info(f"Removed blocked path: {path_str}")
            return True
        return False

    def add_allowed_path(self, path: Union[str, Path]) -> None:
        """Add a path to the allowed list (overrides other safety checks).
        
        Args:
            path: Path to allow
        """
        path_str = str(Path(path).resolve()) if Path(path).exists() else str(path)
        self.allowed_paths.add(path_str)
        logger.info(f"Added allowed path: {path_str}")

    def remove_allowed_path(self, path: Union[str, Path]) -> bool:
        """Remove a path from the allowed list.
        
        Args:
            path: Path to remove from allowed list
            
        Returns:
            True if path was removed, False if not found
        """
        path_str = str(Path(path).resolve()) if Path(path).exists() else str(path)
        if path_str in self.allowed_paths:
            self.allowed_paths.remove(path_str)
            logger.info(f"Removed allowed path: {path_str}")
            return True
        return False

    def get_safety_status(self) -> Dict[str, Any]:
        """Get current safety manager status.
        
        Returns:
            Dict with safety manager configuration and statistics
        """
        return {
            "strict_mode": self.strict_mode,
            "blocked_paths_count": len(self.blocked_paths),
            "allowed_paths_count": len(self.allowed_paths),
            "critical_system_paths_count": len(self.CRITICAL_SYSTEM_PATHS),
            "destructive_operations": list(self.DESTRUCTIVE_OPERATIONS),
            "privileged_operations": list(self.PRIVILEGED_OPERATIONS)
        }

    def set_strict_mode(self, strict_mode: bool) -> None:
        """Set strict mode for safety manager.
        
        Args:
            strict_mode: Whether to enable strict mode
        """
        self.strict_mode = strict_mode
        logger.info(f"Strict mode {'enabled' if strict_mode else 'disabled'}")

    def is_operation_destructive(self, tool_name: str) -> bool:
        """Check if an operation is considered destructive.
        
        Args:
            tool_name: Name of the tool/operation
            
        Returns:
            True if operation is destructive, False otherwise
        """
        return tool_name in self.DESTRUCTIVE_OPERATIONS

    def is_operation_privileged(self, tool_name: str) -> bool:
        """Check if an operation requires elevated privileges.
        
        Args:
            tool_name: Name of the tool/operation
            
        Returns:
            True if operation requires privileges, False otherwise
        """
        return tool_name in self.PRIVILEGED_OPERATIONS

    def get_blocked_paths(self) -> List[str]:
        """Get list of currently blocked paths.
        
        Returns:
            List of blocked path strings
        """
        return list(self.blocked_paths)

    def get_allowed_paths(self) -> List[str]:
        """Get list of currently allowed paths.
        
        Returns:
            List of allowed path strings
        """
        return list(self.allowed_paths)

    def clear_blocked_paths(self) -> int:
        """Clear all blocked paths.
        
        Returns:
            Number of paths that were cleared
        """
        count = len(self.blocked_paths)
        self.blocked_paths.clear()
        logger.info(f"Cleared {count} blocked paths")
        return count

    def clear_allowed_paths(self) -> int:
        """Clear all allowed paths.
        
        Returns:
            Number of paths that were cleared
        """
        count = len(self.allowed_paths)
        self.allowed_paths.clear()
        logger.info(f"Cleared {count} allowed paths")
        return count

    async def validate_batch_operations(self, operations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate a batch of operations for safety.
        
        Args:
            operations: List of operation dictionaries with 'tool_name' and 'arguments'
            
        Returns:
            Dict with validation results for the entire batch
        """
        logger.debug(f"Validating batch of {len(operations)} operations")
        
        batch_result = {
            "allowed": True,
            "total_operations": len(operations),
            "valid_operations": 0,
            "invalid_operations": 0,
            "validation_results": [],
            "overall_risk_level": "low",
            "recommendations": []
        }
        
        destructive_count = 0
        privileged_count = 0
        system_path_operations = 0
        
        for i, operation in enumerate(operations):
            tool_name = operation.get("tool_name", "")
            arguments = operation.get("arguments", {})
            
            # Validate individual operation
            validation_result = await self.validate_operation(tool_name, arguments)
            validation_result["operation_index"] = i
            batch_result["validation_results"].append(validation_result)
            
            if validation_result["allowed"]:
                batch_result["valid_operations"] += 1
            else:
                batch_result["invalid_operations"] += 1
                batch_result["allowed"] = False
            
            # Analyze risk factors
            if tool_name in self.DESTRUCTIVE_OPERATIONS:
                destructive_count += 1
            
            if tool_name in self.PRIVILEGED_OPERATIONS:
                privileged_count += 1
            
            # Check for system path operations
            paths_to_check = self._extract_paths_from_arguments(arguments)
            for path in paths_to_check:
                if PathValidator.is_protected_path(path):
                    system_path_operations += 1
                    break
        
        # Determine overall risk level
        if destructive_count > 5 or privileged_count > 3 or system_path_operations > 0:
            batch_result["overall_risk_level"] = "high"
        elif destructive_count > 2 or privileged_count > 1:
            batch_result["overall_risk_level"] = "medium"
        
        # Add recommendations
        if destructive_count > 0:
            batch_result["recommendations"].append(
                f"Batch contains {destructive_count} destructive operations - consider reviewing each carefully"
            )
        
        if privileged_count > 0:
            batch_result["recommendations"].append(
                f"Batch contains {privileged_count} operations requiring elevated privileges"
            )
        
        if system_path_operations > 0:
            batch_result["recommendations"].append(
                f"Batch contains {system_path_operations} operations on system/protected paths"
            )
        
        if batch_result["overall_risk_level"] == "high":
            batch_result["recommendations"].append(
                "High-risk batch detected - strongly recommend manual review before execution"
            )
        
        logger.debug(f"Batch validation completed: {batch_result['valid_operations']}/{batch_result['total_operations']} valid")
        return batch_result