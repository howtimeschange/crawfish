"""
Browser Manager - 浏览器管理
"""
import asyncio
import logging
from typing import Optional

from pydoll.browser import Chrome
from pydoll.browser.options import ChromiumOptions
from pydoll.browser.tab import Tab

from .config import get_config
from .models import SystemConfig

logger = logging.getLogger(__name__)


class BrowserManager:
    """浏览器管理器"""
    
    def __init__(self, config: Optional[SystemConfig] = None):
        self.config = config or get_config()
        self._browser: Optional[Chrome] = None
        self._tabs: dict[str, Tab] = {}
        self._lock = asyncio.Lock()
    
    async def connect(self) -> Chrome:
        """连接浏览器"""
        async with self._lock:
            if self._browser:
                return self._browser
            
            logger.info(f"Connecting to Chrome on port {self.config.chrome_debugging_port}...")
            
            options = ChromiumOptions()
            options.add_argument(f'--remote-debugging-port={self.config.chrome_debugging_port}')
            
            # 反检测
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.browser_preferences = {
                'profile': {
                    'default_content_setting_values': {
                        'notifications': 2,
                        'geolocation': 2,
                    },
                    'password_manager_enabled': False,
                },
                'intl': {'accept_languages': 'zh-CN,zh,en'},
            }
            
            # User Data Dir
            if self.config.chrome_user_data_dir:
                options.add_argument(f'--user-data-dir={self.config.chrome_user_data_dir}')
            
            options.add_argument('--window-size=1920,1080')
            
            self._browser = Chrome(options=options)
            await self._browser.start()
            
            logger.info("Browser connected")
            return self._browser
    
    async def disconnect(self):
        """断开连接"""
        async with self._lock:
            if self._browser:
                try:
                    await self._browser.stop()
                except:
                    pass
                self._browser = None
                self._tabs.clear()
                logger.info("Browser disconnected")
    
    async def get_tab(self, tab_id: Optional[str] = None) -> Tab:
        """获取标签页"""
        browser = await self.connect()
        
        if tab_id and tab_id in self._tabs:
            return self._tabs[tab_id]
        
        if tab_id:
            tab = await browser.new_tab()
            self._tabs[tab_id] = tab
            return tab
        
        return await browser.start()
    
    async def close_tab(self, tab_id: str):
        """关闭标签页"""
        if tab_id in self._tabs:
            try:
                await self._tabs[tab_id].close()
            except:
                pass
            del self._tabs[tab_id]
    
    async def check_health(self) -> dict:
        """健康检查"""
        if not self._browser:
            return {"status": "disconnected"}
        
        try:
            return {
                "status": "connected",
                "tabs": len(self._tabs),
                "port": self.config.chrome_debugging_port
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}


# 全局实例
_manager: Optional[BrowserManager] = None


def get_browser_manager() -> BrowserManager:
    """获取浏览器管理器"""
    global _manager
    if _manager is None:
        _manager = BrowserManager()
    return _manager


async def close_browser():
    """关闭浏览器"""
    global _manager
    if _manager:
        await _manager.disconnect()
        _manager = None
