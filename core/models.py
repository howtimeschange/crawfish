"""
Crawfish Data Models
"""
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ParamType(str, Enum):
    """UI 参数类型"""
    TEXT = "text"
    NUMBER = "number"
    SELECT = "select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    TEXTAREA = "textarea"
    DATE = "date"
    DATETIME = "datetime"


class ParamOption(BaseModel):
    """选项参数"""
    value: str
    label: str


class TaskParam(BaseModel):
    """任务参数定义（用于 UI 渲染）"""
    id: str
    type: ParamType
    label: str
    required: bool = False
    default: Any = None
    placeholder: Optional[str] = None
    hint: Optional[str] = None  # 提示文字
    options: list[ParamOption] = Field(default_factory=list)  # select/radio/checkbox
    min: Optional[float] = None  # number
    max: Optional[float] = None  # number
    validation: Optional[str] = None  # 正则验证


class TriggerType(str, Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"


class TaskOutput(BaseModel):
    """任务输出配置"""
    type: Literal["excel", "json", "csv", "sqlite"] = "excel"
    filename: str = "data_{datetime}.{ext}"
    sheet_name: Optional[str] = None  # Excel sheet 名称


class TaskConfig(BaseModel):
    """任务配置"""
    id: str
    name: str
    description: str = ""
    script: str  # JS 脚本文件名
    entry_url: Optional[str] = None  # 覆盖适配包默认值
    params: list[TaskParam] = Field(default_factory=list)  # UI 参数定义
    trigger: TriggerType = TriggerType.MANUAL
    # 调度配置
    cron: Optional[str] = None
    interval_minutes: Optional[int] = None
    # 执行配置
    timeout: int = Field(default=300, ge=10)
    max_retries: int = Field(default=2, ge=0)
    page_delay: int = Field(default=2000, ge=0, description="分页间延迟(ms)")
    max_pages: int = Field(default=1000, ge=1, description="最大分页数")
    # 输出配置
    output: list[TaskOutput] = Field(default_factory=lambda: [TaskOutput()])


class AuthConfig(BaseModel):
    """认证配置"""
    check_script: Optional[str] = None  # 登录检测脚本
    login_url: Optional[str] = None  # 登录页面 URL
    login_hint: Optional[str] = None  # 登录提示文字


class AdapterManifest(BaseModel):
    """适配包清单"""
    id: str = Field(..., pattern=r"^[a-z][a-z0-9_-]*$")
    name: str
    version: str = "1.0.0"
    author: Optional[str] = None
    description: str = ""
    icon: Optional[str] = None  # emoji 或图标 URL
    entry_url: Optional[str] = None  # 默认入口 URL
    alt_domains: list[str] = Field(default_factory=list)  # 备用域名
    
    auth: Optional[AuthConfig] = None  # 认证配置
    tasks: list[TaskConfig] = Field(default_factory=list)
    
    @field_validator('id')
    @classmethod
    def validate_id(cls, v: str) -> str:
        if not v.replace('-', '').replace('_', '').isalnum():
            raise ValueError("Adapter ID must be alphanumeric with hyphens/underscores")
        return v


class AdapterInfo(BaseModel):
    """已加载的适配包信息"""
    manifest: AdapterManifest
    path: Path
    installed_at: datetime
    is_valid: bool = True
    error_message: Optional[str] = None


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskRuntime(BaseModel):
    """运行时任务状态"""
    task_id: str
    adapter_id: str
    status: TaskStatus
    started_at: datetime
    progress: float = Field(default=0.0, ge=0.0, le=100.0)
    current_page: int = 0
    total_pages: Optional[int] = None
    total_items: int = 0
    message: str = ""
    error: Optional[str] = None


class JSResult(BaseModel):
    """JS 脚本返回结果"""
    success: bool
    data: list[dict[str, Any]] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class TaskResult(BaseModel):
    """任务执行结果"""
    task_id: str
    adapter_id: str
    status: TaskStatus
    started_at: datetime
    finished_at: Optional[datetime] = None
    data: list[dict[str, Any]] = Field(default_factory=list)
    total_count: int = 0
    page_count: int = 0
    error_message: Optional[str] = None
    output_files: list[Path] = Field(default_factory=list)
    runtime: Optional[TaskRuntime] = None


class SystemConfig(BaseModel):
    """系统配置"""
    api_port: int = 18765
    adapters_dir: Path = Field(default=Path("./adapters"))
    data_dir: Path = Field(default=Path("./data"))
    logs_dir: Path = Field(default=Path("./logs"))
    
    # Chrome 配置
    chrome_debugging_port: int = 9222
    chrome_user_data_dir: Optional[str] = None
    
    # 通知配置
    notify_dingtalk: Optional[str] = None
    notify_feishu: Optional[str] = None
    notify_webhook: Optional[str] = None
