# Error Codes Reference

This document provides a comprehensive reference for all error codes used by the Windows File Operations MCP Server.

## General Errors

### UNKNOWN_ERROR
- **Description**: An unexpected error occurred
- **Typical Causes**: Unhandled exceptions, system failures
- **Suggested Actions**: Check logs for details, report if persistent

### INVALID_ARGUMENTS
- **Description**: Invalid or missing required arguments
- **Typical Causes**: Missing required parameters, invalid parameter types
- **Suggested Actions**: Check parameter requirements, validate input data

### OPERATION_FAILED
- **Description**: The requested operation failed to complete
- **Typical Causes**: System limitations, resource constraints
- **Suggested Actions**: Check system resources, retry operation

## File System Errors

### FILE_NOT_FOUND
- **Description**: The specified file does not exist
- **Typical Causes**: Incorrect path, file was deleted, typo in filename
- **Suggested Actions**: Verify file path, check if file was moved or deleted

### FILE_ACCESS_DENIED
- **Description**: Insufficient permissions to access the file
- **Typical Causes**: Lack of read/write permissions, file in use by another process
- **Suggested Actions**: Run as administrator, check file permissions, close other applications

### FILE_ALREADY_EXISTS
- **Description**: The target file already exists
- **Typical Causes**: Attempting to create file that exists without overwrite flag
- **Suggested Actions**: Use overwrite option, choose different filename, delete existing file

### DIRECTORY_NOT_FOUND
- **Description**: The specified directory does not exist
- **Typical Causes**: Incorrect path, directory was deleted
- **Suggested Actions**: Verify directory path, create parent directories

### DIRECTORY_NOT_EMPTY
- **Description**: Cannot delete non-empty directory without recursive flag
- **Typical Causes**: Attempting to delete directory containing files without recursive option
- **Suggested Actions**: Use recursive deletion, empty directory first, check directory contents

### INVALID_PATH
- **Description**: The provided path is invalid or malformed
- **Typical Causes**: Invalid characters, reserved names, path too long
- **Suggested Actions**: Use valid path format, avoid reserved names, shorten path length

### PATH_TOO_LONG
- **Description**: The path exceeds maximum length (260 characters on Windows)
- **Typical Causes**: Very deep directory structures, long filenames
- **Suggested Actions**: Shorten path, use shorter directory names, enable long path support

### DISK_FULL
- **Description**: Insufficient disk space to complete operation
- **Typical Causes**: Target disk is full or nearly full
- **Suggested Actions**: Free up disk space, choose different destination, clean temporary files

## Windows-Specific Errors

### ACL_ACCESS_DENIED
- **Description**: Access denied when modifying Windows ACL permissions
- **Typical Causes**: Insufficient privileges, system file protection
- **Suggested Actions**: Run as administrator, check user permissions, verify file ownership

### COMPRESSION_NOT_SUPPORTED
- **Description**: NTFS compression is not supported on this file system
- **Typical Causes**: Non-NTFS file system, compression disabled
- **Suggested Actions**: Use NTFS file system, check file system capabilities

### ENCRYPTION_NOT_SUPPORTED
- **Description**: EFS encryption is not supported on this file system
- **Typical Causes**: Non-NTFS file system, EFS disabled, home edition of Windows
- **Suggested Actions**: Use NTFS file system, enable EFS, upgrade Windows edition

### HANDLE_ACCESS_DENIED
- **Description**: Access denied when accessing low-level file handles
- **Typical Causes**: Insufficient privileges, system file protection
- **Suggested Actions**: Run as administrator, check file permissions

## Process Errors

### PROCESS_NOT_FOUND
- **Description**: The specified process does not exist
- **Typical Causes**: Process terminated, incorrect PID
- **Suggested Actions**: Verify process ID, check if process is still running

### PROCESS_ACCESS_DENIED
- **Description**: Access denied when accessing process information
- **Typical Causes**: Insufficient privileges, system process protection
- **Suggested Actions**: Run as administrator, check user permissions

### FILE_LOCKED
- **Description**: File is locked by another process
- **Typical Causes**: File open in another application, system file in use
- **Suggested Actions**: Close other applications, wait for process to release file, use force option

## Safety Errors

### SAFETY_CHECK_FAILED
- **Description**: Operation blocked by safety checks
- **Typical Causes**: Protected system file, dangerous operation
- **Suggested Actions**: Review operation parameters, use force flag if intentional, check safety settings

### SYSTEM_FILE_PROTECTED
- **Description**: Operation blocked because target is a protected system file
- **Typical Causes**: Attempting to modify critical system files
- **Suggested Actions**: Verify target file, use allowed paths, disable strict mode if necessary

### DESTRUCTIVE_OPERATION_BLOCKED
- **Description**: Destructive operation requires explicit confirmation
- **Typical Causes**: Attempting destructive operation without confirmation in strict mode
- **Suggested Actions**: Add confirm=true parameter, review operation impact

## Tool Errors

### TOOL_NOT_FOUND
- **Description**: The requested MCP tool is not registered
- **Typical Causes**: Typo in tool name, tool not implemented
- **Suggested Actions**: Check available tools with --list-tools, verify tool name spelling

### TOOL_EXECUTION_ERROR
- **Description**: Error occurred during tool execution
- **Typical Causes**: Internal tool error, invalid state
- **Suggested Actions**: Check tool parameters, review logs for details, report if persistent

## Error Response Format

All errors follow a consistent response format:

```json
{
  "success": false,
  "message": "Human-readable error message",
  "error_code": "ERROR_CODE_CONSTANT",
  "data": {
    "additional": "error details",
    "suggestions": ["list", "of", "suggested", "actions"]
  },
  "warnings": ["optional", "warning", "messages"]
}
```

## Troubleshooting Guide

### Common Issues

1. **Permission Errors**
   - Run as administrator
   - Check file/directory permissions
   - Ensure user has necessary privileges

2. **Path Issues**
   - Use absolute paths when possible
   - Avoid special characters in filenames
   - Check path length limits

3. **File Lock Issues**
   - Close applications using the file
   - Use process monitoring tools to identify locks
   - Wait for processes to release files

4. **Windows-Specific Issues**
   - Ensure pywin32 is installed
   - Check Windows version compatibility
   - Verify file system type (NTFS for advanced features)

### Getting Help

1. Use `--validate-config` to check server configuration
2. Use `--list-tools` to see available tools
3. Use `--tool-info <tool_name>` for detailed tool information
4. Check log files for detailed error information
5. Run health check script: `python check_server.py`

### Log Analysis

Error logs contain structured information:
- **Timestamp**: When the error occurred
- **Module**: Which module generated the error
- **Function**: Which function was executing
- **Error Type**: Type of exception
- **Context**: Additional context information

Use JSON log format for automated analysis and monitoring.