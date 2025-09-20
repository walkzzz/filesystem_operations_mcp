"""WebSocket handler for real-time communication."""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from fastapi import WebSocket, WebSocketDisconnect

from ..server.mcp_server import WindowsFileOperationsMCPServer

logger = logging.getLogger(__name__)


class WebSocketHandler:
    """Handles WebSocket connections for real-time communication."""

    def __init__(self, mcp_server: WindowsFileOperationsMCPServer) -> None:
        """Initialize WebSocket handler.
        
        Args:
            mcp_server: The MCP server instance
        """
        self.mcp_server = mcp_server
        self.active_connections: Set[WebSocket] = set()
        self.log_connections: Set[WebSocket] = set()
        logger.info("WebSocket handler initialized")

    async def handle_operations_websocket(self, websocket: WebSocket) -> None:
        """Handle operations WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info("New operations WebSocket connection established")
        
        try:
            while True:
                # Receive message from client
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle different message types
                if message.get("type") == "execute_tool":
                    await self._handle_tool_execution(websocket, message)
                elif message.get("type") == "get_progress":
                    await self._handle_progress_request(websocket, message)
                elif message.get("type") == "cancel_operation"):
                    await self._handle_cancel_operation(websocket, message)
                else:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": f"Unknown message type: {message.get('type')}"
                    }))
        
        except WebSocketDisconnect:
            logger.info("Operations WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error in operations WebSocket: {e}")
        finally:
            self.active_connections.discard(websocket)

    async def handle_logs_websocket(self, websocket: WebSocket) -> None:
        """Handle logs WebSocket connection."""
        await websocket.accept()
        self.log_connections.add(websocket)
        logger.info("New logs WebSocket connection established")
        
        try:
            # Send initial log message
            await websocket.send_text(json.dumps({
                "type": "log",
                "level": "info",
                "message": "Connected to log stream",
                "timestamp": datetime.now().isoformat()
            }))
            
            # Keep connection alive and send periodic updates
            while True:
                await asyncio.sleep(30)  # Send keepalive every 30 seconds
                await websocket.send_text(json.dumps({
                    "type": "keepalive",
                    "timestamp": datetime.now().isoformat()
                }))
        
        except WebSocketDisconnect:
            logger.info("Logs WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error in logs WebSocket: {e}")
        finally:
            self.log_connections.discard(websocket)

    async def _handle_tool_execution(self, websocket: WebSocket, message: Dict[str, Any]) -> None:
        """Handle tool execution request via WebSocket."""
        try:
            tool_name = message.get("tool_name")
            arguments = message.get("arguments", {})
            request_id = message.get("request_id")
            
            # Execute tool
            result = await self.mcp_server.tool_registry.execute_tool(tool_name, arguments)
            
            # Convert result to dict
            if hasattr(result, 'to_dict'):
                result_dict = result.to_dict()
            elif isinstance(result, dict):
                result_dict = result
            else:
                result_dict = {"result": str(result)}
            
            # Send response
            response = {
                "type": "tool_result",
                "request_id": request_id,
                "tool_name": tool_name,
                "result": result_dict,
                "timestamp": datetime.now().isoformat()
            }
            
            await websocket.send_text(json.dumps(response))
        
        except Exception as e:
            logger.error(f"Error executing tool via WebSocket: {e}")
            error_response = {
                "type": "error",
                "request_id": message.get("request_id"),
                "message": f"Tool execution failed: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(error_response))

    async def _handle_progress_request(self, websocket: WebSocket, message: Dict[str, Any]) -> None:
        """Handle progress request via WebSocket."""
        try:
            operation_id = message.get("operation_id")
            
            # For now, send a mock progress response
            # In a real implementation, you would track actual operation progress
            progress_response = {
                "type": "progress",
                "operation_id": operation_id,
                "current": 50,
                "total": 100,
                "percent_complete": 50.0,
                "status": "running",
                "message": "Operation in progress...",
                "timestamp": datetime.now().isoformat()
            }
            
            await websocket.send_text(json.dumps(progress_response))
        
        except Exception as e:
            logger.error(f"Error handling progress request: {e}")
            error_response = {
                "type": "error",
                "request_id": message.get("request_id"),
                "message": f"Progress request failed: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(error_response))

    async def _handle_cancel_operation(self, websocket: WebSocket, message: Dict[str, Any]) -> None:
        """Handle operation cancellation via WebSocket."""
        try:
            operation_id = message.get("operation_id")
            
            # For now, send a mock cancellation response
            # In a real implementation, you would cancel the actual operation
            cancel_response = {
                "type": "operation_cancelled",
                "operation_id": operation_id,
                "message": "Operation cancelled successfully",
                "timestamp": datetime.now().isoformat()
            }
            
            await websocket.send_text(json.dumps(cancel_response))
        
        except Exception as e:
            logger.error(f"Error handling cancel operation: {e}")
            error_response = {
                "type": "error",
                "request_id": message.get("request_id"),
                "message": f"Cancel operation failed: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(error_response))

    async def broadcast_to_operations(self, message: Dict[str, Any]) -> None:
        """Broadcast a message to all connected operations WebSockets."""
        if not self.active_connections:
            return
        
        message_str = json.dumps(message)
        disconnected = set()
        
        for websocket in self.active_connections:
            try:
                await websocket.send_text(message_str)
            except Exception as e:
                logger.warning(f"Failed to send message to WebSocket: {e}")
                disconnected.add(websocket)
        
        # Remove disconnected websockets
        self.active_connections -= disconnected

    async def broadcast_log(self, level: str, message: str) -> None:
        """Broadcast a log message to all connected log WebSockets."""
        if not self.log_connections:
            return
        
        log_message = {
            "type": "log",
            "level": level,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        
        message_str = json.dumps(log_message)
        disconnected = set()
        
        for websocket in self.log_connections:
            try:
                await websocket.send_text(message_str)
            except Exception as e:
                logger.warning(f"Failed to send log to WebSocket: {e}")
                disconnected.add(websocket)
        
        # Remove disconnected websockets
        self.log_connections -= disconnected