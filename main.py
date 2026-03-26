#!/usr/bin/env python3
"""
Crawfish - 网页自动化底座

Usage:
    python main.py                    # 启动 GUI
    python main.py --create-adapter   # 创建适配包
    python main.py --list             # 列出适配包
    python main.py --run <id>/<task>  # 运行任务
    python main.py --api              # 启动 API 模式
"""
import argparse
import asyncio
import sys
from pathlib import Path

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from core.adapter_manager import get_adapter_manager
from core.config import Config
from core.task_executor import get_executor


def create_adapter():
    """交互式创建适配包"""
    print("=== 创建适配包 ===\n")
    
    adapter_id = input("适配包 ID (如: taobao-shop): ").strip()
    name = input("适配包名称 (如: 淘宝店铺): ").strip()
    entry_url = input("入口 URL (如: https://example.com): ").strip()
    author = input("作者: ").strip() or "Anonymous"
    
    if not adapter_id or not name:
        print("错误: ID 和名称不能为空")
        return
    
    mgr = get_adapter_manager()
    path = mgr.create_template(adapter_id, name, entry_url, author)
    
    print(f"\n✅ 适配包模板已创建: {path}")
    print(f"\n请编辑:")
    print(f"  - {path}/manifest.yaml")
    print(f"  - {path}/task.js")
    print(f"  - {path}/auth-check.js")


def list_adapters():
    """列出适配包"""
    mgr = get_adapter_manager()
    adapters = mgr.list_adapters()
    
    if not adapters:
        print("暂无适配包，使用 --create-adapter 创建")
        return
    
    print(f"\n{'='*60}")
    print(f"适配包列表 ({len(adapters)}个)")
    print(f"{'='*60}\n")
    
    for a in adapters:
        m = a.manifest
        icon = m.icon or "📦"
        status = "✓" if a.is_valid else "✗"
        print(f"{status} {icon} {m.name} ({m.id}) v{m.version}")
        print(f"   {m.description or '无描述'}")
        print(f"   任务: {', '.join(t.name for t in m.tasks)}")
        print()


async def run_task(adapter_id: str, task_id: str, params: dict = None):
    """运行任务"""
    print(f"\n🚀 运行: {adapter_id}/{task_id}\n")
    
    executor = get_executor()
    
    def on_progress(rt):
        print(f"  [{rt.status.value}] 第{rt.current_page}页 | {rt.message}")
    
    result = await executor.execute(adapter_id, task_id, params, on_progress)
    
    print(f"\n{'='*60}")
    if result.status.value == "success":
        print(f"✅ 成功！共 {result.total_count} 条数据")
        for f in result.output_files:
            print(f"   📁 {f}")
    else:
        print(f"❌ 失败: {result.error_message}")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="Crawfish 网页自动化底座")
    parser.add_argument("--create-adapter", action="store_true", help="创建适配包模板")
    parser.add_argument("--list", action="store_true", help="列出适配包")
    parser.add_argument("--run", metavar="ADAPTER/TASK", help="运行任务")
    parser.add_argument("--api", action="store_true", help="启动 API 模式")
    parser.add_argument("--gui", action="store_true", help="启动 GUI 模式 (默认)")
    
    args = parser.parse_args()
    
    if args.create_adapter:
        create_adapter()
    elif args.list:
        list_adapters()
    elif args.run:
        if "/" not in args.run:
            print("错误: 格式应为 'adapter-id/task-id'")
            sys.exit(1)
        aid, tid = args.run.split("/", 1)
        asyncio.run(run_task(aid, tid))
    elif args.api:
        # 启动 API
        from core.api import start_api
        start_api()
    else:
        # 默认启动 GUI
        try:
            from ui.app import main as gui_main
            gui_main()
        except ImportError:
            print("GUI 模式需要 Streamlit: pip install streamlit")
            print("或使用: python main.py --api")


if __name__ == "__main__":
    main()
