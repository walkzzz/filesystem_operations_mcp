"""Unit tests for Windows operations module."""

import pytest
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

from windows_file_operations_mcp.modules.windows_operations import WindowsOperationsModule
from windows_file_operations_mcp.models.data_models import ErrorCodes


class TestWindowsOperationsModule:
    """Test cases for WindowsOperationsModule."""

    def test_windows_operations_module_initialization(self):
        """Test Windows operations module initializes correctly."""
        module = WindowsOperationsModule()
        assert module is not None

    @patch('os.name', 'posix')
    def test_initialization_non_windows_warning(self):
        """Test initialization warning on non-Windows platform."""
        with patch('windows_file_operations_mcp.modules.windows_operations.logger') as mock_logger:
            module = WindowsOperationsModule()
            mock_logger.warning.assert_called_with(
                "Windows operations module loaded on non-Windows platform"
            )

    @patch('builtins.__import__', side_effect=ImportError("No module named 'win32api'"))
    def test_initialization_no_pywin32_warning(self, mock_import):
        """Test initialization warning when pywin32 is not available."""
        with patch('windows_file_operations_mcp.modules.windows_operations.logger') as mock_logger:
            module = WindowsOperationsModule()
            # Should log warning about pywin32 not being available

    @pytest.mark.asyncio
    async def test_get_acl_non_windows(self, temp_file):
        """Test getting ACL on non-Windows platform."""
        module = WindowsOperationsModule()
        
        with patch('os.name', 'posix'):
            result = await module.get_acl(temp_file)
            
            assert result.success is False
            assert "only supported on Windows" in result.message

    @pytest.mark.asyncio
    async def test_get_acl_file_not_found(self, temp_dir):
        """Test getting ACL for non-existent file."""
        module = WindowsOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        
        with patch('os.name', 'nt'):
            result = await module.get_acl(non_existent)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_get_acl_no_pywin32(self, temp_file):
        """Test getting ACL without pywin32."""
        module = WindowsOperationsModule()
        
        with patch('builtins.__import__', side_effect=ImportError("No module named 'win32security'")):
            result = await module.get_acl(temp_file)
            
            assert result.success is False
            assert "pywin32 is required" in result.message

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_get_acl_success(self, temp_file):
        """Test successful ACL retrieval."""
        module = WindowsOperationsModule()
        
        # Mock pywin32 modules
        mock_security = MagicMock()
        mock_sd = MagicMock()
        mock_dacl = MagicMock()
        
        # Configure mocks
        mock_security.GetFileSecurity.return_value = mock_sd
        mock_sd.GetSecurityDescriptorOwner.return_value = "owner_sid"
        mock_sd.GetSecurityDescriptorGroup.return_value = "group_sid"
        mock_sd.GetSecurityDescriptorDacl.return_value = mock_dacl
        mock_dacl.GetAceCount.return_value = 1
        mock_dacl.GetAce.return_value = (1, 0, 0x1F01FF, "user_sid")  # ACCESS_ALLOWED_ACE_TYPE
        
        with patch.dict('sys.modules', {
            'win32security': mock_security,
            'win32api': MagicMock(),
            'win32con': MagicMock()
        }):
            with patch.object(module, '_sid_to_name', return_value="TestUser"):
                result = await module.get_acl(temp_file)
                
                assert result.success is True
                assert "acl_info" in result.data
                assert result.data["acl_info"]["owner"] == "TestUser"
                assert result.data["acl_info"]["group"] == "TestUser"

    @pytest.mark.asyncio
    async def test_set_acl_non_windows(self, temp_file):
        """Test setting ACL on non-Windows platform."""
        module = WindowsOperationsModule()
        acl_data = {"permissions": []}
        
        with patch('os.name', 'posix'):
            result = await module.set_acl(temp_file, acl_data)
            
            assert result.success is False
            assert "only supported on Windows" in result.message

    @pytest.mark.asyncio
    async def test_set_acl_file_not_found(self, temp_dir):
        """Test setting ACL for non-existent file."""
        module = WindowsOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        acl_data = {"permissions": []}
        
        with patch('os.name', 'nt'):
            result = await module.set_acl(non_existent, acl_data)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_acl_success(self, temp_file):
        """Test successful ACL modification."""
        module = WindowsOperationsModule()
        
        acl_data = {
            "permissions": [
                {
                    "account": "TestUser",
                    "permissions": {"read": True, "write": True},
                    "ace_type": "ACCESS_ALLOWED"
                }
            ]
        }
        
        # Mock pywin32 modules
        mock_security = MagicMock()
        mock_sd = MagicMock()
        mock_dacl = MagicMock()
        
        with patch.dict('sys.modules', {
            'win32security': mock_security,
            'win32api': MagicMock(),
            'win32con': MagicMock()
        }):
            mock_security.GetFileSecurity.return_value = mock_sd
            mock_security.ACL.return_value = mock_dacl
            
            with patch.object(module, '_name_to_sid', return_value="user_sid"), \
                 patch.object(module, '_build_permissions_mask', return_value=0x1F01FF), \
                 patch.object(module, 'get_acl', return_value=MagicMock(success=True, data={"acl_info": {}})):
                
                result = await module.set_acl(temp_file, acl_data)
                
                assert result.success is True
                assert result.data["permissions_added"] == 1

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_add_permission_success(self, temp_file):
        """Test adding permission to file."""
        module = WindowsOperationsModule()
        
        permissions = {"read": True, "write": True}
        
        # Mock get_acl to return current ACL
        mock_acl_result = MagicMock()
        mock_acl_result.success = True
        mock_acl_result.data = {
            "acl_info": {
                "permissions": []
            }
        }
        
        with patch.object(module, 'get_acl', return_value=mock_acl_result), \
             patch.object(module, 'set_acl', return_value=MagicMock(success=True)) as mock_set_acl:
            
            result = await module.add_permission(temp_file, "TestUser", permissions)
            
            # Should call set_acl with modified ACL
            mock_set_acl.assert_called_once()
            call_args = mock_set_acl.call_args[0]
            assert len(call_args[1]["permissions"]) == 1
            assert call_args[1]["permissions"][0]["account"] == "TestUser"

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_remove_permission_success(self, temp_file):
        """Test removing permission from file."""
        module = WindowsOperationsModule()
        
        # Mock get_acl to return ACL with existing permission
        mock_acl_result = MagicMock()
        mock_acl_result.success = True
        mock_acl_result.data = {
            "acl_info": {
                "permissions": [
                    {"account": "TestUser", "permissions": {"read": True}},
                    {"account": "OtherUser", "permissions": {"write": True}}
                ]
            }
        }
        
        mock_set_result = MagicMock()
        mock_set_result.success = True
        mock_set_result.data = {}
        
        with patch.object(module, 'get_acl', return_value=mock_acl_result), \
             patch.object(module, 'set_acl', return_value=mock_set_result) as mock_set_acl:
            
            result = await module.remove_permission(temp_file, "TestUser")
            
            # Should call set_acl with TestUser removed
            mock_set_acl.assert_called_once()
            call_args = mock_set_acl.call_args[0]
            assert len(call_args[1]["permissions"]) == 1
            assert call_args[1]["permissions"][0]["account"] == "OtherUser"

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_remove_permission_not_found(self, temp_file):
        """Test removing non-existent permission."""
        module = WindowsOperationsModule()
        
        # Mock get_acl to return ACL without the target permission
        mock_acl_result = MagicMock()
        mock_acl_result.success = True
        mock_acl_result.data = {
            "acl_info": {
                "permissions": [
                    {"account": "OtherUser", "permissions": {"write": True}}
                ]
            }
        }
        
        with patch.object(module, 'get_acl', return_value=mock_acl_result):
            result = await module.remove_permission(temp_file, "TestUser")
            
            assert result.success is False
            assert "No permissions found" in result.message

    def test_sid_to_name_success(self):
        """Test SID to name conversion."""
        module = WindowsOperationsModule()
        
        mock_security = MagicMock()
        mock_security.LookupAccountSid.return_value = ("TestUser", "DOMAIN", 1)
        
        with patch.dict('sys.modules', {'win32security': mock_security}):
            result = module._sid_to_name("test_sid")
            
            assert result == "DOMAIN\\TestUser"

    def test_sid_to_name_no_domain(self):
        """Test SID to name conversion without domain."""
        module = WindowsOperationsModule()
        
        mock_security = MagicMock()
        mock_security.LookupAccountSid.return_value = ("TestUser", "", 1)
        
        with patch.dict('sys.modules', {'win32security': mock_security}):
            result = module._sid_to_name("test_sid")
            
            assert result == "TestUser"

    def test_sid_to_name_error(self):
        """Test SID to name conversion error handling."""
        module = WindowsOperationsModule()
        
        mock_security = MagicMock()
        mock_security.LookupAccountSid.side_effect = Exception("Lookup failed")
        
        with patch.dict('sys.modules', {'win32security': mock_security}):
            result = module._sid_to_name("test_sid")
            
            assert result == "test_sid"  # Should return original SID as string

    def test_name_to_sid_success(self):
        """Test name to SID conversion."""
        module = WindowsOperationsModule()
        
        mock_security = MagicMock()
        mock_security.LookupAccountName.return_value = ("test_sid", "DOMAIN", 1)
        
        with patch.dict('sys.modules', {'win32security': mock_security}):
            result = module._name_to_sid("TestUser")
            
            assert result == "test_sid"

    def test_name_to_sid_error(self):
        """Test name to SID conversion error handling."""
        module = WindowsOperationsModule()
        
        mock_security = MagicMock()
        mock_security.LookupAccountName.side_effect = Exception("Lookup failed")
        
        with patch.dict('sys.modules', {'win32security': mock_security}):
            with pytest.raises(Exception):
                module._name_to_sid("TestUser")

    def test_parse_permissions(self):
        """Test permissions mask parsing."""
        module = WindowsOperationsModule()
        
        mock_con = MagicMock()
        mock_con.GENERIC_ALL = 0x10000000
        mock_con.GENERIC_READ = 0x80000000
        mock_con.GENERIC_WRITE = 0x40000000
        mock_con.GENERIC_EXECUTE = 0x20000000
        mock_con.DELETE = 0x00010000
        mock_con.READ_CONTROL = 0x00020000
        mock_con.WRITE_DAC = 0x00040000
        mock_con.WRITE_OWNER = 0x00080000
        
        with patch.dict('sys.modules', {'win32con': mock_con}):
            permissions = module._parse_permissions(0x80000000)  # GENERIC_READ
            
            assert permissions["read"] is True
            assert permissions["write"] is False
            assert permissions["full_control"] is False

    def test_parse_permissions_no_pywin32(self):
        """Test permissions parsing without pywin32."""
        module = WindowsOperationsModule()
        
        with patch('builtins.__import__', side_effect=ImportError("No module named 'win32con'")):
            permissions = module._parse_permissions(0x80000000)
            
            assert permissions == {"raw_mask": 0x80000000}

    def test_build_permissions_mask(self):
        """Test building permissions mask."""
        module = WindowsOperationsModule()
        
        mock_con = MagicMock()
        mock_con.GENERIC_ALL = 0x10000000
        mock_con.GENERIC_READ = 0x80000000
        mock_con.GENERIC_WRITE = 0x40000000
        mock_con.GENERIC_EXECUTE = 0x20000000
        mock_con.DELETE = 0x00010000
        mock_con.READ_CONTROL = 0x00020000
        mock_con.WRITE_DAC = 0x00040000
        mock_con.WRITE_OWNER = 0x00080000
        
        with patch.dict('sys.modules', {'win32con': mock_con}):
            permissions = {"read": True, "write": True}
            mask = module._build_permissions_mask(permissions)
            
            expected = 0x80000000 | 0x40000000  # GENERIC_READ | GENERIC_WRITE
            assert mask == expected

    def test_build_permissions_mask_full_control(self):
        """Test building permissions mask with full control."""
        module = WindowsOperationsModule()
        
        mock_con = MagicMock()
        mock_con.GENERIC_ALL = 0x10000000
        
        with patch.dict('sys.modules', {'win32con': mock_con}):
            permissions = {"full_control": True}
            mask = module._build_permissions_mask(permissions)
            
            assert mask == 0x10000000  # GENERIC_ALL

    def test_get_ace_type_name(self):
        """Test ACE type name conversion."""
        module = WindowsOperationsModule()
        
        mock_security = MagicMock()
        mock_security.ACCESS_ALLOWED_ACE_TYPE = 0
        mock_security.ACCESS_DENIED_ACE_TYPE = 1
        
        with patch.dict('sys.modules', {'win32security': mock_security}):
            assert module._get_ace_type_name(0) == "ACCESS_ALLOWED"
            assert module._get_ace_type_name(1) == "ACCESS_DENIED"
            assert module._get_ace_type_name(99) == "UNKNOWN_99"

    def test_get_ace_type_name_no_pywin32(self):
        """Test ACE type name conversion without pywin32."""
        module = WindowsOperationsModule()
        
        with patch('builtins.__import__', side_effect=ImportError("No module named 'win32security'")):
            assert module._get_ace_type_name(0) == "TYPE_0"

    @pytest.mark.asyncio
    async def test_set_compression_non_windows(self, temp_file):
        """Test setting compression on non-Windows platform."""
        module = WindowsOperationsModule()
        
        with patch('os.name', 'posix'):
            result = await module.set_compression(temp_file, True)
            
            assert result.success is False
            assert "only supported on Windows" in result.message

    @pytest.mark.asyncio
    async def test_set_compression_file_not_found(self, temp_dir):
        """Test setting compression for non-existent file."""
        module = WindowsOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        
        with patch('os.name', 'nt'):
            result = await module.set_compression(non_existent, True)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_compression_already_enabled(self, temp_file):
        """Test setting compression when already enabled."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_file.GetFileAttributes.return_value = 0x800  # FILE_ATTRIBUTE_COMPRESSED
        
        with patch.dict('sys.modules', {'win32file': mock_file, 'win32con': MagicMock()}):
            result = await module.set_compression(temp_file, True)
            
            assert result.success is True
            assert result.data["action"] == "already enabled"
            assert result.data["changed"] is False

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_compression_enable_success(self, temp_file):
        """Test successful compression enabling."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_con = MagicMock()
        mock_handle = MagicMock()
        
        # Configure mocks
        mock_file.GetFileAttributes.return_value = 0  # Not compressed
        mock_file.CreateFile.return_value = mock_handle
        mock_file.DeviceIoControl.return_value = None
        
        with patch.dict('sys.modules', {'win32file': mock_file, 'win32con': mock_con}):
            result = await module.set_compression(temp_file, True)
            
            assert result.success is True
            assert result.data["action"] == "enabled"
            assert result.data["changed"] is True
            mock_file.CloseHandle.assert_called_once_with(mock_handle)

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_compression_no_pywin32(self, temp_file):
        """Test setting compression without pywin32."""
        module = WindowsOperationsModule()
        
        with patch('builtins.__import__', side_effect=ImportError("No module named 'win32file'")):
            result = await module.set_compression(temp_file, True)
            
            assert result.success is False
            assert "pywin32 is required" in result.message

    @pytest.mark.asyncio
    async def test_set_encryption_non_windows(self, temp_file):
        """Test setting encryption on non-Windows platform."""
        module = WindowsOperationsModule()
        
        with patch('os.name', 'posix'):
            result = await module.set_encryption(temp_file, True)
            
            assert result.success is False
            assert "only supported on Windows" in result.message

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_encryption_already_enabled(self, temp_file):
        """Test setting encryption when already enabled."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_file.GetFileAttributes.return_value = 0x4000  # FILE_ATTRIBUTE_ENCRYPTED
        
        with patch.dict('sys.modules', {'win32file': mock_file, 'win32con': MagicMock()}):
            result = await module.set_encryption(temp_file, True)
            
            assert result.success is True
            assert result.data["action"] == "already enabled"
            assert result.data["changed"] is False

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_encryption_enable_success(self, temp_file):
        """Test successful encryption enabling."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_file.GetFileAttributes.return_value = 0  # Not encrypted
        mock_file.EncryptFile.return_value = True
        
        with patch.dict('sys.modules', {'win32file': mock_file, 'win32con': MagicMock()}):
            result = await module.set_encryption(temp_file, True)
            
            assert result.success is True
            assert result.data["action"] == "enabled"
            assert result.data["changed"] is True

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_encryption_disable_success(self, temp_file):
        """Test successful encryption disabling."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_file.GetFileAttributes.return_value = 0x4000  # FILE_ATTRIBUTE_ENCRYPTED
        mock_file.DecryptFile.return_value = True
        
        with patch.dict('sys.modules', {'win32file': mock_file, 'win32con': MagicMock()}):
            result = await module.set_encryption(temp_file, False)
            
            assert result.success is True
            assert result.data["action"] == "disabled"
            assert result.data["changed"] is True

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_set_encryption_failure(self, temp_file):
        """Test encryption operation failure."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_file.GetFileAttributes.return_value = 0  # Not encrypted
        mock_file.EncryptFile.return_value = False  # Operation failed
        
        with patch.dict('sys.modules', {'win32file': mock_file, 'win32con': MagicMock()}):
            result = await module.set_encryption(temp_file, True)
            
            assert result.success is False
            assert "Failed to enable encryption" in result.message

    @pytest.mark.asyncio
    async def test_get_file_system_info_non_windows(self, temp_file):
        """Test getting file system info on non-Windows platform."""
        module = WindowsOperationsModule()
        
        with patch('os.name', 'posix'):
            result = await module.get_file_system_info(temp_file)
            
            assert result.success is False
            assert "only supported on Windows" in result.message

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_get_file_system_info_success(self, temp_file):
        """Test successful file system info retrieval."""
        module = WindowsOperationsModule()
        
        mock_api = MagicMock()
        mock_api.GetVolumeInformation.return_value = (
            "TestVolume", 12345, 255, 0x3E, "NTFS"
        )
        mock_api.GetDiskFreeSpaceEx.return_value = (1000000, 2000000, 2000000)
        
        with patch.dict('sys.modules', {'win32api': mock_api, 'win32file': MagicMock()}):
            with patch.object(module, '_parse_file_system_flags', return_value={"supports_compression": True}):
                result = await module.get_file_system_info(temp_file)
                
                assert result.success is True
                assert result.data["volume_name"] == "TestVolume"
                assert result.data["file_system"] == "NTFS"
                assert result.data["total_bytes"] == 2000000
                assert result.data["free_bytes"] == 1000000

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_get_compression_info_success(self, temp_file):
        """Test successful compression info retrieval."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_file.GetFileAttributes.return_value = 0x800  # FILE_ATTRIBUTE_COMPRESSED
        
        # Mock file system info
        mock_fs_result = MagicMock()
        mock_fs_result.success = True
        mock_fs_result.data = {"supports_compression": True}
        
        with patch.dict('sys.modules', {'win32file': mock_file, 'win32con': MagicMock()}):
            with patch.object(module, 'get_file_system_info', return_value=mock_fs_result):
                result = await module.get_compression_info(temp_file)
                
                assert result.success is True
                assert result.data["is_compressed"] is True
                assert result.data["supports_compression"] is True

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_get_compression_info_with_ratio(self, temp_file):
        """Test compression info with compression ratio calculation."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_con = MagicMock()
        mock_handle = MagicMock()
        
        # Configure mocks
        mock_file.GetFileAttributes.return_value = 0x800  # FILE_ATTRIBUTE_COMPRESSED
        mock_file.CreateFile.return_value = mock_handle
        mock_file.GetCompressedFileSize.return_value = 500
        mock_file.GetFileSize.return_value = 1000
        
        # Mock file system info
        mock_fs_result = MagicMock()
        mock_fs_result.success = True
        mock_fs_result.data = {"supports_compression": True}
        
        with patch.dict('sys.modules', {'win32file': mock_file, 'win32con': mock_con}):
            with patch.object(module, 'get_file_system_info', return_value=mock_fs_result):
                result = await module.get_compression_info(temp_file)
                
                assert result.success is True
                assert result.data["compressed_size"] == 500
                assert result.data["uncompressed_size"] == 1000
                assert result.data["compression_ratio"] == 50.0
                assert result.data["space_saved"] == 500
                mock_file.CloseHandle.assert_called_once_with(mock_handle)

    def test_parse_file_system_flags(self):
        """Test file system flags parsing."""
        module = WindowsOperationsModule()
        
        mock_con = MagicMock()
        mock_con.FS_CASE_SENSITIVE = 0x1
        mock_con.FS_CASE_IS_PRESERVED = 0x2
        mock_con.FS_UNICODE_STORED_ON_DISK = 0x4
        mock_con.FS_PERSISTENT_ACLS = 0x8
        mock_con.FS_FILE_COMPRESSION = 0x10
        mock_con.FS_FILE_ENCRYPTION = 0x20000
        mock_con.FS_NAMED_STREAMS = 0x40000
        mock_con.FS_SUPPORTS_REPARSE_POINTS = 0x80
        mock_con.FS_SUPPORTS_SPARSE_FILES = 0x40
        mock_con.FS_VOLUME_QUOTAS = 0x20
        mock_con.FS_SUPPORTS_OBJECT_IDS = 0x10000
        
        with patch.dict('sys.modules', {'win32con': mock_con}):
            flags = 0x10 | 0x20000  # Compression and encryption support
            features = module._parse_file_system_flags(flags)
            
            assert features["supports_compression"] is True
            assert features["supports_encryption"] is True
            assert features["case_sensitive_search"] is False

    def test_parse_file_system_flags_no_pywin32(self):
        """Test file system flags parsing without pywin32."""
        module = WindowsOperationsModule()
        
        with patch('builtins.__import__', side_effect=ImportError("No module named 'win32con'")):
            features = module._parse_file_system_flags(0x30)
            
            assert features == {"raw_flags": 0x30}

    @pytest.mark.asyncio
    async def test_get_handle_info_non_windows(self, temp_file):
        """Test getting handle info on non-Windows platform."""
        module = WindowsOperationsModule()
        
        with patch('os.name', 'posix'):
            result = await module.get_handle_info(temp_file)
            
            assert result.success is False
            assert "only supported on Windows" in result.message

    @pytest.mark.asyncio
    async def test_get_handle_info_file_not_found(self, temp_dir):
        """Test getting handle info for non-existent file."""
        module = WindowsOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        
        with patch('os.name', 'nt'):
            result = await module.get_handle_info(non_existent)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_get_handle_info_success(self, temp_file):
        """Test successful handle info retrieval."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_con = MagicMock()
        mock_handle = MagicMock()
        
        # Configure mocks
        mock_file.CreateFile.return_value = mock_handle
        mock_file.GetFileInformationByHandle.return_value = (
            0x20, "creation_time", "access_time", "write_time", 12345, 0, 1000, 1, 0, 67890
        )
        mock_file.GetFileAttributes.return_value = 0x20
        
        with patch.dict('sys.modules', {
            'win32file': mock_file, 
            'win32con': mock_con, 
            'win32api': MagicMock()
        }):
            with patch.object(module, '_parse_file_attributes', return_value={"archive": True}):
                result = await module.get_handle_info(temp_file)
                
                assert result.success is True
                assert "handles" in result.data
                assert len(result.data["handles"]) == 3  # READ, WRITE, EXECUTE

    def test_parse_file_attributes(self):
        """Test file attributes parsing."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_file.FILE_ATTRIBUTE_READONLY = 0x1
        mock_file.FILE_ATTRIBUTE_HIDDEN = 0x2
        mock_file.FILE_ATTRIBUTE_SYSTEM = 0x4
        mock_file.FILE_ATTRIBUTE_DIRECTORY = 0x10
        mock_file.FILE_ATTRIBUTE_ARCHIVE = 0x20
        mock_file.FILE_ATTRIBUTE_DEVICE = 0x40
        mock_file.FILE_ATTRIBUTE_NORMAL = 0x80
        mock_file.FILE_ATTRIBUTE_TEMPORARY = 0x100
        mock_file.FILE_ATTRIBUTE_SPARSE_FILE = 0x200
        mock_file.FILE_ATTRIBUTE_REPARSE_POINT = 0x400
        mock_file.FILE_ATTRIBUTE_COMPRESSED = 0x800
        mock_file.FILE_ATTRIBUTE_OFFLINE = 0x1000
        mock_file.FILE_ATTRIBUTE_NOT_CONTENT_INDEXED = 0x2000
        mock_file.FILE_ATTRIBUTE_ENCRYPTED = 0x4000
        
        with patch.dict('sys.modules', {'win32file': mock_file}):
            attrs = 0x1 | 0x20  # READONLY | ARCHIVE
            attributes = module._parse_file_attributes(attrs)
            
            assert attributes["readonly"] is True
            assert attributes["archive"] is True
            assert attributes["hidden"] is False

    @pytest.mark.asyncio
    async def test_create_symbolic_link_success(self, temp_dir):
        """Test successful symbolic link creation."""
        module = WindowsOperationsModule()
        
        target = temp_dir / "target.txt"
        link = temp_dir / "link.txt"
        target.write_text("target content")
        
        with patch('os.symlink') as mock_symlink, \
             patch.object(Path, 'is_symlink', return_value=True), \
             patch.object(Path, 'readlink', return_value=target):
            
            result = await module.create_symbolic_link(link, target)
            
            assert result.success is True
            mock_symlink.assert_called_once_with(str(target), str(link), target_is_directory=False)
            assert result.data["link_path"] == str(link)
            assert result.data["target_path"] == str(target)

    @pytest.mark.asyncio
    async def test_create_symbolic_link_already_exists(self, temp_file):
        """Test creating symbolic link when link path already exists."""
        module = WindowsOperationsModule()
        
        target = temp_file.parent / "target.txt"
        
        result = await module.create_symbolic_link(temp_file, target)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_ALREADY_EXISTS

    @pytest.mark.asyncio
    async def test_create_symbolic_link_privilege_error(self, temp_dir):
        """Test symbolic link creation with privilege error."""
        module = WindowsOperationsModule()
        
        target = temp_dir / "target.txt"
        link = temp_dir / "link.txt"
        
        with patch('os.symlink', side_effect=OSError("A required privilege is not held by the client")):
            result = await module.create_symbolic_link(link, target)
            
            assert result.success is False
            assert result.error_code == ErrorCodes.FILE_ACCESS_DENIED
            assert "privilege" in result.message.lower()

    @pytest.mark.asyncio
    async def test_create_hard_link_success(self, temp_dir):
        """Test successful hard link creation."""
        module = WindowsOperationsModule()
        
        target = temp_dir / "target.txt"
        link = temp_dir / "link.txt"
        target.write_text("target content")
        
        # Mock stat results
        mock_stat = MagicMock()
        mock_stat.st_nlink = 1
        mock_stat.st_ino = 12345
        
        with patch('os.link') as mock_link, \
             patch.object(Path, 'stat', return_value=mock_stat):
            
            result = await module.create_hard_link(link, target)
            
            assert result.success is True
            mock_link.assert_called_once_with(str(target), str(link))

    @pytest.mark.asyncio
    async def test_create_hard_link_target_not_found(self, temp_dir):
        """Test creating hard link when target doesn't exist."""
        module = WindowsOperationsModule()
        
        target = temp_dir / "non_existent.txt"
        link = temp_dir / "link.txt"
        
        result = await module.create_hard_link(link, target)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    async def test_create_hard_link_target_is_directory(self, temp_dir):
        """Test creating hard link to directory (not supported)."""
        module = WindowsOperationsModule()
        
        target_dir = temp_dir / "target_dir"
        target_dir.mkdir()
        link = temp_dir / "link"
        
        result = await module.create_hard_link(link, target_dir)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.INVALID_PATH
        assert "directories not supported" in result.message

    @pytest.mark.asyncio
    async def test_get_link_info_regular_file(self, temp_file):
        """Test getting link info for regular file."""
        module = WindowsOperationsModule()
        
        # Mock stat results
        mock_stat = MagicMock()
        mock_stat.st_nlink = 1
        mock_stat.st_ino = 12345
        mock_stat.st_dev = 67890
        
        with patch.object(Path, 'stat', return_value=mock_stat):
            result = await module.get_link_info(temp_file)
            
            assert result.success is True
            assert result.data["is_symlink"] is False
            assert result.data["is_hardlink"] is False
            assert result.data["link_count"] == 1

    @pytest.mark.asyncio
    async def test_get_link_info_symbolic_link(self, temp_dir):
        """Test getting link info for symbolic link."""
        module = WindowsOperationsModule()
        
        target = temp_dir / "target.txt"
        link = temp_dir / "link.txt"
        target.write_text("content")
        
        with patch.object(Path, 'is_symlink', return_value=True), \
             patch.object(Path, 'readlink', return_value=target), \
             patch.object(Path, 'exists', return_value=True):
            
            result = await module.get_link_info(link)
            
            assert result.success is True
            assert result.data["is_symlink"] is True
            assert result.data["target"] == str(target)
            assert result.data["target_exists"] is True

    @pytest.mark.asyncio
    async def test_get_link_info_hard_link(self, temp_file):
        """Test getting link info for hard link."""
        module = WindowsOperationsModule()
        
        # Mock stat results for hard link
        mock_stat = MagicMock()
        mock_stat.st_nlink = 2  # Multiple links
        mock_stat.st_ino = 12345
        mock_stat.st_dev = 67890
        
        with patch.object(Path, 'stat', return_value=mock_stat):
            result = await module.get_link_info(temp_file)
            
            assert result.success is True
            assert result.data["is_hardlink"] is True
            assert result.data["link_count"] == 2

    @pytest.mark.asyncio
    async def test_get_link_info_file_not_found(self, temp_dir):
        """Test getting link info for non-existent file."""
        module = WindowsOperationsModule()
        non_existent = temp_dir / "non_existent.txt"
        
        result = await module.get_link_info(non_existent)
        
        assert result.success is False
        assert result.error_code == ErrorCodes.FILE_NOT_FOUND

    @pytest.mark.asyncio
    @patch('os.name', 'nt')
    async def test_get_link_info_windows_reparse_point(self, temp_file):
        """Test getting link info with Windows reparse point information."""
        module = WindowsOperationsModule()
        
        mock_file = MagicMock()
        mock_file.GetFileAttributes.return_value = 0x400  # FILE_ATTRIBUTE_REPARSE_POINT
        mock_file.FILE_ATTRIBUTE_REPARSE_POINT = 0x400
        
        mock_stat = MagicMock()
        mock_stat.st_nlink = 1
        mock_stat.st_ino = 12345
        mock_stat.st_dev = 67890
        
        with patch.dict('sys.modules', {'win32file': mock_file}), \
             patch.object(Path, 'stat', return_value=mock_stat):
            
            result = await module.get_link_info(temp_file)
            
            assert result.success is True
            assert result.data["is_reparse_point"] is True