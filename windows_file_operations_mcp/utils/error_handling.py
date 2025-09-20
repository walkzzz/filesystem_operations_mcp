"""Error handling and response formatting utilities."""

import logging
import traceback
from typing import Any, Dict, Optional, Union, List
from pathlib import Path

from ..models.data_models import OperationResult, ErrorCodes

logger = logging.getLogger(__name__)


class ErrorHandler:
    """Handles errors and creates standardized responses."""

    @staticmethod
    def create_success_result(
        message: str,
        data: Optional[Dict[str, Any]] = None,
        warnings: Optional[List[str]] = None
    ) -> OperationResult:
        """Create a successful operation result.
        
        Args:
            message: Success message
            data: Optional data payload
            warnings: Optional warnings
            
        Returns:
            OperationResult indicating success
        """
        return OperationResult(
            success=True,
            message=message,
            data=data or {},
            warnings=warnings or []
        )

    @staticmethod
    def create_error_result(
        message: str,
        error_code: str = ErrorCodes.OPERATION_FAILED,
        data: Optional[Dict[str, Any]] = None,
        warnings: Optional[List[str]] = None
    ) -> OperationResult:
        """Create an error operation result.
        
        Args:
            message: Error message
            error_code: Standardized error code
            data: Optional error details
            warnings: Optional warnings
            
        Returns:
            OperationResult indicating failure
        """
        return OperationResult(
            success=False,
            message=message,
            error_code=error_code,
            data=data or {},
            warnings=warnings or []
        )

    @staticmethod
    def handle_file_system_error(
        error: Exception,
        operation: str,
        path: Optional[Union[str, Path]] = None
    ) -> OperationResult:
        """Handle file system related errors.
        
        Args:
            error: The exception that occurred
            operation: Description of the operation being performed
            path: Optional path involved in the operation
            
        Returns:
            OperationResult with appropriate error details
        """
        path_str = str(path) if path else "unknown"
        error_type = type(error).__name__
        
        # Map common exceptions to error codes
        error_mapping = {
            'FileNotFoundError': ErrorCodes.FILE_NOT_FOUND,
            'PermissionError': ErrorCodes.FILE_ACCESS_DENIED,
            'FileExistsError': ErrorCodes.FILE_ALREADY_EXISTS,
            'IsADirectoryError': ErrorCodes.INVALID_PATH,
            'NotADirectoryError': ErrorCodes.INVALID_PATH,
            'OSError': ErrorCodes.OPERATION_FAILED,
        }
        
        error_code = error_mapping.get(error_type, ErrorCodes.UNKNOWN_ERROR)
        
        # Create detailed error message
        if isinstance(error, FileNotFoundError):
            message = f"File or directory not found: {path_str}"
        elif isinstance(error, PermissionError):
            message = f"Access denied to {path_str}. Check permissions or run as administrator."
        elif isinstance(error, FileExistsError):
            message = f"File or directory already exists: {path_str}"
        else:
            message = f"Failed to {operation}: {str(error)}"
        
        # Add suggested actions
        suggestions = ErrorHandler._get_error_suggestions(error_code, path_str)
        
        return ErrorHandler.create_error_result(
            message=message,
            error_code=error_code,
            data={
                "operation": operation,
                "path": path_str,
                "error_type": error_type,
                "suggestions": suggestions,
                "original_error": str(error)
            }
        )

    @staticmethod
    def handle_windows_specific_error(
        error: Exception,
        operation: str,
        path: Optional[Union[str, Path]] = None
    ) -> OperationResult:
        """Handle Windows-specific errors (pywin32 related).
        
        Args:
            error: The exception that occurred
            operation: Description of the operation being performed
            path: Optional path involved in the operation
            
        Returns:
            OperationResult with appropriate error details
        """
        path_str = str(path) if path else "unknown"
        error_type = type(error).__name__
        
        # Handle pywin32 specific errors
        if "pywintypes" in error_type:
            if "access" in str(error).lower():
                error_code = ErrorCodes.ACL_ACCESS_DENIED
                message = f"Windows access denied for {operation} on {path_str}"
            else:
                error_code = ErrorCodes.OPERATION_FAILED
                message = f"Windows API error during {operation}: {str(error)}"
        else:
            error_code = ErrorCodes.OPERATION_FAILED
            message = f"Windows-specific operation failed: {str(error)}"
        
        suggestions = [
            "Try running as administrator",
            "Check if the file is in use by another process",
            "Verify Windows permissions and ACLs"
        ]
        
        return ErrorHandler.create_error_result(
            message=message,
            error_code=error_code,
            data={
                "operation": operation,
                "path": path_str,
                "error_type": error_type,
                "suggestions": suggestions,
                "original_error": str(error)
            }
        )

    @staticmethod
    def handle_validation_error(
        message: str,
        field: Optional[str] = None,
        value: Optional[Any] = None
    ) -> OperationResult:
        """Handle validation errors.
        
        Args:
            message: Validation error message
            field: Optional field name that failed validation
            value: Optional value that failed validation
            
        Returns:
            OperationResult with validation error details
        """
        return ErrorHandler.create_error_result(
            message=f"Validation error: {message}",
            error_code=ErrorCodes.INVALID_ARGUMENTS,
            data={
                "field": field,
                "value": str(value) if value is not None else None,
                "validation_message": message
            }
        )

    @staticmethod
    def handle_safety_error(
        message: str,
        operation: str,
        path: Optional[Union[str, Path]] = None
    ) -> OperationResult:
        """Handle safety check failures.
        
        Args:
            message: Safety error message
            operation: Operation that was blocked
            path: Optional path involved
            
        Returns:
            OperationResult with safety error details
        """
        return ErrorHandler.create_error_result(
            message=f"Safety check failed: {message}",
            error_code=ErrorCodes.SAFETY_CHECK_FAILED,
            data={
                "operation": operation,
                "path": str(path) if path else None,
                "safety_message": message,
                "suggestions": [
                    "Review the operation parameters",
                    "Use force flag if operation is intentional",
                    "Check system file protection settings"
                ]
            }
        )

    @staticmethod
    def _get_error_suggestions(error_code: str, path: str) -> List[str]:
        """Get suggested actions for common errors.
        
        Args:
            error_code: The error code
            path: Path involved in the error
            
        Returns:
            List of suggested actions
        """
        suggestions = []
        
        if error_code == ErrorCodes.FILE_NOT_FOUND:
            suggestions.extend([
                "Verify the file path is correct",
                "Check if the file was moved or deleted",
                "Ensure proper path separators are used"
            ])
        elif error_code == ErrorCodes.FILE_ACCESS_DENIED:
            suggestions.extend([
                "Run as administrator",
                "Check file permissions",
                "Ensure file is not in use by another process",
                "Verify you have write access to the directory"
            ])
        elif error_code == ErrorCodes.FILE_ALREADY_EXISTS:
            suggestions.extend([
                "Use a different filename",
                "Delete the existing file first",
                "Use overwrite option if available"
            ])
        elif error_code == ErrorCodes.DISK_FULL:
            suggestions.extend([
                "Free up disk space",
                "Choose a different destination",
                "Clean up temporary files"
            ])
        
        return suggestions

    @staticmethod
    def log_error(
        error: Exception,
        operation: str,
        path: Optional[Union[str, Path]] = None,
        include_traceback: bool = False
    ) -> None:
        """Log an error with context information.
        
        Args:
            error: The exception that occurred
            operation: Description of the operation
            path: Optional path involved
            include_traceback: Whether to include full traceback
        """
        context = f"Operation: {operation}"
        if path:
            context += f", Path: {path}"
        
        if include_traceback:
            logger.error(f"{context} - {str(error)}\n{traceback.format_exc()}")
        else:
            logger.error(f"{context} - {str(error)}")

    @staticmethod
    def format_response_for_mcp(result: OperationResult) -> str:
        """Format an OperationResult for MCP response.
        
        Args:
            result: The operation result to format
            
        Returns:
            JSON string representation
        """
        return str(result)  # Uses the __str__ method which returns JSON