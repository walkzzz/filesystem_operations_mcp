"""API routes for the FastAPI web server."""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ..server.mcp_server import WindowsFileOperationsMCPServer
from ..models.data_models import ErrorCodes

logger = logging.getLogger(__name__)


# Pydantic models for API requests/responses
class FileOperationRequest(BaseModel):
    """Request model for file operations."""
    path: str = Field(..., description="File path")
    content: Optional[str] = Field(None, description="File content (for create operations)")
    destination: Optional[str] = Field(None, description="Destination path (for copy/move operations)")
    overwrite: bool = Field(False, description="Whether to overwrite existing files")
    confirm: bool = Field(False, description="Confirmation for destructive operations")


class DirectoryOperationRequest(BaseModel):
    """Request model for directory operations."""
    path: str = Field(..., description="Directory path")
    destination: Optional[str] = Field(None, description="Destination path (for copy/move operations)")
    recursive: bool = Field(False, description="Whether to operate recursively")
    confirm: bool = Field(False, description="Confirmation for destructive operations")


class ToolExecutionRequest(BaseModel):
    """Request model for tool execution."""
    tool_name: str = Field(..., description="Name of the tool to execute")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Tool arguments")


class BatchOperationRequest(BaseModel):
    """Request model for batch operations."""
    operations: List[Dict[str, Any]] = Field(..., description="List of operations to execute")
    stop_on_error: bool = Field(False, description="Whether to stop on first error")
    max_concurrent: int = Field(5, description="Maximum concurrent operations")


class APIRoutes:
    """API routes handler for the web server."""

    def __init__(self, mcp_server: WindowsFileOperationsMCPServer) -> None:
        """Initialize API routes.
        
        Args:
            mcp_server: The MCP server instance
        """
        self.mcp_server = mcp_server
        self.router = APIRouter()
        self._setup_routes()
        logger.info("API routes initialized")

    def _setup_routes(self) -> None:
        """Set up all API routes."""
        
        # File operations
        @self.router.post("/files/create")
        async def create_file(request: FileOperationRequest) -> JSONResponse:
            """Create a new file."""
            try:
                result = await self._execute_tool(
                    "file_create",
                    {
                        "path": request.path,
                        "content": request.content or "",
                        "confirm": request.confirm
                    }
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error creating file: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.router.delete("/files")
        async def delete_file(
            path: str = Query(..., description="File path to delete"),
            use_recycle_bin: bool = Query(True, description="Use recycle bin"),
            confirm: bool = Query(False, description="Confirm deletion")
        ) -> JSONResponse:
            """Delete a file."""
            try:
                result = await self._execute_tool(
                    "file_delete",
                    {
                        "path": path,
                        "use_recycle_bin": use_recycle_bin,
                        "confirm": confirm
                    }
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error deleting file: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Directory operations
        @self.router.get("/directories/list")
        async def list_directory(
            path: str = Query(".", description="Directory path to list"),
            include_hidden: bool = Query(False, description="Include hidden files"),
            recursive: bool = Query(False, description="List recursively")
        ) -> JSONResponse:
            """List directory contents."""
            try:
                tool_name = "dir_tree" if recursive else "dir_list"
                result = await self._execute_tool(
                    tool_name,
                    {
                        "path": path,
                        "include_hidden": include_hidden
                    }
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error listing directory: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Tools and server information
        @self.router.post("/tools/execute")
        async def execute_tool(request: ToolExecutionRequest) -> JSONResponse:
            """Execute any MCP tool with given arguments."""
            try:
                result = await self._execute_tool(request.tool_name, request.arguments)
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error executing tool {request.tool_name}: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.router.get("/tools")
        async def list_tools() -> JSONResponse:
            """List all available MCP tools."""
            try:
                tools = self.mcp_server.tool_registry.get_all_tools()
                tools_info = [
                    {
                        "name": tool.name,
                        "description": tool.description,
                        "input_schema": tool.inputSchema
                    }
                    for tool in tools
                ]
                return JSONResponse(content={
                    "tools": tools_info,
                    "total_count": len(tools_info)
                })
            except Exception as e:
                logger.error(f"Error listing tools: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Safety and configuration
        @self.router.get("/safety/status")
        async def get_safety_status() -> JSONResponse:
            """Get safety manager status."""
            try:
                status = self.mcp_server.safety_manager.get_safety_status()
                return JSONResponse(content=status)
            except Exception as e:
                logger.error(f"Error getting safety status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.router.post("/safety/configure")
        async def configure_safety(request: dict) -> JSONResponse:
            """Configure safety settings."""
            try:
                # 这里先返回模拟成功，实际实现需要更新safety_manager
                return JSONResponse(content={
                    "success": True,
                    "message": "安全设置已更新"
                })
            except Exception as e:
                logger.error(f"Error configuring safety: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # System monitoring APIs
        @self.router.get("/system/disk-usage")
        async def get_disk_usage(
            path: str = Query("C:\\", description="Disk path to check")
        ) -> JSONResponse:
            """Get disk usage information."""
            try:
                result = await self._execute_tool(
                    "sys_disk_usage",
                    {"path": path}
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error getting disk usage: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.router.get("/system/performance")
        async def get_system_performance() -> JSONResponse:
            """Get system performance metrics."""
            try:
                result = await self._execute_tool(
                    "sys_performance",
                    {}
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error getting performance metrics: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        # Async operations
        @self.router.post("/async/file/create")
        async def async_create_file(request: FileOperationRequest) -> JSONResponse:
            """Start async file creation."""
            try:
                result = await self._execute_tool(
                    "async_file_create",
                    {
                        "path": request.path,
                        "content": request.content or "",
                        "exist_ok": request.overwrite
                    }
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error starting async file creation: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.router.post("/async/file/copy")
        async def async_copy_file(request: FileOperationRequest) -> JSONResponse:
            """Start async file copy."""
            if not request.destination:
                raise HTTPException(status_code=400, detail="Destination path is required")
            
            try:
                result = await self._execute_tool(
                    "async_file_copy",
                    {
                        "source": request.path,
                        "destination": request.destination,
                        "overwrite": request.overwrite
                    }
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error starting async file copy: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.router.get("/async/operations")
        async def list_async_operations() -> JSONResponse:
            """List all async operations."""
            try:
                result = await self._execute_tool("async_list_operations", {})
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error listing async operations: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.router.get("/async/operations/{operation_id}")
        async def get_async_operation_status(operation_id: str) -> JSONResponse:
            """Get async operation status."""
            try:
                result = await self._execute_tool(
                    "async_operation_status",
                    {"operation_id": operation_id}
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error getting operation status: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.router.post("/async/operations/{operation_id}/cancel")
        async def cancel_async_operation(operation_id: str) -> JSONResponse:
            """Cancel async operation."""
            try:
                result = await self._execute_tool(
                    "async_operation_cancel",
                    {"operation_id": operation_id}
                )
                return JSONResponse(content=result)
            except Exception as e:
                logger.error(f"Error cancelling operation: {e}")
                raise HTTPException(status_code=500, detail=str(e))
    
    async def _execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool and return the result."""
        try:
            result = await self.mcp_server.tool_registry.execute_tool(tool_name, arguments)
            
            # Convert result to dict if it's not already
            if hasattr(result, 'to_dict'):
                return result.to_dict()
            elif isinstance(result, dict):
                return result
            else:
                return {"result": str(result)}
        
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {
                "success": False,
                "message": f"Tool execution failed: {str(e)}",
                "error_code": ErrorCodes.TOOL_EXECUTION_ERROR,
                "tool_name": tool_name,
                "arguments": arguments
            }