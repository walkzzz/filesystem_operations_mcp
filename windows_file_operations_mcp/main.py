"""Main entry point for the Windows File Operations MCP Server."""

import argparse
import asyncio
import json
import logging
import os
import sys
from typing import Optional

from .server.mcp_server import WindowsFileOperationsMCPServer


def setup_logging(level: str = "INFO", log_file: Optional[str] = None) -> None:
    """Set up logging configuration."""
    handlers = [logging.StreamHandler(sys.stdout)]
    
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Windows File Operations MCP Server",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Start server with default settings
  %(prog)s --log-level DEBUG        # Start with debug logging
  %(prog)s --list-tools             # List all available tools
  %(prog)s --validate-config        # Validate server configuration
  %(prog)s --version                # Show version information
        """,
    )
    
    # Server operation arguments
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Set the logging level (default: INFO)",
    )
    
    parser.add_argument(
        "--log-file",
        help="Log to file in addition to stdout",
    )
    
    parser.add_argument(
        "--host",
        default="localhost",
        help="Host to bind the server to (default: localhost)",
    )
    
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to bind the server to (default: 8000)",
    )
    
    parser.add_argument(
        "--config-file",
        help="Path to configuration file (JSON format)",
    )
    
    # Information and utility arguments
    parser.add_argument(
        "--list-tools",
        action="store_true",
        help="List all available MCP tools and exit",
    )
    
    parser.add_argument(
        "--tool-info",
        help="Show detailed information about a specific tool",
    )
    
    parser.add_argument(
        "--validate-config",
        action="store_true",
        help="Validate server configuration and exit",
    )
    
    parser.add_argument(
        "--version",
        action="store_true",
        help="Show version information and exit",
    )
    
    parser.add_argument(
        "--strict-mode",
        action="store_true",
        help="Enable strict safety mode (default: True)",
        default=True,
    )
    
    parser.add_argument(
        "--no-strict-mode",
        action="store_true",
        help="Disable strict safety mode",
    )
    
    return parser.parse_args()


def load_config(config_file: str) -> dict:
    """Load configuration from JSON file."""
    try:
        with open(config_file, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Configuration file not found: {config_file}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Invalid JSON in configuration file: {e}")
        sys.exit(1)


def show_version() -> None:
    """Show version information."""
    from . import __version__
    print(f"Windows File Operations MCP Server v{__version__}")
    print("A comprehensive MCP server for Windows file system operations")
    print()
    print("Features:")
    print("  - File operations (create, delete, copy, move, info)")
    print("  - Directory operations (create, delete, copy, list, tree)")
    print("  - Windows-specific operations (ACL, compression, encryption)")
    print("  - Process monitoring and file lock detection")
    print("  - System resource monitoring")


async def list_tools() -> None:
    """List all available MCP tools."""
    print("Available MCP Tools:")
    print("=" * 50)
    
    try:
        server = WindowsFileOperationsMCPServer()
        tools = server.tool_registry.get_all_tools()
        
        # Group tools by category
        categories = {
            "File Operations": [],
            "Directory Operations": [],
            "Windows ACL": [],
            "Windows Compression/Encryption": [],
            "Windows Links/Handles": [],
            "Process Monitoring": [],
            "System Monitoring": []
        }
        
        for tool in tools:
            name = tool.name
            if name.startswith("file_"):
                categories["File Operations"].append(tool)
            elif name.startswith("dir_"):
                categories["Directory Operations"].append(tool)
            elif name.startswith("win_acl_"):
                categories["Windows ACL"].append(tool)
            elif name.startswith("win_") and ("compress" in name or "encrypt" in name or "filesystem" in name):
                categories["Windows Compression/Encryption"].append(tool)
            elif name.startswith("win_"):
                categories["Windows Links/Handles"].append(tool)
            elif name.startswith("proc_"):
                categories["Process Monitoring"].append(tool)
            elif name.startswith("sys_"):
                categories["System Monitoring"].append(tool)
        
        for category, tools_list in categories.items():
            if tools_list:
                print(f"\n{category}:")
                print("-" * len(category))
                for tool in sorted(tools_list, key=lambda t: t.name):
                    print(f"  {tool.name:<25} - {tool.description}")
        
        print(f"\nTotal: {len(tools)} tools available")
        
    except Exception as e:
        print(f"Error listing tools: {e}")
        sys.exit(1)


async def show_tool_info(tool_name: str) -> None:
    """Show detailed information about a specific tool."""
    try:
        server = WindowsFileOperationsMCPServer()
        tool = server.tool_registry.get_tool(tool_name)
        
        if not tool:
            print(f"Tool '{tool_name}' not found.")
            print("\nAvailable tools:")
            for t in server.tool_registry.get_all_tools():
                print(f"  - {t.name}")
            sys.exit(1)
        
        print(f"Tool: {tool.name}")
        print("=" * (len(tool.name) + 6))
        print(f"Description: {tool.description}")
        print()
        
        if tool.inputSchema:
            print("Parameters:")
            schema = tool.inputSchema
            
            if "required" in schema:
                print("  Required:")
                for param in schema["required"]:
                    prop = schema["properties"].get(param, {})
                    param_type = prop.get("type", "unknown")
                    description = prop.get("description", "No description")
                    print(f"    {param} ({param_type}) - {description}")
            
            optional_params = [
                param for param in schema.get("properties", {}).keys()
                if param not in schema.get("required", [])
            ]
            
            if optional_params:
                print("  Optional:")
                for param in optional_params:
                    prop = schema["properties"][param]
                    param_type = prop.get("type", "unknown")
                    description = prop.get("description", "No description")
                    default = prop.get("default", "None")
                    print(f"    {param} ({param_type}) - {description} (default: {default})")
        
    except Exception as e:
        print(f"Error showing tool info: {e}")
        sys.exit(1)


async def validate_config(args: argparse.Namespace) -> None:
    """Validate server configuration."""
    print("Validating server configuration...")
    
    try:
        # Load config if specified
        config = {}
        if args.config_file:
            config = load_config(args.config_file)
            print(f"✓ Configuration file loaded: {args.config_file}")
        
        # Test server initialization
        server = WindowsFileOperationsMCPServer()
        print(f"✓ Server initialized successfully")
        print(f"✓ {server.get_tool_count()} tools registered")
        
        # Test safety manager
        safety_status = server.safety_manager.get_safety_status()
        print(f"✓ Safety manager initialized (strict_mode: {safety_status['strict_mode']})")
        
        # Check platform compatibility
        if os.name == 'nt':
            print("✓ Running on Windows - all features available")
        else:
            print("⚠ Running on non-Windows platform - some Windows-specific features may not work")
        
        # Check dependencies
        try:
            import psutil
            print("✓ psutil available for process monitoring")
        except ImportError:
            print("⚠ psutil not available - process monitoring features disabled")
        
        try:
            import win32api
            print("✓ pywin32 available for Windows-specific features")
        except ImportError:
            print("⚠ pywin32 not available - Windows-specific features disabled")
        
        print("\n✓ Configuration validation completed successfully")
        
    except Exception as e:
        print(f"✗ Configuration validation failed: {e}")
        sys.exit(1)


async def main() -> None:
    """Main entry point."""
    args = parse_args()
    
    # Handle information commands first
    if args.version:
        show_version()
        return
    
    if args.list_tools:
        await list_tools()
        return
    
    if args.tool_info:
        await show_tool_info(args.tool_info)
        return
    
    if args.validate_config:
        await validate_config(args)
        return
    
    # Set up logging
    setup_logging(args.log_level, args.log_file)
    logger = logging.getLogger(__name__)
    
    # Load configuration if specified
    config = {}
    if args.config_file:
        config = load_config(args.config_file)
        logger.info(f"Loaded configuration from {args.config_file}")
    
    # Apply configuration overrides
    host = config.get("host", args.host)
    port = config.get("port", args.port)
    strict_mode = not args.no_strict_mode if args.no_strict_mode else args.strict_mode
    
    logger.info("Starting Windows File Operations MCP Server...")
    logger.info(f"Host: {host}, Port: {port}")
    logger.info(f"Strict mode: {strict_mode}")
    
    server = None
    try:
        server = WindowsFileOperationsMCPServer()
        logger.info(f"Server initialized with {server.get_tool_count()} tools")
        
        await server.start(host=host, port=port)
        
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)
    finally:
        if server:
            await server.stop()
            logger.info("Server shutdown completed")


def cli_main() -> None:
    """CLI entry point for setuptools."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer stopped by user")
        sys.exit(0)


if __name__ == "__main__":
    cli_main()