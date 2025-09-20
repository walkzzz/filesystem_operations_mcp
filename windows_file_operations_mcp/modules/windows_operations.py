"""Windows-specific operations module using pywin32."""

import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from ..models.data_models import OperationResult, WindowsACLInfo, ErrorCodes
from ..utils.error_handling import ErrorHandler
from ..utils.path_utils import PathValidator

logger = logging.getLogger(__name__)


class WindowsOperationsModule:
    """Handles Windows-specific operations using pywin32."""

    def __init__(self) -> None:
        """Initialize the Windows operations module."""
        self._check_windows_platform()
        self._check_pywin32_availability()
        logger.info("Windows operations module initialized")

    def _check_windows_platform(self) -> None:
        """Check if running on Windows platform."""
        if os.name != 'nt':
            logger.warning("Windows operations module loaded on non-Windows platform")

    def _check_pywin32_availability(self) -> None:
        """Check if pywin32 is available."""
        try:
            import win32api
            import win32file
            import win32security
            logger.debug("pywin32 modules available")
        except ImportError as e:
            logger.warning(f"pywin32 not available: {e}")

    async def get_acl(self, path: Union[str, Path]) -> OperationResult:
        """Read Windows ACL permissions using pywin32.
        
        Args:
            path: Path to the file or directory
            
        Returns:
            OperationResult with ACL information
        """
        try:
            file_path = Path(path)
            
            # Check platform
            if os.name != 'nt':
                return ErrorHandler.create_error_result(
                    message="ACL operations are only supported on Windows",
                    error_code=ErrorCodes.OPERATION_FAILED,
                    data={"platform": os.name}
                )
            
            # Check if file exists
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path)}
                )
            
            try:
                import win32security
                import win32api
                import win32con
                
                # Get security descriptor
                sd = win32security.GetFileSecurity(
                    str(file_path),
                    win32security.OWNER_SECURITY_INFORMATION |
                    win32security.GROUP_SECURITY_INFORMATION |
                    win32security.DACL_SECURITY_INFORMATION
                )
                
                # Get owner
                owner_sid = sd.GetSecurityDescriptorOwner()
                owner_name = self._sid_to_name(owner_sid)
                
                # Get group
                group_sid = sd.GetSecurityDescriptorGroup()
                group_name = self._sid_to_name(group_sid)
                
                # Get DACL (Discretionary Access Control List)
                dacl = sd.GetSecurityDescriptorDacl()
                permissions = []
                
                if dacl:
                    for i in range(dacl.GetAceCount()):
                        ace = dacl.GetAce(i)
                        ace_type, ace_flags, permissions_mask, sid = ace
                        
                        # Convert SID to name
                        account_name = self._sid_to_name(sid)
                        
                        # Parse permissions
                        permission_details = self._parse_permissions(permissions_mask)
                        
                        # Parse ACE type
                        ace_type_name = self._get_ace_type_name(ace_type)
                        
                        permissions.append({
                            "account": account_name,
                            "ace_type": ace_type_name,
                            "permissions": permission_details,
                            "permissions_mask": permissions_mask,
                            "ace_flags": ace_flags
                        })
                
                # Create ACL info
                acl_info = WindowsACLInfo(
                    path=str(file_path),
                    owner=owner_name,
                    group=group_name,
                    permissions=permissions
                )
                
                logger.debug(f"Retrieved ACL for {file_path}")
                
                return ErrorHandler.create_success_result(
                    message=f"ACL retrieved successfully: {file_path}",
                    data={
                        "path": str(file_path),
                        "acl_info": acl_info.to_dict(),
                        "total_permissions": len(permissions)
                    }
                )
                
            except ImportError:
                return ErrorHandler.create_error_result(
                    message="pywin32 is required for ACL operations",
                    error_code=ErrorCodes.OPERATION_FAILED
                )
                
        except Exception as e:
            logger.error(f"Error getting ACL for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "get ACL", path)

    async def set_acl(
        self,
        path: Union[str, Path],
        acl_data: Dict[str, Any],
        backup_current: bool = True
    ) -> OperationResult:
        """Modify Windows ACL permissions using pywin32.
        
        Args:
            path: Path to the file or directory
            acl_data: ACL data to set
            backup_current: Backup current ACL before modification
            
        Returns:
            OperationResult with modification details
        """
        try:
            file_path = Path(path)
            
            # Check platform
            if os.name != 'nt':
                return ErrorHandler.create_error_result(
                    message="ACL operations are only supported on Windows",
                    error_code=ErrorCodes.OPERATION_FAILED,
                    data={"platform": os.name}
                )
            
            # Check if file exists
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path)}
                )
            
            try:
                import win32security
                import win32api
                import win32con
                
                # Backup current ACL if requested
                backup_acl = None
                if backup_current:
                    backup_result = await self.get_acl(file_path)
                    if backup_result.success:
                        backup_acl = backup_result.data["acl_info"]
                
                # Get current security descriptor
                sd = win32security.GetFileSecurity(
                    str(file_path),
                    win32security.OWNER_SECURITY_INFORMATION |
                    win32security.GROUP_SECURITY_INFORMATION |
                    win32security.DACL_SECURITY_INFORMATION
                )
                
                # Create new DACL
                new_dacl = win32security.ACL()
                
                # Process ACL data
                permissions_added = 0
                
                if "permissions" in acl_data:
                    for perm in acl_data["permissions"]:
                        try:
                            # Convert account name to SID
                            account_name = perm.get("account", "")
                            sid = self._name_to_sid(account_name)
                            
                            # Get permission mask
                            permissions_mask = perm.get("permissions_mask", 0)
                            if "permissions" in perm:
                                permissions_mask = self._build_permissions_mask(perm["permissions"])
                            
                            # Get ACE type
                            ace_type = win32security.ACCESS_ALLOWED_ACE_TYPE
                            if perm.get("ace_type") == "ACCESS_DENIED":
                                ace_type = win32security.ACCESS_DENIED_ACE_TYPE
                            
                            # Add ACE to DACL
                            new_dacl.AddAccessAllowedAce(
                                win32security.ACL_REVISION,
                                permissions_mask,
                                sid
                            )
                            permissions_added += 1
                            
                        except Exception as e:
                            logger.warning(f"Could not add permission for {perm}: {e}")
                            continue
                
                # Set new DACL
                sd.SetSecurityDescriptorDacl(1, new_dacl, 0)
                
                # Apply security descriptor
                win32security.SetFileSecurity(
                    str(file_path),
                    win32security.DACL_SECURITY_INFORMATION,
                    sd
                )
                
                logger.info(f"Set ACL for {file_path}")
                
                return ErrorHandler.create_success_result(
                    message=f"ACL modified successfully: {file_path}",
                    data={
                        "path": str(file_path),
                        "permissions_added": permissions_added,
                        "backup_acl": backup_acl,
                        "acl_data": acl_data
                    }
                )
                
            except ImportError:
                return ErrorHandler.create_error_result(
                    message="pywin32 is required for ACL operations",
                    error_code=ErrorCodes.OPERATION_FAILED
                )
                
        except Exception as e:
            logger.error(f"Error setting ACL for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "set ACL", path)

    def _sid_to_name(self, sid) -> str:
        """Convert SID to account name.
        
        Args:
            sid: Security identifier
            
        Returns:
            Account name string
        """
        try:
            import win32security
            name, domain, account_type = win32security.LookupAccountSid(None, sid)
            if domain:
                return f"{domain}\\{name}"
            return name
        except Exception as e:
            logger.warning(f"Could not convert SID to name: {e}")
            return str(sid)

    def _name_to_sid(self, name: str):
        """Convert account name to SID.
        
        Args:
            name: Account name
            
        Returns:
            Security identifier
        """
        try:
            import win32security
            sid, domain, account_type = win32security.LookupAccountName(None, name)
            return sid
        except Exception as e:
            logger.error(f"Could not convert name to SID: {e}")
            raise

    def _parse_permissions(self, permissions_mask: int) -> Dict[str, bool]:
        """Parse permissions mask into readable permissions.
        
        Args:
            permissions_mask: Permissions bitmask
            
        Returns:
            Dictionary of permission names and their status
        """
        try:
            import win32con
            
            permissions = {
                "full_control": bool(permissions_mask & win32con.GENERIC_ALL),
                "modify": bool(permissions_mask & (win32con.GENERIC_WRITE | win32con.GENERIC_READ | win32con.GENERIC_EXECUTE)),
                "read_execute": bool(permissions_mask & (win32con.GENERIC_READ | win32con.GENERIC_EXECUTE)),
                "read": bool(permissions_mask & win32con.GENERIC_READ),
                "write": bool(permissions_mask & win32con.GENERIC_WRITE),
                "execute": bool(permissions_mask & win32con.GENERIC_EXECUTE),
                "delete": bool(permissions_mask & win32con.DELETE),
                "read_permissions": bool(permissions_mask & win32con.READ_CONTROL),
                "change_permissions": bool(permissions_mask & win32con.WRITE_DAC),
                "take_ownership": bool(permissions_mask & win32con.WRITE_OWNER)
            }
            
            return permissions
            
        except ImportError:
            return {"raw_mask": permissions_mask}

    def _build_permissions_mask(self, permissions: Dict[str, bool]) -> int:
        """Build permissions mask from permission dictionary.
        
        Args:
            permissions: Dictionary of permission names and their status
            
        Returns:
            Permissions bitmask
        """
        try:
            import win32con
            
            mask = 0
            
            if permissions.get("full_control", False):
                mask |= win32con.GENERIC_ALL
            else:
                if permissions.get("read", False):
                    mask |= win32con.GENERIC_READ
                if permissions.get("write", False):
                    mask |= win32con.GENERIC_WRITE
                if permissions.get("execute", False):
                    mask |= win32con.GENERIC_EXECUTE
                if permissions.get("delete", False):
                    mask |= win32con.DELETE
                if permissions.get("read_permissions", False):
                    mask |= win32con.READ_CONTROL
                if permissions.get("change_permissions", False):
                    mask |= win32con.WRITE_DAC
                if permissions.get("take_ownership", False):
                    mask |= win32con.WRITE_OWNER
            
            return mask
            
        except ImportError:
            return 0

    def _get_ace_type_name(self, ace_type: int) -> str:
        """Get ACE type name from type code.
        
        Args:
            ace_type: ACE type code
            
        Returns:
            ACE type name
        """
        try:
            import win32security
            
            ace_types = {
                win32security.ACCESS_ALLOWED_ACE_TYPE: "ACCESS_ALLOWED",
                win32security.ACCESS_DENIED_ACE_TYPE: "ACCESS_DENIED",
                win32security.SYSTEM_AUDIT_ACE_TYPE: "SYSTEM_AUDIT",
                win32security.SYSTEM_ALARM_ACE_TYPE: "SYSTEM_ALARM"
            }
            
            return ace_types.get(ace_type, f"UNKNOWN_{ace_type}")
            
        except ImportError:
            return f"TYPE_{ace_type}"

    async def add_permission(
        self,
        path: Union[str, Path],
        account: str,
        permissions: Dict[str, bool],
        ace_type: str = "ACCESS_ALLOWED"
    ) -> OperationResult:
        """Add a permission entry to a file or directory.
        
        Args:
            path: Path to the file or directory
            account: Account name to grant permissions to
            permissions: Dictionary of permissions to grant
            ace_type: Type of ACE (ACCESS_ALLOWED or ACCESS_DENIED)
            
        Returns:
            OperationResult with operation details
        """
        try:
            file_path = Path(path)
            
            # Get current ACL
            current_acl_result = await self.get_acl(file_path)
            if not current_acl_result.success:
                return current_acl_result
            
            # Add new permission to existing ACL
            current_acl = current_acl_result.data["acl_info"]
            new_permission = {
                "account": account,
                "ace_type": ace_type,
                "permissions": permissions
            }
            
            current_acl["permissions"].append(new_permission)
            
            # Set modified ACL
            return await self.set_acl(file_path, current_acl)
            
        except Exception as e:
            logger.error(f"Error adding permission for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "add permission", path)

    async def remove_permission(
        self,
        path: Union[str, Path],
        account: str
    ) -> OperationResult:
        """Remove all permission entries for an account.
        
        Args:
            path: Path to the file or directory
            account: Account name to remove permissions for
            
        Returns:
            OperationResult with operation details
        """
        try:
            file_path = Path(path)
            
            # Get current ACL
            current_acl_result = await self.get_acl(file_path)
            if not current_acl_result.success:
                return current_acl_result
            
            # Remove permissions for the specified account
            current_acl = current_acl_result.data["acl_info"]
            original_count = len(current_acl["permissions"])
            
            current_acl["permissions"] = [
                perm for perm in current_acl["permissions"]
                if perm["account"].lower() != account.lower()
            ]
            
            removed_count = original_count - len(current_acl["permissions"])
            
            if removed_count == 0:
                return ErrorHandler.create_error_result(
                    message=f"No permissions found for account: {account}",
                    error_code=ErrorCodes.OPERATION_FAILED,
                    data={"account": account, "path": str(file_path)}
                )
            
            # Set modified ACL
            result = await self.set_acl(file_path, current_acl)
            if result.success:
                result.data["removed_permissions"] = removed_count
                result.message = f"Removed {removed_count} permission(s) for {account}: {file_path}"
            
            return result
            
        except Exception as e:
            logger.error(f"Error removing permission for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "remove permission", path)

    async def set_compression(
        self,
        path: Union[str, Path],
        enable: bool = True
    ) -> OperationResult:
        """Enable or disable NTFS compression for a file or directory.
        
        Args:
            path: Path to the file or directory
            enable: True to enable compression, False to disable
            
        Returns:
            OperationResult with compression operation details
        """
        try:
            file_path = Path(path)
            
            # Check platform
            if os.name != 'nt':
                return ErrorHandler.create_error_result(
                    message="NTFS compression is only supported on Windows",
                    error_code=ErrorCodes.COMPRESSION_NOT_SUPPORTED,
                    data={"platform": os.name}
                )
            
            # Check if file exists
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path)}
                )
            
            try:
                import win32file
                import win32con
                
                # Get current attributes
                current_attrs = win32file.GetFileAttributes(str(file_path))
                
                # Check if already in desired state
                is_compressed = bool(current_attrs & win32file.FILE_ATTRIBUTE_COMPRESSED)
                if is_compressed == enable:
                    action = "already enabled" if enable else "already disabled"
                    return ErrorHandler.create_success_result(
                        message=f"Compression {action}: {file_path}",
                        data={
                            "path": str(file_path),
                            "compression_enabled": enable,
                            "action": action,
                            "changed": False
                        }
                    )
                
                # Open file handle
                handle = win32file.CreateFile(
                    str(file_path),
                    win32con.GENERIC_READ | win32con.GENERIC_WRITE,
                    win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE,
                    None,
                    win32con.OPEN_EXISTING,
                    win32con.FILE_FLAG_BACKUP_SEMANTICS,  # Required for directories
                    None
                )
                
                try:
                    # Set compression state
                    compression_state = 1 if enable else 0
                    win32file.DeviceIoControl(
                        handle,
                        win32con.FSCTL_SET_COMPRESSION,
                        compression_state.to_bytes(2, 'little'),
                        None
                    )
                    
                    action = "enabled" if enable else "disabled"
                    logger.info(f"Compression {action} for {file_path}")
                    
                    return ErrorHandler.create_success_result(
                        message=f"Compression {action}: {file_path}",
                        data={
                            "path": str(file_path),
                            "compression_enabled": enable,
                            "action": action,
                            "changed": True,
                            "previous_state": is_compressed
                        }
                    )
                    
                finally:
                    win32file.CloseHandle(handle)
                    
            except ImportError:
                return ErrorHandler.create_error_result(
                    message="pywin32 is required for compression operations",
                    error_code=ErrorCodes.OPERATION_FAILED
                )
                
        except Exception as e:
            logger.error(f"Error setting compression for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "set compression", path)

    async def set_encryption(
        self,
        path: Union[str, Path],
        enable: bool = True
    ) -> OperationResult:
        """Enable or disable EFS encryption for a file or directory.
        
        Args:
            path: Path to the file or directory
            enable: True to enable encryption, False to disable
            
        Returns:
            OperationResult with encryption operation details
        """
        try:
            file_path = Path(path)
            
            # Check platform
            if os.name != 'nt':
                return ErrorHandler.create_error_result(
                    message="EFS encryption is only supported on Windows",
                    error_code=ErrorCodes.ENCRYPTION_NOT_SUPPORTED,
                    data={"platform": os.name}
                )
            
            # Check if file exists
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path)}
                )
            
            try:
                import win32file
                import win32con
                
                # Get current attributes
                current_attrs = win32file.GetFileAttributes(str(file_path))
                
                # Check if already in desired state
                is_encrypted = bool(current_attrs & win32file.FILE_ATTRIBUTE_ENCRYPTED)
                if is_encrypted == enable:
                    action = "already enabled" if enable else "already disabled"
                    return ErrorHandler.create_success_result(
                        message=f"Encryption {action}: {file_path}",
                        data={
                            "path": str(file_path),
                            "encryption_enabled": enable,
                            "action": action,
                            "changed": False
                        }
                    )
                
                # Use EncryptFile or DecryptFile API
                if enable:
                    success = win32file.EncryptFile(str(file_path))
                    action = "enabled"
                else:
                    success = win32file.DecryptFile(str(file_path), 0)
                    action = "disabled"
                
                if success:
                    logger.info(f"Encryption {action} for {file_path}")
                    
                    return ErrorHandler.create_success_result(
                        message=f"Encryption {action}: {file_path}",
                        data={
                            "path": str(file_path),
                            "encryption_enabled": enable,
                            "action": action,
                            "changed": True,
                            "previous_state": is_encrypted
                        }
                    )
                else:
                    return ErrorHandler.create_error_result(
                        message=f"Failed to {action.replace('ed', '')} encryption for {file_path}",
                        error_code=ErrorCodes.OPERATION_FAILED,
                        data={"path": str(file_path), "enable": enable}
                    )
                    
            except ImportError:
                return ErrorHandler.create_error_result(
                    message="pywin32 is required for encryption operations",
                    error_code=ErrorCodes.OPERATION_FAILED
                )
                
        except Exception as e:
            logger.error(f"Error setting encryption for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "set encryption", path)

    async def get_file_system_info(
        self,
        path: Union[str, Path]
    ) -> OperationResult:
        """Get file system information for a path.
        
        Args:
            path: Path to check file system for
            
        Returns:
            OperationResult with file system information
        """
        try:
            file_path = Path(path)
            
            # Check platform
            if os.name != 'nt':
                return ErrorHandler.create_error_result(
                    message="File system info is only supported on Windows",
                    error_code=ErrorCodes.OPERATION_FAILED,
                    data={"platform": os.name}
                )
            
            # Get the root path (drive)
            if file_path.is_absolute():
                root_path = file_path.anchor
            else:
                root_path = Path.cwd().anchor
            
            try:
                import win32api
                import win32file
                
                # Get volume information
                volume_info = win32api.GetVolumeInformation(root_path)
                volume_name, serial_number, max_component_length, file_system_flags, file_system_name = volume_info
                
                # Get disk space information
                free_bytes, total_bytes = win32api.GetDiskFreeSpaceEx(root_path)[:2]
                used_bytes = total_bytes - free_bytes
                
                # Parse file system flags
                fs_features = self._parse_file_system_flags(file_system_flags)
                
                # Check if path supports compression and encryption
                supports_compression = fs_features.get("supports_compression", False)
                supports_encryption = fs_features.get("supports_encryption", False)
                
                logger.debug(f"Retrieved file system info for {root_path}")
                
                return ErrorHandler.create_success_result(
                    message=f"File system information retrieved: {root_path}",
                    data={
                        "path": str(file_path),
                        "root_path": root_path,
                        "volume_name": volume_name,
                        "file_system": file_system_name,
                        "serial_number": serial_number,
                        "max_component_length": max_component_length,
                        "total_bytes": total_bytes,
                        "free_bytes": free_bytes,
                        "used_bytes": used_bytes,
                        "usage_percent": (used_bytes / total_bytes * 100) if total_bytes > 0 else 0,
                        "supports_compression": supports_compression,
                        "supports_encryption": supports_encryption,
                        "file_system_features": fs_features
                    }
                )
                
            except ImportError:
                return ErrorHandler.create_error_result(
                    message="pywin32 is required for file system operations",
                    error_code=ErrorCodes.OPERATION_FAILED
                )
                
        except Exception as e:
            logger.error(f"Error getting file system info for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "get file system info", path)

    def _parse_file_system_flags(self, flags: int) -> Dict[str, bool]:
        """Parse file system flags into readable features.
        
        Args:
            flags: File system flags bitmask
            
        Returns:
            Dictionary of file system features
        """
        try:
            import win32con
            
            features = {
                "case_sensitive_search": bool(flags & win32con.FS_CASE_SENSITIVE),
                "case_preserved_names": bool(flags & win32con.FS_CASE_IS_PRESERVED),
                "unicode_on_disk": bool(flags & win32con.FS_UNICODE_STORED_ON_DISK),
                "persistent_acls": bool(flags & win32con.FS_PERSISTENT_ACLS),
                "supports_compression": bool(flags & win32con.FS_FILE_COMPRESSION),
                "supports_encryption": bool(flags & win32con.FS_FILE_ENCRYPTION),
                "supports_named_streams": bool(flags & win32con.FS_NAMED_STREAMS),
                "supports_reparse_points": bool(flags & win32con.FS_SUPPORTS_REPARSE_POINTS),
                "supports_sparse_files": bool(flags & win32con.FS_SUPPORTS_SPARSE_FILES),
                "volume_quotas": bool(flags & win32con.FS_VOLUME_QUOTAS),
                "supports_object_ids": bool(flags & win32con.FS_SUPPORTS_OBJECT_IDS),
            }
            
            return features
            
        except ImportError:
            return {"raw_flags": flags}

    async def get_compression_info(
        self,
        path: Union[str, Path]
    ) -> OperationResult:
        """Get detailed compression information for a file or directory.
        
        Args:
            path: Path to check compression for
            
        Returns:
            OperationResult with compression details
        """
        try:
            file_path = Path(path)
            
            # Check platform
            if os.name != 'nt':
                return ErrorHandler.create_error_result(
                    message="Compression info is only supported on Windows",
                    error_code=ErrorCodes.COMPRESSION_NOT_SUPPORTED,
                    data={"platform": os.name}
                )
            
            # Check if file exists
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path)}
                )
            
            try:
                import win32file
                import win32con
                
                # Get file attributes
                attrs = win32file.GetFileAttributes(str(file_path))
                is_compressed = bool(attrs & win32file.FILE_ATTRIBUTE_COMPRESSED)
                
                # Get file system info to check support
                fs_info_result = await self.get_file_system_info(file_path)
                supports_compression = False
                if fs_info_result.success:
                    supports_compression = fs_info_result.data.get("supports_compression", False)
                
                compression_info = {
                    "path": str(file_path),
                    "is_compressed": is_compressed,
                    "supports_compression": supports_compression,
                    "file_system_supports": supports_compression
                }
                
                # Get compression ratio if compressed and it's a file
                if is_compressed and file_path.is_file():
                    try:
                        # Get compressed and uncompressed sizes
                        handle = win32file.CreateFile(
                            str(file_path),
                            win32con.GENERIC_READ,
                            win32con.FILE_SHARE_READ,
                            None,
                            win32con.OPEN_EXISTING,
                            0,
                            None
                        )
                        
                        try:
                            compressed_size = win32file.GetCompressedFileSize(str(file_path))
                            uncompressed_size = win32file.GetFileSize(handle)
                            
                            if uncompressed_size > 0:
                                compression_ratio = (1 - compressed_size / uncompressed_size) * 100
                                space_saved = uncompressed_size - compressed_size
                                
                                compression_info.update({
                                    "compressed_size": compressed_size,
                                    "uncompressed_size": uncompressed_size,
                                    "compression_ratio": compression_ratio,
                                    "space_saved": space_saved
                                })
                                
                        finally:
                            win32file.CloseHandle(handle)
                            
                    except Exception as e:
                        logger.warning(f"Could not get compression details: {e}")
                
                logger.debug(f"Retrieved compression info for {file_path}")
                
                return ErrorHandler.create_success_result(
                    message=f"Compression information retrieved: {file_path}",
                    data=compression_info
                )
                
            except ImportError:
                return ErrorHandler.create_error_result(
                    message="pywin32 is required for compression operations",
                    error_code=ErrorCodes.OPERATION_FAILED
                )
                
        except Exception as e:
            logger.error(f"Error getting compression info for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "get compression info", path)

    async def get_handle_info(
        self,
        path: Union[str, Path]
    ) -> OperationResult:
        """Get low-level file handle information.
        
        Args:
            path: Path to the file or directory
            
        Returns:
            OperationResult with handle information
        """
        try:
            file_path = Path(path)
            
            # Check platform
            if os.name != 'nt':
                return ErrorHandler.create_error_result(
                    message="Handle operations are only supported on Windows",
                    error_code=ErrorCodes.HANDLE_ACCESS_DENIED,
                    data={"platform": os.name}
                )
            
            # Check if file exists
            if not file_path.exists():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path)}
                )
            
            try:
                import win32file
                import win32con
                import win32api
                
                handle_info = {
                    "path": str(file_path),
                    "handles": []
                }
                
                # Try to open the file with different access modes to get handle info
                access_modes = [
                    ("READ", win32con.GENERIC_READ),
                    ("WRITE", win32con.GENERIC_WRITE),
                    ("EXECUTE", win32con.GENERIC_EXECUTE)
                ]
                
                for mode_name, access_mode in access_modes:
                    try:
                        handle = win32file.CreateFile(
                            str(file_path),
                            access_mode,
                            win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE,
                            None,
                            win32con.OPEN_EXISTING,
                            win32con.FILE_FLAG_BACKUP_SEMANTICS if file_path.is_dir() else 0,
                            None
                        )
                        
                        try:
                            # Get file information by handle
                            file_info = win32file.GetFileInformationByHandle(handle)
                            
                            handle_data = {
                                "access_mode": mode_name,
                                "handle_valid": True,
                                "file_attributes": file_info[0],
                                "creation_time": file_info[1],
                                "last_access_time": file_info[2],
                                "last_write_time": file_info[3],
                                "volume_serial_number": file_info[4],
                                "file_size": (file_info[5] << 32) | file_info[6],
                                "number_of_links": file_info[7],
                                "file_index": (file_info[8] << 32) | file_info[9]
                            }
                            
                            handle_info["handles"].append(handle_data)
                            
                        finally:
                            win32file.CloseHandle(handle)
                            
                    except Exception as e:
                        # Access denied or other error for this mode
                        handle_info["handles"].append({
                            "access_mode": mode_name,
                            "handle_valid": False,
                            "error": str(e)
                        })
                
                # Get additional file information
                try:
                    attrs = win32file.GetFileAttributes(str(file_path))
                    handle_info["file_attributes"] = attrs
                    handle_info["attribute_flags"] = self._parse_file_attributes(attrs)
                except Exception as e:
                    handle_info["attribute_error"] = str(e)
                
                logger.debug(f"Retrieved handle info for {file_path}")
                
                return ErrorHandler.create_success_result(
                    message=f"Handle information retrieved: {file_path}",
                    data=handle_info
                )
                
            except ImportError:
                return ErrorHandler.create_error_result(
                    message="pywin32 is required for handle operations",
                    error_code=ErrorCodes.OPERATION_FAILED
                )
                
        except Exception as e:
            logger.error(f"Error getting handle info for {path}: {e}")
            return ErrorHandler.handle_windows_specific_error(e, "get handle info", path)

    def _parse_file_attributes(self, attrs: int) -> Dict[str, bool]:
        """Parse file attributes into readable flags.
        
        Args:
            attrs: File attributes bitmask
            
        Returns:
            Dictionary of attribute flags
        """
        try:
            import win32file
            
            attributes = {
                "readonly": bool(attrs & win32file.FILE_ATTRIBUTE_READONLY),
                "hidden": bool(attrs & win32file.FILE_ATTRIBUTE_HIDDEN),
                "system": bool(attrs & win32file.FILE_ATTRIBUTE_SYSTEM),
                "directory": bool(attrs & win32file.FILE_ATTRIBUTE_DIRECTORY),
                "archive": bool(attrs & win32file.FILE_ATTRIBUTE_ARCHIVE),
                "device": bool(attrs & win32file.FILE_ATTRIBUTE_DEVICE),
                "normal": bool(attrs & win32file.FILE_ATTRIBUTE_NORMAL),
                "temporary": bool(attrs & win32file.FILE_ATTRIBUTE_TEMPORARY),
                "sparse_file": bool(attrs & win32file.FILE_ATTRIBUTE_SPARSE_FILE),
                "reparse_point": bool(attrs & win32file.FILE_ATTRIBUTE_REPARSE_POINT),
                "compressed": bool(attrs & win32file.FILE_ATTRIBUTE_COMPRESSED),
                "offline": bool(attrs & win32file.FILE_ATTRIBUTE_OFFLINE),
                "not_content_indexed": bool(attrs & win32file.FILE_ATTRIBUTE_NOT_CONTENT_INDEXED),
                "encrypted": bool(attrs & win32file.FILE_ATTRIBUTE_ENCRYPTED),
            }
            
            return attributes
            
        except ImportError:
            return {"raw_attributes": attrs}

    async def create_symbolic_link(
        self,
        link_path: Union[str, Path],
        target_path: Union[str, Path],
        target_is_directory: bool = False
    ) -> OperationResult:
        """Create a symbolic link using os.symlink.
        
        Args:
            link_path: Path where the symbolic link will be created
            target_path: Path that the symbolic link will point to
            target_is_directory: True if target is a directory
            
        Returns:
            OperationResult with symbolic link creation details
        """
        try:
            link = Path(link_path)
            target = Path(target_path)
            
            # Validate paths
            is_valid, validation_error = PathValidator.validate_path(link)
            if not is_valid:
                return ErrorHandler.handle_validation_error(
                    validation_error, "link_path", str(link)
                )
            
            # Check if link already exists
            if link.exists() or link.is_symlink():
                return ErrorHandler.create_error_result(
                    message=f"Link path already exists: {link}",
                    error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                    data={"link_path": str(link)}
                )
            
            # Create parent directories if needed
            link.parent.mkdir(parents=True, exist_ok=True)
            
            # Create symbolic link
            try:
                os.symlink(str(target), str(link), target_is_directory=target_is_directory)
                
                logger.info(f"Created symbolic link: {link} -> {target}")
                
                # Verify the link was created
                if link.is_symlink():
                    actual_target = link.readlink()
                    
                    return ErrorHandler.create_success_result(
                        message=f"Symbolic link created: {link} -> {target}",
                        data={
                            "link_path": str(link),
                            "target_path": str(target),
                            "actual_target": str(actual_target),
                            "target_is_directory": target_is_directory,
                            "link_exists": True,
                            "target_exists": target.exists()
                        }
                    )
                else:
                    return ErrorHandler.create_error_result(
                        message=f"Failed to create symbolic link: {link}",
                        error_code=ErrorCodes.OPERATION_FAILED,
                        data={"link_path": str(link), "target_path": str(target)}
                    )
                    
            except OSError as e:
                if "privilege" in str(e).lower() or "required privilege" in str(e).lower():
                    return ErrorHandler.create_error_result(
                        message=f"Insufficient privileges to create symbolic link: {e}",
                        error_code=ErrorCodes.FILE_ACCESS_DENIED,
                        data={
                            "link_path": str(link),
                            "target_path": str(target),
                            "suggestion": "Run as administrator or enable Developer Mode on Windows 10+"
                        }
                    )
                else:
                    raise
                    
        except Exception as e:
            logger.error(f"Error creating symbolic link {link_path} -> {target_path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "create symbolic link", link_path)

    async def create_hard_link(
        self,
        link_path: Union[str, Path],
        target_path: Union[str, Path]
    ) -> OperationResult:
        """Create a hard link using os.link.
        
        Args:
            link_path: Path where the hard link will be created
            target_path: Path to the existing file to link to
            
        Returns:
            OperationResult with hard link creation details
        """
        try:
            link = Path(link_path)
            target = Path(target_path)
            
            # Validate paths
            is_valid, validation_error = PathValidator.validate_path(link)
            if not is_valid:
                return ErrorHandler.handle_validation_error(
                    validation_error, "link_path", str(link)
                )
            
            # Check if target exists and is a file
            if not target.exists():
                return ErrorHandler.create_error_result(
                    message=f"Target file not found: {target}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"target_path": str(target)}
                )
            
            if not target.is_file():
                return ErrorHandler.create_error_result(
                    message=f"Target must be a file (hard links to directories not supported): {target}",
                    error_code=ErrorCodes.INVALID_PATH,
                    data={"target_path": str(target), "is_file": False}
                )
            
            # Check if link already exists
            if link.exists():
                return ErrorHandler.create_error_result(
                    message=f"Link path already exists: {link}",
                    error_code=ErrorCodes.FILE_ALREADY_EXISTS,
                    data={"link_path": str(link)}
                )
            
            # Create parent directories if needed
            link.parent.mkdir(parents=True, exist_ok=True)
            
            # Get target file info before creating link
            target_stat = target.stat()
            original_link_count = target_stat.st_nlink
            
            # Create hard link
            os.link(str(target), str(link))
            
            logger.info(f"Created hard link: {link} -> {target}")
            
            # Verify the link was created
            if link.exists():
                link_stat = link.stat()
                new_link_count = target.stat().st_nlink
                
                return ErrorHandler.create_success_result(
                    message=f"Hard link created: {link} -> {target}",
                    data={
                        "link_path": str(link),
                        "target_path": str(target),
                        "original_link_count": original_link_count,
                        "new_link_count": new_link_count,
                        "same_inode": target_stat.st_ino == link_stat.st_ino,
                        "link_exists": True
                    }
                )
            else:
                return ErrorHandler.create_error_result(
                    message=f"Failed to create hard link: {link}",
                    error_code=ErrorCodes.OPERATION_FAILED,
                    data={"link_path": str(link), "target_path": str(target)}
                )
                
        except Exception as e:
            logger.error(f"Error creating hard link {link_path} -> {target_path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "create hard link", link_path)

    async def get_link_info(
        self,
        path: Union[str, Path]
    ) -> OperationResult:
        """Get information about symbolic or hard links.
        
        Args:
            path: Path to check for link information
            
        Returns:
            OperationResult with link information
        """
        try:
            file_path = Path(path)
            
            # Check if file exists
            if not file_path.exists() and not file_path.is_symlink():
                return ErrorHandler.create_error_result(
                    message=f"File not found: {file_path}",
                    error_code=ErrorCodes.FILE_NOT_FOUND,
                    data={"path": str(file_path)}
                )
            
            link_info = {
                "path": str(file_path),
                "is_symlink": file_path.is_symlink(),
                "is_hardlink": False,
                "link_count": 1,
                "target": None,
                "target_exists": False
            }
            
            # Check for symbolic link
            if file_path.is_symlink():
                try:
                    target = file_path.readlink()
                    link_info["target"] = str(target)
                    link_info["target_exists"] = target.exists()
                    link_info["target_is_absolute"] = target.is_absolute()
                except Exception as e:
                    link_info["symlink_error"] = str(e)
            
            # Check for hard links
            if file_path.exists():
                try:
                    stat_info = file_path.stat()
                    link_info["link_count"] = stat_info.st_nlink
                    link_info["is_hardlink"] = stat_info.st_nlink > 1
                    link_info["inode"] = stat_info.st_ino
                    link_info["device"] = stat_info.st_dev
                except Exception as e:
                    link_info["stat_error"] = str(e)
            
            # Additional Windows-specific link information
            if os.name == 'nt':
                try:
                    import win32file
                    attrs = win32file.GetFileAttributes(str(file_path))
                    link_info["is_reparse_point"] = bool(attrs & win32file.FILE_ATTRIBUTE_REPARSE_POINT)
                except Exception:
                    pass  # Not critical
            
            logger.debug(f"Retrieved link info for {file_path}")
            
            return ErrorHandler.create_success_result(
                message=f"Link information retrieved: {file_path}",
                data=link_info
            )
            
        except Exception as e:
            logger.error(f"Error getting link info for {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "get link info", path)