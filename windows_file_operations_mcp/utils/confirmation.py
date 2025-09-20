"""Confirmation prompt mechanisms for destructive operations."""

import logging
from typing import Any, Dict, List, Optional, Union
from pathlib import Path

logger = logging.getLogger(__name__)


class ConfirmationManager:
    """Manages confirmation prompts for destructive operations."""

    # Operations that require confirmation
    CONFIRMATION_REQUIRED_OPERATIONS = {
        'file_delete': 'Delete file',
        'dir_delete': 'Delete directory',
        'file_move': 'Move file',
        'dir_copy': 'Copy directory',
        'win_acl_set': 'Modify file permissions',
        'win_compress': 'Change compression settings',
        'win_encrypt': 'Change encryption settings'
    }

    # High-risk operations that require explicit confirmation
    HIGH_RISK_OPERATIONS = {
        'dir_delete': 'Recursively delete directory',
        'win_acl_set': 'Modify Windows ACL permissions'
    }

    def __init__(self, auto_confirm: bool = False) -> None:
        """Initialize the confirmation manager.
        
        Args:
            auto_confirm: If True, automatically confirm all operations (dangerous!)
        """
        self.auto_confirm = auto_confirm
        self._confirmed_operations: Dict[str, bool] = {}
        logger.info(f"Confirmation manager initialized (auto_confirm={auto_confirm})")

    def requires_confirmation(self, tool_name: str, arguments: Dict[str, Any]) -> bool:
        """Check if an operation requires confirmation.
        
        Args:
            tool_name: Name of the tool
            arguments: Tool arguments
            
        Returns:
            True if confirmation is required
        """
        # Check if operation is in confirmation required list
        if tool_name not in self.CONFIRMATION_REQUIRED_OPERATIONS:
            return False

        # Check if confirmation was already provided in arguments
        if arguments.get('confirm', False):
            return False

        # Check if auto-confirm is enabled
        if self.auto_confirm:
            return False

        # Special cases that always require confirmation
        if tool_name == 'dir_delete' and arguments.get('recursive', False):
            return True

        if tool_name in ['file_delete', 'dir_delete']:
            path = arguments.get('path')
            if path and self._is_important_path(path):
                return True

        return True

    def generate_confirmation_prompt(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a confirmation prompt for an operation.
        
        Args:
            tool_name: Name of the tool
            arguments: Tool arguments
            
        Returns:
            Dict with confirmation prompt details
        """
        operation_desc = self.CONFIRMATION_REQUIRED_OPERATIONS.get(tool_name, tool_name)
        
        # Build detailed prompt based on operation
        if tool_name == 'file_delete':
            path = arguments.get('path', 'unknown')
            use_recycle_bin = arguments.get('use_recycle_bin', True)
            deletion_type = "move to recycle bin" if use_recycle_bin else "permanently delete"
            
            prompt = {
                "operation": operation_desc,
                "message": f"Are you sure you want to {deletion_type} the file?",
                "details": {
                    "path": path,
                    "deletion_type": deletion_type,
                    "recoverable": use_recycle_bin
                },
                "risk_level": "medium" if use_recycle_bin else "high"
            }

        elif tool_name == 'dir_delete':
            path = arguments.get('path', 'unknown')
            recursive = arguments.get('recursive', False)
            
            if recursive:
                prompt = {
                    "operation": operation_desc,
                    "message": "Are you sure you want to recursively delete this directory and ALL its contents?",
                    "details": {
                        "path": path,
                        "recursive": True,
                        "warning": "This will delete all files and subdirectories"
                    },
                    "risk_level": "high"
                }
            else:
                prompt = {
                    "operation": operation_desc,
                    "message": "Are you sure you want to delete this directory?",
                    "details": {
                        "path": path,
                        "recursive": False
                    },
                    "risk_level": "medium"
                }

        elif tool_name == 'file_move':
            src = arguments.get('path', 'unknown')
            dst = arguments.get('destination', 'unknown')
            
            prompt = {
                "operation": operation_desc,
                "message": "Are you sure you want to move this file?",
                "details": {
                    "source": src,
                    "destination": dst,
                    "warning": "Original file will be removed from source location"
                },
                "risk_level": "medium"
            }

        elif tool_name == 'win_acl_set':
            path = arguments.get('path', 'unknown')
            
            prompt = {
                "operation": operation_desc,
                "message": "Are you sure you want to modify Windows ACL permissions?",
                "details": {
                    "path": path,
                    "warning": "Incorrect permissions can make files inaccessible"
                },
                "risk_level": "high"
            }

        else:
            # Generic confirmation prompt
            prompt = {
                "operation": operation_desc,
                "message": f"Are you sure you want to perform this operation: {operation_desc}?",
                "details": arguments,
                "risk_level": "medium"
            }

        # Add common confirmation options
        prompt["options"] = {
            "confirm": "Proceed with operation",
            "cancel": "Cancel operation",
            "details": "Show more details"
        }

        # Add safety recommendations
        prompt["recommendations"] = self._get_safety_recommendations(tool_name, arguments)

        return prompt

    def _is_important_path(self, path: Union[str, Path]) -> bool:
        """Check if a path is considered important and requires extra confirmation.
        
        Args:
            path: Path to check
            
        Returns:
            True if path is important
        """
        try:
            path_obj = Path(path)
            path_str = str(path_obj.resolve()).upper()
            
            # System directories
            important_patterns = [
                r'C:\WINDOWS',
                r'C:\PROGRAM FILES',
                r'C:\USERS\.*\DOCUMENTS',
                r'C:\USERS\.*\DESKTOP',
                r'C:\USERS\.*\PICTURES',
                r'.*\.EXE$',
                r'.*\.DLL$',
                r'.*\.SYS$'
            ]
            
            import re
            for pattern in important_patterns:
                if re.match(pattern, path_str):
                    return True
                    
        except Exception:
            # If we can't resolve the path, consider it important for safety
            return True
            
        return False

    def _get_safety_recommendations(self, tool_name: str, arguments: Dict[str, Any]) -> List[str]:
        """Get safety recommendations for an operation.
        
        Args:
            tool_name: Name of the tool
            arguments: Tool arguments
            
        Returns:
            List of safety recommendations
        """
        recommendations = []
        
        if tool_name in ['file_delete', 'dir_delete']:
            recommendations.extend([
                "Consider backing up important files before deletion",
                "Use recycle bin option for recoverable deletion",
                "Verify the path is correct before proceeding"
            ])

        elif tool_name == 'file_move':
            recommendations.extend([
                "Ensure destination directory exists and is writable",
                "Verify you have permissions for both source and destination",
                "Consider copying instead of moving for important files"
            ])

        elif tool_name == 'win_acl_set':
            recommendations.extend([
                "Backup current permissions before making changes",
                "Test permission changes on a copy first",
                "Ensure you understand the security implications"
            ])

        elif tool_name in ['win_compress', 'win_encrypt']:
            recommendations.extend([
                "Backup files before changing compression/encryption",
                "Verify the file system supports the requested feature",
                "Consider performance implications of the change"
            ])

        # Add general recommendations
        recommendations.extend([
            "Double-check the operation parameters",
            "Ensure you have appropriate permissions",
            "Consider the impact on other applications"
        ])

        return recommendations

    def create_confirmation_response(self, confirmed: bool, operation_id: Optional[str] = None) -> Dict[str, Any]:
        """Create a confirmation response.
        
        Args:
            confirmed: Whether the operation was confirmed
            operation_id: Optional operation identifier
            
        Returns:
            Dict with confirmation response
        """
        response = {
            "confirmed": confirmed,
            "timestamp": logger.handlers[0].formatter.formatTime(logger.makeRecord(
                "", 0, "", 0, "", (), None
            )) if logger.handlers else "unknown"
        }
        
        if operation_id:
            response["operation_id"] = operation_id
            self._confirmed_operations[operation_id] = confirmed

        return response

    def is_operation_confirmed(self, operation_id: str) -> bool:
        """Check if an operation was previously confirmed.
        
        Args:
            operation_id: Operation identifier
            
        Returns:
            True if operation was confirmed
        """
        return self._confirmed_operations.get(operation_id, False)

    def clear_confirmations(self) -> None:
        """Clear all stored confirmations."""
        self._confirmed_operations.clear()
        logger.info("Cleared all stored confirmations")

    def get_confirmation_stats(self) -> Dict[str, Any]:
        """Get confirmation statistics.
        
        Returns:
            Dict with confirmation statistics
        """
        total_confirmations = len(self._confirmed_operations)
        confirmed_count = sum(1 for confirmed in self._confirmed_operations.values() if confirmed)
        
        return {
            "auto_confirm": self.auto_confirm,
            "total_confirmations": total_confirmations,
            "confirmed_operations": confirmed_count,
            "cancelled_operations": total_confirmations - confirmed_count,
            "confirmation_required_operations": list(self.CONFIRMATION_REQUIRED_OPERATIONS.keys()),
            "high_risk_operations": list(self.HIGH_RISK_OPERATIONS.keys())
        }