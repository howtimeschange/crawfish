"""
JS Runner - JavaScript 执行引擎
自动处理分页、超时、重试
"""
import json
import logging
import time
from pathlib import Path
from typing import Any, Callable, Optional

from pydoll.browser.tab import Tab

from .models import JSResult, TaskConfig, TaskRuntime, TaskStatus

logger = logging.getLogger(__name__)


class JSRunner:
    """
    JavaScript 执行器
    
    功能：
    1. 注入全局变量 __CRAWFISH_PARAMS__, __CRAWFISH_PAGE__
    2. 自动分页循环执行
    3. 超时检测和重试
    4. 数据聚合
    """
    
    def __init__(
        self,
        tab: Tab,
        task_config: TaskConfig,
        runtime: TaskRuntime,
        progress_callback: Optional[Callable[[TaskRuntime], None]] = None
    ):
        self.tab = tab
        self.config = task_config
        self.runtime = runtime
        self.progress_callback = progress_callback
        
        self.all_data: list[dict] = []
        self.current_page = 1
        self.has_more = True
        self.errors: list[str] = []
    
    async def run(self, params: dict[str, Any]) -> JSResult:
        """
        执行 JS 脚本，自动处理分页
        
        Returns:
            JSResult: 聚合后的结果
        """
        script_content = self._load_script()
        
        while self.has_more and self.current_page <= self.config.max_pages:
            self.runtime.current_page = self.current_page
            self.runtime.message = f"正在抓取第 {self.current_page} 页..."
            self._notify_progress()
            
            try:
                result = await self._execute_page(script_content, params)
                
                if not result.success:
                    # 执行失败，尝试重试
                    if await self._retry_page(script_content, params):
                        continue
                    else:
                        # 重试耗尽
                        return JSResult(
                            success=False,
                            data=self.all_data,
                            error=result.error or f"第 {self.current_page} 页执行失败",
                            meta={"pages": self.current_page - 1, "total": len(self.all_data)}
                        )
                
                # 收集数据
                if result.data:
                    self.all_data.extend(result.data)
                    self.runtime.total_items = len(self.all_data)
                
                # 检查是否有更多页
                self.has_more = result.meta.get("has_more", False)
                
                # 更新进度
                if self.has_more:
                    self.runtime.progress = min(95, (self.current_page / (self.current_page + 1)) * 100)
                else:
                    self.runtime.progress = 100
                
                self._notify_progress()
                
                # 分页延迟
                if self.has_more and self.current_page < self.config.max_pages:
                    await self._sleep(self.config.page_delay / 1000)
                
                self.current_page += 1
                
            except Exception as e:
                logger.exception(f"Page {self.current_page} execution error")
                self.errors.append(f"Page {self.current_page}: {str(e)}")
                
                # 尝试重试
                if await self._retry_page(script_content, params):
                    continue
                else:
                    return JSResult(
                        success=False,
                        data=self.all_data,
                        error=f"第 {self.current_page} 页执行异常: {str(e)}",
                        meta={"pages": self.current_page - 1, "total": len(self.all_data), "errors": self.errors}
                    )
        
        # 完成
        self.runtime.message = f"抓取完成，共 {len(self.all_data)} 条数据"
        self._notify_progress()
        
        return JSResult(
            success=True,
            data=self.all_data,
            meta={
                "pages": self.current_page - 1,
                "total": len(self.all_data),
                "has_more": self.has_more,
                "reached_limit": self.current_page > self.config.max_pages
            }
        )
    
    def _load_script(self) -> str:
        """加载 JS 脚本"""
        # 从适配包路径加载
        script_path = Path(self.runtime.adapter_id) / self.config.script
        
        # 尝试多个位置
        possible_paths = [
            script_path,
            Path("adapters") / script_path,
            Path(self.config.script),
        ]
        
        for path in possible_paths:
            if path.exists():
                return path.read_text(encoding='utf-8')
        
        raise FileNotFoundError(f"Script not found: {self.config.script}")
    
    async def _execute_page(self, script: str, params: dict) -> JSResult:
        """执行单页脚本"""
        # 构建注入代码
        inject_code = f"""
        window.__CRAWFISH_PARAMS__ = {json.dumps(params, ensure_ascii=False)};
        window.__CRAWFISH_PAGE__ = {self.current_page};
        """
        
        # 注入参数
        await self.tab.execute_script(inject_code)
        
        # 执行脚本
        result = await self.tab.execute_script(script)
        
        # 解析结果
        return self._parse_result(result)
    
    def _parse_result(self, result: Any) -> JSResult:
        """解析 JS 返回结果"""
        if result is None:
            return JSResult(success=True, data=[], meta={"has_more": False})
        
        if isinstance(result, dict):
            return JSResult(
                success=result.get("success", True),
                data=result.get("data", []),
                meta=result.get("meta", {}),
                error=result.get("error")
            )
        
        if isinstance(result, list):
            return JSResult(success=True, data=result, meta={"has_more": False})
        
        return JSResult(success=True, data=[{"result": result}], meta={"has_more": False})
    
    async def _retry_page(self, script: str, params: dict) -> bool:
        """重试单页执行"""
        max_retries = self.config.max_retries
        
        for attempt in range(max_retries):
            self.runtime.message = f"第 {self.current_page} 页失败，正在重试 ({attempt + 1}/{max_retries})..."
            self._notify_progress()
            
            await self._sleep(2)  # 重试延迟
            
            try:
                result = await self._execute_page(script, params)
                if result.success:
                    return True
            except Exception as e:
                logger.warning(f"Retry {attempt + 1} failed: {e}")
        
        return False
    
    def _notify_progress(self):
        """通知进度更新"""
        if self.progress_callback:
            try:
                self.progress_callback(self.runtime)
            except Exception as e:
                logger.warning(f"Progress callback error: {e}")
    
    async def _sleep(self, seconds: float):
        """异步睡眠"""
        import asyncio
        await asyncio.sleep(seconds)


