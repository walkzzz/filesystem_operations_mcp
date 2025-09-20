# Windows文件操作MCP服务器设计文档

## 1. 项目概述

### 1.1 项目背景
Windows文件操作MCP服务器是一个基于Model Context Protocol (MCP)的专业文件系统操作工具，专为Windows环境设计。该项目整合了多个Python库，提供统一的接口来执行复杂的文件和目录操作，支持Windows特有的高级功能如ACL权限管理、NTFS压缩和EFS加密。

### 1.2 核心价值
- **安全性优先**: 内置安全管理器，防止意外操作系统关键文件
- **Windows深度集成**: 充分利用Windows原生API实现高级功能
- **MCP协议标准**: 遵循Model Context Protocol标准，易于与AI模型集成
- **操作可追溯**: 支持回收站删除、操作日志和错误码标准化

## 2. 技术架构

### 2.1 整体架构图

```mermaid
graph TB
    subgraph "MCP客户端层"
        A[AI模型/代理] --> B[MCP客户端]
    end
    
    subgraph "MCP服务器层"
        B --> C[MCP服务器]
        C --> D[工具注册器]
        D --> E[文件工具]
        D --> F[目录工具] 
        D --> G[Windows工具]
    end
    
    subgraph "业务逻辑层"
        E --> H[文件操作模块]
        F --> I[目录操作模块]
        G --> J[Windows操作模块]
        G --> K[进程监控模块]
        H --> L[异步文件操作]
    end
    
    subgraph "安全与工具层"
        H --> M[安全管理器]
        I --> M
        J --> M
        H --> N[路径工具]
        I --> N
        J --> N
        H --> O[文件工具]
        I --> O
    end
    
    subgraph "数据模型层"
        M --> P[数据模型]
        N --> P
        O --> P
    end
    
    subgraph "系统接口层"
        L --> Q[pathlib/shutil/os]
        J --> R[pywin32 APIs]
        K --> S[psutil]
        H --> T[send2trash]
    end
```

### 2.2 模块分层结构

```mermaid
graph TD
    subgraph "应用入口层"
        A[main.py] --> B[CLI参数解析]
        A --> C[配置加载]
        A --> D[日志设置]
    end
    
    subgraph "服务器层"
        A --> E[mcp_server.py]
        E --> F[工具注册器]
        E --> G[MCP协议处理]
    end
    
    subgraph "工具接口层"
        F --> H[file_tools.py]
        F --> I[directory_tools.py]
        F --> J[windows_tools.py]
    end
    
    subgraph "核心逻辑层"
        H --> K[file_operations.py]
        I --> L[directory_operations.py]
        J --> M[windows_operations.py]
        J --> N[process_monitor.py]
        K --> O[async_file_operations.py]
    end
    
    subgraph "工具支撑层"
        K --> P[utils/]
        L --> P
        M --> P
        P --> Q[safety.py]
        P --> R[path_utils.py]
        P --> S[file_utils.py]
        P --> T[error_handling.py]
    end
    
    subgraph "数据模型层"
        Q --> U[data_models.py]
        R --> U
        S --> U
    end
```

## 3. 核心组件设计

### 3.1 MCP服务器核心

**WindowsFileOperationsMCPServer**负责整个服务的生命周期管理：

```mermaid
sequenceDiagram
    participant Client as MCP客户端
    participant Server as MCP服务器
    participant Registry as 工具注册器
    participant Tools as 工具模块
    participant Safety as 安全管理器
    
    Client->>Server: list_tools()
    Server->>Registry: get_all_tools()
    Registry-->>Server: 工具列表
    Server-->>Client: 返回可用工具
    
    Client->>Server: call_tool(name, args)
    Server->>Safety: validate_operation()
    Safety-->>Server: 验证结果
    Server->>Registry: execute_tool()
    Registry->>Tools: 执行具体操作
    Tools-->>Registry: 操作结果
    Registry-->>Server: 包装结果
    Server-->>Client: 返回结果
```

### 3.2 安全管理器设计

**SafetyManager**是系统安全的核心守护者：

| 安全检查类型 | 检查内容 | 保护级别 |
|-------------|----------|----------|
| 路径安全检查 | 系统关键目录、路径格式验证 | 高 |
| 操作权限检查 | 管理员权限、文件权限 | 高 |
| 破坏性操作检查 | 删除、移动等危险操作 | 中 |
| 参数验证检查 | 必需参数、参数类型 | 低 |

```mermaid
flowchart TD
    A[操作请求] --> B{参数验证}
    B -->|失败| C[返回参数错误]
    B -->|通过| D{路径安全检查}
    D -->|失败| E[返回路径错误]
    D -->|通过| F{操作安全检查}
    F -->|失败| G[返回操作错误]
    F -->|通过| H{权限检查}
    H -->|失败| I[返回权限错误]
    H -->|通过| J[允许执行]
```

### 3.3 工具模块架构

每个工具模块遵循统一的设计模式：

**文件工具模块**：
- `file_create` - 创建文件
- `file_delete` - 删除文件（回收站）
- `file_copy` - 复制文件
- `file_move` - 移动文件
- `file_info` - 获取文件信息
- `file_touch` - 更新时间戳

**目录工具模块**：
- `dir_create` - 创建目录
- `dir_delete` - 删除目录树
- `dir_copy` - 复制目录树
- `dir_list` - 列出目录内容
- `dir_tree` - 生成目录树

**Windows专用工具模块**：
- `win_acl_get/set` - ACL权限管理
- `win_compress` - NTFS压缩控制
- `win_encrypt` - EFS加密控制
- `win_handle_info` - 句柄信息查询

**进程监控工具模块**：
- `proc_file_locks` - 查找锁定文件的进程
- `proc_file_usage` - 分析进程文件使用
- `sys_disk_usage` - 磁盘空间查询

## 4. 数据模型设计

### 4.1 核心数据结构

```mermaid
classDiagram
    class OperationResult {
        +bool success
        +string message
        +dict data
        +string error_code
        +list warnings
        +to_dict() dict
    }
    
    class FileInfo {
        +string path
        +int size
        +datetime created
        +datetime modified
        +datetime accessed
        +string permissions
        +string owner
        +bool is_directory
        +bool is_symlink
        +dict attributes
    }
    
    class ProcessLockInfo {
        +int pid
        +string process_name
        +string file_path
        +string lock_type
        +string user
    }
    
    class DirectoryTreeNode {
        +string name
        +string path
        +bool is_directory
        +int size
        +list children
    }
    
    class AsyncOperationResult {
        +string operation_id
        +datetime start_time
        +datetime end_time
        +float duration
        +bool cancelled
    }
    
    OperationResult <|-- AsyncOperationResult
```

### 4.2 错误码标准化

| 错误类别 | 错误码示例 | 描述 |
|----------|------------|------|
| 文件系统错误 | `FILE_NOT_FOUND`, `FILE_ACCESS_DENIED` | 基础文件操作错误 |
| Windows特定错误 | `ACL_ACCESS_DENIED`, `COMPRESSION_NOT_SUPPORTED` | Windows API相关错误 |
| 安全检查错误 | `SAFETY_CHECK_FAILED`, `SYSTEM_FILE_PROTECTED` | 安全管理器拦截 |
| 工具执行错误 | `TOOL_NOT_FOUND`, `TOOL_EXECUTION_ERROR` | MCP工具层错误 |

## 5. 异步操作设计

### 5.1 异步文件操作流程

```mermaid
sequenceDiagram
    participant Client as 客户端
    participant Server as 服务器
    participant AsyncOp as 异步操作管理器
    participant FileOp as 文件操作
    
    Client->>Server: 请求大文件操作
    Server->>AsyncOp: 创建异步任务
    AsyncOp->>FileOp: 启动后台操作
    AsyncOp-->>Server: 返回操作ID
    Server-->>Client: 返回操作ID
    
    loop 进度查询
        Client->>Server: 查询进度(operation_id)
        Server->>AsyncOp: 获取进度
        AsyncOp-->>Server: 当前进度
        Server-->>Client: 进度信息
    end
    
    FileOp-->>AsyncOp: 操作完成
    AsyncOp->>Server: 通知完成
```

