"""Unit tests for main entry point."""

import pytest
import json
import tempfile
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path

from windows_file_operations_mcp.main import (
    parse_args, load_config, setup_logging, show_version,
    list_tools, show_tool_info, validate_config
)


class TestMainEntryPoint:
    """Test cases for main entry point functions."""

    def test_parse_args_default(self):
        """Test parsing default arguments."""
        with patch('sys.argv', ['main.py']):
            args = parse_args()
            
            assert args.log_level == "INFO"
            assert args.host == "localhost"
            assert args.port == 8000
            assert args.strict_mode is True
            assert args.list_tools is False
            assert args.version is False

    def test_parse_args_custom(self):
        """Test parsing custom arguments."""
        test_args = [
            'main.py',
            '--log-level', 'DEBUG',
            '--host', '0.0.0.0',
            '--port', '9000',
            '--list-tools',
            '--no-strict-mode'
        ]
        
        with patch('sys.argv', test_args):
            args = parse_args()
            
            assert args.log_level == "DEBUG"
            assert args.host == "0.0.0.0"
            assert args.port == 9000
            assert args.list_tools is True
            assert args.no_strict_mode is True

    def test_load_config_success(self):
        """Test successful configuration loading."""
        config_data = {
            "host": "test.example.com",
            "port": 9000,
            "log_level": "DEBUG"
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            config_file = f.name
        
        try:
            config = load_config(config_file)
            assert config == config_data
        finally:
            Path(config_file).unlink()

    def test_load_config_file_not_found(self):
        """Test configuration loading with missing file."""
        with pytest.raises(SystemExit):
            load_config("nonexistent.json")

    def test_load_config_invalid_json(self):
        """Test configuration loading with invalid JSON."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("invalid json content")
            config_file = f.name
        
        try:
            with pytest.raises(SystemExit):
                load_config(config_file)
        finally:
            Path(config_file).unlink()

    @patch('logging.basicConfig')
    def test_setup_logging_stdout_only(self, mock_basic_config):
        """Test logging setup with stdout only."""
        setup_logging("DEBUG")
        
        mock_basic_config.assert_called_once()
        call_args = mock_basic_config.call_args
        assert call_args.kwargs['level'] == 10  # DEBUG level

    @patch('logging.basicConfig')
    def test_setup_logging_with_file(self, mock_basic_config):
        """Test logging setup with file output."""
        setup_logging("INFO", "test.log")
        
        mock_basic_config.assert_called_once()
        call_args = mock_basic_config.call_args
        assert len(call_args.kwargs['handlers']) == 2  # stdout + file

    @patch('builtins.print')
    def test_show_version(self, mock_print):
        """Test version information display."""
        show_version()
        
        mock_print.assert_called()
        # Check that version info was printed
        printed_text = ' '.join(str(call.args[0]) for call in mock_print.call_args_list)
        assert "Windows File Operations MCP Server" in printed_text

    @pytest.mark.asyncio
    @patch('windows_file_operations_mcp.main.WindowsFileOperationsMCPServer')
    @patch('builtins.print')
    async def test_list_tools(self, mock_print, mock_server_class):
        """Test tool listing functionality."""
        # Mock server and tools
        mock_server = MagicMock()
        mock_tool1 = MagicMock()
        mock_tool1.name = "file_create"
        mock_tool1.description = "Create a file"
        
        mock_tool2 = MagicMock()
        mock_tool2.name = "dir_list"
        mock_tool2.description = "List directory contents"
        
        mock_server.tool_registry.get_all_tools.return_value = [mock_tool1, mock_tool2]
        mock_server_class.return_value = mock_server
        
        await list_tools()
        
        mock_print.assert_called()
        # Check that tools were listed
        printed_text = ' '.join(str(call.args[0]) for call in mock_print.call_args_list)
        assert "file_create" in printed_text
        assert "dir_list" in printed_text

    @pytest.mark.asyncio
    @patch('windows_file_operations_mcp.main.WindowsFileOperationsMCPServer')
    @patch('builtins.print')
    async def test_show_tool_info_found(self, mock_print, mock_server_class):
        """Test showing information for existing tool."""
        # Mock server and tool
        mock_server = MagicMock()
        mock_tool = MagicMock()
        mock_tool.name = "file_create"
        mock_tool.description = "Create a new file"
        mock_tool.inputSchema = {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "File path"
                },
                "content": {
                    "type": "string",
                    "description": "File content",
                    "default": ""
                }
            },
            "required": ["path"]
        }
        
        mock_server.tool_registry.get_tool.return_value = mock_tool
        mock_server_class.return_value = mock_server
        
        await show_tool_info("file_create")
        
        mock_print.assert_called()
        printed_text = ' '.join(str(call.args[0]) for call in mock_print.call_args_list)
        assert "file_create" in printed_text
        assert "Create a new file" in printed_text

    @pytest.mark.asyncio
    @patch('windows_file_operations_mcp.main.WindowsFileOperationsMCPServer')
    @patch('builtins.print')
    async def test_show_tool_info_not_found(self, mock_print, mock_server_class):
        """Test showing information for non-existent tool."""
        # Mock server
        mock_server = MagicMock()
        mock_server.tool_registry.get_tool.return_value = None
        mock_server.tool_registry.get_all_tools.return_value = []
        mock_server_class.return_value = mock_server
        
        with pytest.raises(SystemExit):
            await show_tool_info("nonexistent_tool")

    @pytest.mark.asyncio
    @patch('windows_file_operations_mcp.main.WindowsFileOperationsMCPServer')
    @patch('builtins.print')
    async def test_validate_config_success(self, mock_print, mock_server_class):
        """Test successful configuration validation."""
        # Mock server
        mock_server = MagicMock()
        mock_server.get_tool_count.return_value = 24
        mock_server.safety_manager.get_safety_status.return_value = {"strict_mode": True}
        mock_server_class.return_value = mock_server
        
        # Mock args
        mock_args = MagicMock()
        mock_args.config_file = None
        
        with patch('os.name', 'nt'), \
             patch('builtins.__import__') as mock_import:
            
            await validate_config(mock_args)
            
            mock_print.assert_called()
            printed_text = ' '.join(str(call.args[0]) for call in mock_print.call_args_list)
            assert "validation completed successfully" in printed_text

    @pytest.mark.asyncio
    @patch('windows_file_operations_mcp.main.WindowsFileOperationsMCPServer')
    @patch('builtins.print')
    async def test_validate_config_with_config_file(self, mock_print, mock_server_class):
        """Test configuration validation with config file."""
        # Create temporary config file
        config_data = {"host": "test.com", "port": 9000}
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            config_file = f.name
        
        try:
            # Mock server
            mock_server = MagicMock()
            mock_server.get_tool_count.return_value = 24
            mock_server.safety_manager.get_safety_status.return_value = {"strict_mode": True}
            mock_server_class.return_value = mock_server
            
            # Mock args
            mock_args = MagicMock()
            mock_args.config_file = config_file
            
            await validate_config(mock_args)
            
            mock_print.assert_called()
            printed_text = ' '.join(str(call.args[0]) for call in mock_print.call_args_list)
            assert "Configuration file loaded" in printed_text
            
        finally:
            Path(config_file).unlink()

    @pytest.mark.asyncio
    @patch('windows_file_operations_mcp.main.WindowsFileOperationsMCPServer')
    @patch('builtins.print')
    async def test_validate_config_failure(self, mock_print, mock_server_class):
        """Test configuration validation failure."""
        # Mock server to raise exception
        mock_server_class.side_effect = Exception("Server initialization failed")
        
        mock_args = MagicMock()
        mock_args.config_file = None
        
        with pytest.raises(SystemExit):
            await validate_config(mock_args)

    def test_parse_args_tool_info(self):
        """Test parsing tool info argument."""
        with patch('sys.argv', ['main.py', '--tool-info', 'file_create']):
            args = parse_args()
            
            assert args.tool_info == "file_create"

    def test_parse_args_config_file(self):
        """Test parsing config file argument."""
        with patch('sys.argv', ['main.py', '--config-file', 'config.json']):
            args = parse_args()
            
            assert args.config_file == "config.json"

    def test_parse_args_log_file(self):
        """Test parsing log file argument."""
        with patch('sys.argv', ['main.py', '--log-file', 'server.log']):
            args = parse_args()
            
            assert args.log_file == "server.log"