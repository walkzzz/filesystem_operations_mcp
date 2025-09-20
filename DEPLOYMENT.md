# Windows文件操作MCP服务器 - 部署指南

## 快速开始

### 1. 环境准备

#### 系统要求
- Windows 10/11 或 Windows Server 2019+
- Python 3.8+
- 管理员权限（用于Windows特定功能）

#### 自动环境设置
```bash
# 克隆项目（如果需要）
cd d:\workspace\kiro\windows_operations_mcp

# 使用自动化脚本设置环境
python setup_env.py setup --dev

# 或者手动设置
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip install -e .[dev]
```

### 2. 配置文件

创建 `config.json`（基于 `config.example.json`）：
```json
{
  "server": {
    "host": "localhost",
    "port": 8000,
    "strict_mode": true
  },
  "web": {
    "host": "localhost", 
    "port": 8080,
    "enable": true
  },
  "logging": {
    "level": "INFO",
    "file": "windows_mcp.log"
  },
  "safety": {
    "blocked_paths": [
      "C:\\Windows\\System32",
      "C:\\Program Files"
    ],
    "allowed_paths": [],
    "require_confirmation": ["file_delete", "dir_delete"]
  }
}
```

### 3. 启动服务

#### 选项1: 启动完整服务（MCP + Web界面）
```bash
python start_combined_server.py
```

#### 选项2: 仅启动MCP服务器
```bash
python -m windows_file_operations_mcp.main
```

#### 选项3: 仅启动Web界面
```bash
python start_combined_server.py --web-only
```

#### 选项4: 使用环境管理器
```bash
python setup_env.py run --web
```

## 功能特性

### 核心MCP功能
- **文件操作**: 创建、删除（回收站）、复制、移动、获取信息
- **目录操作**: 创建、删除、列表、树形结构
- **Windows特性**: ACL权限、NTFS压缩、EFS加密
- **进程监控**: 文件锁检测、进程分析
- **安全管理**: 多层安全检查、路径保护

### Web界面功能
- **直观操作**: 图形化文件操作界面
- **实时通信**: WebSocket实时状态更新
- **批量操作**: 支持批量文件处理
- **系统监控**: 磁盘使用、进程状态
- **安全设置**: 在线配置安全策略

## API使用示例

### 文件操作
```python
import requests

# 创建文件
response = requests.post('http://localhost:8080/api/files/create', json={
    'path': 'C:\\temp\\test.txt',
    'content': 'Hello World',
    'confirm': True
})

# 删除文件
response = requests.delete('http://localhost:8080/api/files', params={
    'path': 'C:\\temp\\test.txt',
    'use_recycle_bin': True,
    'confirm': True
})

# 获取文件信息
response = requests.get('http://localhost:8080/api/files/info', params={
    'path': 'C:\\temp\\test.txt'
})
```

### 目录操作
```python
# 列出目录内容
response = requests.get('http://localhost:8080/api/directories/list', params={
    'path': 'C:\\temp',
    'include_hidden': False,
    'recursive': False
})

# 创建目录
response = requests.post('http://localhost:8080/api/directories/create', json={
    'path': 'C:\\temp\\new_directory',
    'confirm': True
})
```

### 系统监控
```python
# 检查磁盘使用
response = requests.get('http://localhost:8080/api/system/disk-usage', params={
    'path': 'C:\\'
})

# 检查文件锁
response = requests.get('http://localhost:8080/api/system/process-locks', params={
    'path': 'C:\\temp\\locked_file.txt'
})
```

## 安全配置

### 严格模式设置
```python
import requests

# 配置安全设置
response = requests.post('http://localhost:8080/api/safety/configure', json={
    'strict_mode': True,
    'blocked_paths': [
        'C:\\Windows\\System32',
        'C:\\Program Files',
        'C:\\Users\\*\\Documents'
    ],
    'allowed_paths': [
        'C:\\temp',
        'D:\\workspace'
    ]
})
```

## 开发和测试

### 运行测试
```bash
# 运行所有测试
python setup_env.py test

# 或使用pytest直接
pytest tests/ -v

# 运行特定测试
pytest tests/unit/test_web_server.py -v
```

### 代码质量检查
```bash
# 格式化代码
black windows_file_operations_mcp/
isort windows_file_operations_mcp/

# 类型检查
mypy windows_file_operations_mcp/

# 语法检查
flake8 windows_file_operations_mcp/
```

## 部署选项

### 开发环境
```bash
# 启动开发服务器（带热重载）
uvicorn windows_file_operations_mcp.web.web_server:app --host localhost --port 8080 --reload
```

### 生产环境
```bash
# 使用Gunicorn（需要安装）
pip install gunicorn
gunicorn windows_file_operations_mcp.web.web_server:app -w 4 -k uvicorn.workers.UvicornWorker

# 或使用内置服务器
python start_combined_server.py --web-host 0.0.0.0 --web-port 8080
```

### Windows服务
创建Windows服务脚本（`install_service.py`）：
```python
import win32serviceutil
import win32service
import subprocess
import sys

class WindowsMCPService(win32serviceutil.ServiceFramework):
    _svc_name_ = "WindowsFileMCP"
    _svc_display_name_ = "Windows File Operations MCP Server"
    
    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        self.stop_event.set()
    
    def SvcDoRun(self):
        # 启动服务器
        subprocess.run([sys.executable, "start_combined_server.py"])

if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(WindowsMCPService)
```

## 故障排除

### 常见问题

1. **权限错误**
   - 以管理员身份运行
   - 检查文件/目录权限

2. **端口占用**
   - 更改配置文件中的端口
   - 检查防火墙设置

3. **依赖问题**
   - 重新安装依赖：`pip install -r requirements.txt`
   - 检查Python版本兼容性

4. **WebSocket连接失败**
   - 检查防火墙设置
   - 确认Web服务器正在运行

### 日志查看
```bash
# 查看应用日志
tail -f windows_mcp.log

# 在Windows中
type windows_mcp.log
```

## 性能优化

### 并发配置
在 `config.json` 中调整：
```json
{
  "performance": {
    "max_concurrent_operations": 5,
    "chunk_size": 65536,
    "timeout_seconds": 300
  }
}
```

### 内存优化
- 调整块大小以平衡内存使用和性能
- 限制并发操作数量
- 定期清理临时文件

## 监控和维护

### 健康检查
```bash
curl http://localhost:8080/health
```

### 状态监控
- Web界面：http://localhost:8080
- API状态：http://localhost:8080/api/safety/status
- 工具列表：http://localhost:8080/api/tools

### 备份策略
- 定期备份配置文件
- 记录重要操作日志
- 设置适当的回收站策略