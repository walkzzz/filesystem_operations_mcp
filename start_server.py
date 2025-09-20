#!/usr/bin/env python3
"""
Convenience script to start the Windows File Operations MCP Server.

This script provides an easy way to start the server with common configurations.
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from windows_file_operations_mcp.main import cli_main

if __name__ == "__main__":
    # Set default environment variables if not already set
    if "PYTHONPATH" not in os.environ:
        os.environ["PYTHONPATH"] = str(project_root)
    
    # Start the server
    cli_main()