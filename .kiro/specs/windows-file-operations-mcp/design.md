# Design Document

## Overview

The Windows File Operations MCP tool will be implemented as a Python-based MCP server that provides a comprehensive interface for file and directory operations on Windows systems. The tool will expose multiple MCP tools through a single server, each wrapping specific functionality from pathlib, shutil, os, pywin32, send2trash, and psutil libraries.

The design follows the MCP protocol specification, providing JSON-RPC based communication with structured tool definitions, parameter validation, and comprehensive error handling.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    A[MCP Client] -->|JSON-RPC| B[MCP Server]
    B --> C[Tool Router]
    C --> D[File Operations Module]
    C --> E[Directory Operations Module]
    C --> F[Windows Specific Module]
    C --> G[Process Monitor Module]
    C --> H[Safety & Validation Module]
    
    D --> I[pathlib]
    D --> J[shutil]
    D --> K[os]
    E --> I
    E --> J
    F --> L[pywin32]
    G --> M[psutil]
    H --> N[send2trash]
```

### Module Structure

- **MCP Server Core**: Handles protocol communication and tool registration
- **Tool Router**: Dispatches requests to appropriate operation modules
- **Operation Modules**: Specialized modules for different types of operations
- **Safety Layer**: Cross-cutting validation and safety checks
- **Library Adapters**: Thin wrappers around external libraries

## Components and Interfaces

### 1. MCP Server Implementation

```python
class WindowsFileOperationsMCPServer:
    """Main MCP server class implementing the protocol"""
    
    def __init__(self):
        self.tools = self._register_tools()
        self.safety_manager = SafetyManager()
    
    async def handle_call_tool(self, request: CallToolRequest) -> CallToolResult:
        """Handle tool execution requests"""
        pass
    
    async def handle_list_tools(self) -> ListToolsResult:
        """Return available tools"""
        pass
```

### 2. Tool Definitions

#### File Operations Tools
- `file_create` - Create files with pathlib
- `file_delete` - Delete files (permanent or recycle bin)
- `file_copy` - Copy files with metadata options
- `file_move` - Move/rename files
- `file_info` - Get comprehensive file metadata
- `file_touch` - Update file timestamps

#### Directory Operations Tools
- `dir_create` - Create directories with parent options
- `dir_delete` - Recursive directory deletion
- `dir_copy` - Copy directory trees
- `dir_list` - List directory contents with patterns
- `dir_tree` - Generate directory tree structure

#### Windows Specific Tools
- `win_acl_get` - Read Windows ACL permissions
- `win_acl_set` - Modify Windows ACL permissions
- `win_compress` - Enable/disable NTFS compression
- `win_encrypt` - Enable/disable EFS encryption
- `win_handle_info` - Get low-level file handle information

#### Process Monitor Tools
- `proc_file_locks` - Find processes locking files
- `proc_file_usage` - Analyze process file usage
- `sys_disk_usage` - Get disk space information

### 3. Operation Modules

#### FileOperationsModule
```python
class FileOperationsModule:
    """Handles basic file operations using pathlib, shutil, os"""
    
    def create_file(self, path: str, content: str = "", mode: int = 0o644) -> dict:
        """Create a file using pathlib"""
        pass
    
    def delete_file(self, path: str, use_recycle_bin: bool = True) -> dict:
        """Delete file using os.remove or send2trash"""
        pass
    
    def copy_file(self, src: str, dst: str, preserve_metadata: bool = True) -> dict:
        """Copy file using shutil"""
        pass
```

#### DirectoryOperationsModule
```python
class DirectoryOperationsModule:
    """Handles directory operations"""
    
    def create_directory(self, path: str, parents: bool = True, exist_ok: bool = True) -> dict:
        """Create directory using pathlib"""
        pass
    
    def delete_directory(self, path: str, recursive: bool = False) -> dict:
        """Delete directory using shutil.rmtree"""
        pass
```

#### WindowsSpecificModule
```python
class WindowsSpecificModule:
    """Handles Windows-specific operations using pywin32"""
    
    def get_acl(self, path: str) -> dict:
        """Get Windows ACL using pywin32"""
        pass
    
    def set_acl(self, path: str, acl_data: dict) -> dict:
        """Set Windows ACL using pywin32"""
        pass
    
    def compress_file(self, path: str, enable: bool = True) -> dict:
        """Enable/disable NTFS compression"""
        pass
```

#### ProcessMonitorModule
```python
class ProcessMonitorModule:
    """Handles process and file usage monitoring using psutil"""
    
    def find_file_locks(self, path: str) -> dict:
        """Find processes holding file locks"""
        pass
    
    def get_process_files(self, pid: int) -> dict:
        """Get files opened by a process"""
        pass
```

## Data Models

### Common Response Structure
```python
@dataclass
class OperationResult:
    success: bool
    message: str
    data: Optional[dict] = None
    error_code: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
```

### File Information Model
```python
@dataclass
class FileInfo:
    path: str
    size: int
    created: datetime
    modified: datetime
    accessed: datetime
    permissions: str
    owner: str
    is_directory: bool
    is_symlink: bool
    attributes: dict  # Windows-specific attributes
```

### Process Lock Information
```python
@dataclass
class ProcessLockInfo:
    pid: int
    process_name: str
    file_path: str
    lock_type: str
    user: str
```

## Error Handling

### Error Categories
1. **Validation Errors**: Invalid paths, parameters, or permissions
2. **System Errors**: OS-level failures, access denied, file not found
3. **Library Errors**: Specific library exceptions (pywin32, psutil)
4. **Safety Errors**: Operations blocked by safety checks

### Error Response Format
```python
{
    "success": false,
    "error_code": "FILE_ACCESS_DENIED",
    "message": "Access denied to file: C:\\protected\\file.txt",
    "details": {
        "path": "C:\\protected\\file.txt",
        "required_permission": "WRITE",
        "current_user": "DOMAIN\\user",
        "suggested_action": "Run as administrator or change file permissions"
    }
}
```

### Safety Mechanisms
- Path validation and sanitization
- Permission checks before operations
- Confirmation prompts for destructive operations
- Rollback capabilities for batch operations
- System file protection warnings

## Testing Strategy

### Unit Testing
- Mock external library calls (pathlib, shutil, os, pywin32, psutil)
- Test parameter validation and error handling
- Test safety mechanisms and edge cases
- Cross-platform compatibility tests (where applicable)

### Integration Testing
- Test actual file operations in isolated test directories
- Test Windows-specific features on Windows systems
- Test process monitoring with controlled processes
- Test MCP protocol compliance

### Test Structure
```
tests/
├── unit/
│   ├── test_file_operations.py
│   ├── test_directory_operations.py
│   ├── test_windows_specific.py
│   └── test_process_monitor.py
├── integration/
│   ├── test_mcp_protocol.py
│   ├── test_end_to_end.py
│   └── test_safety_mechanisms.py
└── fixtures/
    ├── test_files/
    └── mock_data/
```

### Testing Tools and Frameworks
- pytest for test framework
- pytest-mock for mocking external dependencies
- pytest-asyncio for async test support
- tempfile for creating isolated test environments
- Windows-specific test runners for pywin32 functionality