// Main JavaScript for Windows File Operations MCP Web Interface

class MCPWebInterface {
    constructor() {
        this.wsHandler = null;
        this.activeOperations = new Map();
        this.init();
    }

    init() {
        // Initialize WebSocket connection
        this.wsHandler = new WebSocketHandler();
        
        // Set up event listeners
        this.setupEventListeners();
        
        // Load initial data
        this.loadServerStatus();
        
        console.log('MCP Web界面已初始化');
    }

    setupEventListeners() {
        // Modal close events
        window.addEventListener('click', (event) => {
            const modal = document.getElementById('operationModal');
            if (event.target === modal) {
                this.closeModal();
            }
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape') {
                this.closeModal();
            }
        });
    }

    async loadServerStatus() {
        try {
            const response = await fetch('/api/safety/status');
            const safetyStatus = await response.json();
            
            // Update safety mode display
            const safetyModeElement = document.getElementById('safety-mode');
            if (safetyModeElement) {
                if (safetyStatus.strict_mode) {
                    safetyModeElement.innerHTML = '<span class="text-green"><i class="fas fa-check-circle"></i> 严格</span>';
                } else {
                    safetyModeElement.innerHTML = '<span class="text-yellow"><i class="fas fa-exclamation-triangle"></i> 宽松</span>';
                }
            }
            
            this.addActivityItem('系统状态已加载', 'info');
        } catch (error) {
            console.error('加载服务器状态失败:', error);
            this.addActivityItem('加载服务器状态失败', 'error');
        }
    }

    showModal(title, content) {
        const modal = document.getElementById('operationModal');
        const modalTitle = document.getElementById('modal-title');
        const modalBody = document.getElementById('modal-body');
        
        modalTitle.textContent = title;
        modalBody.innerHTML = content;
        modal.style.display = 'block';
    }

    closeModal() {
        const modal = document.getElementById('operationModal');
        modal.style.display = 'none';
    }

    addActivityItem(description, type = 'info', time = null) {
        const activityLog = document.getElementById('activity-log');
        const noActivity = activityLog.querySelector('.no-activity');
        
        if (noActivity) {
            noActivity.remove();
        }
        
        const activityItem = document.createElement('div');
        activityItem.className = 'activity-item';
        
        const timeStr = time || new Date().toLocaleTimeString();
        const iconClass = this.getIconForType(type);
        
        activityItem.innerHTML = `
            <div class="activity-description">
                <i class="${iconClass}"></i> ${description}
            </div>
            <div class="activity-time">${timeStr}</div>
        `;
        
        activityLog.insertBefore(activityItem, activityLog.firstChild);
        
        // Keep only last 10 items
        const items = activityLog.querySelectorAll('.activity-item');
        if (items.length > 10) {
            items[items.length - 1].remove();
        }
    }

    getIconForType(type) {
        const icons = {
            'info': 'fas fa-info-circle text-blue',
            'success': 'fas fa-check-circle text-green',
            'warning': 'fas fa-exclamation-triangle text-yellow',
            'error': 'fas fa-times-circle text-red'
        };
        return icons[type] || icons['info'];
    }

    async executeOperation(toolName, args) {
        try {
            const response = await fetch('/api/tools/execute', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    tool_name: toolName,
                    arguments: args
                })
            });
            
            const result = await response.json();
            console.log('API响应:', result); // 调试日志
            
            if (result.success) {
                this.addActivityItem(`${toolName} 执行成功`, 'success');
            } else {
                this.addActivityItem(`${toolName} 执行失败: ${result.message}`, 'error');
            }
            
            return result; // 返回完整结果对象
        } catch (error) {
            console.error('操作失败:', error);
            this.addActivityItem(`${toolName} 执行失败: ${error.message}`, 'error');
            throw error;
        }
    }

    updateActiveOperations(count) {
        const element = document.getElementById('active-operations');
        if (element) {
            element.textContent = count;
        }
    }
}

