"""
Adapter Manager - 适配包管理
"""
import json
import logging
import shutil
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml

from .models import AdapterInfo, AdapterManifest

logger = logging.getLogger(__name__)


class AdapterManager:
    """适配包管理器"""
    
    def __init__(self, adapters_dir: Path):
        self.adapters_dir = Path(adapters_dir)
        self.adapters_dir.mkdir(parents=True, exist_ok=True)
        self._adapters: dict[str, AdapterInfo] = {}
        self._load_all()
    
    def _load_all(self):
        """加载所有适配包"""
        logger.info(f"Loading adapters from: {self.adapters_dir}")
        
        for item in self.adapters_dir.iterdir():
            if item.is_dir() and not item.name.startswith('.'):
                try:
                    adapter = self._load_adapter(item)
                    self._adapters[adapter.manifest.id] = adapter
                    status = "✓" if adapter.is_valid else "✗"
                    logger.info(f"{status} {adapter.manifest.id} v{adapter.manifest.version}")
                except Exception as e:
                    logger.error(f"Failed to load adapter {item.name}: {e}")
    
    def _load_adapter(self, path: Path) -> AdapterInfo:
        """加载单个适配包"""
        manifest_path = path / "manifest.yaml"
        
        if not manifest_path.exists():
            raise ValueError(f"manifest.yaml not found in {path}")
        
        with open(manifest_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        manifest = AdapterManifest(**data)
        
        # 校验任务脚本
        for task in manifest.tasks:
            script_path = path / task.script
            if not script_path.exists():
                return AdapterInfo(
                    manifest=manifest,
                    path=path,
                    installed_at=datetime.now(),
                    is_valid=False,
                    error_message=f"Script not found: {task.script}"
                )
        
        return AdapterInfo(
            manifest=manifest,
            path=path,
            installed_at=datetime.now(),
            is_valid=True
        )
    
    def list_adapters(self) -> list[AdapterInfo]:
        """列出所有适配包"""
        return list(self._adapters.values())
    
    def get_adapter(self, adapter_id: str) -> Optional[AdapterInfo]:
        """获取适配包"""
        return self._adapters.get(adapter_id)
    
    def get_task(self, adapter_id: str, task_id: str):
        """获取任务配置"""
        adapter = self._adapters.get(adapter_id)
        if not adapter:
            return None
        
        for task in adapter.manifest.tasks:
            if task.id == task_id:
                return adapter, task
        return None
    
    def install_from_directory(self, source: Path) -> AdapterInfo:
        """从目录安装"""
        source = Path(source)
        info = self._load_adapter(source)
        
        target = self.adapters_dir / info.manifest.id
        
        # 备份旧版本
        if target.exists():
            backup = self.adapters_dir / f"{info.manifest.id}.backup.{datetime.now().strftime('%Y%m%d%H%M%S')}"
            shutil.move(target, backup)
        
        shutil.copytree(source, target)
        info = self._load_adapter(target)
        self._adapters[info.manifest.id] = info
        
        logger.info(f"Installed adapter: {info.manifest.id}")
        return info
    
    def install_from_zip(self, zip_path: Path) -> AdapterInfo:
        """从 ZIP 安装"""
        temp_dir = self.adapters_dir / f".temp.{datetime.now().strftime('%Y%m%d%H%M%S')}"
        temp_dir.mkdir(exist_ok=True)
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as z:
                z.extractall(temp_dir)
            
            # 查找 manifest
            manifest_file = None
            for f in temp_dir.rglob("manifest.yaml"):
                manifest_file = f
                break
            
            if not manifest_file:
                raise ValueError("No manifest.yaml found in ZIP")
            
            return self.install_from_directory(manifest_file.parent)
        finally:
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
    
    def uninstall(self, adapter_id: str) -> bool:
        """卸载适配包"""
        if adapter_id not in self._adapters:
            return False
        
        target = self.adapters_dir / adapter_id
        if target.exists():
            shutil.rmtree(target)
        
        del self._adapters[adapter_id]
        logger.info(f"Uninstalled adapter: {adapter_id}")
        return True
    
    def create_template(
        self,
        adapter_id: str,
        name: str,
        entry_url: str = "https://example.com",
        author: str = "Anonymous"
    ) -> Path:
        """创建适配包模板"""
        path = self.adapters_dir / adapter_id
        path.mkdir(parents=True, exist_ok=True)
        
        # manifest.yaml
        manifest = {
            "id": adapter_id,
            "name": name,
            "version": "1.0.0",
            "author": author,
            "description": f"Adapter for {name}",
            "icon": "🦐",
            "entry_url": entry_url,
            "auth": {
                "check_script": "auth-check.js",
                "login_url": entry_url,
                "login_hint": f"请先登录 {name}"
            },
            "tasks": [
                {
                    "id": "scrape_data",
                    "name": "抓取数据",
                    "description": f"抓取 {name} 数据",
                    "script": "task.js",
                    "params": [
                        {
                            "id": "keyword",
                            "type": "text",
                            "label": "关键词",
                            "placeholder": "输入搜索关键词",
                            "hint": "留空抓取全部"
                        }
                    ],
                    "trigger": "manual",
                    "output": [{"type": "excel", "filename": "data_{datetime}.xlsx"}]
                }
            ]
        }
        
        with open(path / "manifest.yaml", 'w', encoding='utf-8') as f:
            yaml.dump(manifest, f, allow_unicode=True, sort_keys=False)
        
        # task.js 模板
        task_js = '''// Task script for ''' + name + '''
// SDK: window.__CRAWFISH_PARAMS__ = { keyword: "..." }
//      window.__CRAWFISH_PAGE__ = 1

;(async () => {
  const params = window.__CRAWFISH_PARAMS__ || {}
  const page = window.__CRAWFISH_PAGE__ || 1
  const keyword = params.keyword || ''

  // 等待元素加载
  function wait(ms) { return new Promise(r => setTimeout(r, ms)) }

  // 如果是第1页，先搜索
  if (page === 1 && keyword) {
    const input = document.querySelector('input[type="search"]')
    if (input) {
      input.value = keyword
      input.dispatchEvent(new Event('input', { bubbles: true }))
      await wait(500)
      const btn = document.querySelector('button[type="submit"]')
      if (btn) btn.click()
      await wait(2000)
    }
  }

  // 抓取数据
  const data = []
  const items = document.querySelectorAll('.item')  // 根据实际页面调整选择器

  items.forEach(el => {
    data.push({
      title: el.querySelector('.title')?.textContent?.trim() || '',
      price: el.querySelector('.price')?.textContent?.trim() || '',
      url: el.querySelector('a')?.href || ''
    })
  })

  // 检查是否有下一页
  const nextBtn = document.querySelector('.next-page')  // 根据实际页面调整
  const hasMore = nextBtn && !nextBtn.disabled

  // 点击下一页（为下一次执行做准备）
  if (hasMore) {
    nextBtn.click()
    await wait(1000)
  }

  // 返回结果
  return {
    success: true,
    data: data,
    meta: {
      page: page,
      has_more: hasMore
    }
  }
})()
'''
        
        with open(path / "task.js", 'w', encoding='utf-8') as f:
            f.write(task_js)
        
        # auth-check.js 模板
        auth_js = '''// Auth check script for ''' + name + '''

;(async () => {
  // 检测登录状态的方法
  // 1. 检查登录标记
  const userAvatar = document.querySelector('.user-avatar')
  const userName = document.querySelector('.user-name')
  const logoutLink = document.querySelector('a[href*="logout"]')

  if (userAvatar || userName || logoutLink) {
    return {
      is_logged_in: true,
      message: "已登录"
    }
  }

  // 2. 检查是否在登录页
  if (location.href.includes('login')) {
    return {
      is_logged_in: false,
      message: "当前在登录页面，请先登录",
      login_url: location.href
    }
  }

  return {
    is_logged_in: false,
    message: "未检测到登录状态，请先登录",
    login_url: "''' + entry_url + '''"
  }
})()
'''
        
        with open(path / "auth-check.js", 'w', encoding='utf-8') as f:
            f.write(auth_js)
        
        logger.info(f"Created adapter template: {path}")
        return path


# 全局实例
_manager: Optional[AdapterManager] = None


def get_adapter_manager(adapters_dir: Optional[Path] = None) -> AdapterManager:
    """获取适配包管理器"""
    global _manager
    if _manager is None:
        if adapters_dir is None:
            from .config import get_config
            adapters_dir = get_config().adapters_dir
        _manager = AdapterManager(adapters_dir)
    return _manager
