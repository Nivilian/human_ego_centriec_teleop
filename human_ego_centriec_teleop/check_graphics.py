#!/usr/bin/env python3
import os
import subprocess
import sys

def check_graphics_support():
    print("=== 图形支持诊断 ===")
    
    # 检查环境变量
    print("1. 环境变量检查:")
    graphics_vars = ['DISPLAY', 'XDG_RUNTIME_DIR', 'LIBGL_ALWAYS_SOFTWARE']
    for var in graphics_vars:
        value = os.environ.get(var, '未设置')
        print(f"   {var}: {value}")
    
    # 检查 OpenGL 支持
    print("\n2. OpenGL 支持检查:")
    try:
        result = subprocess.run(['glxinfo', '-B'], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            lines = result.stdout.split('\n')
            for line in lines:
                if any(keyword in line.lower() for keyword in ['opengl', 'direct rendering', 'vendor']):
                    print(f"   {line}")
        else:
            print("   glxinfo 命令失败")
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        print(f"   glxinfo 不可用: {e}")
    
    # 测试 Open3D 可视化
    print("\n3. Open3D 可视化测试:")
    try:
        import open3d as o3d
        print(f"   Open3D 版本: {o3d.__version__}")
        
        # 测试创建可视化器（使用软件渲染）
        test_env = os.environ.copy()
        test_env['LIBGL_ALWAYS_SOFTWARE'] = '1'
        
        result = subprocess.run([
            'python3', '-c', 
            '''
import os
os.environ["LIBGL_ALWAYS_SOFTWARE"] = "1"
try:
    import open3d as o3d
    vis = o3d.visualization.Visualizer()
    vis.create_window(visible=False, width=100, height=100)
    vis.destroy_window()
    print("SUCCESS: Open3D 窗口创建成功")
except Exception as e:
    print(f"FAILED: {e}")
            '''
        ], env=test_env, capture_output=True, text=True, timeout=30)
        
        print(f"   测试结果: {result.stdout.strip()}")
        
    except ImportError as e:
        print(f"   Open3D 导入失败: {e}")

if __name__ == "__main__":
    check_graphics_support()