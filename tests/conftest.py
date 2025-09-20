"""Pytest configuration and fixtures for Windows File Operations MCP tests."""

import pytest
import tempfile
import shutil
from pathlib import Path
from typing import Generator

from windows_file_operations_mcp.server.mcp_server import WindowsFileOperationsMCPServer
from windows_file_operations_mcp.server.tool_registry import ToolRegistry
from windows_file_operations_mcp.utils.safety import SafetyManager
from windows_file_operations_mcp.utils.confirmation import ConfirmationManager


@pytest.fixture
def safety_manager() -> SafetyManager:
    """Create a SafetyManager instance for testing."""
    return SafetyManager()


@pytest.fixture
def tool_registry(safety_manager: SafetyManager) -> ToolRegistry:
    """Create a ToolRegistry instance for testing."""
    return ToolRegistry(safety_manager)


@pytest.fixture
def mcp_server() -> WindowsFileOperationsMCPServer:
    """Create an MCP server instance for testing."""
    return WindowsFileOperationsMCPServer()


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for testing file operations."""
    temp_path = Path(tempfile.mkdtemp())
    try:
        yield temp_path
    finally:
        shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def temp_file(temp_dir: Path) -> Path:
    """Create a temporary file for testing."""
    temp_file_path = temp_dir / "test_file.txt"
    temp_file_path.write_text("Test content")
    return temp_file_path


@pytest.fixture
def confirmation_manager() -> ConfirmationManager:
    """Create a ConfirmationManager instance for testing."""
    return ConfirmationManager(auto_confirm=False)


@pytest.fixture
def auto_confirm_manager() -> ConfirmationManager:
    """Create a ConfirmationManager with auto-confirm enabled for testing."""
    return ConfirmationManager(auto_confirm=True)


@pytest.fixture
def strict_safety_manager() -> SafetyManager:
    """Create a SafetyManager in strict mode for testing."""
    return SafetyManager(strict_mode=True)


@pytest.fixture
def lenient_safety_manager() -> SafetyManager:
    """Create a SafetyManager in non-strict mode for testing."""
    return SafetyManager(strict_mode=False)