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
        
        console.log('MCP Web Interface initialized');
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
                    safetyModeElement.innerHTML = '<span class="text-green"><i class="fas fa-check-circle"></i> Strict</span>';
                } else {
                    safetyModeElement.innerHTML = '<span class="text-yellow"><i class="fas fa-exclamation-triangle"></i> Relaxed</span>';
                }
            }
            
            this.addActivityItem('System status loaded', 'info');
        } catch (error) {
            console.error('Failed to load server status:', error);
            this.addActivityItem('Failed to load server status', 'error');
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

    async executeOperation(toolName, arguments) {
        try {
            const response = await fetch('/api/tools/execute', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    tool_name: toolName,
                    arguments: arguments
                })
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.addActivityItem(`${toolName} completed successfully`, 'success');
            } else {
                this.addActivityItem(`${toolName} failed: ${result.message}`, 'error');
            }
            
            return result;
        } catch (error) {
            console.error('Operation failed:', error);
            this.addActivityItem(`${toolName} failed: ${error.message}`, 'error');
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
            <label for="file-operation-type">Operation Type:</label>
            <select id="file-operation-type" class="form-input">
                <option value="create">Create File</option>
                <option value="delete">Delete File</option>
                <option value="copy">Copy File</option>
                <option value="move">Move File</option>
                <option value="info">Get File Info</option>
            </select>
        </div>
        <div class="form-group">
            <label for="file-path">File Path:</label>
            <input type="text" id="file-path" class="form-input" placeholder="C:\\path\\to\\file.txt">
        </div>
        <div class="form-group" id="file-destination-group" style="display: none;">
            <label for="file-destination">Destination:</label>
            <input type="text" id="file-destination" class="form-input" placeholder="C:\\path\\to\\destination">
        </div>
        <div class="form-group" id="file-content-group" style="display: none;">
            <label for="file-content">File Content:</label>
            <textarea id="file-content" class="form-input" rows="4" placeholder="Enter file content..."></textarea>
        </div>
        <div class="form-group">
            <label>
                <input type="checkbox" id="file-confirm" class="form-checkbox">
                Confirm destructive operations
            </label>
        </div>
        <div class="form-group">
            <button class="btn btn-primary" onclick="executeFileOperation()">Execute</button>
            <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
        </div>
    `;
    
    mcpInterface.showModal('File Operations', content);
    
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
        alert('Please enter a file path');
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
        alert(`Operation failed: ${error.message}`);
    }
}

function showDirectoryOperations() {
    const content = `
        <div class="form-group">
            <label for="dir-operation-type">Operation Type:</label>
            <select id="dir-operation-type" class="form-input">
                <option value="create">Create Directory</option>
                <option value="delete">Delete Directory</option>
                <option value="list">List Contents</option>
                <option value="tree">Directory Tree</option>
            </select>
        </div>
        <div class="form-group">
            <label for="dir-path">Directory Path:</label>
            <input type="text" id="dir-path" class="form-input" placeholder="C:\\path\\to\\directory">
        </div>
        <div class="form-group">
            <label>
                <input type="checkbox" id="dir-recursive" class="form-checkbox">
                Recursive operation
            </label>
        </div>
        <div class="form-group">
            <label>
                <input type="checkbox" id="dir-confirm" class="form-checkbox">
                Confirm destructive operations
            </label>
        </div>
        <div class="form-group">
            <button class="btn btn-primary" onclick="executeDirectoryOperation()">Execute</button>
            <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
        </div>
    `;
    
    mcpInterface.showModal('Directory Operations', content);
}

async function executeDirectoryOperation() {
    const operationType = document.getElementById('dir-operation-type').value;
    const dirPath = document.getElementById('dir-path').value;
    const recursive = document.getElementById('dir-recursive').checked;
    const confirm = document.getElementById('dir-confirm').checked;
    
    if (!dirPath) {
        alert('Please enter a directory path');
        return;
    }
    
    const toolName = `dir_${operationType}`;
    const arguments = {
        path: dirPath,
        recursive: recursive,
        confirm: confirm
    };
    
    try {
        await mcpInterface.executeOperation(toolName, arguments);
        mcpInterface.closeModal();
    } catch (error) {
        alert(`Operation failed: ${error.message}`);
    }
}

function showSystemMonitor() {
    const content = `
        <div class="form-group">
            <h4>System Information</h4>
            <p>Monitor system resources and file locks</p>
        </div>
        <div class="form-group">
            <button class="btn btn-primary" onclick="checkDiskUsage()">Check Disk Usage</button>
            <button class="btn btn-primary" onclick="listProcesses()">List Processes</button>
        </div>
        <div id="system-results" class="mt-2"></div>
        <div class="form-group mt-3">
            <button class="btn btn-secondary" onclick="closeModal()">Close</button>
        </div>
    `;
    
    mcpInterface.showModal('System Monitor', content);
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
                    <h4>Disk Usage (C:)</h4>
                    <p>Total: ${(data.total / 1024 / 1024 / 1024).toFixed(2)} GB</p>
                    <p>Used: ${(data.used / 1024 / 1024 / 1024).toFixed(2)} GB</p>
                    <p>Free: ${(data.free / 1024 / 1024 / 1024).toFixed(2)} GB</p>
                    <p>Usage: ${data.percent.toFixed(1)}%</p>
                </div>
            `;
        } else {
            resultsDiv.innerHTML = `<p class="text-red">Error: ${result.message}</p>`;
        }
    } catch (error) {
        console.error('Failed to check disk usage:', error);
    }
}

function showSafetySettings() {
    const content = `
        <div class="form-group">
            <h4>Safety Configuration</h4>
            <p>Configure safety settings and restrictions</p>
        </div>
        <div class="form-group">
            <label>
                <input type="checkbox" id="strict-mode" class="form-checkbox">
                Enable Strict Mode
            </label>
        </div>
        <div class="form-group">
            <label for="blocked-paths">Blocked Paths (one per line):</label>
            <textarea id="blocked-paths" class="form-input" rows="4" placeholder="C:\\Windows\\System32&#10;C:\\Program Files"></textarea>
        </div>
        <div class="form-group">
            <button class="btn btn-primary" onclick="updateSafetySettings()">Update Settings</button>
            <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
        </div>
    `;
    
    mcpInterface.showModal('Safety Settings', content);
    
    // Load current settings
    loadCurrentSafetySettings();
}

async function loadCurrentSafetySettings() {
    try {
        const response = await fetch('/api/safety/status');
        const status = await response.json();
        
        document.getElementById('strict-mode').checked = status.strict_mode;
        // Note: In a real implementation, you'd load the actual blocked paths
    } catch (error) {
        console.error('Failed to load safety settings:', error);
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
            mcpInterface.addActivityItem('Safety settings updated', 'success');
            mcpInterface.loadServerStatus(); // Reload status
            mcpInterface.closeModal();
        } else {
            alert(`Failed to update settings: ${result.message || 'Unknown error'}`);
        }
    } catch (error) {
        console.error('Failed to update safety settings:', error);
        alert(`Failed to update settings: ${error.message}`);
    }
}

function closeModal() {
    mcpInterface.closeModal();
}

// Initialize the interface when DOM is loaded
let mcpInterface;

document.addEventListener('DOMContentLoaded', function() {
    mcpInterface = new MCPWebInterface();
});

// Global interface reference for debugging
window.mcpInterface = mcpInterface;