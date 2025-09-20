// WebSocket handler for real-time communication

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
        
        // Reconnect on page visibility change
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
                console.log('Operations WebSocket connected');
                this.isConnected = true;
                this.reconnectAttempts = 0;
                this.updateConnectionStatus(true);
            };
            
            this.operationsWS.onmessage = (event) => {
                this.handleOperationsMessage(JSON.parse(event.data));
            };
            
            this.operationsWS.onclose = () => {
                console.log('Operations WebSocket disconnected');
                this.isConnected = false;
                this.updateConnectionStatus(false);
                this.scheduleReconnect();
            };
            
            this.operationsWS.onerror = (error) => {
                console.error('Operations WebSocket error:', error);
                this.updateConnectionStatus(false);
            };
            
        } catch (error) {
            console.error('Failed to create operations WebSocket:', error);
            this.scheduleReconnect();
        }
    }

    connectLogsWebSocket() {
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/logs`;
            
            this.logsWS = new WebSocket(wsUrl);
            
            this.logsWS.onopen = () => {
                console.log('Logs WebSocket connected');
            };
            
            this.logsWS.onmessage = (event) => {
                this.handleLogsMessage(JSON.parse(event.data));
            };
            
            this.logsWS.onclose = () => {
                console.log('Logs WebSocket disconnected');
            };
            
            this.logsWS.onerror = (error) => {
                console.error('Logs WebSocket error:', error);
            };
            
        } catch (error) {
            console.error('Failed to create logs WebSocket:', error);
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
        
        // Update UI based on tool result
        if (window.mcpInterface) {
            if (result.success) {
                window.mcpInterface.addActivityItem(
                    `${tool_name} completed successfully`,
                    'success'
                );
            } else {
                window.mcpInterface.addActivityItem(
                    `${tool_name} failed: ${result.message}`,
                    'error'
                );
            }
        }
        
        // Trigger custom event for any listeners
        this.dispatchCustomEvent('toolResult', { request_id, tool_name, result });
    }

    handleProgress(message) {
        const { operation_id, current, total, percent_complete, status, message: progressMessage } = message;
        
        // Update progress in UI
        console.log(`Progress for ${operation_id}: ${percent_complete}% - ${progressMessage}`);
        
        // Trigger custom event
        this.dispatchCustomEvent('progress', message);
    }

    handleOperationCancelled(message) {
        const { operation_id } = message;
        
        if (window.mcpInterface) {
            window.mcpInterface.addActivityItem(
                `Operation ${operation_id} cancelled`,
                'warning'
            );
        }
        
        // Trigger custom event
        this.dispatchCustomEvent('operationCancelled', message);
    }

    handleError(message) {
        console.error('WebSocket error message:', message);
        
        if (window.mcpInterface) {
            window.mcpInterface.addActivityItem(
                `Error: ${message.message}`,
                'error'
            );
        }
        
        // Trigger custom event
        this.dispatchCustomEvent('error', message);
    }

    handleLogMessage(message) {
        const { level, message: logMessage, timestamp } = message;
        
        // Add to activity log if it's an important message
        if (level === 'error' || level === 'warning') {
            if (window.mcpInterface) {
                window.mcpInterface.addActivityItem(
                    logMessage,
                    level === 'error' ? 'error' : 'warning',
                    new Date(timestamp).toLocaleTimeString()
                );
            }
        }
        
        // Trigger custom event
        this.dispatchCustomEvent('logMessage', message);
    }

    executeToolViaWebSocket(toolName, arguments) {
        if (!this.operationsWS || this.operationsWS.readyState !== WebSocket.OPEN) {
            throw new Error('Operations WebSocket is not connected');
        }
        
        const requestId = this.generateRequestId();
        
        const message = {
            type: 'execute_tool',
            request_id: requestId,
            tool_name: toolName,
            arguments: arguments
        };
        
        this.operationsWS.send(JSON.stringify(message));
        
        return requestId;
    }

    getProgressViaWebSocket(operationId) {
        if (!this.operationsWS || this.operationsWS.readyState !== WebSocket.OPEN) {
            throw new Error('Operations WebSocket is not connected');
        }
        
        const message = {
            type: 'get_progress',
            operation_id: operationId
        };
        
        this.operationsWS.send(JSON.stringify(message));
    }

    cancelOperationViaWebSocket(operationId) {
        if (!this.operationsWS || this.operationsWS.readyState !== WebSocket.OPEN) {
            throw new Error('Operations WebSocket is not connected');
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
                statusElement.innerHTML = '<i class="fas fa-circle text-green"></i> Connected';
            } else {
                statusElement.innerHTML = '<i class="fas fa-circle text-red"></i> Disconnected';
            }
        }
    }

    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.log('Max reconnect attempts reached');
            return;
        }
        
        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1); // Exponential backoff
        
        console.log(`Scheduling reconnect attempt ${this.reconnectAttempts} in ${delay}ms`);
        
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

    // Public methods for external use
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

// Event listeners for WebSocket events
document.addEventListener('ws_toolResult', (event) => {
    console.log('Tool result event:', event.detail);
});

document.addEventListener('ws_progress', (event) => {
    console.log('Progress event:', event.detail);
});

document.addEventListener('ws_error', (event) => {
    console.error('WebSocket error event:', event.detail);
});

// Export for use in other modules
window.WebSocketHandler = WebSocketHandler;