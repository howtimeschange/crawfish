"""
Streamlit GUI for Crawfish
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from datetime import datetime

import streamlit as st

from core.adapter_manager import get_adapter_manager
from core.browser_manager import get_browser_manager
from core.task_executor import get_executor

# 页面配置
st.set_page_config(
    page_title="Crawfish - 网页自动化",
    page_icon="🦐",
    layout="wide"
)

# 样式
st.markdown("""
<style>
.adapter-card {
    padding: 1rem;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    margin-bottom: 1rem;
}
.adapter-card:hover {
    border-color: #ff6b6b;
}
.task-status-running {
    color: #f39c12;
}
.task-status-success {
    color: #27ae60;
}
.task-status-failed {
    color: #e74c3c;
}
</style>
""", unsafe_allow_html=True)


def init_session():
    """初始化 session state"""
    if "running_tasks" not in st.session_state:
        st.session_state.running_tasks = {}
    if "selected_adapter" not in st.session_state:
        st.session_state.selected_adapter = None
    if "selected_task" not in st.session_state:
        st.session_state.selected_task = None


def render_header():
    """渲染头部"""
    col1, col2 = st.columns([1, 4])
    with col1:
        st.title("🦐")
    with col2:
        st.title("Crawfish 网页自动化")
        st.caption("基于 CDP 的浏览器自动化底座 | 开箱即用")


def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.header("导航")
        
        page = st.radio(
            "选择页面",
            ["🏠 首页", "📦 适配包", "⚙️ 设置", "📊 数据文件"]
        )
        
        st.divider()
        
        # 浏览器状态
        st.subheader("浏览器状态")
        browser_mgr = get_browser_manager()
        
        if st.button("🔄 连接 Chrome"):
            with st.spinner("连接中..."):
                try:
                    asyncio.run(browser_mgr.connect())
                    st.success("已连接")
                except Exception as e:
                    st.error(f"连接失败: {e}")
        
        health = asyncio.run(browser_mgr.check_health())
        if health["status"] == "connected":
            st.success("🟢 已连接")
        else:
            st.error("🔴 未连接")
        
        st.caption("请先启动 Chrome:\n```\nchrome --remote-debugging-port=9222\n```")
        
        return page


def render_home():
    """渲染首页"""
    st.header("欢迎使用 Crawfish")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("适配包", len(get_adapter_manager().list_adapters()))
    with col2:
        st.metric("运行中任务", len(st.session_state.running_tasks))
    with col3:
        st.metric("数据文件", 0)  # TODO
    
    st.divider()
    
    st.markdown("""
    ### 快速开始
    
    1. **启动 Chrome**（带远程调试）
       ```bash
       chrome --remote-debugging-port=9222
       ```
    
    2. **在 Chrome 中登录**你需要抓取的平台
    
    3. **选择适配包** → 运行任务
    
    ### 创建适配包
    
    ```bash
    python main.py --create-adapter
    ```
    """)


def render_adapters():
    """渲染适配包列表"""
    st.header("📦 适配包")
    
    mgr = get_adapter_manager()
    adapters = mgr.list_adapters()
    
    if not adapters:
        st.info("暂无适配包，使用下方按钮创建")
        if st.button("➕ 创建适配包"):
            st.switch_page("pages/create_adapter.py")
        return
    
    # 适配包网格
    cols = st.columns(3)
    
    for i, adapter in enumerate(adapters):
        with cols[i % 3]:
            m = adapter.manifest
            icon = m.icon or "📦"
            
            with st.container():
                st.subheader(f"{icon} {m.name}")
                st.caption(f"ID: {m.id} | v{m.version}")
                st.write(m.description or "无描述")
                
                # 任务列表
                for task in m.tasks:
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"• {task.name}")
                    with col2:
                        if st.button("运行", key=f"run_{m.id}_{task.id}"):
                            st.session_state.selected_adapter = adapter
                            st.session_state.selected_task = task
                            st.rerun()
                
                st.divider()


def render_task_form():
    """渲染任务表单"""
    adapter = st.session_state.selected_adapter
    task = st.session_state.selected_task
    
    if not adapter or not task:
        return
    
    st.header(f"运行: {adapter.manifest.name} - {task.name}")
    
    # 参数表单
    params = {}
    
    for param in task.params:
        key = f"param_{param.id}"
        
        if param.type == "text":
            params[param.id] = st.text_input(
                param.label,
                value=param.default or "",
                placeholder=param.placeholder,
                help=param.hint
            )
        
        elif param.type == "select":
            options = {opt.label: opt.value for opt in param.options}
            selected = st.selectbox(
                param.label,
                options=list(options.keys()),
                help=param.hint
            )
            params[param.id] = options[selected]
        
        elif param.type == "radio":
            options = {opt.label: opt.value for opt in param.options}
            selected = st.radio(
                param.label,
                options=list(options.keys()),
                help=param.hint
            )
            params[param.id] = options[selected]
        
        elif param.type == "checkbox":
            selected = []
            for opt in param.options:
                if st.checkbox(opt.label, key=f"{key}_{opt.value}"):
                    selected.append(opt.value)
            params[param.id] = selected
        
        elif param.type == "number":
            params[param.id] = st.number_input(
                param.label,
                value=float(param.default) if param.default else 0,
                min_value=param.min,
                max_value=param.max
            )
    
    # 运行按钮
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("▶️ 开始运行", type="primary"):
            run_task_async(adapter.manifest.id, task.id, params)
    with col2:
        if st.button("⬅️ 返回"):
            st.session_state.selected_adapter = None
            st.session_state.selected_task = None
            st.rerun()


def run_task_async(adapter_id: str, task_id: str, params: dict):
    """异步运行任务"""
    import asyncio
    
    async def run():
        executor = get_executor()
        
        # 进度显示区域
        progress_placeholder = st.empty()
        
        def on_progress(rt):
            with progress_placeholder.container():
                st.progress(rt.progress / 100)
                st.write(f"状态: {rt.status.value}")
                st.write(f"页面: {rt.current_page}")
                st.write(f"消息: {rt.message}")
        
        with st.spinner("运行中..."):
            result = await executor.execute(adapter_id, task_id, params, on_progress)
        
        # 显示结果
        if result.status.value == "success":
            st.success(f"✅ 完成！共 {result.total_count} 条数据")
            
            if result.output_files:
                st.write("📁 导出文件:")
                for f in result.output_files:
                    st.write(f"  - {f}")
            
            # 数据预览
            if result.data:
                st.subheader("数据预览")
                import pandas as pd
                df = pd.DataFrame(result.data[:10])
                st.dataframe(df, use_container_width=True)
        else:
            st.error(f"❌ 失败: {result.error_message}")
    
    asyncio.run(run())


def render_settings():
    """渲染设置页面"""
    st.header("⚙️ 设置")
    
    from core.config import get_config, Config
    
    config = get_config()
    
    with st.form("settings"):
        st.subheader("Chrome 配置")
        port = st.number_input("调试端口", value=config.chrome_debugging_port, min_value=1024, max_value=65535)
        
        st.subheader("目录配置")
        adapters_dir = st.text_input("适配包目录", value=str(config.adapters_dir))
        data_dir = st.text_input("数据目录", value=str(config.data_dir))
        
        if st.form_submit_button("保存"):
            new_config = config.copy()
            new_config.chrome_debugging_port = port
            new_config.adapters_dir = Path(adapters_dir)
            new_config.data_dir = Path(data_dir)
            Config.save(new_config)
            st.success("已保存")


def render_data_files():
    """渲染数据文件页面"""
    st.header("📊 数据文件")
    
    from core.data_exporter import get_exporter
    
    exporter = get_exporter()
    files = exporter.list_files()
    
    if not files:
        st.info("暂无数据文件")
        return
    
    # 文件列表
    st.write(f"共 {len(files)} 个文件")
    
    for f in files[:50]:  # 限制显示数量
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            # 图标根据扩展名
            icon = "📄"
            if f["ext"] == ".xlsx":
                icon = "📊"
            elif f["ext"] == ".json":
                icon = "📋"
            elif f["ext"] == ".csv":
                icon = "📑"
            elif f["ext"] == ".db":
                icon = "🗄️"
            
            st.write(f"{icon} {f['name']}")
        
        with col2:
            size = f["size"]
            if size < 1024:
                size_str = f"{size} B"
            elif size < 1024 * 1024:
                size_str = f"{size / 1024:.1f} KB"
            else:
                size_str = f"{size / (1024 * 1024):.1f} MB"
            st.caption(size_str)
        
        with col3:
            file_path = exporter.data_dir / f["path"]
            if file_path.exists():
                with open(file_path, "rb") as fp:
                    st.download_button(
                        "下载",
                        fp.read(),
                        file_name=f["name"],
                        key=f"dl_{f['path']}"
                    )


def main():
    """主函数"""
    init_session()
    render_header()
    page = render_sidebar()
    
    # 根据页面渲染内容
    if st.session_state.selected_adapter and st.session_state.selected_task:
        render_task_form()
    elif "首页" in page:
        render_home()
    elif "适配包" in page:
        render_adapters()
    elif "设置" in page:
        render_settings()
    elif "数据文件" in page:
        render_data_files()


if __name__ == "__main__":
    main()
