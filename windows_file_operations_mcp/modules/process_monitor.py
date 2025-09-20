"""Process monitoring module using psutil."""

import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import psutil

from ..models.data_models import OperationResult, ProcessLockInfo, DiskUsageInfo, ErrorCodes
from ..utils.error_handling import ErrorHandler
from ..utils.path_utils import PathValidator

logger = logging.getLogger(__name__)


class ProcessMonitorModule:
    """Handles process and file usage monitoring using psutil."""

    def __init__(self) -> None:
        """Initialize the process monitor module."""
        self._check_psutil_availability()
        logger.info("Process monitor module initialized")

    def _check_psutil_availability(self) -> None:
        """Check if psutil is available."""
        try:
            psutil.version_info
            logger.debug("psutil is available")
        except Exception as e:
            logger.warning(f"psutil may not be properly installed: {e}")

    async def find_file_locks(
        self,
        path: Union[str, Path],
        include_descendants: bool = True
    ) -> OperationResult:
        """Find processes holding file locks using psutil.
        
        Args:
            path: Path to check for locks
            include_descendants: Include child processes in search
            
        Returns:
            OperationResult with process lock information
        """
        try:
            file_path = Path(path)
            
            # Validate path
            is_valid, validation_error = PathValidator.validate_path(file_path)
            if not is_valid:
                return ErrorHandler.handle_validation_error(
                    validation_error, "path", str(file_path)
                )
            
            # Normalize path for comparison
            try:
                normalized_path = str(file_path.resolve())
            except Exception:
                normalized_path = str(file_path.absolute())
            
            locks = []
            checked_processes = 0
            errors = []
            
            # Iterate through all processes
            for proc in psutil.process_iter(['pid', 'name', 'username']):
                try:
                    checked_processes += 1
                    
                    # Get process info
                    proc_info = proc.info
                    pid = proc_info['pid']
                    name = proc_info['name'] or f"Process_{pid}"
                    username = proc_info['username'] or "Unknown"
                    
                    # Check open files
                    try:
                        open_files = proc.open_files()
                        for file_info in open_files:
                            file_path_str = file_info.path
                            
                            # Check if this file matches our target
                            if self._path_matches(file_path_str, normalized_path, include_descendants):
                                lock_info = ProcessLockInfo(
                                    pid=pid,
                                    process_name=name,
                                    file_path=file_path_str,
                                    lock_type=self._determine_lock_type(file_info),
                                    user=username
                                )
                                locks.append(lock_info)
                                
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        # Can't access this process's files
                        continue
                    except Exception as e:
                        errors.append(f"Error checking process {pid} ({name}): {str(e)}")
                        continue
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    # Process disappeared or access denied
                    continue
                except Exception as e:
                    errors.append(f"Error processing process: {str(e)}")
                    continue
            
            # Remove duplicates based on pid and file_path
            unique_locks = []
            seen = set()
            for lock in locks:
                key = (lock.pid, lock.file_path)
                if key not in seen:
                    seen.add(key)
                    unique_locks.append(lock)
            
            logger.debug(f"Found {len(unique_locks)} file locks for {normalized_path}")
            
            return ErrorHandler.create_success_result(
                message=f"File lock scan completed: {normalized_path}",
                data={
                    "path": normalized_path,
                    "include_descendants": include_descendants,
                    "locks_found": len(unique_locks),
                    "processes_checked": checked_processes,
                    "locks": [lock.to_dict() for lock in unique_locks],
                    "errors": errors,
                    "scan_summary": {
                        "total_locks": len(unique_locks),
                        "unique_processes": len(set(lock.pid for lock in unique_locks)),
                        "unique_users": len(set(lock.user for lock in unique_locks))
                    }
                }
            )
            
        except Exception as e:
            logger.error(f"Error finding file locks for {path}: {e}")
            return ErrorHandler.handle_file_system_error(e, "find file locks", path)

    def _path_matches(
        self, 
        file_path: str, 
        target_path: str, 
        include_descendants: bool
    ) -> bool:
        """Check if a file path matches the target path.
        
        Args:
            file_path: Path from process open files
            target_path: Target path to match against
            include_descendants: Include files in subdirectories
            
        Returns:
            True if paths match
        """
        try:
            # Normalize paths for comparison
            file_path_norm = os.path.normpath(file_path).lower()
            target_path_norm = os.path.normpath(target_path).lower()
            
            # Exact match
            if file_path_norm == target_path_norm:
                return True
            
            # If including descendants, check if file is under target directory
            if include_descendants:
                target_dir = target_path_norm
                if not target_dir.endswith(os.sep):
                    target_dir += os.sep
                
                if file_path_norm.startswith(target_dir):
                    return True
            
            return False
            
        except Exception:
            # If normalization fails, try simple string comparison
            return file_path.lower() == target_path.lower()

    def _determine_lock_type(self, file_info) -> str:
        """Determine the type of file lock.
        
        Args:
            file_info: psutil open file info
            
        Returns:
            Lock type description
        """
        # psutil doesn't provide detailed lock type info on all platforms
        # This is a simplified implementation
        try:
            if hasattr(file_info, 'mode'):
                mode = file_info.mode
                if 'w' in mode or 'a' in mode:
                    return "write"
                elif 'r' in mode:
                    return "read"
                else:
                    return "unknown"
            else:
                return "open"
        except Exception:
            return "unknown"

    async def get_process_file_usage(
        self,
        pid: int,
        include_memory_maps: bool = False
    ) -> OperationResult:
        """Get file usage information for a specific process.
        
        Args:
            pid: Process ID to analyze
            include_memory_maps: Include memory-mapped files
            
        Returns:
            OperationResult with process file usage details
        """
        try:
            # Check if process exists
            if not psutil.pid_exists(pid):
                return ErrorHandler.create_error_result(
                    message=f"Process not found: {pid}",
                    error_code=ErrorCodes.PROCESS_NOT_FOUND,
                    data={"pid": pid}
                )
            
            try:
                proc = psutil.Process(pid)
                
                # Get basic process info
                proc_info = {
                    "pid": pid,
                    "name": proc.name(),
                    "status": proc.status(),
                    "create_time": proc.create_time(),
                    "username": None,
                    "cmdline": [],
                    "cwd": None
                }
                
                # Get additional info (may fail due to permissions)
                try:
                    proc_info["username"] = proc.username()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    pass
                
                try:
                    proc_info["cmdline"] = proc.cmdline()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    pass
                
                try:
                    proc_info["cwd"] = proc.cwd()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    pass
                
                # Get open files
                open_files = []
                try:
                    for file_info in proc.open_files():
                        file_data = {
                            "path": file_info.path,
                            "fd": file_info.fd,
                            "position": getattr(file_info, 'position', None),
                            "mode": getattr(file_info, 'mode', None),
                            "flags": getattr(file_info, 'flags', None)
                        }
                        
                        # Get additional file info
                        try:
                            file_path = Path(file_info.path)
                            if file_path.exists():
                                stat_info = file_path.stat()
                                file_data.update({
                                    "size": stat_info.st_size,
                                    "modified": stat_info.st_mtime,
                                    "is_directory": file_path.is_dir()
                                })
                        except Exception:
                            pass
                        
                        open_files.append(file_data)
                        
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    open_files = []
                
                # Get memory maps if requested
                memory_maps = []
                if include_memory_maps:
                    try:
                        for mmap in proc.memory_maps():
                            mmap_data = {
                                "path": mmap.path,
                                "rss": mmap.rss,
                                "size": mmap.size,
                                "pss": getattr(mmap, 'pss', None),
                                "shared_clean": getattr(mmap, 'shared_clean', None),
                                "shared_dirty": getattr(mmap, 'shared_dirty', None),
                                "private_clean": getattr(mmap, 'private_clean', None),
                                "private_dirty": getattr(mmap, 'private_dirty', None),
                                "referenced": getattr(mmap, 'referenced', None),
                                "anonymous": getattr(mmap, 'anonymous', None),
                                "swap": getattr(mmap, 'swap', None)
                            }
                            memory_maps.append(mmap_data)
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        pass
                
                # Calculate statistics
                stats = {
                    "total_open_files": len(open_files),
                    "total_memory_maps": len(memory_maps),
                    "unique_paths": len(set(f["path"] for f in open_files if f["path"])),
                    "total_file_size": sum(f.get("size", 0) for f in open_files if f.get("size")),
                    "file_types": {}
                }
                
                # Analyze file types
                for file_data in open_files:
                    try:
                        path = Path(file_data["path"])
                        ext = path.suffix.lower() or "no_extension"
                        stats["file_types"][ext] = stats["file_types"].get(ext, 0) + 1
                    except Exception:
                        continue
                
                logger.debug(f"Retrieved file usage for process {pid}")
                
                return ErrorHandler.create_success_result(
                    message=f"Process file usage retrieved: {pid}",
                    data={
                        "process_info": proc_info,
                        "open_files": open_files,
                        "memory_maps": memory_maps,
                        "statistics": stats,
                        "include_memory_maps": include_memory_maps
                    }
                )
                
            except psutil.NoSuchProcess:
                return ErrorHandler.create_error_result(
                    message=f"Process no longer exists: {pid}",
                    error_code=ErrorCodes.PROCESS_NOT_FOUND,
                    data={"pid": pid}
                )
            except psutil.AccessDenied:
                return ErrorHandler.create_error_result(
                    message=f"Access denied to process: {pid}",
                    error_code=ErrorCodes.PROCESS_ACCESS_DENIED,
                    data={"pid": pid, "suggestion": "Run as administrator for full access"}
                )
                
        except Exception as e:
            logger.error(f"Error getting process file usage for {pid}: {e}")
            return ErrorHandler.create_error_result(
                message=f"Error analyzing process {pid}: {str(e)}",
                error_code=ErrorCodes.OPERATION_FAILED,
                data={"pid": pid, "error": str(e)}
            )

    async def get_system_file_usage(
        self,
        top_processes: int = 10
    ) -> OperationResult:
        """Get system-wide file usage statistics.
        
        Args:
            top_processes: Number of top processes to include
            
        Returns:
            OperationResult with system file usage statistics
        """
        try:
            start_time = time.time()
            
            system_stats = {
                "scan_time": start_time,
                "total_processes": 0,
                "accessible_processes": 0,
                "total_open_files": 0,
                "top_processes": [],
                "file_type_distribution": {},
                "most_accessed_paths": {},
                "errors": []
            }
            
            process_file_counts = []
            
            # Scan all processes
            for proc in psutil.process_iter(['pid', 'name', 'username']):
                try:
                    system_stats["total_processes"] += 1
                    
                    proc_info = proc.info
                    pid = proc_info['pid']
                    name = proc_info['name'] or f"Process_{pid}"
                    username = proc_info['username'] or "Unknown"
                    
                    # Count open files for this process
                    try:
                        open_files = proc.open_files()
                        file_count = len(open_files)
                        
                        if file_count > 0:
                            system_stats["accessible_processes"] += 1
                            system_stats["total_open_files"] += file_count
                            
                            process_file_counts.append({
                                "pid": pid,
                                "name": name,
                                "username": username,
                                "file_count": file_count,
                                "files": [f.path for f in open_files[:5]]  # Sample of files
                            })
                            
                            # Analyze file types and paths
                            for file_info in open_files:
                                try:
                                    path = Path(file_info.path)
                                    
                                    # File type distribution
                                    ext = path.suffix.lower() or "no_extension"
                                    system_stats["file_type_distribution"][ext] = \
                                        system_stats["file_type_distribution"].get(ext, 0) + 1
                                    
                                    # Most accessed paths (directories)
                                    parent_dir = str(path.parent)
                                    system_stats["most_accessed_paths"][parent_dir] = \
                                        system_stats["most_accessed_paths"].get(parent_dir, 0) + 1
                                        
                                except Exception:
                                    continue
                                    
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        continue
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                except Exception as e:
                    system_stats["errors"].append(f"Error processing process: {str(e)}")
                    continue
            
            # Sort and get top processes by file count
            process_file_counts.sort(key=lambda x: x["file_count"], reverse=True)
            system_stats["top_processes"] = process_file_counts[:top_processes]
            
            # Sort file type distribution
            system_stats["file_type_distribution"] = dict(
                sorted(system_stats["file_type_distribution"].items(), 
                       key=lambda x: x[1], reverse=True)
            )
            
            # Sort most accessed paths
            system_stats["most_accessed_paths"] = dict(
                sorted(system_stats["most_accessed_paths"].items(), 
                       key=lambda x: x[1], reverse=True)
            )
            
            scan_duration = time.time() - start_time
            system_stats["scan_duration"] = scan_duration
            
            logger.debug(f"System file usage scan completed in {scan_duration:.2f}s")
            
            return ErrorHandler.create_success_result(
                message="System file usage statistics retrieved",
                data=system_stats
            )
            
        except Exception as e:
            logger.error(f"Error getting system file usage: {e}")
            return ErrorHandler.create_error_result(
                message=f"Error analyzing system file usage: {str(e)}",
                error_code=ErrorCodes.OPERATION_FAILED,
                data={"error": str(e)}
            )

    async def get_disk_usage(
        self,
        path: Union[str, Path] = None
    ) -> OperationResult:
        """Get disk usage statistics using psutil.
        
        Args:
            path: Path to check disk usage for (defaults to current directory)
            
        Returns:
            OperationResult with disk usage information
        """
        try:
            if path is None:
                path = Path.cwd()
            else:
                path = Path(path)
            
            # Get the root path (mount point)
            if path.is_absolute():
                root_path = path.anchor if os.name == 'nt' else '/'
            else:
                root_path = Path.cwd().anchor if os.name == 'nt' else '/'
            
            # Get disk usage
            usage = psutil.disk_usage(root_path)
            
            # Create disk usage info
            disk_info = DiskUsageInfo(
                path=root_path,
                total=usage.total,
                used=usage.used,
                free=usage.free,
                percent=(usage.used / usage.total * 100) if usage.total > 0 else 0
            )
            
            # Get additional disk information
            additional_info = {
                "original_path": str(path),
                "mount_point": root_path,
                "total_formatted": self._format_bytes(usage.total),
                "used_formatted": self._format_bytes(usage.used),
                "free_formatted": self._format_bytes(usage.free),
                "usage_level": self._get_usage_level(disk_info.percent)
            }
            
            # Get disk partitions if available
            partitions = []
            try:
                for partition in psutil.disk_partitions():
                    if partition.mountpoint == root_path:
                        partition_info = {
                            "device": partition.device,
                            "mountpoint": partition.mountpoint,
                            "fstype": partition.fstype,
                            "opts": partition.opts
                        }
                        partitions.append(partition_info)
                        break
            except Exception as e:
                additional_info["partition_error"] = str(e)
            
            additional_info["partitions"] = partitions
            
            logger.debug(f"Retrieved disk usage for {root_path}")
            
            return ErrorHandler.create_success_result(
                message=f"Disk usage retrieved: {root_path}",
                data={
                    "disk_usage": disk_info.to_dict(),
                    "additional_info": additional_info
                }
            )
            
        except Exception as e:
            logger.error(f"Error getting disk usage for {path}: {e}")
            return ErrorHandler.create_error_result(
                message=f"Error getting disk usage: {str(e)}",
                error_code=ErrorCodes.OPERATION_FAILED,
                data={"path": str(path) if path else None, "error": str(e)}
            )

    def _format_bytes(self, bytes_value: int) -> str:
        """Format bytes in human-readable format.
        
        Args:
            bytes_value: Size in bytes
            
        Returns:
            Formatted size string
        """
        if bytes_value == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB", "PB"]
        i = 0
        size = float(bytes_value)
        
        while size >= 1024.0 and i < len(size_names) - 1:
            size /= 1024.0
            i += 1
        
        return f"{size:.1f} {size_names[i]}"

    def _get_usage_level(self, percent: float) -> str:
        """Get usage level description.
        
        Args:
            percent: Usage percentage
            
        Returns:
            Usage level description
        """
        if percent < 50:
            return "low"
        elif percent < 80:
            return "medium"
        elif percent < 95:
            return "high"
        else:
            return "critical"

    async def get_system_performance(self) -> OperationResult:
        """Get system performance metrics.
        
        Returns:
            OperationResult with system performance information
        """
        try:
            performance_data = {
                "timestamp": time.time(),
                "cpu": {},
                "memory": {},
                "disk": {},
                "network": {},
                "processes": {}
            }
            
            # CPU information
            try:
                performance_data["cpu"] = {
                    "usage_percent": psutil.cpu_percent(interval=1),
                    "count_logical": psutil.cpu_count(logical=True),
                    "count_physical": psutil.cpu_count(logical=False),
                    "freq_current": psutil.cpu_freq().current if psutil.cpu_freq() else None,
                    "freq_min": psutil.cpu_freq().min if psutil.cpu_freq() else None,
                    "freq_max": psutil.cpu_freq().max if psutil.cpu_freq() else None,
                    "load_avg": psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
                }
            except Exception as e:
                performance_data["cpu"]["error"] = str(e)
            
            # Memory information
            try:
                memory = psutil.virtual_memory()
                swap = psutil.swap_memory()
                
                performance_data["memory"] = {
                    "total": memory.total,
                    "available": memory.available,
                    "used": memory.used,
                    "free": memory.free,
                    "percent": memory.percent,
                    "total_formatted": self._format_bytes(memory.total),
                    "available_formatted": self._format_bytes(memory.available),
                    "used_formatted": self._format_bytes(memory.used),
                    "swap_total": swap.total,
                    "swap_used": swap.used,
                    "swap_free": swap.free,
                    "swap_percent": swap.percent
                }
            except Exception as e:
                performance_data["memory"]["error"] = str(e)
            
            # Disk I/O information
            try:
                disk_io = psutil.disk_io_counters()
                if disk_io:
                    performance_data["disk"] = {
                        "read_count": disk_io.read_count,
                        "write_count": disk_io.write_count,
                        "read_bytes": disk_io.read_bytes,
                        "write_bytes": disk_io.write_bytes,
                        "read_time": disk_io.read_time,
                        "write_time": disk_io.write_time,
                        "read_bytes_formatted": self._format_bytes(disk_io.read_bytes),
                        "write_bytes_formatted": self._format_bytes(disk_io.write_bytes)
                    }
            except Exception as e:
                performance_data["disk"]["error"] = str(e)
            
            # Network I/O information
            try:
                net_io = psutil.net_io_counters()
                if net_io:
                    performance_data["network"] = {
                        "bytes_sent": net_io.bytes_sent,
                        "bytes_recv": net_io.bytes_recv,
                        "packets_sent": net_io.packets_sent,
                        "packets_recv": net_io.packets_recv,
                        "errin": net_io.errin,
                        "errout": net_io.errout,
                        "dropin": net_io.dropin,
                        "dropout": net_io.dropout,
                        "bytes_sent_formatted": self._format_bytes(net_io.bytes_sent),
                        "bytes_recv_formatted": self._format_bytes(net_io.bytes_recv)
                    }
            except Exception as e:
                performance_data["network"]["error"] = str(e)
            
            # Process information
            try:
                process_count = len(psutil.pids())
                running_processes = len([p for p in psutil.process_iter() 
                                       if p.status() == psutil.STATUS_RUNNING])
                
                performance_data["processes"] = {
                    "total_count": process_count,
                    "running_count": running_processes,
                    "sleeping_count": process_count - running_processes
                }
            except Exception as e:
                performance_data["processes"]["error"] = str(e)
            
            logger.debug("Retrieved system performance metrics")
            
            return ErrorHandler.create_success_result(
                message="System performance metrics retrieved",
                data=performance_data
            )
            
        except Exception as e:
            logger.error(f"Error getting system performance: {e}")
            return ErrorHandler.create_error_result(
                message=f"Error getting system performance: {str(e)}",
                error_code=ErrorCodes.OPERATION_FAILED,
                data={"error": str(e)}
            )

    async def find_resource_conflicts(
        self,
        path: Union[str, Path],
        check_disk_space: bool = True,
        check_file_locks: bool = True,
        min_free_space_mb: int = 100
    ) -> OperationResult:
        """Find potential resource conflicts for file operations.
        
        Args:
            path: Path to check for conflicts
            check_disk_space: Check available disk space
            check_file_locks: Check for file locks
            min_free_space_mb: Minimum free space required in MB
            
        Returns:
            OperationResult with conflict analysis
        """
        try:
            file_path = Path(path)
            
            conflicts = {
                "path": str(file_path),
                "conflicts_found": [],
                "warnings": [],
                "recommendations": [],
                "checks_performed": {
                    "disk_space": check_disk_space,
                    "file_locks": check_file_locks
                }
            }
            
            # Check disk space
            if check_disk_space:
                try:
                    disk_result = await self.get_disk_usage(file_path)
                    if disk_result.success:
                        disk_data = disk_result.data["disk_usage"]
                        free_mb = disk_data["free"] / (1024 * 1024)
                        
                        if free_mb < min_free_space_mb:
                            conflicts["conflicts_found"].append({
                                "type": "low_disk_space",
                                "severity": "high" if free_mb < 10 else "medium",
                                "description": f"Low disk space: {free_mb:.1f} MB available",
                                "free_space_mb": free_mb,
                                "required_mb": min_free_space_mb
                            })
                            
                            conflicts["recommendations"].append(
                                "Free up disk space before performing large file operations"
                            )
                        
                        if disk_data["percent"] > 95:
                            conflicts["warnings"].append(
                                f"Disk usage is critical: {disk_data['percent']:.1f}%"
                            )
                            
                except Exception as e:
                    conflicts["warnings"].append(f"Could not check disk space: {str(e)}")
            
            # Check file locks
            if check_file_locks:
                try:
                    locks_result = await self.find_file_locks(file_path)
                    if locks_result.success and locks_result.data["locks_found"] > 0:
                        locks = locks_result.data["locks"]
                        
                        conflicts["conflicts_found"].append({
                            "type": "file_locks",
                            "severity": "high",
                            "description": f"File is locked by {len(locks)} process(es)",
                            "lock_count": len(locks),
                            "processes": [
                                {
                                    "pid": lock["pid"],
                                    "name": lock["process_name"],
                                    "user": lock["user"]
                                }
                                for lock in locks
                            ]
                        })
                        
                        conflicts["recommendations"].extend([
                            "Close applications that are using the file",
                            "Consider using force options if available",
                            "Wait for processes to release the file"
                        ])
                        
                except Exception as e:
                    conflicts["warnings"].append(f"Could not check file locks: {str(e)}")
            
            # Additional system checks
            try:
                perf_result = await self.get_system_performance()
                if perf_result.success:
                    perf_data = perf_result.data
                    
                    # Check memory usage
                    if "memory" in perf_data and "percent" in perf_data["memory"]:
                        memory_percent = perf_data["memory"]["percent"]
                        if memory_percent > 90:
                            conflicts["warnings"].append(
                                f"High memory usage: {memory_percent:.1f}%"
                            )
                            conflicts["recommendations"].append(
                                "Consider closing unnecessary applications"
                            )
                    
                    # Check CPU usage
                    if "cpu" in perf_data and "usage_percent" in perf_data["cpu"]:
                        cpu_percent = perf_data["cpu"]["usage_percent"]
                        if cpu_percent > 90:
                            conflicts["warnings"].append(
                                f"High CPU usage: {cpu_percent:.1f}%"
                            )
                            
            except Exception as e:
                conflicts["warnings"].append(f"Could not check system performance: {str(e)}")
            
            # Summary
            conflicts["summary"] = {
                "total_conflicts": len(conflicts["conflicts_found"]),
                "total_warnings": len(conflicts["warnings"]),
                "has_critical_issues": any(
                    c.get("severity") == "high" for c in conflicts["conflicts_found"]
                ),
                "safe_to_proceed": len(conflicts["conflicts_found"]) == 0
            }
            
            logger.debug(f"Resource conflict analysis completed for {file_path}")
            
            return ErrorHandler.create_success_result(
                message=f"Resource conflict analysis completed: {file_path}",
                data=conflicts
            )
            
        except Exception as e:
            logger.error(f"Error finding resource conflicts for {path}: {e}")
            return ErrorHandler.create_error_result(
                message=f"Error analyzing resource conflicts: {str(e)}",
                error_code=ErrorCodes.OPERATION_FAILED,
                data={"path": str(path), "error": str(e)}
            )