### 5.2 并发控制配置

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| max_concurrent_operations | 5 | 最大并发操作数 |
| max_concurrent_file_operations | 3 | 最大并发文件操作数 |
| max_file_size_for_concurrent | 100MB | 并发操作的文件大小限制 |
| chunk_size | 64KB | 文件处理块大小 |
| timeout_seconds | 300 | 操作超时时间 |

## 6. 安全策略

### 6.1 多层安全防护

```mermaid
graph LR
    A[用户请求] --> B[参数验证层]
    B --> C[路径安全层]
    C --> D[操作权限层]
    D --> E[系统保护层]
    E --> F[执行操作]
    
    B --> G[阻止无效请求]
    C --> H[阻止危险路径]
    D --> I[阻止权限不足]
    E --> J[保护系统文件]
```

### 6.2 受保护的系统路径

- `C:\Windows\System32` - 系统核心文件
- `C:\Windows\SysWOW64` - 32位兼容层
- `C:\Windows\Boot` - 启动文件
- `C:\System Volume Information` - 系统卷信息
- `C:\$Recycle.Bin` - 回收站
- `C:\Recovery` - 系统恢复

### 6.3 安全操作模式

| 模式 | 严格程度 | 适用场景 |
|------|----------|----------|
| 严格模式 | 高 | 生产环境，自动化运维 |
| 标准模式 | 中 | 开发环境，人工操作 |
| 宽松模式 | 低 | 测试环境，专家用户 |

## 7. 测试架构

### 7.1 测试分层结构

```mermaid
graph TD
    A[测试套件] --> B[单元测试]
    A --> C[集成测试]
    A --> D[系统测试]
    
    B --> E[数据模型测试]
    B --> F[工具函数测试]
    B --> G[安全管理器测试]
    B --> H[文件操作测试]
    
    C --> I[MCP协议测试]
    C --> J[工具集成测试]
    C --> K[Windows API测试]
    
    D --> L[端到端场景测试]
    D --> M[性能测试]
    D --> N[安全测试]
```

### 7.2 测试覆盖策略

| 测试类型 | 覆盖范围 | 工具 |
|----------|----------|------|
| 单元测试 | 核心逻辑、数据模型 | pytest |
| 集成测试 | 模块交互、API调用 | pytest + pytest-asyncio |
| 安全测试 | 权限检查、路径验证 | pytest + 自定义fixture |
| 性能测试 | 大文件操作、并发处理 | pytest-benchmark |

## 8. 配置管理

### 8.1 配置文件结构

```json
{
  "server": {
    "host": "localhost",
    "port": 8000,
    "strict_mode": true
  },
  "logging": {
    "level": "INFO",
    "file": "windows_mcp.log",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  },
  "safety": {
    "blocked_paths": [],
    "allowed_paths": [],
    "require_confirmation": ["file_delete", "dir_delete"]
  },
  "performance": {
    "max_concurrent_operations": 5,
    "chunk_size": 65536,
    "timeout_seconds": 300
  }
}
```

### 8.2 环境变量支持

| 环境变量 | 描述 | 默认值 |
|----------|------|--------|
| `WINDOWS_MCP_HOST` | 服务器绑定地址 | localhost |
| `WINDOWS_MCP_PORT` | 服务器端口 | 8000 |
| `WINDOWS_MCP_LOG_LEVEL` | 日志级别 | INFO |
| `WINDOWS_MCP_STRICT_MODE` | 严格模式开关 | true |

## 9. 虚拟环境与前端设计

### 9.1 虚拟环境配置

**环境隔离策略**：
```bash
# 创建项目专用虚拟环境
python -m venv venv

# Windows激活
venv\Scripts\activate

# 安装项目依赖
pip install -e ".[dev]"

# 验证环境
python -c "import windows_file_operations_mcp; print('环境配置成功')"
```

**依赖管理优化**：
- 使用 `requirements.txt` 锁定精确版本
- 使用 `pip-tools` 管理依赖树
- 定期更新安全补丁

### 9.2 轻量级HTML前端设计

**前端架构选择**：
```mermaid
graph TB
    subgraph "前端技术栈"
        A[Vanilla JavaScript] --> B[现代ES6+语法]
        C[HTML5] --> D[语义化标签]
        E[CSS3] --> F[响应式设计]
        G[Web Components] --> H[自定义组件]
    end
    
    subgraph "通信层"
        I[WebSocket] --> J[实时通信]
        K[Fetch API] --> L[HTTP请求]
        M[Server-Sent Events] --> N[服务器推送]
    end
    
    subgraph "后端接口"
        O[FastAPI Web服务] --> P[RESTful API]
        Q[MCP服务器] --> R[核心功能]
    end
```

### 9.3 Web界面设计

**主界面布局**：
```mermaid
graph TD
    A[Web管理界面] --> B[顶部导航栏]
    A --> C[左侧功能菜单]
    A --> D[主工作区域]
    A --> E[底部状态栏]
    
    C --> F[文件操作]
    C --> G[目录管理]
    C --> H[Windows功能]
    C --> I[进程监控]
    C --> J[系统信息]
    
    D --> K[操作面板]
    D --> L[结果展示]
    D --> M[日志输出]
```

**前端组件设计**：

| 组件名称 | 功能描述 | 技术实现 |
|----------|----------|----------|
| FileExplorer | 文件浏览器 | Web Components + File API |
| OperationPanel | 操作控制面板 | 原生JavaScript + CSS Grid |
| LogViewer | 日志查看器 | WebSocket + 虚拟滚动 |
| ProgressBar | 进度条组件 | CSS3 Animation + SVG |
| NotificationToast | 通知提示 | CSS3 Transform + Promise |

### 9.4 部署架构更新

```mermaid
graph TB
    subgraph "开发环境"
        A[虚拟环境] --> B[本地开发服务器]
        B --> C[MCP服务 + Web服务]
        C --> D[浏览器访问 localhost:8080]
    end
    
    subgraph "测试环境"
        E[Docker容器] --> F[多服务编排]
        F --> G[MCP服务:8000]
        F --> H[Web服务:8080]
        G --> I[内部通信]
        H --> I
    end
    
    subgraph "生产环境"
        J[Windows服务器] --> K[反向代理 Nginx]
        K --> L[Web服务]
        K --> M[MCP服务]
        L --> N[静态资源]
        M --> O[文件系统操作]
    end
```

### 9.5 依赖管理优化

**生产环境依赖** (`requirements.txt`)：
```txt
# MCP核心
mcp==1.0.12
send2trash==1.8.2
psutil==5.9.6
pywin32==306; sys_platform == "win32"
pydantic==2.5.2

# Web服务器
fastapi==0.104.1
uvicorn[standard]==0.24.0
websockets==12.0
starlette==0.27.0

# 模板引擎(轻量级)
jinja2==3.1.2

# 异步支持
aiofiles==23.2.1
watchdog==3.0.0
```

**开发环境依赖** (`requirements-dev.txt`)：
```txt
# 测试工具
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-mock==3.12.0
pytest-cov==4.1.0
httpx==0.25.2  # 用于测试Web API

# 代码质量
black==23.11.0
isort==5.12.0
flake8==6.1.0
mypy==1.7.1

# 依赖管理
pip-tools==7.3.0
```

