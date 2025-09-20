# Windows File Operations MCP Server

一个功能强大的Windows文件系统操作MCP服务器，提供统一的接口来执行复杂的文件和目录操作，支持Windows特有的高级功能如ACL权限管理、NTFS压缩和EFS加密。

## ✨ 主要特性

### 🔧 核心功能
- **完整的文件操作**: 创建、删除（回收站安全删除）、复制、移动、获取详细信息
- **目录管理**: 创建目录树、递归删除、目录结构展示
- **Windows深度集成**: ACL权限管理、NTFS压缩控制、EFS加密支持
- **进程监控**: 文件锁检测、进程文件使用分析
- **系统监控**: 磁盘空间查询、性能监控

### 🛡️ 安全特性
- **多层安全保护**: 路径验证、操作权限检查、系统文件保护
- **智能安全管理器**: 可配置的安全策略、操作确认机制
- **严格模式**: 生产环境的额外安全保障
- **批量操作验证**: 大规模操作的安全预检

### 🌐 Web界面
- **现代化Web界面**: 基于FastAPI和现代前端技术
- **实时通信**: WebSocket支持的实时操作状态更新
- **直观操作**: 图形化的文件管理界面
- **系统监控**: 实时系统状态和性能监控

### ⚡ 高性能
- **异步操作**: 支持大文件的异步处理和进度跟踪
- **并发控制**: 可配置的并发限制和资源管理
- **块传输**: 优化的文件传输机制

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

### Async Operations
- `async_file_create` - Asynchronous file creation with progress tracking
- `async_file_copy` - Asynchronous file copying for large files
- `async_file_delete` - Asynchronous file deletion
- `async_file_hash` - Asynchronous hash computation
- `async_operation_status` - Get status of async operations
- `async_operation_cancel` - Cancel running async operations
- `async_list_operations` - List all active async operations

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