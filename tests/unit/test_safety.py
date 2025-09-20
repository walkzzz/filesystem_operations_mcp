"""Unit tests for safety and confirmation modules."""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from windows_file_operations_mcp.utils.safety import SafetyManager
from windows_file_operations_mcp.utils.confirmation import ConfirmationManager
from windows_file_operations_mcp.models.data_models import ErrorCodes


class TestSafetyManager:
    """Test cases for SafetyManager."""

    def test_safety_manager_initialization(self):
        """Test safety manager initializes correctly."""
        safety_manager = SafetyManager(strict_mode=True)
        
        assert safety_manager.strict_mode is True
        assert len(safety_manager.blocked_paths) == 0
        assert len(safety_manager.allowed_paths) == 0

    def test_safety_manager_non_strict_mode(self):
        """Test safety manager in non-strict mode."""
        safety_manager = SafetyManager(strict_mode=False)
        
        assert safety_manager.strict_mode is False

    @pytest.mark.asyncio
    async def test_validate_operation_missing_arguments(self):
        """Test validation with missing required arguments."""
        safety_manager = SafetyManager()
        
        result = await safety_manager.validate_operation("file_create", {})
        
        assert result["allowed"] is False
        assert result["error_code"] == ErrorCodes.INVALID_ARGUMENTS
        assert "missing" in result["reason"].lower()

    @pytest.mark.asyncio
    async def test_validate_operation_valid_arguments(self):
        """Test validation with valid arguments."""
        safety_manager = SafetyManager()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "test.txt"
            
            result = await safety_manager.validate_operation(
                "file_create", 
                {"path": str(test_file)}
            )
            
            assert result["allowed"] is True

    @pytest.mark.asyncio
    async def test_validate_operation_invalid_path(self):
        """Test validation with invalid path."""
        safety_manager = SafetyManager()
        
        result = await safety_manager.validate_operation(
            "file_create", 
            {"path": "invalid<path>"}
        )
        
        assert result["allowed"] is False
        assert result["error_code"] == ErrorCodes.INVALID_PATH

    @pytest.mark.asyncio
    async def test_validate_operation_blocked_path(self):
        """Test validation with blocked path."""
        safety_manager = SafetyManager()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "blocked.txt"
            safety_manager.add_blocked_path(test_file)
            
            result = await safety_manager.validate_operation(
                "file_create", 
                {"path": str(test_file)}
            )
            
            assert result["allowed"] is False
            assert result["error_code"] == ErrorCodes.SYSTEM_FILE_PROTECTED

    @pytest.mark.asyncio
    async def test_validate_operation_allowed_path_override(self):
        """Test that allowed paths override other safety checks."""
        safety_manager = SafetyManager()
        
        # Add a system path that would normally be blocked
        system_path = "C:\\Windows\\System32\\test.dll"
        safety_manager.add_allowed_path(system_path)
        
        result = await safety_manager.validate_operation(
            "file_delete", 
            {"path": system_path, "confirm": True}
        )
        
        assert result["allowed"] is True

    @pytest.mark.asyncio
    async def test_validate_destructive_operation_without_confirmation(self):
        """Test destructive operation without confirmation in strict mode."""
        safety_manager = SafetyManager(strict_mode=True)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "test.txt"
            
            result = await safety_manager.validate_operation(
                "file_delete", 
                {"path": str(test_file)}
            )
            
            assert result["allowed"] is False
            assert result["error_code"] == ErrorCodes.DESTRUCTIVE_OPERATION_BLOCKED

    @pytest.mark.asyncio
    async def test_validate_destructive_operation_with_confirmation(self):
        """Test destructive operation with confirmation."""
        safety_manager = SafetyManager(strict_mode=True)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "test.txt"
            
            result = await safety_manager.validate_operation(
                "file_delete", 
                {"path": str(test_file), "confirm": True}
            )
            
            assert result["allowed"] is True

    @pytest.mark.asyncio
    async def test_validate_system_file_protection(self):
        """Test system file protection."""
        safety_manager = SafetyManager()
        
        system_file = "C:\\Windows\\System32\\kernel32.dll"
        
        result = await safety_manager.validate_operation(
            "file_delete", 
            {"path": system_file, "confirm": True}
        )
        
        assert result["allowed"] is False
        assert result["error_code"] == ErrorCodes.SYSTEM_FILE_PROTECTED

    @pytest.mark.asyncio
    async def test_validate_directory_copy_to_subdirectory(self):
        """Test prevention of copying directory to its own subdirectory."""
        safety_manager = SafetyManager()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            source_dir = Path(temp_dir) / "source"
            dest_dir = source_dir / "destination"
            source_dir.mkdir()
            
            result = await safety_manager.validate_operation(
                "dir_copy", 
                {"path": str(source_dir), "destination": str(dest_dir), "confirm": True}
            )
            
            assert result["allowed"] is False
            assert result["error_code"] == ErrorCodes.INVALID_PATH

    def test_add_and_remove_blocked_path(self):
        """Test adding and removing blocked paths."""
        safety_manager = SafetyManager()
        test_path = "/test/blocked/path"
        
        # Add blocked path
        safety_manager.add_blocked_path(test_path)
        assert len(safety_manager.blocked_paths) == 1
        
        # Remove blocked path
        removed = safety_manager.remove_blocked_path(test_path)
        assert removed is True
        assert len(safety_manager.blocked_paths) == 0
        
        # Try to remove non-existent path
        removed = safety_manager.remove_blocked_path(test_path)
        assert removed is False

    def test_add_and_remove_allowed_path(self):
        """Test adding and removing allowed paths."""
        safety_manager = SafetyManager()
        test_path = "/test/allowed/path"
        
        # Add allowed path
        safety_manager.add_allowed_path(test_path)
        assert len(safety_manager.allowed_paths) == 1
        
        # Remove allowed path
        removed = safety_manager.remove_allowed_path(test_path)
        assert removed is True
        assert len(safety_manager.allowed_paths) == 0

    def test_get_safety_status(self):
        """Test getting safety status."""
        safety_manager = SafetyManager(strict_mode=True)
        
        status = safety_manager.get_safety_status()
        
        assert status["strict_mode"] is True
        assert "blocked_paths_count" in status
        assert "allowed_paths_count" in status
        assert "destructive_operations" in status
        assert "privileged_operations" in status

    @patch('os.name', 'nt')
    @patch('ctypes.windll.shell32.IsUserAnAdmin')
    def test_check_privileges_windows_admin(self, mock_is_admin):
        """Test privilege checking on Windows as admin."""
        mock_is_admin.return_value = True
        safety_manager = SafetyManager()
        
        result = safety_manager._check_privileges("win_acl_get")
        
        assert result["sufficient"] is True

    @patch('os.name', 'nt')
    @patch('ctypes.windll.shell32.IsUserAnAdmin')
    def test_check_privileges_windows_non_admin(self, mock_is_admin):
        """Test privilege checking on Windows as non-admin."""
        mock_is_admin.return_value = False
        safety_manager = SafetyManager()
        
        result = safety_manager._check_privileges("win_acl_get")
        
        assert result["sufficient"] is False
        assert "administrator" in result["reason"].lower()