**虚拟环境管理脚本** (`scripts/setup_env.py`)：
```python
#!/usr/bin/env python3
"""项目环境初始化脚本"""
import subprocess
import sys
from pathlib import Path

def setup_virtual_environment():
    """设置虚拟环境"""
    project_root = Path(__file__).parent.parent
    venv_path = project_root / "venv"
    
    if not venv_path.exists():
        print("创建虚拟环境...")
        subprocess.run([sys.executable, "-m", "venv", str(venv_path)])
    
    # 激活虚拟环境并安装依赖
    if sys.platform == "win32":
        python_exe = venv_path / "Scripts" / "python.exe"
    else:
        python_exe = venv_path / "bin" / "python"
    
    print("安装生产依赖...")
    subprocess.run([str(python_exe), "-m", "pip", "install", "-r", "requirements.txt"])
    
    print("安装开发依赖...")
    subprocess.run([str(python_exe), "-m", "pip", "install", "-r", "requirements-dev.txt"])
    
    print("安装项目本身...")
    subprocess.run([str(python_exe), "-m", "pip", "install", "-e", ".[dev]"])

if __name__ == "__main__":
    setup_virtual_environment()
```

## 10. Web服务器集成

### 10.1 FastAPI Web服务设计

**Web服务器架构**：
```mermaid
graph TB
    subgraph "Web服务层"
        A[FastAPI应用] --> B[API路由]
        A --> C[静态文件服务]
        A --> D[WebSocket端点]
    end
    
    subgraph "MCP集成层"
        B --> E[MCP客户端封装]
        D --> F[MCP WebSocket代理]
        E --> G[MCP服务器]
    end
    
    subgraph "前端资源"
        C --> H[HTML/CSS/JS文件]
        C --> I[图标和图片]
        C --> J[模板文件]
    end
```

**API端点设计**：

| 端点路径 | HTTP方法 | 功能描述 |
|----------|----------|----------|
| `/api/files` | GET/POST/DELETE | 文件操作 API |
| `/api/directories` | GET/POST/DELETE | 目录操作 API |
| `/api/windows` | GET/POST | Windows特有功能 API |
| `/api/processes` | GET | 进程监控 API |
| `/api/system` | GET | 系统信息 API |
| `/ws/operations` | WebSocket | 实时操作通信 |
| `/ws/logs` | WebSocket | 实时日志推送 |

### 10.2 前端组件实现

**文件浏览器组件** (`static/components/file-explorer.js`)：
```javascript
class FileExplorer extends HTMLElement {
    constructor() {
        super();
        this.attachShadow({ mode: 'open' });
        this.currentPath = 'C:\\';
        this.selectedItems = new Set();
    }
    
    connectedCallback() {
        this.render();
        this.setupEventListeners();
        this.loadDirectory(this.currentPath);
    }
    
    async loadDirectory(path) {
        try {
            const response = await fetch(`/api/directories?path=${encodeURIComponent(path)}`);
            const data = await response.json();
            this.renderFileList(data.files);
        } catch (error) {
            this.showError('加载目录失败: ' + error.message);
        }
    }
}

customElements.define('file-explorer', FileExplorer);
```

**操作面板组件** (`static/components/operation-panel.js`)：
```javascript
class OperationPanel extends HTMLElement {
    constructor() {
        super();
        this.attachShadow({ mode: 'open' });
        this.wsConnection = null;
    }
    
    connectedCallback() {
        this.render();
        this.setupWebSocket();
    }
    
    setupWebSocket() {
        this.wsConnection = new WebSocket('ws://localhost:8080/ws/operations');
        this.wsConnection.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleOperationUpdate(data);
        };
    }
    
    async executeFileOperation(operation, params) {
        const response = await fetch('/api/files', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ operation, ...params })
        });
        return await response.json();
    }
}

customElements.define('operation-panel', OperationPanel);
```

### 10.3 HTML界面模板

**主界面模板** (`templates/index.html`)：
```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Windows文件操作 MCP 服务器</title>
    <link rel="stylesheet" href="/static/css/main.css">
    <link rel="stylesheet" href="/static/css/components.css">
</head>
<body>
    <div class="app-container">
        <!-- 顶部导航栏 -->
        <header class="app-header">
            <h1>📼 Windows文件操作管理器</h1>
            <div class="header-controls">
                <button id="refreshBtn">🔄 刷新</button>
                <button id="settingsBtn">⚙️ 设置</button>
                <div class="connection-status" id="connectionStatus">
                    <span class="status-indicator"></span>
                    <span class="status-text">连接中...</span>
                </div>
            </div>
        </header>
        
        <!-- 主内容区域 -->
        <main class="app-main">
            <!-- 左侧功能菜单 -->
            <aside class="sidebar">
                <nav class="sidebar-nav">
                    <div class="nav-section">
                        <h3>📁 文件操作</h3>
                        <ul>
                            <li><a href="#" data-view="file-browser">📂 文件浏览</a></li>
                            <li><a href="#" data-view="file-operations">✂️ 文件操作</a></li>
                            <li><a href="#" data-view="batch-operations">🗃️ 批量操作</a></li>
                        </ul>
                    </div>
                    
                    <div class="nav-section">
                        <h3>🗂 目录管理</h3>
                        <ul>
                            <li><a href="#" data-view="dir-tree">🌳 目录树</a></li>
                            <li><a href="#" data-view="dir-operations">📁 目录操作</a></li>
                            <li><a href="#" data-view="disk-usage">📊 磁盘空间</a></li>
                        </ul>
                    </div>
                    
                    <div class="nav-section">
                        <h3>🎯 Windows功能</h3>
                        <ul>
                            <li><a href="#" data-view="acl-manager">🔒 ACL权限</a></li>
                            <li><a href="#" data-view="compression">🗃️ NTFS压缩</a></li>
                            <li><a href="#" data-view="encryption">🔐 EFS加密</a></li>
                        </ul>
                    </div>
                    
                    <div class="nav-section">
                        <h3>🔍 系统监控</h3>
                        <ul>
                            <li><a href="#" data-view="process-monitor">⚙️ 进程监控</a></li>
                            <li><a href="#" data-view="file-locks">🔒 文件锁定</a></li>
                            <li><a href="#" data-view="system-info">📊 系统信息</a></li>
                        </ul>
                    </div>
                </nav>
            </aside>
            
            <!-- 主工作区域 -->
            <section class="content-area">
                <div class="view-container" id="viewContainer">
                    <!-- 动态加载的视图内容 -->
                    <file-explorer id="fileExplorer" style="display: none;"></file-explorer>
                    <operation-panel id="operationPanel" style="display: none;"></operation-panel>
                    <log-viewer id="logViewer" style="display: none;"></log-viewer>
                    <progress-monitor id="progressMonitor" style="display: none;"></progress-monitor>
                </div>
            </section>
        </main>
        
        <!-- 底部状态栏 -->
        <footer class="app-footer">
            <div class="status-info">
                <span id="serverStatus">服务器状态: 连接中</span>
                <span id="operationCount">操作数: 0</span>
                <span id="lastUpdate">最后更新: --</span>
            </div>
            <div class="quick-actions">
                <button class="btn-small" id="clearLogsBtn">清空日志</button>
                <button class="btn-small" id="exportLogsBtn">导出日志</button>
            </div>
        </footer>
    </div>
    
    <!-- 加载JavaScript模块 -->
    <script type="module" src="/static/js/main.js"></script>
    <script type="module" src="/static/components/file-explorer.js"></script>
    <script type="module" src="/static/components/operation-panel.js"></script>
    <script type="module" src="/static/components/log-viewer.js"></script>
    <script type="module" src="/static/components/progress-monitor.js"></script>
</body>
</html>
```

### 10.4 启动脚本优化

