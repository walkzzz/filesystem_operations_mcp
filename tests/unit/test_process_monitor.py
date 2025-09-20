"""Unit tests for process monitor module."""

import pytest
import time
from pathlib import Path
from unittest.mock import patch, MagicMock

try:
    import psutil
except ImportError:
    psutil = MagicMock()

from windows_file_operations_mcp.modules.process_monitor import ProcessMonitorModule
from windows_file_operations_mcp.models.data_models import ErrorCodes


class TestProcessMonitorModule:
    """Test cases for ProcessMonitorModule."""

    def test_process_monitor_module_initialization(self):
        """Test process monitor module initializes correctly."""
        module = ProcessMonitorModule()
        assert module is not None

    @patch('psutil.version_info', side_effect=Exception("psutil error"))
    def test_initialization_psutil_warning(self, mock_version):
        """Test initialization warning when psutil has issues."""
        with patch('windows_file_operations_mcp.modules.process_monitor.logger') as mock_logger:
            module = ProcessMonitorModule()
            mock_logger.warning.assert_called()

    @pytest.mark.asyncio
    async def test_find_file_locks_invalid_path(self):
        """Test finding file locks with invalid path."""
        module = ProcessMonitorModule()
        
        result = await module.find_file_locks("invalid<path>")
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_ARGUMENTS

    @pytest.mark.asyncio
    async def test_find_file_locks_success(self, temp_file):
        """Test successful file lock detection."""
        module = ProcessMonitorModule()
        
        # Mock psutil process iteration
        mock_proc = MagicMock()
        mock_proc.info = {
            'pid': 1234,
            'name': 'test_process.exe',
            'username': 'testuser'
        }
        
        # Mock open files
        mock_file_info = MagicMock()
        mock_file_info.path = str(temp_file)
        mock_proc.open_files.return_value = [mock_file_info]
        
        with patch('psutil.process_iter', return_value=[mock_proc]):
            with patch.object(module, '_determine_lock_type', return_value='read'):
                result = await module.find_file_locks(temp_file)
                
                assert result.success is True
                assert result.data["locks_found"] == 1
                assert len(result.data["locks"]) == 1
                assert result.data["locks"][0]["pid"] == 1234
                assert result.data["locks"][0]["process_name"] == 'test_process.exe'

    @pytest.mark.asyncio
    async def test_find_file_locks_no_locks(self, temp_file):
        """Test file lock detection when no locks found."""
        module = ProcessMonitorModule()
        
        # Mock psutil process iteration with no matching files
        mock_proc = MagicMock()
        mock_proc.info = {
            'pid': 1234,
            'name': 'test_process.exe',
            'username': 'testuser'
        }
        mock_proc.open_files.return_value = []
        
        with patch('psutil.process_iter', return_value=[mock_proc]):
            result = await module.find_file_locks(temp_file)
            
            assert result.success is True
            assert result.data["locks_found"] == 0
            assert len(result.data["locks"]) == 0

    @pytest.mark.asyncio
    async def test_find_file_locks_access_denied(self, temp_file):
        """Test file lock detection with access denied."""
        module = ProcessMonitorModule()
        
        # Mock psutil process with access denied
        mock_proc = MagicMock()
        mock_proc.info = {
            'pid': 1234,
            'name': 'system_process.exe',
            'username': 'SYSTEM'
        }
        mock_proc.open_files.side_effect = psutil.AccessDenied()
        
        with patch('psutil.process_iter', return_value=[mock_proc]):
            result = await module.find_file_locks(temp_file)
            
            assert result.success is True
            assert result.data["locks_found"] == 0
            # Should handle access denied gracefully

    @pytest.mark.asyncio
    async def test_find_file_locks_with_descendants(self, temp_dir):
        """Test file lock detection including descendants."""
        module = ProcessMonitorModule()
        
        # Create a file in subdirectory
        subdir = temp_dir / "subdir"
        subdir.mkdir()
        subfile = subdir / "subfile.txt"
        subfile.write_text("content")
        
        # Mock process with file in subdirectory
        mock_proc = MagicMock()
        mock_proc.info = {
            'pid': 1234,
            'name': 'test_process.exe',
            'username': 'testuser'
        }
        
        mock_file_info = MagicMock()
        mock_file_info.path = str(subfile)
        mock_proc.open_files.return_value = [mock_file_info]
        
        with patch('psutil.process_iter', return_value=[mock_proc]):
            with patch.object(module, '_determine_lock_type', return_value='read'):
                result = await module.find_file_locks(temp_dir, include_descendants=True)
                
                assert result.success is True
                assert result.data["locks_found"] == 1

    def test_path_matches_exact(self):
        """Test exact path matching."""
        module = ProcessMonitorModule()
        
        assert module._path_matches("/test/file.txt", "/test/file.txt", False) is True
        assert module._path_matches("/test/file.txt", "/test/other.txt", False) is False

    def test_path_matches_descendants(self):
        """Test path matching with descendants."""
        module = ProcessMonitorModule()
        
        # Should match files in subdirectories
        assert module._path_matches("/test/sub/file.txt", "/test", True) is True
        assert module._path_matches("/test/file.txt", "/test", True) is False  # Not in subdir
        assert module._path_matches("/other/file.txt", "/test", True) is False

    def test_determine_lock_type(self):
        """Test lock type determination."""
        module = ProcessMonitorModule()
        
        # Mock file info with mode
        mock_file_info = MagicMock()
        mock_file_info.mode = "r"
        assert module._determine_lock_type(mock_file_info) == "read"
        
        mock_file_info.mode = "w"
        assert module._determine_lock_type(mock_file_info) == "write"
        
        mock_file_info.mode = "a"
        assert module._determine_lock_type(mock_file_info) == "write"
        
        # Mock file info without mode
        mock_file_info_no_mode = MagicMock()
        del mock_file_info_no_mode.mode
        assert module._determine_lock_type(mock_file_info_no_mode) == "open"

    @pytest.mark.asyncio
    async def test_get_process_file_usage_not_found(self):
        """Test getting file usage for non-existent process."""
        module = ProcessMonitorModule()
        
        with patch('psutil.pid_exists', return_value=False):
            result = await module.get_process_file_usage(99999)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.PROCESS_NOT_FOUND

    @pytest.mark.asyncio
    async def test_get_process_file_usage_success(self):
        """Test successful process file usage retrieval."""
        module = ProcessMonitorModule()
        
        # Mock process
        mock_proc = MagicMock()
        mock_proc.name.return_value = "test_process.exe"
        mock_proc.status.return_value = "running"
        mock_proc.create_time.return_value = time.time()
        mock_proc.username.return_value = "testuser"
        mock_proc.cmdline.return_value = ["test_process.exe", "--arg"]
        mock_proc.cwd.return_value = "/test/dir"
        
        # Mock open files
        mock_file_info = MagicMock()
        mock_file_info.path = "/test/file.txt"
        mock_file_info.fd = 3
        mock_file_info.position = 0
        mock_file_info.mode = "r"
        mock_file_info.flags = 0
        mock_proc.open_files.return_value = [mock_file_info]
        
        with patch('psutil.pid_exists', return_value=True), \
             patch('psutil.Process', return_value=mock_proc):
            
            result = await module.get_process_file_usage(1234)
            
            assert result.success is True
            assert result.data["process_info"]["pid"] == 1234
            assert result.data["process_info"]["name"] == "test_process.exe"
            assert len(result.data["open_files"]) == 1
            assert result.data["statistics"]["total_open_files"] == 1

    @pytest.mark.asyncio
    async def test_get_process_file_usage_access_denied(self):
        """Test process file usage with access denied."""
        module = ProcessMonitorModule()
        
        with patch('psutil.pid_exists', return_value=True), \
             patch('psutil.Process', side_effect=psutil.AccessDenied()):
            
            result = await module.get_process_file_usage(1234)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.PROCESS_ACCESS_DENIED

    @pytest.mark.asyncio
    async def test_get_process_file_usage_no_such_process(self):
        """Test process file usage when process disappears."""
        module = ProcessMonitorModule()
        
        with patch('psutil.pid_exists', return_value=True), \
             patch('psutil.Process', side_effect=psutil.NoSuchProcess(1234)):
            
            result = await module.get_process_file_usage(1234)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.PROCESS_NOT_FOUND

    @pytest.mark.asyncio
    async def test_get_process_file_usage_with_memory_maps(self):
        """Test process file usage including memory maps."""
        module = ProcessMonitorModule()
        
        # Mock process
        mock_proc = MagicMock()
        mock_proc.name.return_value = "test_process.exe"
        mock_proc.status.return_value = "running"
        mock_proc.create_time.return_value = time.time()
        mock_proc.username.return_value = "testuser"
        mock_proc.cmdline.return_value = ["test_process.exe"]
        mock_proc.cwd.return_value = "/test/dir"
        mock_proc.open_files.return_value = []
        
        # Mock memory maps
        mock_mmap = MagicMock()
        mock_mmap.path = "/test/lib.dll"
        mock_mmap.rss = 1024
        mock_mmap.size = 2048
        mock_proc.memory_maps.return_value = [mock_mmap]
        
        with patch('psutil.pid_exists', return_value=True), \
             patch('psutil.Process', return_value=mock_proc):
            
            result = await module.get_process_file_usage(1234, include_memory_maps=True)
            
            assert result.success is True
            assert len(result.data["memory_maps"]) == 1
            assert result.data["memory_maps"][0]["path"] == "/test/lib.dll"
            assert result.data["statistics"]["total_memory_maps"] == 1

    @pytest.mark.asyncio
    async def test_get_system_file_usage_success(self):
        """Test successful system file usage retrieval."""
        module = ProcessMonitorModule()
        
        # Mock processes
        mock_proc1 = MagicMock()
        mock_proc1.info = {
            'pid': 1234,
            'name': 'process1.exe',
            'username': 'user1'
        }
        mock_file_info1 = MagicMock()
        mock_file_info1.path = "/test/file1.txt"
        mock_proc1.open_files.return_value = [mock_file_info1]
        
        mock_proc2 = MagicMock()
        mock_proc2.info = {
            'pid': 5678,
            'name': 'process2.exe',
            'username': 'user2'
        }
        mock_file_info2 = MagicMock()
        mock_file_info2.path = "/test/file2.log"
        mock_proc2.open_files.return_value = [mock_file_info2]
        
        with patch('psutil.process_iter', return_value=[mock_proc1, mock_proc2]):
            result = await module.get_system_file_usage(top_processes=5)
            
            assert result.success is True
            assert result.data["total_processes"] == 2
            assert result.data["accessible_processes"] == 2
            assert result.data["total_open_files"] == 2
            assert len(result.data["top_processes"]) == 2
            assert ".txt" in result.data["file_type_distribution"]
            assert ".log" in result.data["file_type_distribution"]

    @pytest.mark.asyncio
    async def test_get_system_file_usage_with_errors(self):
        """Test system file usage with some process errors."""
        module = ProcessMonitorModule()
        
        # Mock processes - one successful, one with error
        mock_proc1 = MagicMock()
        mock_proc1.info = {
            'pid': 1234,
            'name': 'process1.exe',
            'username': 'user1'
        }
        mock_proc1.open_files.return_value = []
        
        mock_proc2 = MagicMock()
        mock_proc2.info = {
            'pid': 5678,
            'name': 'process2.exe',
            'username': 'user2'
        }
        mock_proc2.open_files.side_effect = psutil.AccessDenied()
        
        with patch('psutil.process_iter', return_value=[mock_proc1, mock_proc2]):
            result = await module.get_system_file_usage()
            
            assert result.success is True
            assert result.data["total_processes"] == 2
            # Should handle errors gracefully

    @pytest.mark.asyncio
    async def test_find_file_locks_duplicate_removal(self, temp_file):
        """Test that duplicate locks are removed."""
        module = ProcessMonitorModule()
        
        # Mock process that opens the same file twice (different file descriptors)
        mock_proc = MagicMock()
        mock_proc.info = {
            'pid': 1234,
            'name': 'test_process.exe',
            'username': 'testuser'
        }
        
        # Same file opened twice
        mock_file_info1 = MagicMock()
        mock_file_info1.path = str(temp_file)
        mock_file_info2 = MagicMock()
        mock_file_info2.path = str(temp_file)
        mock_proc.open_files.return_value = [mock_file_info1, mock_file_info2]
        
        with patch('psutil.process_iter', return_value=[mock_proc]):
            with patch.object(module, '_determine_lock_type', return_value='read'):
                result = await module.find_file_locks(temp_file)
                
                assert result.success is True
                assert result.data["locks_found"] == 1  # Duplicates removed
                assert len(result.data["locks"]) == 1

    @pytest.mark.asyncio
    async def test_get_disk_usage_success(self, temp_dir):
        """Test successful disk usage retrieval."""
        module = ProcessMonitorModule()
        
        # Mock psutil disk usage
        mock_usage = MagicMock()
        mock_usage.total = 1000000000  # 1GB
        mock_usage.used = 600000000    # 600MB
        mock_usage.free = 400000000    # 400MB
        
        with patch('psutil.disk_usage', return_value=mock_usage):
            result = await module.get_disk_usage(temp_dir)
            
            assert result.success is True
            assert result.data["disk_usage"]["total"] == 1000000000
            assert result.data["disk_usage"]["used"] == 600000000
            assert result.data["disk_usage"]["free"] == 400000000
            assert result.data["disk_usage"]["percent"] == 60.0

    @pytest.mark.asyncio
    async def test_get_disk_usage_default_path(self):
        """Test disk usage with default path."""
        module = ProcessMonitorModule()
        
        mock_usage = MagicMock()
        mock_usage.total = 1000000000
        mock_usage.used = 600000000
        mock_usage.free = 400000000
        
        with patch('psutil.disk_usage', return_value=mock_usage):
            result = await module.get_disk_usage()
            
            assert result.success is True
            assert "disk_usage" in result.data

    def test_format_bytes(self):
        """Test byte formatting."""
        module = ProcessMonitorModule()
        
        assert module._format_bytes(0) == "0 B"
        assert module._format_bytes(1024) == "1.0 KB"
        assert module._format_bytes(1024 * 1024) == "1.0 MB"
        assert module._format_bytes(1024 * 1024 * 1024) == "1.0 GB"

    def test_get_usage_level(self):
        """Test usage level determination."""
        module = ProcessMonitorModule()
        
        assert module._get_usage_level(30) == "low"
        assert module._get_usage_level(60) == "medium"
        assert module._get_usage_level(85) == "high"
        assert module._get_usage_level(98) == "critical"

    @pytest.mark.asyncio
    async def test_get_system_performance_success(self):
        """Test successful system performance retrieval."""
        module = ProcessMonitorModule()
        
        # Mock psutil functions
        mock_memory = MagicMock()
        mock_memory.total = 8000000000
        mock_memory.available = 4000000000
        mock_memory.used = 4000000000
        mock_memory.free = 4000000000
        mock_memory.percent = 50.0
        
        mock_swap = MagicMock()
        mock_swap.total = 2000000000
        mock_swap.used = 500000000
        mock_swap.free = 1500000000
        mock_swap.percent = 25.0
        
        mock_disk_io = MagicMock()
        mock_disk_io.read_count = 1000
        mock_disk_io.write_count = 500
        mock_disk_io.read_bytes = 1000000
        mock_disk_io.write_bytes = 500000
        mock_disk_io.read_time = 100
        mock_disk_io.write_time = 50
        
        with patch('psutil.cpu_percent', return_value=25.5), \
             patch('psutil.cpu_count', side_effect=[8, 4]), \
             patch('psutil.virtual_memory', return_value=mock_memory), \
             patch('psutil.swap_memory', return_value=mock_swap), \
             patch('psutil.disk_io_counters', return_value=mock_disk_io), \
             patch('psutil.pids', return_value=list(range(100))):
            
            result = await module.get_system_performance()
            
            assert result.success is True
            assert result.data["cpu"]["usage_percent"] == 25.5
            assert result.data["cpu"]["count_logical"] == 8
            assert result.data["cpu"]["count_physical"] == 4
            assert result.data["memory"]["total"] == 8000000000
            assert result.data["memory"]["percent"] == 50.0
            assert result.data["disk"]["read_count"] == 1000
            assert result.data["processes"]["total_count"] == 100

    @pytest.mark.asyncio
    async def test_get_system_performance_with_errors(self):
        """Test system performance with some component errors."""
        module = ProcessMonitorModule()
        
        with patch('psutil.cpu_percent', side_effect=Exception("CPU error")), \
             patch('psutil.virtual_memory', side_effect=Exception("Memory error")):
            
            result = await module.get_system_performance()
            
            assert result.success is True
            assert "error" in result.data["cpu"]
            assert "error" in result.data["memory"]

    @pytest.mark.asyncio
    async def test_find_resource_conflicts_no_conflicts(self, temp_file):
        """Test resource conflict detection with no conflicts."""
        module = ProcessMonitorModule()
        
        # Mock successful disk usage (plenty of space)
        mock_disk_result = MagicMock()
        mock_disk_result.success = True
        mock_disk_result.data = {
            "disk_usage": {
                "free": 1000000000,  # 1GB free
                "percent": 50.0
            }
        }
        
        # Mock no file locks
        mock_locks_result = MagicMock()
        mock_locks_result.success = True
        mock_locks_result.data = {"locks_found": 0}
        
        with patch.object(module, 'get_disk_usage', return_value=mock_disk_result), \
             patch.object(module, 'find_file_locks', return_value=mock_locks_result):
            
            result = await module.find_resource_conflicts(temp_file)
            
            assert result.success is True
            assert len(result.data["conflicts_found"]) == 0
            assert result.data["summary"]["safe_to_proceed"] is True

    @pytest.mark.asyncio
    async def test_find_resource_conflicts_low_disk_space(self, temp_file):
        """Test resource conflict detection with low disk space."""
        module = ProcessMonitorModule()
        
        # Mock low disk space
        mock_disk_result = MagicMock()
        mock_disk_result.success = True
        mock_disk_result.data = {
            "disk_usage": {
                "free": 50000000,  # 50MB free (less than default 100MB requirement)
                "percent": 95.0
            }
        }
        
        # Mock no file locks
        mock_locks_result = MagicMock()
        mock_locks_result.success = True
        mock_locks_result.data = {"locks_found": 0}
        
        with patch.object(module, 'get_disk_usage', return_value=mock_disk_result), \
             patch.object(module, 'find_file_locks', return_value=mock_locks_result):
            
            result = await module.find_resource_conflicts(temp_file)
            
            assert result.success is True
            assert len(result.data["conflicts_found"]) == 1
            assert result.data["conflicts_found"][0]["type"] == "low_disk_space"
            assert result.data["summary"]["safe_to_proceed"] is False

    @pytest.mark.asyncio
    async def test_find_resource_conflicts_file_locks(self, temp_file):
        """Test resource conflict detection with file locks."""
        module = ProcessMonitorModule()
        
        # Mock good disk space
        mock_disk_result = MagicMock()
        mock_disk_result.success = True
        mock_disk_result.data = {
            "disk_usage": {
                "free": 1000000000,
                "percent": 50.0
            }
        }
        
        # Mock file locks
        mock_locks_result = MagicMock()
        mock_locks_result.success = True
        mock_locks_result.data = {
            "locks_found": 1,
            "locks": [
                {
                    "pid": 1234,
                    "process_name": "notepad.exe",
                    "user": "testuser"
                }
            ]
        }
        
        with patch.object(module, 'get_disk_usage', return_value=mock_disk_result), \
             patch.object(module, 'find_file_locks', return_value=mock_locks_result):
            
            result = await module.find_resource_conflicts(temp_file)
            
            assert result.success is True
            assert len(result.data["conflicts_found"]) == 1
            assert result.data["conflicts_found"][0]["type"] == "file_locks"
            assert result.data["summary"]["safe_to_proceed"] is False

    @pytest.mark.asyncio
    async def test_find_resource_conflicts_with_performance_check(self, temp_file):
        """Test resource conflict detection including performance checks."""
        module = ProcessMonitorModule()
        
        # Mock disk and locks (no conflicts)
        mock_disk_result = MagicMock()
        mock_disk_result.success = True
        mock_disk_result.data = {"disk_usage": {"free": 1000000000, "percent": 50.0}}
        
        mock_locks_result = MagicMock()
        mock_locks_result.success = True
        mock_locks_result.data = {"locks_found": 0}
        
        # Mock high memory usage
        mock_perf_result = MagicMock()
        mock_perf_result.success = True
        mock_perf_result.data = {
            "memory": {"percent": 95.0},
            "cpu": {"usage_percent": 85.0}
        }
        
        with patch.object(module, 'get_disk_usage', return_value=mock_disk_result), \
             patch.object(module, 'find_file_locks', return_value=mock_locks_result), \
             patch.object(module, 'get_system_performance', return_value=mock_perf_result):
            
            result = await module.find_resource_conflicts(temp_file)
            
            assert result.success is True
            assert len(result.data["warnings"]) > 0
            assert any("memory usage" in warning.lower() for warning in result.data["warnings"])

    @pytest.mark.asyncio
    async def test_find_resource_conflicts_selective_checks(self, temp_file):
        """Test resource conflict detection with selective checks."""
        module = ProcessMonitorModule()
        
        # Test with only disk space check
        result = await module.find_resource_conflicts(
            temp_file, 
            check_disk_space=True, 
            check_file_locks=False
        )
        
        assert result.success is True
        assert result.data["checks_performed"]["disk_space"] is True
        assert result.data["checks_performed"]["file_locks"] is False