#!/usr/bin/env python3
"""启动脚本 - 同时运行MCP服务器和Web界面"""

import asyncio
import argparse
import logging
import signal
import sys
from typing import Optional

from windows_file_operations_mcp.server.mcp_server import WindowsFileOperationsMCPServer
from windows_file_operations_mcp.web.web_server import WebServer

logger = logging.getLogger(__name__)


class ServerManager:
    """服务器管理器 - 管理MCP服务器和Web服务器"""
    
    def __init__(self):
        self.mcp_server: Optional[WindowsFileOperationsMCPServer] = None
        self.web_server: Optional[WebServer] = None
        self.mcp_task: Optional[asyncio.Task] = None
        self.web_task: Optional[asyncio.Task] = None
        self.shutdown_event = asyncio.Event()

    async def start_servers(
        self,
        mcp_host: str = "localhost",
        mcp_port: int = 8000,
        web_host: str = "localhost", 
        web_port: int = 8080,
        web_only: bool = False
    ):
        """启动服务器"""
        try:
            # 初始化MCP服务器
            if not web_only:
                logger.info("初始化MCP服务器...")
                self.mcp_server = WindowsFileOperationsMCPServer()
            
            # 初始化Web服务器
            logger.info("初始化Web服务器...")
            self.web_server = WebServer(
                mcp_server=self.mcp_server,
                host=web_host,
                port=web_port
            )
            
            # 启动服务器任务
            if not web_only and self.mcp_server:
                logger.info(f"启动MCP服务器在 {mcp_host}:{mcp_port}")
                self.mcp_task = asyncio.create_task(
                    self.mcp_server.start(host=mcp_host, port=mcp_port)
                )
            
            logger.info(f"启动Web服务器在 http://{web_host}:{web_port}")
            self.web_task = asyncio.create_task(
                self.web_server.start()
            )
            
            # 设置信号处理
            self._setup_signal_handlers()
            
            # 等待关闭信号
            logger.info("服务器已启动，按 Ctrl+C 停止")
            await self.shutdown_event.wait()
            
        except Exception as e:
            logger.error(f"启动服务器失败: {e}")
            raise

    async def stop_servers(self):
        """停止服务器"""
        logger.info("正在停止服务器...")
        
        # 停止Web服务器
        if self.web_server:
            await self.web_server.stop()
        
        # 停止MCP服务器
        if self.mcp_server:
            await self.mcp_server.stop()
        
        # 取消任务
        if self.web_task and not self.web_task.done():
            self.web_task.cancel()
        
        if self.mcp_task and not self.mcp_task.done():
            self.mcp_task.cancel()
        
        logger.info("服务器已停止")

    def _setup_signal_handlers(self):
        """设置信号处理器"""
        def signal_handler():
            logger.info("收到停止信号")
            self.shutdown_event.set()
        
        # Windows和Unix的信号处理
        if sys.platform == "win32":
            # Windows: 只能处理SIGINT
            signal.signal(signal.SIGINT, lambda s, f: signal_handler())
        else:
            # Unix: 可以处理SIGTERM和SIGINT
            signal.signal(signal.SIGTERM, lambda s, f: signal_handler())
            signal.signal(signal.SIGINT, lambda s, f: signal_handler())


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Windows File Operations MCP 服务器启动器"
    )
    
    parser.add_argument(
        "--mcp-host",
        default="localhost",
        help="MCP服务器主机地址 (默认: localhost)"
    )
    
    parser.add_argument(
        "--mcp-port",
        type=int,
        default=8000,
        help="MCP服务器端口 (默认: 8000)"
    )
    
    parser.add_argument(
        "--web-host",
        default="localhost",
        help="Web服务器主机地址 (默认: localhost)"
    )
    
    parser.add_argument(
        "--web-port",
        type=int,
        default=8080,
        help="Web服务器端口 (默认: 8080)"
    )
    
    parser.add_argument(
        "--web-only",
        action="store_true",
        help="只启动Web服务器（不启动MCP服务器）"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别 (默认: INFO)"
    )
    
    args = parser.parse_args()
    
    # 设置日志
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # 创建服务器管理器
    manager = ServerManager()
    
    try:
        await manager.start_servers(
            mcp_host=args.mcp_host,
            mcp_port=args.mcp_port,
            web_host=args.web_host,
            web_port=args.web_port,
            web_only=args.web_only
        )
    except KeyboardInterrupt:
        logger.info("用户中断")
    except Exception as e:
        logger.error(f"服务器错误: {e}")
        sys.exit(1)
    finally:
        await manager.stop_servers()


if __name__ == "__main__":
    asyncio.run(main())