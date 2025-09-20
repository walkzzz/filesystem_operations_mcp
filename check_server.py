#!/usr/bin/env python3
"""
Server status and health check script for Windows File Operations MCP Server.

This script can be used to check if the server is running properly and
perform basic health checks.
"""

import asyncio
import json
import sys
import time
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from windows_file_operations_mcp.server.mcp_server import WindowsFileOperationsMCPServer


async def check_server_health():
    """Perform comprehensive server health checks."""
    print("Windows File Operations MCP Server Health Check")
    print("=" * 50)
    print()
    
    health_status = {
        "timestamp": time.time(),
        "checks": {},
        "overall_status": "unknown"
    }
    
    try:
        # Test 1: Server Initialization
        print("1. Testing server initialization...")
        start_time = time.time()
        server = WindowsFileOperationsMCPServer()
        init_time = time.time() - start_time
        
        health_status["checks"]["server_init"] = {
            "status": "pass",
            "duration": init_time,
            "message": f"Server initialized in {init_time:.3f}s"
        }
        print(f"   ✓ Server initialized successfully ({init_time:.3f}s)")
        
        # Test 2: Tool Registration
        print("2. Testing tool registration...")
        tool_count = server.get_tool_count()
        tool_names = server.get_tool_names()
        
        health_status["checks"]["tool_registration"] = {
            "status": "pass" if tool_count > 0 else "fail",
            "tool_count": tool_count,
            "tools": tool_names,
            "message": f"{tool_count} tools registered"
        }
        
        if tool_count > 0:
            print(f"   ✓ {tool_count} tools registered successfully")
        else:
            print(f"   ✗ No tools registered")
        
        # Test 3: Safety Manager
        print("3. Testing safety manager...")
        safety_status = server.safety_manager.get_safety_status()
        
        health_status["checks"]["safety_manager"] = {
            "status": "pass",
            "safety_status": safety_status,
            "message": f"Safety manager active (strict_mode: {safety_status['strict_mode']})"
        }
        print(f"   ✓ Safety manager operational (strict_mode: {safety_status['strict_mode']})")
        
        # Test 4: Tool Registry
        print("4. Testing tool registry...")
        registry_info = server.tool_registry.get_tool_info()
        
        health_status["checks"]["tool_registry"] = {
            "status": "pass",
            "registry_info": registry_info,
            "message": f"Tool registry operational with {registry_info['total_tools']} tools"
        }
        print(f"   ✓ Tool registry operational ({registry_info['total_tools']} tools)")
        
        # Test 5: Platform Compatibility
        print("5. Testing platform compatibility...")
        import os
        platform_info = {
            "os_name": os.name,
            "platform": sys.platform
        }
        
        # Check for optional dependencies
        dependencies = {}
        
        try:
            import psutil
            dependencies["psutil"] = {
                "available": True,
                "version": psutil.__version__
            }
        except ImportError:
            dependencies["psutil"] = {
                "available": False,
                "impact": "Process monitoring features disabled"
            }
        
        try:
            import win32api
            dependencies["pywin32"] = {
                "available": True,
                "version": "available"
            }
        except ImportError:
            dependencies["pywin32"] = {
                "available": False,
                "impact": "Windows-specific features disabled"
            }
        
        health_status["checks"]["platform_compatibility"] = {
            "status": "pass",
            "platform_info": platform_info,
            "dependencies": dependencies,
            "message": f"Running on {platform_info['platform']}"
        }
        
        print(f"   ✓ Platform: {platform_info['platform']}")
        for dep_name, dep_info in dependencies.items():
            if dep_info["available"]:
                print(f"   ✓ {dep_name}: Available")
            else:
                print(f"   ⚠ {dep_name}: Not available - {dep_info['impact']}")
        
        # Overall status
        failed_checks = [
            check_name for check_name, check_info in health_status["checks"].items()
            if check_info["status"] == "fail"
        ]
        
        if not failed_checks:
            health_status["overall_status"] = "healthy"
            print("\n✓ Overall Status: HEALTHY")
            print("  All systems operational")
        else:
            health_status["overall_status"] = "degraded"
            print(f"\n⚠ Overall Status: DEGRADED")
            print(f"  Failed checks: {', '.join(failed_checks)}")
        
        # Summary
        print(f"\nSummary:")
        print(f"  - Tools available: {tool_count}")
        print(f"  - Safety mode: {'Strict' if safety_status['strict_mode'] else 'Lenient'}")
        print(f"  - Platform: {platform_info['platform']}")
        print(f"  - Dependencies: {len([d for d in dependencies.values() if d['available']])}/{len(dependencies)} available")
        
        return health_status
        
    except Exception as e:
        health_status["checks"]["server_init"] = {
            "status": "fail",
            "error": str(e),
            "message": f"Server initialization failed: {e}"
        }
        health_status["overall_status"] = "unhealthy"
        
        print(f"   ✗ Server initialization failed: {e}")
        print(f"\n✗ Overall Status: UNHEALTHY")
        
        return health_status


async def main():
    """Main entry point for health check."""
    try:
        health_status = await check_server_health()
        
        # Save health report
        report_file = Path("health_report.json")
        with open(report_file, 'w') as f:
            json.dump(health_status, f, indent=2, default=str)
        
        print(f"\nHealth report saved to: {report_file}")
        
        # Exit with appropriate code
        if health_status["overall_status"] == "healthy":
            sys.exit(0)
        elif health_status["overall_status"] == "degraded":
            sys.exit(1)
        else:
            sys.exit(2)
            
    except Exception as e:
        print(f"Health check failed: {e}")
        sys.exit(3)


if __name__ == "__main__":
    asyncio.run(main())