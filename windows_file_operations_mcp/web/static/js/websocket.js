// WebSocket处理程序，用于实时通信

class WebSocketHandler {
    constructor() {
        this.operationsWS = null;
        this.logsWS = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.isConnected = false;
        
        this.init();
    }

    init() {
        this.connect();
        
        // 在页面可见性改变时重新连接
        document.addEventListener('visibilitychange', () => {
            if (!document.hidden && !this.isConnected) {
                this.connect();
            }
        });
    }

    connect() {
        this.connectOperationsWebSocket();
        this.connectLogsWebSocket();
    }

    connectOperationsWebSocket() {
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/operations`;
            
            this.operationsWS = new WebSocket(wsUrl);
            
            this.operationsWS.onopen = () => {
                console.log('操作WebSocket已连接');
                this.isConnected = true;
                this.reconnectAttempts = 0;
                this.updateConnectionStatus(true);
            };
            
            this.operationsWS.onmessage = (event) => {
                this.handleOperationsMessage(JSON.parse(event.data));
            };
            
            this.operationsWS.onclose = () => {
                console.log('操作WebSocket已断开');
                this.isConnected = false;
                this.updateConnectionStatus(false);
                this.scheduleReconnect();
            };
            
            this.operationsWS.onerror = (error) => {
                console.error('操作WebSocket错误:', error);
                this.updateConnectionStatus(false);
            };
            
        } catch (error) {
            console.error('创建操作WebSocket失败:', error);
            this.scheduleReconnect();
        }
    }

    connectLogsWebSocket() {
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/logs`;
            
            this.logsWS = new WebSocket(wsUrl);
            
            this.logsWS.onopen = () => {
                console.log('日志WebSocket已连接');
            };
            
            this.logsWS.onmessage = (event) => {
                this.handleLogsMessage(JSON.parse(event.data));
            };
            
            this.logsWS.onclose = () => {
                console.log('日志WebSocket已断开');
            };
            
            this.logsWS.onerror = (error) => {
                console.error('日志WebSocket错误:', error);
            };
            
        } catch (error) {
            console.error('创建日志WebSocket失败:', error);
        }
    }

    handleOperationsMessage(message) {
        console.log('Operations message received:', message);
        
        switch (message.type) {
            case 'tool_result':
                this.handleToolResult(message);
                break;
            case 'progress':
                this.handleProgress(message);
                break;
            case 'operation_cancelled':
                this.handleOperationCancelled(message);
                break;
            case 'error':
                this.handleError(message);
                break;
            default:
                console.log('Unknown operations message type:', message.type);
        }
    }

    handleLogsMessage(message) {
        console.log('Logs message received:', message);
        
        switch (message.type) {
            case 'log':
                this.handleLogMessage(message);
                break;
            case 'keepalive':
                // Just acknowledge keepalive
                break;
            default:
                console.log('Unknown logs message type:', message.type);
        }
    }

    handleToolResult(message) {
        const { request_id, tool_name, result } = message;
        
        // 根据工具结果更新UI
        if (window.mcpInterface) {
            if (result.success) {
                window.mcpInterface.addActivityItem(
                    `${tool_name} 执行成功`,
                    'success'
                );
            } else {
                window.mcpInterface.addActivityItem(
                    `${tool_name} 执行失败: ${result.message}`,
                    'error'
                );
            }
        }
        
        // 触发自定义事件给任何监听器
        this.dispatchCustomEvent('toolResult', { request_id, tool_name, result });
    }

    handleProgress(message) {
        const { operation_id, current, total, percent_complete, status, message: progressMessage } = message;
        
        // 更新UI中的进度
        console.log(`${operation_id}的进度: ${percent_complete}% - ${progressMessage}`);
        
        // 触发自定义事件
        this.dispatchCustomEvent('progress', message);
    }

    handleOperationCancelled(message) {
        const { operation_id } = message;
        
        if (window.mcpInterface) {
            window.mcpInterface.addActivityItem(
                `操作 ${operation_id} 已取消`,
                'warning'
            );
        }
        
        // 触发自定义事件
        this.dispatchCustomEvent('operationCancelled', message);
    }

    handleError(message) {
        console.error('WebSocket错误消息:', message);
        
        if (window.mcpInterface) {
            window.mcpInterface.addActivityItem(
                `错误: ${message.message}`,
                'error'
            );
        }
        
        // 触发自定义事件
        this.dispatchCustomEvent('error', message);
    }

    handleLogMessage(message) {
        const { level, message: logMessage, timestamp } = message;
        
        // 如果是重要消息，添加到活动日志
        if (level === 'error' || level === 'warning') {
            if (window.mcpInterface) {
                window.mcpInterface.addActivityItem(
                    logMessage,
                    level === 'error' ? 'error' : 'warning',
                    new Date(timestamp).toLocaleTimeString()
                );
            }
        }
        
        // 触发自定义事件
        this.dispatchCustomEvent('logMessage', message);
    }

    executeToolViaWebSocket(toolName, args) {
        if (!this.operationsWS || this.operationsWS.readyState !== WebSocket.OPEN) {
            throw new Error('Operations WebSocket is not connected');
        }
        
        const requestId = this.generateRequestId();
        
        const message = {
            type: 'execute_tool',
            request_id: requestId,
            tool_name: toolName,
            arguments: args
        };
        
        this.operationsWS.send(JSON.stringify(message));
        
        return requestId;
    }

    getProgressViaWebSocket(operationId) {
        if (!this.operationsWS || this.operationsWS.readyState !== WebSocket.OPEN) {
            throw new Error('操作WebSocket未连接');
        }
        
        const message = {
            type: 'get_progress',
            operation_id: operationId
        };
        
        this.operationsWS.send(JSON.stringify(message));
    }

    cancelOperationViaWebSocket(operationId) {
        if (!this.operationsWS || this.operationsWS.readyState !== WebSocket.OPEN) {
            throw new Error('操作WebSocket未连接');
        }
        
        const message = {
            type: 'cancel_operation',
            operation_id: operationId
        };
        
        this.operationsWS.send(JSON.stringify(message));
    }

    updateConnectionStatus(connected) {
        const statusElement = document.getElementById('connection-status');
        if (statusElement) {
            if (connected) {
                statusElement.innerHTML = '<i class="fas fa-circle text-green"></i> 已连接';
            } else {
                statusElement.innerHTML = '<i class="fas fa-circle text-red"></i> 已断开';
            }
        }
    }

    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.log('已达到最大重连接尝试次数');
            return;
        }
        
        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1); // Exponential backoff
        
        console.log(`计划在${delay}ms后进行第${this.reconnectAttempts}次重连接尝试`);
        
        setTimeout(() => {
            if (!this.isConnected) {
                this.connect();
            }
        }, delay);
    }

    generateRequestId() {
        return 'req_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }

    dispatchCustomEvent(eventType, data) {
        const event = new CustomEvent(`ws_${eventType}`, {
            detail: data
        });
        document.dispatchEvent(event);
    }

    // 供外部使用的公共方法
    isConnectedToOperations() {
        return this.operationsWS && this.operationsWS.readyState === WebSocket.OPEN;
    }

    isConnectedToLogs() {
        return this.logsWS && this.logsWS.readyState === WebSocket.OPEN;
    }

    close() {
        if (this.operationsWS) {
            this.operationsWS.close();
        }
        if (this.logsWS) {
            this.logsWS.close();
        }
    }
}

// WebSocket事件的事件监听器
document.addEventListener('ws_toolResult', (event) => {
    console.log('工具结果事件:', event.detail);
});

document.addEventListener('ws_progress', (event) => {
    console.log('进度事件:', event.detail);
});

document.addEventListener('ws_error', (event) => {
    console.error('WebSocket错误事件:', event.detail);
});

// 导出供其他模块使用
window.WebSocketHandler = WebSocketHandler;