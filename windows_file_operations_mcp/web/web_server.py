"""FastAPI web server integration for the Windows File Operations MCP Server."""

import asyncio
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from starlette.responses import HTMLResponse

from ..server.mcp_server import WindowsFileOperationsMCPServer
from .api_routes import APIRoutes
from .websocket_handler import WebSocketHandler

logger = logging.getLogger(__name__)


class WebServer:
    """FastAPI web server that provides a web interface for the MCP server."""

    def __init__(
        self,
        mcp_server: Optional[WindowsFileOperationsMCPServer] = None,
        host: str = "localhost",
        port: int = 8080,
        static_dir: Optional[str] = None,
        templates_dir: Optional[str] = None
    ) -> None:
        """Initialize the web server.
        
        Args:
            mcp_server: The MCP server instance to integrate with
            host: Host to bind the web server to
            port: Port to bind the web server to
            static_dir: Directory for static files
            templates_dir: Directory for Jinja2 templates
        """
        self.mcp_server = mcp_server or WindowsFileOperationsMCPServer()
        self.host = host
        self.port = port
        
        # Initialize FastAPI app
        self.app = FastAPI(
            title="Windows File Operations MCP Web Interface",
            description="Web interface for Windows file system operations via MCP protocol",
            version="0.1.0",
            docs_url="/docs",
            redoc_url="/redoc"
        )
        
        # Set up directories
        current_dir = Path(__file__).parent
        self.static_dir = Path(static_dir) if static_dir else current_dir / "static"
        self.templates_dir = Path(templates_dir) if templates_dir else current_dir / "templates"
        
        # Create directories if they don't exist
        self.static_dir.mkdir(exist_ok=True)
        self.templates_dir.mkdir(exist_ok=True)
        
        # Initialize templates
        self.templates = Jinja2Templates(directory=str(self.templates_dir))
        
        # Initialize components
        self.api_routes = APIRoutes(self.mcp_server)
        self.websocket_handler = WebSocketHandler(self.mcp_server)
        
        # Set up the application
        self._setup_middleware()
        self._setup_routes()
        self._setup_static_files()
        
        logger.info(f"Web server initialized on {host}:{port}")

    def _setup_middleware(self) -> None:
        """Set up middleware for the FastAPI app."""
        # CORS middleware
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # In production, specify exact origins
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    def _setup_routes(self) -> None:
        """Set up routes for the FastAPI app."""
        # Include API routes
        self.app.include_router(
            self.api_routes.router,
            prefix="/api",
            tags=["api"]
        )
        
        # WebSocket endpoint
        @self.app.websocket("/ws/operations")
        async def websocket_operations(websocket: WebSocket):
            await self.websocket_handler.handle_operations_websocket(websocket)
        
        @self.app.websocket("/ws/logs")
        async def websocket_logs(websocket: WebSocket):
            await self.websocket_handler.handle_logs_websocket(websocket)
        
        # Main web interface routes
        @self.app.get("/", response_class=HTMLResponse)
        async def get_index(request: Request):
            """Serve the main web interface."""
            context = {
                "request": request,
                "title": "Windows File Operations MCP",
                "server_info": {
                    "tool_count": self.mcp_server.get_tool_count(),
                    "tool_names": self.mcp_server.get_tool_names(),
                    "safety_status": self.mcp_server.safety_manager.get_safety_status()
                }
            }
            return self.templates.TemplateResponse("index.html", context)
        
        @self.app.get("/file-explorer", response_class=HTMLResponse)
        async def get_file_explorer(request: Request):
            """Serve the file explorer interface."""
            context = {
                "request": request,
                "title": "File Explorer - Windows File Operations MCP"
            }
            return self.templates.TemplateResponse("file_explorer.html", context)
        
        @self.app.get("/operations", response_class=HTMLResponse)
        async def get_operations(request: Request):
            """Serve the operations management interface."""
            context = {
                "request": request,
                "title": "Operations - Windows File Operations MCP"
            }
            return self.templates.TemplateResponse("operations.html", context)
        
        @self.app.get("/system-info", response_class=HTMLResponse)
        async def get_system_info(request: Request):
            """Serve the system information interface."""
            context = {
                "request": request,
                "title": "System Info - Windows File Operations MCP"
            }
            return self.templates.TemplateResponse("system_info.html", context)
        
        @self.app.get("/health")
        async def health_check():
            """Health check endpoint."""
            return {
                "status": "healthy",
                "mcp_server": "running",
                "tool_count": self.mcp_server.get_tool_count()
            }

    def _setup_static_files(self) -> None:
        """Set up static file serving."""
        # Mount static files
        self.app.mount("/static", StaticFiles(directory=str(self.static_dir)), name="static")

    async def start(self) -> None:
        """Start the web server."""
        logger.info(f"Starting web server on http://{self.host}:{self.port}")
        
        # Create server configuration
        config = uvicorn.Config(
            app=self.app,
            host=self.host,
            port=self.port,
            log_level="info",
            access_log=True
        )
        
        # Create and start server
        server = uvicorn.Server(config)
        await server.serve()

    async def start_background(self) -> None:
        """Start the web server in the background."""
        logger.info(f"Starting web server in background on http://{self.host}:{self.port}")
        
        config = uvicorn.Config(
            app=self.app,
            host=self.host,
            port=self.port,
            log_level="info",
            access_log=False
        )
        
        server = uvicorn.Server(config)
        
        # Start server in background task
        task = asyncio.create_task(server.serve())
        return task

    async def stop(self) -> None:
        """Stop the web server."""
        logger.info("Stopping web server")
        # Cleanup operations if needed

    def get_app(self) -> FastAPI:
        """Get the FastAPI application instance.
        
        Returns:
            The FastAPI app instance
        """
        return self.app


# Standalone function to run the web server
async def run_web_server(
    host: str = "localhost",
    port: int = 8080,
    mcp_server: Optional[WindowsFileOperationsMCPServer] = None
) -> None:
    """Run the web server as a standalone application.
    
    Args:
        host: Host to bind to
        port: Port to bind to
        mcp_server: Optional MCP server instance
    """
    web_server = WebServer(
        mcp_server=mcp_server,
        host=host,
        port=port
    )
    
    try:
        await web_server.start()
    except KeyboardInterrupt:
        logger.info("Web server stopped by user")
    except Exception as e:
        logger.error(f"Web server error: {e}")
        raise
    finally:
        await web_server.stop()


if __name__ == "__main__":
    # Run the web server directly
    asyncio.run(run_web_server())


def main():
    """Entry point for the web server command."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Windows File Operations MCP Web Server"
    )
    parser.add_argument(
        "--host",
        default="localhost",
        help="Host to bind to (default: localhost)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Port to bind to (default: 8080)"
    )
    parser.add_argument(
        "--mcp-server",
        action="store_true",
        help="Start integrated MCP server"
    )
    
    args = parser.parse_args()
    
    mcp_server = None
    if args.mcp_server:
        mcp_server = WindowsFileOperationsMCPServer()
    
    asyncio.run(run_web_server(
        host=args.host,
        port=args.port,
        mcp_server=mcp_server
    ))