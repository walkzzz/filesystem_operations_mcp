#!/usr/bin/env python3
"""项目环境初始化和管理脚本"""

import argparse
import subprocess
import sys
import os
from pathlib import Path
import json
import logging


class EnvironmentManager:
    """虚拟环境和依赖管理器"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.venv_path = self.project_root / "venv"
        self.requirements_file = self.project_root / "requirements.txt"
        self.dev_requirements_file = self.project_root / "requirements-dev.txt"
        self.python_exe = self._get_python_executable()
        
        # 设置日志
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s"
        )
        self.logger = logging.getLogger(__name__)

    def _get_python_executable(self):
        """获取Python可执行文件路径"""
        if sys.platform == "win32":
            return self.venv_path / "Scripts" / "python.exe"
        else:
            return self.venv_path / "bin" / "python"

    def create_virtual_environment(self):
        """创建虚拟环境"""
        if self.venv_path.exists():
            self.logger.info(f"虚拟环境已存在: {self.venv_path}")
            return True
        
        try:
            self.logger.info("创建虚拟环境...")
            subprocess.run([
                sys.executable, "-m", "venv", str(self.venv_path)
            ], check=True)
            self.logger.info(f"虚拟环境创建成功: {self.venv_path}")
            return True
        except subprocess.CalledProcessError as e:
            self.logger.error(f"创建虚拟环境失败: {e}")
            return False

    def install_dependencies(self, dev=False):
        """安装依赖包"""
        if not self.python_exe.exists():
            self.logger.error("虚拟环境不存在，请先创建虚拟环境")
            return False
        
        try:
            # 升级pip
            self.logger.info("升级pip...")
            subprocess.run([
                str(self.python_exe), "-m", "pip", "install", "--upgrade", "pip"
            ], check=True)
            
            # 安装生产依赖
            if self.requirements_file.exists():
                self.logger.info("安装生产依赖...")
                subprocess.run([
                    str(self.python_exe), "-m", "pip", "install", 
                    "-r", str(self.requirements_file)
                ], check=True)
            
            # 安装开发依赖
            if dev and self.dev_requirements_file.exists():
                self.logger.info("安装开发依赖...")
                subprocess.run([
                    str(self.python_exe), "-m", "pip", "install", 
                    "-r", str(self.dev_requirements_file)
                ], check=True)
            
            # 安装项目本身（可编辑模式）
            self.logger.info("安装项目（可编辑模式）...")
            if dev:
                subprocess.run([
                    str(self.python_exe), "-m", "pip", "install", "-e", ".[dev]"
                ], check=True, cwd=str(self.project_root))
            else:
                subprocess.run([
                    str(self.python_exe), "-m", "pip", "install", "-e", "."
                ], check=True, cwd=str(self.project_root))
            
            self.logger.info("依赖安装完成")
            return True
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"安装依赖失败: {e}")
            return False

    def update_dependencies(self):
        """更新依赖包"""
        if not self.python_exe.exists():
            self.logger.error("虚拟环境不存在")
            return False
        
        try:
            self.logger.info("更新所有依赖包...")
            subprocess.run([
                str(self.python_exe), "-m", "pip", "list", "--outdated"
            ], check=True)
            
            # 这里可以添加自动更新逻辑
            self.logger.info("请手动检查需要更新的包")
            return True
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"检查依赖更新失败: {e}")
            return False

    def generate_requirements(self):
        """生成requirements.txt"""
        if not self.python_exe.exists():
            self.logger.error("虚拟环境不存在")
            return False
        
        try:
            self.logger.info("生成requirements.txt...")
            result = subprocess.run([
                str(self.python_exe), "-m", "pip", "freeze"
            ], check=True, capture_output=True, text=True)
            
            freeze_file = self.project_root / "requirements-freeze.txt"
            with open(freeze_file, 'w') as f:
                f.write(result.stdout)
            
            self.logger.info(f"依赖列表已保存到: {freeze_file}")
            return True
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"生成requirements失败: {e}")
            return False

    def validate_environment(self):
        """验证环境配置"""
        issues = []
        
        # 检查Python版本
        if sys.version_info < (3, 8):
            issues.append("Python版本需要3.8或更高")
        
        # 检查虚拟环境
        if not self.venv_path.exists():
            issues.append("虚拟环境不存在")
        elif not self.python_exe.exists():
            issues.append("Python可执行文件不存在")
        
        # 检查关键依赖
        if self.python_exe.exists():
            try:
                result = subprocess.run([
                    str(self.python_exe), "-c", 
                    "import mcp, fastapi, psutil; print('关键依赖检查通过')"
                ], capture_output=True, text=True, timeout=10)
                
                if result.returncode != 0:
                    issues.append(f"关键依赖检查失败: {result.stderr}")
                else:
                    self.logger.info(result.stdout.strip())
            except subprocess.TimeoutExpired:
                issues.append("依赖检查超时")
            except Exception as e:
                issues.append(f"依赖检查异常: {e}")
        
        # 检查项目文件
        required_files = [
            "pyproject.toml",
            "windows_file_operations_mcp/__init__.py",
            "windows_file_operations_mcp/main.py"
        ]
        
        for file_path in required_files:
            if not (self.project_root / file_path).exists():
                issues.append(f"缺少必需文件: {file_path}")
        
        if issues:
            self.logger.error("环境验证失败:")
            for issue in issues:
                self.logger.error(f"  - {issue}")
            return False
        else:
            self.logger.info("✓ 环境验证通过")
            return True

    def clean_environment(self):
        """清理环境"""
        if self.venv_path.exists():
            import shutil
            try:
                self.logger.info("清理虚拟环境...")
                shutil.rmtree(self.venv_path)
                self.logger.info("虚拟环境已清理")
                return True
            except Exception as e:
                self.logger.error(f"清理失败: {e}")
                return False
        else:
            self.logger.info("虚拟环境不存在，无需清理")
            return True

    def run_server(self, web=False, host="localhost", port=8000):
        """运行服务器"""
        if not self.validate_environment():
            return False
        
        try:
            if web:
                self.logger.info(f"启动Web服务器在 http://{host}:{port}")
                subprocess.run([
                    str(self.python_exe), "-m", "windows_file_operations_mcp.web.web_server",
                    "--host", host, "--port", str(port)
                ], cwd=str(self.project_root))
            else:
                self.logger.info("启动MCP服务器")
                subprocess.run([
                    str(self.python_exe), "-m", "windows_file_operations_mcp.main"
                ], cwd=str(self.project_root))
            
            return True
            
        except KeyboardInterrupt:
            self.logger.info("服务器已停止")
            return True
        except Exception as e:
            self.logger.error(f"运行服务器失败: {e}")
            return False

    def run_tests(self):
        """运行测试"""
        if not self.python_exe.exists():
            self.logger.error("虚拟环境不存在")
            return False
        
        try:
            self.logger.info("运行测试...")
            subprocess.run([
                str(self.python_exe), "-m", "pytest", "tests/", "-v"
            ], check=True, cwd=str(self.project_root))
            
            self.logger.info("测试完成")
            return True
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"测试失败: {e}")
            return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Windows File Operations MCP 环境管理工具"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="可用命令")
    
    # 环境设置命令
    setup_parser = subparsers.add_parser("setup", help="设置开发环境")
    setup_parser.add_argument("--dev", action="store_true", help="安装开发依赖")
    
    # 更新命令
    subparsers.add_parser("update", help="更新依赖")
    
    # 验证命令
    subparsers.add_parser("validate", help="验证环境")
    
    # 清理命令
    subparsers.add_parser("clean", help="清理环境")
    
    # 生成requirements命令
    subparsers.add_parser("freeze", help="生成requirements-freeze.txt")
    
    # 运行服务器命令
    run_parser = subparsers.add_parser("run", help="运行服务器")
    run_parser.add_argument("--web", action="store_true", help="启动Web界面")
    run_parser.add_argument("--host", default="localhost", help="主机地址")
    run_parser.add_argument("--port", type=int, default=8000, help="端口号")
    
    # 测试命令
    subparsers.add_parser("test", help="运行测试")
    
    args = parser.parse_args()
    
    manager = EnvironmentManager()
    
    if args.command == "setup":
        success = True
        success &= manager.create_virtual_environment()
        success &= manager.install_dependencies(dev=args.dev)
        success &= manager.validate_environment()
        
        if success:
            print("\n✓ 环境设置完成！")
            print(f"激活虚拟环境: {manager.venv_path}")
            if sys.platform == "win32":
                print(f"  {manager.venv_path}\\Scripts\\activate")
            else:
                print(f"  source {manager.venv_path}/bin/activate")
        else:
            print("\n✗ 环境设置失败")
            sys.exit(1)
    
    elif args.command == "update":
        manager.update_dependencies()
    
    elif args.command == "validate":
        if not manager.validate_environment():
            sys.exit(1)
    
    elif args.command == "clean":
        manager.clean_environment()
    
    elif args.command == "freeze":
        manager.generate_requirements()
    
    elif args.command == "run":
        manager.run_server(web=args.web, host=args.host, port=args.port)
    
    elif args.command == "test":
        if not manager.run_tests():
            sys.exit(1)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()