class TestConfirmationManager:
    """Test cases for ConfirmationManager."""

    def test_confirmation_manager_initialization(self):
        """Test confirmation manager initializes correctly."""
        confirmation_manager = ConfirmationManager(auto_confirm=False)
        
        assert confirmation_manager.auto_confirm is False
        assert len(confirmation_manager._confirmed_operations) == 0

    def test_confirmation_manager_auto_confirm(self):
        """Test confirmation manager with auto-confirm enabled."""
        confirmation_manager = ConfirmationManager(auto_confirm=True)
        
        assert confirmation_manager.auto_confirm is True

    def test_requires_confirmation_destructive_operation(self):
        """Test that destructive operations require confirmation."""
        confirmation_manager = ConfirmationManager()
        
        requires = confirmation_manager.requires_confirmation(
            "file_delete", 
            {"path": "/test/file.txt"}
        )
        
        assert requires is True

    def test_requires_confirmation_with_confirm_flag(self):
        """Test that confirmation is not required when confirm flag is set."""
        confirmation_manager = ConfirmationManager()
        
        requires = confirmation_manager.requires_confirmation(
            "file_delete", 
            {"path": "/test/file.txt", "confirm": True}
        )
        
        assert requires is False

    def test_requires_confirmation_auto_confirm_enabled(self):
        """Test that confirmation is not required when auto-confirm is enabled."""
        confirmation_manager = ConfirmationManager(auto_confirm=True)
        
        requires = confirmation_manager.requires_confirmation(
            "file_delete", 
            {"path": "/test/file.txt"}
        )
        
        assert requires is False

    def test_requires_confirmation_non_destructive_operation(self):
        """Test that non-destructive operations don't require confirmation."""
        confirmation_manager = ConfirmationManager()
        
        requires = confirmation_manager.requires_confirmation(
            "file_info", 
            {"path": "/test/file.txt"}
        )
        
        assert requires is False

    def test_generate_confirmation_prompt_file_delete(self):
        """Test generating confirmation prompt for file deletion."""
        confirmation_manager = ConfirmationManager()
        
        prompt = confirmation_manager.generate_confirmation_prompt(
            "file_delete", 
            {"path": "/test/file.txt", "use_recycle_bin": True}
        )
        
        assert prompt["operation"] == "Delete file"
        assert "recycle bin" in prompt["message"].lower()
        assert prompt["details"]["recoverable"] is True
        assert prompt["risk_level"] == "medium"

    def test_generate_confirmation_prompt_permanent_delete(self):
        """Test generating confirmation prompt for permanent deletion."""
        confirmation_manager = ConfirmationManager()
        
        prompt = confirmation_manager.generate_confirmation_prompt(
            "file_delete", 
            {"path": "/test/file.txt", "use_recycle_bin": False}
        )
        
        assert "permanently delete" in prompt["message"].lower()
        assert prompt["details"]["recoverable"] is False
        assert prompt["risk_level"] == "high"

    def test_generate_confirmation_prompt_recursive_delete(self):
        """Test generating confirmation prompt for recursive directory deletion."""
        confirmation_manager = ConfirmationManager()
        
        prompt = confirmation_manager.generate_confirmation_prompt(
            "dir_delete", 
            {"path": "/test/dir", "recursive": True}
        )
        
        assert "recursively delete" in prompt["message"].lower()
        assert prompt["details"]["recursive"] is True
        assert prompt["risk_level"] == "high"

    def test_generate_confirmation_prompt_file_move(self):
        """Test generating confirmation prompt for file move."""
        confirmation_manager = ConfirmationManager()
        
        prompt = confirmation_manager.generate_confirmation_prompt(
            "file_move", 
            {"path": "/test/source.txt", "destination": "/test/dest.txt"}
        )
        
        assert prompt["operation"] == "Move file"
        assert prompt["details"]["source"] == "/test/source.txt"
        assert prompt["details"]["destination"] == "/test/dest.txt"
        assert "removed from source" in prompt["details"]["warning"]

    def test_create_confirmation_response(self):
        """Test creating confirmation response."""
        confirmation_manager = ConfirmationManager()
        
        response = confirmation_manager.create_confirmation_response(
            confirmed=True, 
            operation_id="op_123"
        )
        
        assert response["confirmed"] is True
        assert response["operation_id"] == "op_123"
        assert "timestamp" in response

    def test_is_operation_confirmed(self):
        """Test checking if operation was confirmed."""
        confirmation_manager = ConfirmationManager()
        
        # Initially not confirmed
        assert confirmation_manager.is_operation_confirmed("op_123") is False
        
        # After confirmation
        confirmation_manager.create_confirmation_response(True, "op_123")
        assert confirmation_manager.is_operation_confirmed("op_123") is True

    def test_clear_confirmations(self):
        """Test clearing all confirmations."""
        confirmation_manager = ConfirmationManager()
        
        # Add some confirmations
        confirmation_manager.create_confirmation_response(True, "op_1")
        confirmation_manager.create_confirmation_response(False, "op_2")
        
        assert len(confirmation_manager._confirmed_operations) == 2
        
        # Clear confirmations
        confirmation_manager.clear_confirmations()
        assert len(confirmation_manager._confirmed_operations) == 0

    def test_get_confirmation_stats(self):
        """Test getting confirmation statistics."""
        confirmation_manager = ConfirmationManager()
        
        # Add some confirmations
        confirmation_manager.create_confirmation_response(True, "op_1")
        confirmation_manager.create_confirmation_response(False, "op_2")
        confirmation_manager.create_confirmation_response(True, "op_3")
        
        stats = confirmation_manager.get_confirmation_stats()
        
        assert stats["total_confirmations"] == 3
        assert stats["confirmed_operations"] == 2
        assert stats["cancelled_operations"] == 1
        assert stats["auto_confirm"] is False