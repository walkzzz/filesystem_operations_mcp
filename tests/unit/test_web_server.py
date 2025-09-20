"""测试Web服务器基本功能"""

import pytest
from unittest.mock import Mock
from fastapi.testclient import TestClient

from windows_file_operations_mcp.web.web_server import WebServer
from windows_file_operations_mcp.server.mcp_server import WindowsFileOperationsMCPServer


@pytest.fixture
def mock_mcp_server():
    """模拟MCP服务器"""
    server = Mock(spec=WindowsFileOperationsMCPServer)
    server.get_tool_count.return_value = 10
    server.get_tool_names.return_value = ["file_create", "file_delete", "dir_list"]
    
    # 模拟安全管理器
    safety_manager = Mock()
    safety_manager.get_safety_status.return_value = {
        "strict_mode": True,
        "blocked_paths_count": 0,
        "allowed_paths_count": 0
    }
    server.safety_manager = safety_manager
    
    # 模拟工具注册器
    tool_registry = Mock()
    tool_registry.get_all_tools.return_value = []
    server.tool_registry = tool_registry
    
    return server


@pytest.fixture
def client(mock_mcp_server):
    """创建测试客户端"""
    web_server = WebServer(
        mcp_server=mock_mcp_server,
        host="localhost",
        port=8080
    )
    return TestClient(web_server.app)


class TestWebServerAPI:
    """Web服务器API测试"""
    
    def test_health_check(self, client):
        """测试健康检查端点"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "tool_count" in data
    
    def test_list_tools(self, client):
        """测试工具列表端点"""
        response = client.get("/api/tools")
        assert response.status_code == 200
        
        data = response.json()
        assert "tools" in data
        assert "total_count" in data
    
    def test_safety_status(self, client):
        """测试安全状态端点"""
        response = client.get("/api/safety/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "strict_mode" in data
    
    def test_create_file_api(self, client, mock_mcp_server):
        """测试文件创建API"""
        mock_result = {
            "success": True,
            "message": "File created successfully",
            "data": {"path": "test.txt"}
        }
        
        mock_mcp_server.tool_registry.execute_tool.return_value = mock_result
        
        response = client.post("/api/files/create", json={
            "path": "test.txt",
            "content": "Hello World",
            "confirm": True
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
    
    def test_index_page(self, client):
        """测试主页"""
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]


if __name__ == "__main__":
    pytest.main(["-v", __file__])