class AuthChecker:
    """登录状态检测器"""
    
    def __init__(self, tab: Tab):
        self.tab = tab
    
    async def check(self, script_path: Optional[Path], login_url: Optional[str]) -> dict:
        """
        检测登录状态
        
        Returns:
            {"is_logged_in": bool, "message": str, "login_url": str}
        """
        # 如果有检测脚本，执行脚本
        if script_path and script_path.exists():
            try:
                script = script_path.read_text(encoding='utf-8')
                result = await self.tab.execute_script(script)
                
                if isinstance(result, dict):
                    return {
                        "is_logged_in": result.get("is_logged_in", False),
                        "message": result.get("message", "请检查登录状态"),
                        "login_url": result.get("login_url") or login_url
                    }
            except Exception as e:
                logger.error(f"Auth check script error: {e}")
        
        # 默认检测：检查当前页面 URL
        current_url = await self._get_current_url()
        
        if login_url and login_url in current_url:
            return {
                "is_logged_in": False,
                "message": "当前在登录页面，请完成登录",
                "login_url": login_url
            }
        
        # 检查常见的登录标记
        has_login_marker = await self.tab.execute_script("""
            () => {
                // 检查常见的登录标记
                const markers = [
                    document.querySelector('.user-name'),
                    document.querySelector('.user-avatar'),
                    document.querySelector('[data-testid="user-menu"]'),
                    document.querySelector('a[href*="logout"]'),
                    document.querySelector('a[href*="退出"]'),
                ];
                return markers.some(el => el !== null);
            }
        """)
        
        if has_login_marker:
            return {
                "is_logged_in": True,
                "message": "已检测到登录状态",
                "login_url": login_url
            }
        
        return {
            "is_logged_in": None,  # 未知
            "message": "无法确认登录状态，请确保已登录",
            "login_url": login_url
        }
    
    async def _get_current_url(self) -> str:
        """获取当前 URL"""
        try:
            return await self.tab.execute_script("() => location.href")
        except:
            return ""
