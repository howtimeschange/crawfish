"""
Task Executor - 任务执行器
"""
import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from .adapter_manager import get_adapter_manager
from .browser_manager import close_browser, get_browser_manager
from .config import get_config
from .data_exporter import get_exporter
from .js_runner import AuthChecker, JSRunner
from .models import AdapterInfo, JSResult, TaskConfig, TaskResult, TaskRuntime, TaskStatus

logger = logging.getLogger(__name__)


class TaskExecutor:
    """任务执行器"""
    
    def __init__(self):
        self._running: dict[str, TaskRuntime] = {}
        self._lock = asyncio.Lock()
    
    async def execute(
        self,
        adapter_id: str,
        task_id: str,
        params: Optional[dict[str, Any]] = None,
        progress_callback: Optional[Callable[[TaskRuntime], None]] = None
    ) -> TaskResult:
        """
        执行任务
        
        Args:
            adapter_id: 适配包 ID
            task_id: 任务 ID
            params: 任务参数
            progress_callback: 进度回调
        """
        started_at = datetime.now()
        
        # 获取适配包和任务
        adapter_mgr = get_adapter_manager()
        task_info = adapter_mgr.get_task(adapter_id, task_id)
        
        if not task_info:
            return TaskResult(
                task_id=task_id,
                adapter_id=adapter_id,
                status=TaskStatus.FAILED,
                started_at=started_at,
                finished_at=datetime.now(),
                error_message=f"Task not found: {adapter_id}/{task_id}"
            )
        
        adapter, task_config = task_info
        runtime = TaskRuntime(
            task_id=task_id,
            adapter_id=adapter_id,
            status=TaskStatus.RUNNING,
            started_at=started_at,
            message="初始化..."
        )
        
        async with self._lock:
            self._running[f"{adapter_id}/{task_id}"] = runtime
        
        try:
            # 连接浏览器
            browser_mgr = get_browser_manager()
            tab = await browser_mgr.get_tab(f"{adapter_id}_{task_id}")
            
            # 检查登录状态
            if adapter.manifest.auth:
                runtime.message = "检查登录状态..."
                self._notify(runtime, progress_callback)
                
                auth_script = adapter.path / adapter.manifest.auth.check_script if adapter.manifest.auth.check_script else None
                checker = AuthChecker(tab)
                auth_result = await checker.check(
                    auth_script,
                    adapter.manifest.auth.login_url
                )
                
                if auth_result.get("is_logged_in") is False:
                    return TaskResult(
                        task_id=task_id,
                        adapter_id=adapter_id,
                        status=TaskStatus.FAILED,
                        started_at=started_at,
                        finished_at=datetime.now(),
                        error_message=f"未登录: {auth_result.get('message', '请先登录')}",
                        runtime=runtime
                    )
            
            # 导航到入口 URL
            entry_url = task_config.entry_url or adapter.manifest.entry_url
            if entry_url:
                runtime.message = f"正在打开页面..."
                self._notify(runtime, progress_callback)
                await tab.go_to(entry_url)
            
            # 执行 JS 脚本
            runner = JSRunner(tab, task_config, runtime, progress_callback)
            js_result = await runner.run(params or {})
            
            # 导出数据
            output_files = []
            if js_result.success and js_result.data:
                exporter = get_exporter()
                
                extra_vars = {
                    "adapter": adapter.manifest.id,
                    "task": task_config.id,
                }
                
                for output_config in task_config.output:
                    path = exporter.export(js_result.data, output_config, extra_vars)
                    output_files.append(path)
            
            # 更新状态
            runtime.status = TaskStatus.SUCCESS
            runtime.progress = 100
            runtime.message = f"完成，共 {len(js_result.data)} 条数据"
            
            return TaskResult(
                task_id=task_id,
                adapter_id=adapter_id,
                status=TaskStatus.SUCCESS,
                started_at=started_at,
                finished_at=datetime.now(),
                data=js_result.data,
                total_count=len(js_result.data),
                page_count=js_result.meta.get("pages", 0),
                output_files=output_files,
                runtime=runtime
            )
        
        except Exception as e:
            logger.exception("Task execution failed")
            runtime.status = TaskStatus.FAILED
            runtime.error = str(e)
            
            return TaskResult(
                task_id=task_id,
                adapter_id=adapter_id,
                status=TaskStatus.FAILED,
                started_at=started_at,
                finished_at=datetime.now(),
                error_message=str(e),
                runtime=runtime
            )
        
        finally:
            async with self._lock:
                if f"{adapter_id}/{task_id}" in self._running:
                    del self._running[f"{adapter_id}/{task_id}"]
            
            self._notify(runtime, progress_callback)
    
    def _notify(self, runtime: TaskRuntime, callback: Optional[Callable]):
        """通知进度"""
        if callback:
            try:
                callback(runtime)
            except Exception as e:
                logger.warning(f"Callback error: {e}")
    
    def get_running(self) -> list[TaskRuntime]:
        """获取运行中的任务"""
        return list(self._running.values())
    
    def get_status(self, adapter_id: str, task_id: str) -> Optional[TaskRuntime]:
        """获取任务状态"""
        return self._running.get(f"{adapter_id}/{task_id}")


# 全局实例
_executor: TaskExecutor = None


def get_executor() -> TaskExecutor:
    """获取执行器"""
    global _executor
    if _executor is None:
        _executor = TaskExecutor()
    return _executor