// Global functions for modal operations
function showFileOperations() {
    const content = `
        <div class="form-group">
            <label for="file-operation-type">操作类型：</label>
            <select id="file-operation-type" class="form-input">
                <option value="create">创建文件</option>
                <option value="delete">删除文件</option>
                <option value="copy">复制文件</option>
                <option value="move">移动文件</option>
                <option value="info">获取文件信息</option>
            </select>
        </div>
        <div class="form-group">
            <label for="file-path">文件路径：</label>
            <input type="text" id="file-path" class="form-input" placeholder="C:\\path\\to\\file.txt">
        </div>
        <div class="form-group" id="file-destination-group" style="display: none;">
            <label for="file-destination">目标路径：</label>
            <input type="text" id="file-destination" class="form-input" placeholder="C:\\path\\to\\destination">
        </div>
        <div class="form-group" id="file-content-group" style="display: none;">
            <label for="file-content">文件内容：</label>
            <textarea id="file-content" class="form-input" rows="4" placeholder="输入文件内容..."></textarea>
        </div>
        <div class="form-group">
            <label>
                <input type="checkbox" id="file-confirm" class="form-checkbox">
                确认危险操作
            </label>
        </div>
        <div class="form-group">
            <button class="btn btn-primary" onclick="executeFileOperation()">执行</button>
            <button class="btn btn-secondary" onclick="closeModal()">取消</button>
        </div>
    `;
    
    mcpInterface.showModal('文件操作', content);
    
    // Set up operation type change handler
    document.getElementById('file-operation-type').addEventListener('change', function() {
        const operationType = this.value;
        const destinationGroup = document.getElementById('file-destination-group');
        const contentGroup = document.getElementById('file-content-group');
        
        // Show/hide fields based on operation type
        if (operationType === 'copy' || operationType === 'move') {
            destinationGroup.style.display = 'block';
        } else {
            destinationGroup.style.display = 'none';
        }
        
        if (operationType === 'create') {
            contentGroup.style.display = 'block';
        } else {
            contentGroup.style.display = 'none';
        }
    });
}

async function executeFileOperation() {
    const operationType = document.getElementById('file-operation-type').value;
    const filePath = document.getElementById('file-path').value;
    const destination = document.getElementById('file-destination').value;
    const content = document.getElementById('file-content').value;
    const confirm = document.getElementById('file-confirm').checked;
    
    if (!filePath) {
        alert('请输入文件路径');
        return;
    }
    
    const toolName = `file_${operationType}`;
    const arguments = {
        path: filePath,
        confirm: confirm
    };
    
    if (destination) {
        arguments.destination = destination;
    }
    
    if (content) {
        arguments.content = content;
    }
    
    try {
        await mcpInterface.executeOperation(toolName, arguments);
        mcpInterface.closeModal();
    } catch (error) {
        alert(`操作失败: ${error.message}`);
    }
}