**开发环境启动脚本** (`scripts/start_dev.py`)：
```python
#!/usr/bin/env python3
"""开发环境启动脚本"""
import asyncio
import os
import subprocess
import sys
from pathlib import Path

async def start_development_server():
    """启动开发环境服务器"""
    project_root = Path(__file__).parent.parent
    
    # 确保在虚拟环境中运行
    if sys.platform == "win32":
        python_exe = project_root / "venv" / "Scripts" / "python.exe"
    else:
        python_exe = project_root / "bin" / "python"
    
    if not python_exe.exists():
        print("❌ 虚拟环境不存在，请先运行 python scripts/setup_env.py")
        sys.exit(1)
    
    # 设置环境变量
    env = os.environ.copy()
    env.update({
        "PYTHONPATH": str(project_root),
        "WINDOWS_MCP_LOG_LEVEL": "DEBUG",
        "WINDOWS_MCP_HOST": "localhost",
        "WINDOWS_MCP_PORT": "8080"
    })
    
    try:
        print("🚀 启动Windows文件操作MCP服务器 (开发模式)")
        print("📡 Web界面: http://localhost:8080")
        print("🔧 MCP服务: stdio模式")
        print("⏹️  按 Ctrl+C 停止服务")
        
        # 启动Web服务器
        process = subprocess.Popen([
            str(python_exe), "-m", "windows_file_operations_mcp.web_server",
            "--host", "localhost",
            "--port", "8080",
            "--reload",
            "--log-level", "debug"
        ], env=env)
        
        # 等待进程
        process.wait()
        
    except KeyboardInterrupt:
        print("\n🛑 正在停止服务器...")
        process.terminate()
        process.wait()
        print("✅ 服务器已停止")

if __name__ == "__main__":
    asyncio.run(start_development_server())
```

## 11. 监控与运维

### 11.1 实时监控组件

