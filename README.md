# Windows File Operations MCP Server

A Model Context Protocol (MCP) server that provides comprehensive Windows file and directory operations through a unified interface. This tool leverages multiple Python libraries to offer object-oriented file handling, advanced Windows-specific operations, and cross-platform compatibility for file system management tasks.

## Features

- **Basic File Operations**: Create, delete, copy, move, and get metadata for files using pathlib, shutil, and os
- **Advanced Directory Operations**: Manage complex directory structures with recursive operations
- **Windows-Specific Features**: Access Windows ACL permissions, NTFS compression, EFS encryption via pywin32
- **Process Monitoring**: Identify file locks and process relationships using psutil
- **Safe Operations**: Built-in safety mechanisms with validation, confirmation prompts, and rollback capabilities
- **Recycle Bin Support**: Safe file deletion using send2trash

## Libraries Used

- **pathlib**: Object-oriented path handling, touch, unlink, stat, glob operations
- **shutil**: Copy, move, recursive directory tree operations
- **os**: Low-level rename, remove, chmod, utime, link, symlink operations
- **pywin32**: Windows native API access for compression, encryption, ACL, handle-level operations
- **send2trash**: Safe file deletion to recycle bin
- **psutil**: Cross-platform process and file usage monitoring

## Installation

```bash
pip install windows-file-operations-mcp
```

For development:
```bash
pip install -e ".[dev]"
```

## Usage

The MCP server can be started using:
```bash
windows-file-mcp
```

## Available Tools

### File Operations
- `file_create` - Create files with pathlib
- `file_delete` - Delete files (permanent or recycle bin)
- `file_copy` - Copy files with metadata options
- `file_move` - Move/rename files
- `file_info` - Get comprehensive file metadata
- `file_touch` - Update file timestamps

### Directory Operations
- `dir_create` - Create directories with parent options
- `dir_delete` - Recursive directory deletion
- `dir_copy` - Copy directory trees
- `dir_list` - List directory contents with patterns
- `dir_tree` - Generate directory tree structure

### Windows Specific Operations
- `win_acl_get` - Read Windows ACL permissions
- `win_acl_set` - Modify Windows ACL permissions
- `win_compress` - Enable/disable NTFS compression
- `win_encrypt` - Enable/disable EFS encryption
- `win_handle_info` - Get low-level file handle information

### Process Monitoring
- `proc_file_locks` - Find processes locking files
- `proc_file_usage` - Analyze process file usage
- `sys_disk_usage` - Get disk space information

## Development

### Running Tests
```bash
pytest
```

### Code Formatting
```bash
black .
isort .
```

### Type Checking
```bash
mypy windows_file_operations_mcp
```

## License

MIT License - see LICENSE file for details.