function showDirectoryOperationResult(data, operationType) {
    console.log('显示目录操作结果:', data, '操作类型:', operationType); // 调试日志
    
    // 在模态框中添加结果显示区域
    let resultHtml = '<div class="form-group"><h4>执行结果</h4>';
    
    // 检查数据是否存在
    if (!data || typeof data !== 'object') {
        resultHtml += '<p>没有返回数据或数据格式错误</p>';
    } else if (operationType === 'tree') {
        // 显示目录树
        let hasContent = false;
        
        // 检查多种可能的数据字段
        const treeData = data.tree || data.directory_tree || data.output || data.result;
        if (treeData) {
            hasContent = true;
            resultHtml += `<div class="directory-tree">`;
            resultHtml += `<h5>目录树结构:</h5>`;
            resultHtml += `<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 300px; overflow-y: auto;">${treeData}</pre>`;
            resultHtml += `</div>`;
        }
        
        // 显示统计信息
        const summary = data.summary || data.statistics || data.stats;
        if (summary) {
            hasContent = true;
            resultHtml += `<div class="tree-summary">`;
            resultHtml += `<p><strong>统计信息:</strong></p>`;
            resultHtml += `<p>总目录数: ${summary.total_directories || summary.directories || 0}</p>`;
            resultHtml += `<p>总文件数: ${summary.total_files || summary.files || 0}</p>`;
            resultHtml += `<p>最大深度: ${summary.max_depth || summary.depth || 0}</p>`;
            resultHtml += `</div>`;
        }
        
        if (!hasContent) {
            // 如果没有找到预期的数据，显示原始数据
            resultHtml += '<h5>返回的数据:</h5>';
            resultHtml += `<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 300px; overflow-y: auto;">${JSON.stringify(data, null, 2)}</pre>`;
        }
        
    } else if (operationType === 'list') {
        // 显示目录列表
        let hasContent = false;
        
        // 检查多种可能的列表数据字段
        const items = data.items || data.contents || data.files || data.entries;
        if (items && Array.isArray(items) && items.length > 0) {
            hasContent = true;
            resultHtml += `<div class="directory-list">`;
            resultHtml += `<h5>目录内容 (${items.length} 个项目):</h5>`;
            resultHtml += `<div style="max-height: 300px; overflow-y: auto; border: 1px solid #ddd; border-radius: 4px;">`;
            
            items.forEach(item => {
                const icon = (item.type === 'directory' || item.is_directory) ? '📁' : '📄';
                const size = item.size ? formatFileSize(item.size) : '-';
                const modified = item.modified || item.modified_time || item.last_modified;
                const modifiedStr = modified ? new Date(modified).toLocaleString('zh-CN') : '-';
                
                resultHtml += `
                    <div style="padding: 8px; border-bottom: 1px solid #eee; display: flex; align-items: center;">
                        <span style="margin-right: 8px;">${icon}</span>
                        <div style="flex: 1;">
                            <div style="font-weight: bold;">${item.name}</div>
                            <small style="color: #666;">大小: ${size} | 修改时间: ${modifiedStr}</small>
                        </div>
                    </div>
                `;
            });
            
            resultHtml += `</div></div>`;
        } else if (items && Array.isArray(items) && items.length === 0) {
            hasContent = true;
            resultHtml += `<p>目录为空</p>`;
        }
        
        // 显示统计信息
        if (data.file_count !== undefined || data.directory_count !== undefined || data.summary) {
            hasContent = true;
            resultHtml += `<div class="list-summary">`;
            resultHtml += `<p><strong>统计信息:</strong></p>`;
            resultHtml += `<p>文件数: ${data.file_count || 0}</p>`;
            resultHtml += `<p>目录数: ${data.directory_count || 0}</p>`;
            if (data.total_size) {
                resultHtml += `<p>总大小: ${formatFileSize(data.total_size)}</p>`;
            }
            resultHtml += `</div>`;
        }
        
        if (!hasContent) {
            // 如果没有找到预期的数据，显示原始数据
            resultHtml += '<h5>返回的数据:</h5>';
            resultHtml += `<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 300px; overflow-y: auto;">${JSON.stringify(data, null, 2)}</pre>`;
        }
    } else {
        // 其他操作类型，显示原始数据
        resultHtml += '<h5>操作结果:</h5>';
        resultHtml += `<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 300px; overflow-y: auto;">${JSON.stringify(data, null, 2)}</pre>`;
    }
    
    resultHtml += '</div>';
    resultHtml += '<div class="form-group"><button class="btn btn-secondary" onclick="closeModal()">关闭</button></div>';
    
    // 更新模态框内容
    const modalBody = document.getElementById('modal-body');
    if (modalBody) {
        modalBody.innerHTML = resultHtml;
    } else {
        console.error('找不到modal-body元素');
        alert('显示结果失败：找不到模态框');
    }
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function showDirectoryOperations() {
    const content = `
        <div class="form-group">
            <label for="dir-operation-type">操作类型：</label>
            <select id="dir-operation-type" class="form-input">
                <option value="create">创建目录</option>
                <option value="delete">删除目录</option>
                <option value="list">列出内容</option>
                <option value="tree">目录树</option>
            </select>
        </div>
        <div class="form-group">
            <label for="dir-path">目录路径：</label>
            <input type="text" id="dir-path" class="form-input" placeholder="C:\\path\\to\\directory">
        </div>
        <div class="form-group">
            <label>
                <input type="checkbox" id="dir-recursive" class="form-checkbox">
                递归操作
            </label>
        </div>
        <div class="form-group">
            <label>
                <input type="checkbox" id="dir-confirm" class="form-checkbox">
                确认危险操作
            </label>
        </div>
        <div class="form-group">
            <button class="btn btn-primary" onclick="executeDirectoryOperation()">执行</button>
            <button class="btn btn-secondary" onclick="closeModal()">取消</button>
        </div>
    `;
    
    mcpInterface.showModal('目录操作', content);
}

async function executeDirectoryOperation() {
    const operationType = document.getElementById('dir-operation-type').value;
    const dirPath = document.getElementById('dir-path').value;
    const recursive = document.getElementById('dir-recursive').checked;
    const confirm = document.getElementById('dir-confirm').checked;
    
    if (!dirPath) {
        alert('请输入目录路径');
        return;
    }
    
    const toolName = `dir_${operationType}`;
    const arguments = {
        path: dirPath,
        recursive: recursive,
        confirm: confirm
    };
    
    try {
        const result = await mcpInterface.executeOperation(toolName, arguments);
        console.log('目录操作结果:', result); // 调试日志
        
        // 显示执行结果
        if (result && result.success) {
            if (operationType === 'tree' || operationType === 'list') {
                // 确保data字段存在
                const data = result.data || result.content || result.result || {};
                console.log('解析的数据:', data); // 调试日志
                
                // 对于目录树和列表操作，显示结果在模态框中
                showDirectoryOperationResult(data, operationType);
                return; // 不关闭模态框，让用户查看结果
            }
        } else {
            alert(`操作失败: ${result.message || '未知错误'}`);
            return;
        }
        
        mcpInterface.closeModal();
    } catch (error) {
        console.error('目录操作错误:', error);
        alert(`操作失败: ${error.message}`);
    }
}

function showSystemMonitor() {
    const content = `
        <div class="form-group">
            <h4>系统信息</h4>
            <p>监控系统资源和文件锁</p>
        </div>
        <div class="form-group">
            <button class="btn btn-primary" onclick="checkDiskUsage()">检查磁盘使用情况</button>
            <button class="btn btn-primary" onclick="listProcesses()">进程列表</button>
        </div>
        <div id="system-results" class="mt-2"></div>
        <div class="form-group mt-3">
            <button class="btn btn-secondary" onclick="closeModal()">关闭</button>
        </div>
    `;
    
    mcpInterface.showModal('系统监控', content);
}

async function checkDiskUsage() {
    try {
        const response = await fetch('/api/system/disk-usage?path=C:\\\\');
        const result = await response.json();
        
        const resultsDiv = document.getElementById('system-results');
        if (result.success) {
            const data = result.data;
            resultsDiv.innerHTML = `
                <div class="status-card">
                    <h4>磁盘使用情况 (C:)</h4>
                    <p>总容量: ${(data.total / 1024 / 1024 / 1024).toFixed(2)} GB</p>
                    <p>已使用: ${(data.used / 1024 / 1024 / 1024).toFixed(2)} GB</p>
                    <p>可用: ${(data.free / 1024 / 1024 / 1024).toFixed(2)} GB</p>
                    <p>使用率: ${data.percent.toFixed(1)}%</p>
                </div>
            `;
        } else {
            resultsDiv.innerHTML = `<p class="text-red">错误: ${result.message}</p>`;
        }
    } catch (error) {
        console.error('检查磁盘使用情况失败:', error);
    }
}

function showSafetySettings() {
    const content = `
        <div class="form-group">
            <h4>安全配置</h4>
            <p>配置安全设置和限制</p>
        </div>
        <div class="form-group">
            <label>
                <input type="checkbox" id="strict-mode" class="form-checkbox">
                启用严格模式
            </label>
        </div>
        <div class="form-group">
            <label for="blocked-paths">阻止路径 (每行一个)：</label>
            <textarea id="blocked-paths" class="form-input" rows="4" placeholder="C:\\Windows\\System32&#10;C:\\Program Files"></textarea>
        </div>
        <div class="form-group">
            <button class="btn btn-primary" onclick="updateSafetySettings()">更新设置</button>
            <button class="btn btn-secondary" onclick="closeModal()">取消</button>
        </div>
    `;
    
    mcpInterface.showModal('安全设置', content);
    
    // Load current settings
    loadCurrentSafetySettings();
}

async function loadCurrentSafetySettings() {
    try {
        const response = await fetch('/api/safety/status');
        const status = await response.json();
        
        document.getElementById('strict-mode').checked = status.strict_mode;
        // 注意：在实际实现中，您需要加载实际的阻止路径
    } catch (error) {
        console.error('加载安全设置失败:', error);
    }
}

async function updateSafetySettings() {
    const strictMode = document.getElementById('strict-mode').checked;
    const blockedPathsText = document.getElementById('blocked-paths').value;
    const blockedPaths = blockedPathsText.split('\\n').filter(path => path.trim());
    
    try {
        const response = await fetch('/api/safety/configure', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                strict_mode: strictMode,
                blocked_paths: blockedPaths
            })
        });
        
        const result = await response.json();
        
        if (response.ok) {
            mcpInterface.addActivityItem('安全设置已更新', 'success');
            mcpInterface.loadServerStatus(); // 重新加载状态
            mcpInterface.closeModal();
        } else {
            alert(`更新设置失败: ${result.message || '未知错误'}`);
        }
    } catch (error) {
        console.error('更新安全设置失败:', error);
        alert(`更新设置失败: ${error.message}`);
    }
}

function closeModal() {
    mcpInterface.closeModal();
}

// 在DOM加载完成后初始化界面
let mcpInterface;

document.addEventListener('DOMContentLoaded', function() {
    mcpInterface = new MCPWebInterface();
});

// 用于调试的全局界面引用
window.mcpInterface = mcpInterface;