**日志查看器组件** (`static/components/log-viewer.js`)：
```javascript
class LogViewer extends HTMLElement {
    constructor() {
        super();
        this.attachShadow({ mode: 'open' });
        this.logs = [];
        this.maxLogs = 1000;
        this.wsConnection = null;
        this.autoScroll = true;
    }
    
    connectedCallback() {
        this.render();
        this.setupWebSocket();
        this.setupEventListeners();
    }
    
    setupWebSocket() {
        this.wsConnection = new WebSocket('ws://localhost:8080/ws/logs');
        this.wsConnection.onmessage = (event) => {
            const logEntry = JSON.parse(event.data);
            this.addLogEntry(logEntry);
        };
    }
    
    addLogEntry(entry) {
        this.logs.push({
            timestamp: new Date(entry.timestamp),
            level: entry.level,
            message: entry.message,
            module: entry.module || 'system'
        });
        
        // 限制日志数量
        if (this.logs.length > this.maxLogs) {
            this.logs = this.logs.slice(-this.maxLogs);
        }
        
        this.renderLogs();
        if (this.autoScroll) {
            this.scrollToBottom();
        }
    }
    
    filterLogs(level, module) {
        return this.logs.filter(log => {
            const levelMatch = !level || log.level === level;
            const moduleMatch = !module || log.module === module;
            return levelMatch && moduleMatch;
        });
    }
    
    render() {
        this.shadowRoot.innerHTML = `
            <style>
                :host {
                    display: block;
                    height: 100%;
                    border: 1px solid #ddd;
                    border-radius: 8px;
                    overflow: hidden;
                    background: #1e1e1e;
                    color: #d4d4d4;
                    font-family: 'Consolas', 'Monaco', monospace;
                }
                
                .log-header {
                    background: #2d2d30;
                    padding: 10px;
                    border-bottom: 1px solid #404040;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }
                
                .log-controls {
                    display: flex;
                    gap: 10px;
                    align-items: center;
                }
                
                select, button {
                    background: #3c3c3c;
                    color: #d4d4d4;
                    border: 1px solid #404040;
                    padding: 4px 8px;
                    border-radius: 4px;
                    font-size: 12px;
                }
                
                .log-content {
                    height: calc(100% - 50px);
                    overflow-y: auto;
                    padding: 10px;
                }
                
                .log-entry {
                    padding: 4px 0;
                    border-bottom: 1px solid #333;
                    display: flex;
                    gap: 10px;
                    font-size: 13px;
                    line-height: 1.4;
                }
                
                .log-timestamp {
                    color: #808080;
                    min-width: 100px;
                    font-size: 11px;
                }
                
                .log-level {
                    min-width: 60px;
                    font-weight: bold;
                    text-align: center;
                    padding: 2px 6px;
                    border-radius: 3px;
                    font-size: 10px;
                }
                
                .log-level.DEBUG { background: #0e4b99; color: #87ceeb; }
                .log-level.INFO { background: #0f5132; color: #75b798; }
                .log-level.WARNING { background: #664d03; color: #ffda6a; }
                .log-level.ERROR { background: #721c24; color: #f1aeb5; }
                .log-level.CRITICAL { background: #842029; color: #ea868f; }
                
                .log-module {
                    color: #9cdcfe;
                    min-width: 80px;
                    font-size: 11px;
                }
                
                .log-message {
                    flex: 1;
                    word-break: break-word;
                }
            </style>
            
            <div class="log-header">
                <span>📋 系统日志</span>
                <div class="log-controls">
                    <select id="levelFilter">
                        <option value="">所有级别</option>
                        <option value="DEBUG">DEBUG</option>
                        <option value="INFO">INFO</option>
                        <option value="WARNING">WARNING</option>
                        <option value="ERROR">ERROR</option>
                        <option value="CRITICAL">CRITICAL</option>
                    </select>
                    <select id="moduleFilter">
                        <option value="">所有模块</option>
                        <option value="file">文件操作</option>
                        <option value="directory">目录操作</option>
                        <option value="windows">Windows功能</option>
                        <option value="process">进程监控</option>
                        <option value="system">系统</option>
                    </select>
                    <button id="clearBtn">清空</button>
                    <button id="exportBtn">导出</button>
                    <label>
                        <input type="checkbox" id="autoScrollChk" checked> 自动滚动
                    </label>
                </div>
            </div>
            
            <div class="log-content" id="logContent"></div>
        `;
    }
}

customElements.define('log-viewer', LogViewer);
```

**进度监控组件** (`static/components/progress-monitor.js`)：
```javascript
class ProgressMonitor extends HTMLElement {
    constructor() {
        super();
        this.attachShadow({ mode: 'open' });
        this.activeOperations = new Map();
        this.completedOperations = [];
        this.wsConnection = null;
    }
    
    connectedCallback() {
        this.render();
        this.setupWebSocket();
        this.startProgressUpdates();
    }
    
    setupWebSocket() {
        this.wsConnection = new WebSocket('ws://localhost:8080/ws/progress');
        this.wsConnection.onmessage = (event) => {
            const progressData = JSON.parse(event.data);
            this.updateProgress(progressData);
        };
    }
    
    updateProgress(data) {
        const { operation_id, status, percent_complete, message, operation_type } = data;
        
        if (status === 'completed' || status === 'failed') {
            // 移动到完成列表
            if (this.activeOperations.has(operation_id)) {
                this.completedOperations.unshift({
                    ...this.activeOperations.get(operation_id),
                    ...data,
                    completedAt: new Date()
                });
                this.activeOperations.delete(operation_id);
            }
        } else {
            // 更新活跃操作
            this.activeOperations.set(operation_id, {
                operation_id,
                operation_type,
                status,
                percent_complete,
                message,
                updatedAt: new Date()
            });
        }
        
        // 限制完成操作历史记录
        if (this.completedOperations.length > 50) {
            this.completedOperations = this.completedOperations.slice(0, 50);
        }
        
        this.renderProgress();
    }
    
    render() {
        this.shadowRoot.innerHTML = `
            <style>
                :host {
                    display: block;
                    height: 100%;
                    background: white;
                    border-radius: 8px;
                    overflow: hidden;
                }
                
                .progress-container {
                    height: 100%;
                    display: flex;
                    flex-direction: column;
                }
                
                .progress-header {
                    background: linear-gradient(45deg, #667eea, #764ba2);
                    color: white;
                    padding: 15px;
                    font-weight: 600;
                }
                
                .progress-content {
                    flex: 1;
                    overflow-y: auto;
                    padding: 20px;
                }
                
                .section {
                    margin-bottom: 30px;
                }
                
                .section-title {
                    font-size: 1.1rem;
                    font-weight: 600;
                    margin-bottom: 15px;
                    color: #333;
                    border-bottom: 2px solid #e9ecef;
                    padding-bottom: 5px;
                }
                
                .operation-item {
                    background: #f8f9fa;
                    border: 1px solid #e9ecef;
                    border-radius: 8px;
                    padding: 15px;
                    margin-bottom: 10px;
                    position: relative;
                    overflow: hidden;
                }
                
                .operation-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 10px;
                }
                
                .operation-type {
                    font-weight: 600;
                    color: #495057;
                }
                
                .operation-status {
                    padding: 4px 8px;
                    border-radius: 4px;
                    font-size: 0.8rem;
                    font-weight: 500;
                }
                
                .status-running { background: #cfe2ff; color: #0a58ca; }
                .status-completed { background: #d1e7dd; color: #0a3622; }
                .status-failed { background: #f8d7da; color: #721c24; }
                .status-pending { background: #fff3cd; color: #664d03; }
                
                .progress-bar {
                    width: 100%;
                    height: 8px;
                    background: #e9ecef;
                    border-radius: 4px;
                    overflow: hidden;
                    margin: 10px 0;
                }
                
                .progress-fill {
                    height: 100%;
                    background: linear-gradient(45deg, #4a90e2, #7b68ee);
                    transition: width 0.3s ease;
                    position: relative;
                }
                
                .progress-fill::after {
                    content: '';
                    position: absolute;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background: linear-gradient(
                        90deg,
                        transparent,
                        rgba(255,255,255,0.3),
                        transparent
                    );
                    animation: shine 2s infinite;
                }
                
                @keyframes shine {
                    0% { transform: translateX(-100%); }
                    100% { transform: translateX(100%); }
                }
                
                .operation-message {
                    color: #6c757d;
                    font-size: 0.9rem;
                    margin-top: 5px;
                }
                
                .operation-time {
                    color: #adb5bd;
                    font-size: 0.8rem;
                    margin-top: 5px;
                }
                
                .no-operations {
                    text-align: center;
                    color: #6c757d;
                    padding: 40px;
                    font-style: italic;
                }
            </style>
            
            <div class="progress-container">
                <div class="progress-header">
                    ⚡ 操作进度监控
                </div>
                
                <div class="progress-content">
                    <div class="section">
                        <div class="section-title">🔄 进行中的操作</div>
                        <div id="activeOperations"></div>
                    </div>
                    
                    <div class="section">
                        <div class="section-title">✅ 最近完成的操作</div>
                        <div id="completedOperations"></div>
                    </div>
                </div>
            </div>
        `;
    }
}

customElements.define('progress-monitor', ProgressMonitor);
```

### 11.2 Web服务器实现

**FastAPI Web服务器** (`windows_file_operations_mcp/web_server.py`)：
```python
"""轻量级Web服务器实现"""

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, WebSocket, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
import uvicorn

from .server.mcp_server import WindowsFileOperationsMCPServer
from .models.data_models import OperationResult, ErrorCodes
from .utils.logging_config import setup_logging

logger = logging.getLogger(__name__)

# 请求/响应模型
class FileOperationRequest(BaseModel):
    operation: str
    path: str
    destination: Optional[str] = None
    options: Dict = {}
    confirm: bool = False

class DirectoryOperationRequest(BaseModel):
    operation: str
    path: str
    destination: Optional[str] = None
    recursive: bool = False
    options: Dict = {}

class WindowsOperationRequest(BaseModel):
    operation: str
    path: str
    options: Dict = {}

class WebMCPServer:
    """结合Web服务和MCP服务的整合服务器"""
    
    def __init__(self):
        self.app = FastAPI(
            title="Windows文件操作 MCP 服务器",
            description="基于MCP协议的Windows文件系统操作 Web 界面",
            version="0.1.0"
        )
        self.mcp_server = WindowsFileOperationsMCPServer()
        self.connected_clients: List[WebSocket] = []
        self.operation_history: List[Dict] = []
        
        # 设置静态文件和模板
        self.setup_static_files()
        self.setup_routes()
        
    def setup_static_files(self):
        """设置静态文件服务"""
        static_dir = Path(__file__).parent / "static"
        templates_dir = Path(__file__).parent / "templates"
        
        # 创建目录如果不存在
        static_dir.mkdir(exist_ok=True)
        templates_dir.mkdir(exist_ok=True)
        
        self.app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
        self.templates = Jinja2Templates(directory=str(templates_dir))
        
    def setup_routes(self):
        """设置路由"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def index(request: Request):
            return self.templates.TemplateResponse("index.html", {"request": request})
        
        @self.app.get("/api/health")
        async def health_check():
            return {
                "status": "healthy",
                "mcp_server": "running",
                "tools_count": self.mcp_server.get_tool_count(),
                "connected_clients": len(self.connected_clients)
            }
        
        @self.app.get("/api/tools")
        async def list_tools():
            """MCP工具列表"""
            tools = self.mcp_server.tool_registry.get_all_tools()
            return {
                "tools": [
                    {
                        "name": tool.name,
                        "description": tool.description,
                        "input_schema": tool.inputSchema
                    }
                    for tool in tools
                ]
            }
        
        @self.app.post("/api/files")
        async def file_operations(request: FileOperationRequest):
            """文件操作 API"""
            try:
                args = {
                    "path": request.path,
                    "confirm": request.confirm,
                    **request.options
                }
                
                if request.destination:
                    args["destination"] = request.destination
                
                result = await self.mcp_server.tool_registry.execute_tool(
                    request.operation, args
                )
                
                # 记录操作历史
                self.operation_history.append({
                    "operation": request.operation,
                    "args": args,
                    "result": result,
                    "timestamp": asyncio.get_event_loop().time()
                })
                
                # 广播结果给所有客户端
                await self.broadcast_to_clients({
                    "type": "operation_complete",
                    "operation": request.operation,
                    "result": result
                })
                
                return result
                
            except Exception as e:
                logger.error(f"File operation failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/directories")
        async def directory_operations(request: DirectoryOperationRequest):
            """目录操作 API"""
            try:
                args = {
                    "path": request.path,
                    "recursive": request.recursive,
                    **request.options
                }
                
                if request.destination:
                    args["destination"] = request.destination
                
                result = await self.mcp_server.tool_registry.execute_tool(
                    request.operation, args
                )
                
                await self.broadcast_to_clients({
                    "type": "operation_complete",
                    "operation": request.operation,
                    "result": result
                })
                
                return result
                
            except Exception as e:
                logger.error(f"Directory operation failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/directories")
        async def list_directory(path: str = "C:\\"):
            """列出目录内容"""
            try:
                result = await self.mcp_server.tool_registry.execute_tool(
                    "dir_list", {"path": path}
                )
                return result
                
            except Exception as e:
                logger.error(f"List directory failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/api/windows")
        async def windows_operations(request: WindowsOperationRequest):
            """Windows特有功能 API"""
            try:
                args = {
                    "path": request.path,
                    **request.options
                }
                
                result = await self.mcp_server.tool_registry.execute_tool(
                    request.operation, args
                )
                
                await self.broadcast_to_clients({
                    "type": "operation_complete",
                    "operation": request.operation,
                    "result": result
                })
                
                return result
                
            except Exception as e:
                logger.error(f"Windows operation failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/api/system")
        async def system_info():
            """系统信息 API"""
            try:
                disk_usage = await self.mcp_server.tool_registry.execute_tool(
                    "sys_disk_usage", {"path": "C:\\"}
                )
                
                return {
                    "disk_usage": disk_usage,
                    "mcp_status": {
                        "tools_count": self.mcp_server.get_tool_count(),
                        "safety_mode": self.mcp_server.safety_manager.strict_mode
                    }
                }
                
            except Exception as e:
                logger.error(f"Get system info failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.websocket("/ws/operations")
        async def websocket_operations(websocket: WebSocket):
            """操作结果实时推送"""
            await websocket.accept()
            self.connected_clients.append(websocket)
            
            try:
                while True:
                    # 保持连接活跃
                    await websocket.receive_text()
                    
            except Exception as e:
                logger.info(f"WebSocket client disconnected: {e}")
            finally:
                if websocket in self.connected_clients:
                    self.connected_clients.remove(websocket)
        
        @self.app.websocket("/ws/logs")
        async def websocket_logs(websocket: WebSocket):
            """日志实时推送"""
            await websocket.accept()
            
            # 发送历史日志
            for log_entry in self.get_recent_logs(50):
                await websocket.send_text(json.dumps(log_entry))
            
            try:
                while True:
                    await websocket.receive_text()
                    
            except Exception as e:
                logger.info(f"Log WebSocket client disconnected: {e}")
    
    async def broadcast_to_clients(self, message: Dict):
        """向所有连接的客户端广播消息"""
        if not self.connected_clients:
            return
        
        message_str = json.dumps(message)
        disconnected_clients = []
        
        for client in self.connected_clients:
            try:
                await client.send_text(message_str)
            except Exception:
                disconnected_clients.append(client)
        
        # 清理断开的连接
        for client in disconnected_clients:
            self.connected_clients.remove(client)
    
    def get_recent_logs(self, count: int = 100) -> List[Dict]:
        """获取最近的日志条目"""
        # 这里应该从日志系统获取实际日志
        # 简化实现，返回操作历史
        return [
            {
                "timestamp": entry["timestamp"],
                "level": "INFO",
                "module": "operations",
                "message": f"Operation {entry['operation']} completed"
            }
            for entry in self.operation_history[-count:]
        ]
    
    async def start(self, host: str = "localhost", port: int = 8080):
        """启动Web服务器"""
        config = uvicorn.Config(
            app=self.app,
            host=host,
            port=port,
            log_level="info"
        )
        server = uvicorn.Server(config)
        await server.serve()


async def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Windows File Operations Web Server")
    parser.add_argument("--host", default="localhost", help="Host to bind")
    parser.add_argument("--port", type=int, default=8080, help="Port to bind")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    parser.add_argument("--log-level", default="info", help="Log level")
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logging(args.log_level.upper())
    
    # 启动服务器
    web_server = WebMCPServer()
    await web_server.start(args.host, args.port)

if __name__ == "__main__":
    asyncio.run(main())
```

### 11.3 主应用JavaScript控制器

**主应用逻辑** (`static/js/main.js`)：
```javascript
// 应用主控制器
class WindowsMCPApp {
    constructor() {
        this.currentView = 'file-browser';
        this.wsConnections = {
            operations: null,
            logs: null
        };
        this.connectionStatus = 'disconnected';
        this.operationCount = 0;
    }
    
    async init() {
        this.setupEventListeners();
        this.setupWebSocketConnections();
        this.loadInitialView();
        await this.checkServerHealth();
    }
    
    setupEventListeners() {
        // 导航菜单事件
        const navLinks = document.querySelectorAll('[data-view]');
        navLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const view = e.target.getAttribute('data-view');
                this.switchView(view);
            });
        });
        
        // 头部控制按钮
        document.getElementById('refreshBtn')?.addEventListener('click', () => {
            this.refreshCurrentView();
        });
        
        document.getElementById('settingsBtn')?.addEventListener('click', () => {
            this.showSettings();
        });
        
        // 底部快速操作
        document.getElementById('clearLogsBtn')?.addEventListener('click', () => {
            this.clearLogs();
        });
        
        document.getElementById('exportLogsBtn')?.addEventListener('click', () => {
            this.exportLogs();
        });
    }
    
    setupWebSocketConnections() {
        // 操作结果连接
        this.wsConnections.operations = new WebSocket('ws://localhost:8080/ws/operations');
        
        this.wsConnections.operations.onopen = () => {
            this.updateConnectionStatus('connected');
            console.log('操作 WebSocket 连接成功');
        };
        
        this.wsConnections.operations.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleOperationUpdate(data);
        };
        
        this.wsConnections.operations.onclose = () => {
            this.updateConnectionStatus('disconnected');
            console.log('操作 WebSocket 连接断开');
            // 5秒后重连
            setTimeout(() => this.setupWebSocketConnections(), 5000);
        };
        
        // 日志连接
        this.wsConnections.logs = new WebSocket('ws://localhost:8080/ws/logs');
        
        this.wsConnections.logs.onmessage = (event) => {
            const logEntry = JSON.parse(event.data);
            this.handleLogEntry(logEntry);
        };
    }
    
    async checkServerHealth() {
        try {
            const response = await fetch('/api/health');
            const health = await response.json();
            
            if (health.status === 'healthy') {
                this.updateConnectionStatus('connected');
                this.updateServerInfo(health);
            }
        } catch (error) {
            console.error('服务器健康检查失败:', error);
            this.updateConnectionStatus('error');
        }
    }
    
    switchView(viewName) {
        // 隐藏所有视图
        const views = document.querySelectorAll('.view-container > *');
        views.forEach(view => view.style.display = 'none');
        
        // 更新导航状态
        const navLinks = document.querySelectorAll('[data-view]');
        navLinks.forEach(link => link.classList.remove('active'));
        document.querySelector(`[data-view="${viewName}"]`)?.classList.add('active');
        
        // 显示目标视图
        this.currentView = viewName;
        this.loadView(viewName);
    }
    
    loadView(viewName) {
        const viewContainer = document.getElementById('viewContainer');
        
        switch (viewName) {
            case 'file-browser':
                this.loadFileBrowser();
                break;
            case 'file-operations':
                this.loadFileOperations();
                break;
            case 'dir-tree':
                this.loadDirectoryTree();
                break;
            case 'process-monitor':
                this.loadProcessMonitor();
                break;
            case 'acl-manager':
                this.loadACLManager();
                break;
            default:
                this.loadDefaultView();
        }
    }
    
    loadFileBrowser() {
        const fileExplorer = document.getElementById('fileExplorer');
        if (fileExplorer) {
            fileExplorer.style.display = 'block';
            // 触发组件刷新
            fileExplorer.dispatchEvent(new CustomEvent('refresh'));
        }
    }
    
    loadFileOperations() {
        const operationPanel = document.getElementById('operationPanel');
        if (operationPanel) {
            operationPanel.style.display = 'block';
        }
    }
    
    loadDirectoryTree() {
        // 动态创建目录树视图
        const viewContainer = document.getElementById('viewContainer');
        viewContainer.innerHTML = `
            <div class="directory-tree-view">
                <div class="tree-header">
                    <h2>🌳 目录树结构</h2>
                    <div class="tree-controls">
                        <input type="text" id="treePathInput" placeholder="输入路径..." value="C:\\">
                        <button id="loadTreeBtn">加载</button>
                        <button id="expandAllBtn">展开全部</button>
                        <button id="collapseAllBtn">折叠全部</button>
                    </div>
                </div>
                <div class="tree-content" id="treeContent">
                    <div class="loading">🔄 加载中...</div>
                </div>
            </div>
        `;
        
        // 设置事件监听
        document.getElementById('loadTreeBtn')?.addEventListener('click', () => {
            const path = document.getElementById('treePathInput').value;
            this.loadDirectoryTreeData(path);
        });
        
        // 自动加载默认路径
        this.loadDirectoryTreeData('C:\\');
    }
    
    async loadDirectoryTreeData(path) {
        const treeContent = document.getElementById('treeContent');
        treeContent.innerHTML = '<div class="loading">🔄 加载中...</div>';
        
        try {
            const response = await fetch('/api/directories', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    operation: 'dir_tree',
                    path: path,
                    options: { max_depth: 3 }
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.renderDirectoryTree(result.data.tree, treeContent);
            } else {
                treeContent.innerHTML = `<div class="error">❌ 加载失败: ${result.message}</div>`;
            }
        } catch (error) {
            treeContent.innerHTML = `<div class="error">❌ 网络错误: ${error.message}</div>`;
        }
    }
    
    renderDirectoryTree(treeData, container) {
        // 渲染目录树的递归函数
        function renderNode(node, level = 0) {
            const indent = '  '.repeat(level);
            const icon = node.is_directory ? '📁' : '📄';
            const size = node.is_directory ? '' : ` (${formatFileSize(node.size || 0)})`;
            
            let html = `<div class="tree-node level-${level}" data-path="${node.path}">`;
            html += `${indent}${icon} ${node.name}${size}`;
            html += '</div>';
            
            if (node.children && node.children.length > 0) {
                for (const child of node.children) {
                    html += renderNode(child, level + 1);
                }
            }
            
            return html;
        }
        
        container.innerHTML = renderNode(treeData);
        
        // 添加点击事件
        container.querySelectorAll('.tree-node').forEach(node => {
            node.addEventListener('click', (e) => {
                const path = e.target.getAttribute('data-path');
                this.handleTreeNodeClick(path);
            });
        });
    }
    
    handleTreeNodeClick(path) {
        console.log('点击了路径:', path);
        // 可以在这里添加更多交互逻辑
    }
    
    loadDefaultView() {
        const viewContainer = document.getElementById('viewContainer');
        viewContainer.innerHTML = `
            <div class="default-view">
                <div class="welcome-message">
                    <h2>🚀 欢迎使用 Windows 文件操作 MCP 服务器</h2>
                    <p>请从左侧菜单选择您需要的功能。</p>
                    <div class="feature-cards">
                        <div class="feature-card" data-view="file-browser">
                            <h3>📂 文件浏览</h3>
                            <p>浏览和管理您的文件</p>
                        </div>
                        <div class="feature-card" data-view="dir-tree">
                            <h3>🌳 目录树</h3>
                            <p>查看完整的目录结构</p>
                        </div>
                        <div class="feature-card" data-view="process-monitor">
                            <h3>⚙️ 进程监控</h3>
                            <p>监控系统进程和文件锁定</p>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // 添加快捷导航事件
        viewContainer.querySelectorAll('.feature-card[data-view]').forEach(card => {
            card.addEventListener('click', (e) => {
                const view = e.currentTarget.getAttribute('data-view');
                this.switchView(view);
            });
        });
    }
    
    handleOperationUpdate(data) {
        this.operationCount++;
        this.updateOperationCount(this.operationCount);
        
        // 显示通知
        this.showNotification(
            data.type === 'operation_complete' ? '✅' : '❌',
            `操作 ${data.operation} ${data.result?.success ? '完成' : '失败'}`,
            data.result?.success ? 'success' : 'error'
        );
    }
    
    handleLogEntry(logEntry) {
        // 将日志条目传递给日志查看器组件
        const logViewer = document.getElementById('logViewer');
        if (logViewer && typeof logViewer.addLogEntry === 'function') {
            logViewer.addLogEntry(logEntry);
        }
    }
    
    updateConnectionStatus(status) {
        this.connectionStatus = status;
        const statusElement = document.getElementById('connectionStatus');
        const indicator = statusElement?.querySelector('.status-indicator');
        const text = statusElement?.querySelector('.status-text');
        
        if (indicator && text) {
            switch (status) {
                case 'connected':
                    indicator.style.background = '#4caf50';
                    text.textContent = '已连接';
                    break;
                case 'disconnected':
                    indicator.style.background = '#f44336';
                    text.textContent = '已断开';
                    break;
                case 'error':
                    indicator.style.background = '#ff9800';
                    text.textContent = '连接错误';
                    break;
            }
        }
    }
    
    updateServerInfo(health) {
        document.getElementById('serverStatus').textContent = 
            `服务器状态: 运行中 (工具: ${health.tools_count})`;
    }
    
    updateOperationCount(count) {
        document.getElementById('operationCount').textContent = `操作数: ${count}`;
    }
    
    showNotification(icon, message, type = 'info') {
        // 创建通知元素
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.innerHTML = `
            <span class="notification-icon">${icon}</span>
            <span class="notification-message">${message}</span>
            <button class="notification-close">×</button>
        `;
        
        // 添加到页面
        document.body.appendChild(notification);
        
        // 自动消失
        setTimeout(() => {
            notification.remove();
        }, 5000);
        
        // 手动关闭
        notification.querySelector('.notification-close').addEventListener('click', () => {
            notification.remove();
        });
    }
    
    refreshCurrentView() {
        this.loadView(this.currentView);
        this.updateLastUpdate();
    }
    
    updateLastUpdate() {
        const now = new Date();
        document.getElementById('lastUpdate').textContent = 
            `最后更新: ${now.toLocaleTimeString()}`;
    }
    
    showSettings() {
        // 显示设置对话框的简单实现
        alert('设置功能尚未实现');
    }
    
    clearLogs() {
        const logViewer = document.getElementById('logViewer');
        if (logViewer && typeof logViewer.clearLogs === 'function') {
            logViewer.clearLogs();
        }
    }
    
    exportLogs() {
        // 导出日志的简单实现
        const logs = this.getAllLogs();
        const blob = new Blob([JSON.stringify(logs, null, 2)], 
            { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = `mcp-logs-${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
        
        URL.revokeObjectURL(url);
    }
    
    getAllLogs() {
        // 获取所有日志的简单实现
        return [
            {
                timestamp: new Date().toISOString(),
                level: 'INFO',
                message: '日志导出成功'
            }
        ];
    }
    
    loadInitialView() {
        this.switchView('file-browser');
    }
}

// 工具函数
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
    const app = new WindowsMCPApp();
    app.init();
    
    // 全局对象，供调试使用
    window.mcpApp = app;
});
```

### 11.4 配置文件模板

**项目配置文件** (`config/development.json`)：
```json
{
  "server": {
    "host": "localhost",
    "port": 8080,
    "reload": true,
    "workers": 1
  },
  "mcp": {
    "strict_mode": false,
    "max_concurrent_operations": 3,
    "operation_timeout": 300
  },
  "logging": {
    "level": "DEBUG",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "logs/development.log",
    "max_file_size": "10MB",
    "backup_count": 5
  },
  "web": {
    "static_path": "static",
    "templates_path": "templates",
    "cors_origins": ["http://localhost:3000", "http://127.0.0.1:3000"]
  },
  "safety": {
    "blocked_paths": [
      "C:\\Windows\\System32\\config",
      "C:\\Windows\\System32\\drivers"
    ],
    "allowed_extensions": [".txt", ".log", ".json", ".xml", ".csv"],
    "max_file_size": "100MB",
    "require_confirmation": [
      "file_delete",
      "dir_delete",
      "win_acl_set"
    ]
  },
  "monitoring": {
    "enable_metrics": true,
    "metrics_interval": 60,
    "health_check_interval": 30
  }
}
```

**生产环境配置** (`config/production.json`)：
```json
{
  "server": {
    "host": "0.0.0.0",
    "port": 8080,
    "reload": false,
    "workers": 4
  },
  "mcp": {
    "strict_mode": true,
    "max_concurrent_operations": 10,
    "operation_timeout": 600
  },
  "logging": {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "/var/log/windows-mcp/production.log",
    "max_file_size": "50MB",
    "backup_count": 10
  },
  "web": {
    "static_path": "static",
    "templates_path": "templates",
    "cors_origins": []
  },
  "safety": {
    "blocked_paths": [
      "C:\\Windows",
      "C:\\Program Files",
      "C:\\System Volume Information"
    ],
    "allowed_extensions": [".txt", ".log", ".json", ".xml", ".csv", ".md"],
    "max_file_size": "1GB",
    "require_confirmation": [
      "file_delete",
      "dir_delete",
      "file_move",
      "dir_copy",
      "win_acl_set",
      "win_compress",
      "win_encrypt"
    ]
  },
  "monitoring": {
    "enable_metrics": true,
    "metrics_interval": 30,
    "health_check_interval": 15,
    "alert_thresholds": {
      "error_rate": 0.05,
      "response_time": 5.0,
      "memory_usage": 0.8
    }
  }
}
```

### 11.5 Docker部署配置

**Dockerfile**：
```dockerfile
# 使用官方Python镜像
FROM python:3.11-slim-bullseye

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY requirements.txt .
COPY pyproject.toml .
COPY README.md .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制源代码
COPY windows_file_operations_mcp/ ./windows_file_operations_mcp/
COPY static/ ./static/
COPY templates/ ./templates/
COPY config/ ./config/

# 安装项目
RUN pip install -e .

# 创建非 root 用户
RUN useradd -m -u 1000 mcpuser && chown -R mcpuser:mcpuser /app
USER mcpuser

# 创建日志目录
RUN mkdir -p /app/logs

# 暴露端口
EXPOSE 8080

# 设置环境变量
ENV PYTHONPATH=/app
ENV WINDOWS_MCP_CONFIG=/app/config/production.json

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/api/health || exit 1

# 启动命令
CMD ["python", "-m", "windows_file_operations_mcp.web_server", \
     "--host", "0.0.0.0", \
     "--port", "8080", \
     "--log-level", "info"]
```

**docker-compose.yml**：
```yaml
version: '3.8'

services:
  windows-mcp-server:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8080:8080"
    environment:
      - WINDOWS_MCP_HOST=0.0.0.0
      - WINDOWS_MCP_PORT=8080
      - WINDOWS_MCP_LOG_LEVEL=INFO
      - WINDOWS_MCP_STRICT_MODE=true
    volumes:
      - ./logs:/app/logs
      - ./config:/app/config:ro
      - ./data:/app/data  # 用于数据持久化
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    networks:
      - mcp-network

  # 反向代理 (Nginx)
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro  # SSL证书
    depends_on:
      - windows-mcp-server
    restart: unless-stopped
    networks:
      - mcp-network

  # 日志收集 (ELK Stack 简化版)
  elasticsearch:
    image: elasticsearch:7.17.0
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    volumes:
      - es-data:/usr/share/elasticsearch/data
    networks:
      - mcp-network

  kibana:
    image: kibana:7.17.0
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
    depends_on:
      - elasticsearch
    networks:
      - mcp-network

volumes:
  es-data:
    driver: local

networks:
  mcp-network:
    driver: bridge
```

### 11.6 性能监控和告警

**性能指标收集** (`monitoring/metrics.py`)：
```python
"""性能指标收集和分析"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, field
import psutil
import json

@dataclass
class MetricPoint:
    """Single metric data point"""
    timestamp: datetime
    value: float
    tags: Dict[str, str] = field(default_factory=dict)

@dataclass
class SystemMetrics:
    """System-level metrics"""
    cpu_percent: float
    memory_percent: float
    disk_usage_percent: float
    network_bytes_sent: int
    network_bytes_recv: int
    process_count: int
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class ApplicationMetrics:
    """Application-level metrics"""
    request_count: int
    error_count: int
    active_operations: int
    average_response_time: float
    websocket_connections: int
    mcp_tool_executions: int
    timestamp: datetime = field(default_factory=datetime.now)

class MetricsCollector:
    """Metrics collection and aggregation"""
    
    def __init__(self):
        self.system_metrics: List[SystemMetrics] = []
        self.app_metrics: List[ApplicationMetrics] = []
        self.request_times: List[float] = []
        self.max_history = 1000  # Keep last 1000 data points
        
    def collect_system_metrics(self) -> SystemMetrics:
        """Collect current system metrics"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        network = psutil.net_io_counters()
        
        metrics = SystemMetrics(
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            disk_usage_percent=(disk.used / disk.total) * 100,
            network_bytes_sent=network.bytes_sent,
            network_bytes_recv=network.bytes_recv,
            process_count=len(psutil.pids())
        )
        
        self.system_metrics.append(metrics)
        if len(self.system_metrics) > self.max_history:
            self.system_metrics = self.system_metrics[-self.max_history:]
            
        return metrics
    
    def record_request(self, response_time: float, error: bool = False):
        """Record a request with response time"""
        self.request_times.append(response_time)
        if len(self.request_times) > self.max_history:
            self.request_times = self.request_times[-self.max_history:]
    
    def get_metrics_summary(self, period_minutes: int = 5) -> Dict:
        """Get metrics summary for the specified period"""
        cutoff_time = datetime.now() - timedelta(minutes=period_minutes)
        
        # Filter recent system metrics
        recent_system = [
            m for m in self.system_metrics 
            if m.timestamp >= cutoff_time
        ]
        
        if not recent_system:
            return {"error": "No metrics available for the specified period"}
        
        # Calculate averages
        avg_cpu = sum(m.cpu_percent for m in recent_system) / len(recent_system)
        avg_memory = sum(m.memory_percent for m in recent_system) / len(recent_system)
        avg_disk = sum(m.disk_usage_percent for m in recent_system) / len(recent_system)
        
        # Calculate request metrics
        recent_requests = self.request_times[-100:]  # Last 100 requests
        avg_response_time = sum(recent_requests) / len(recent_requests) if recent_requests else 0
        
        return {
            "period_minutes": period_minutes,
            "system": {
                "cpu_percent": round(avg_cpu, 2),
                "memory_percent": round(avg_memory, 2),
                "disk_usage_percent": round(avg_disk, 2),
                "data_points": len(recent_system)
            },
            "application": {
                "average_response_time": round(avg_response_time, 3),
                "total_requests": len(recent_requests)
            },
            "timestamp": datetime.now().isoformat()
        }
    
    def export_metrics(self, format: str = "json") -> str:
        """Export metrics in specified format"""
        data = {
            "system_metrics": [
                {
                    "timestamp": m.timestamp.isoformat(),
                    "cpu_percent": m.cpu_percent,
                    "memory_percent": m.memory_percent,
                    "disk_usage_percent": m.disk_usage_percent,
                    "process_count": m.process_count
                }
                for m in self.system_metrics[-100:]  # Last 100 points
            ],
            "request_times": self.request_times[-100:],
            "export_timestamp": datetime.now().isoformat()
        }
        
        if format == "json":
            return json.dumps(data, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")

# 全局指标收集器实例
metrics_collector = MetricsCollector()

async def start_metrics_collection(interval_seconds: int = 60):
    """Start periodic metrics collection"""
    while True:
        try:
            metrics_collector.collect_system_metrics()
            await asyncio.sleep(interval_seconds)
        except Exception as e:
            print(f"Metrics collection error: {e}")
            await asyncio.sleep(interval_seconds)
```

| 日志级别 | 记录内容 | 用途 |
|----------|----------|------|
| DEBUG | 详细的操作步骤、参数信息 | 开发调试 |
| INFO | 操作成功、状态变化 | 运维监控 |
| WARNING | 安全检查阻止、权限不足 | 安全审计 |
| ERROR | 操作失败、系统错误 | 故障排查 |
| CRITICAL | 服务启动失败、系统崩溃 | 紧急响应 |

### 10.2 性能监控指标

```mermaid
graph LR
    A[性能指标] --> B[操作计数]
    A --> C[响应时间]
    A --> D[错误率]
    A --> E[并发数]
    
    B --> F[每秒操作数]
    C --> G[平均响应时间]
    D --> H[错误百分比]
    E --> I[活跃连接数]
```

### 10.3 健康检查

- **服务可用性**: MCP协议响应正常
- **功能完整性**: 关键工具可正常执行
- **安全状态**: 安全管理器工作正常
- **系统资源**: 内存、CPU使用率正常