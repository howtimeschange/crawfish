# Crawfish SDK 开发文档

本文档介绍如何为 Crawfish 开发适配包。

## 目录

1. [快速开始](#快速开始)
2. [manifest.yaml 详解](#manifestyaml-详解)
3. [JavaScript SDK](#javascript-sdk)
4. [最佳实践](#最佳实践)
5. [示例](#示例)

## 快速开始

### 1. 创建适配包

```bash
python main.py --create-adapter
```

### 2. 编辑配置

修改 `manifest.yaml` 定义你的任务。

### 3. 编写脚本

编辑 `task.js` 实现抓取逻辑。

### 4. 测试运行

```bash
python main.py --run your-adapter/task-id
```

## manifest.yaml 详解

### 基础配置

```yaml
id: my-adapter                    # 唯一标识（小写字母、数字、下划线）
name: 我的适配包                   # 显示名称
version: "1.0.0"                  # 版本号
author: your-name                 # 作者
description: 描述文字            # 描述
icon: 🦐                          # 图标（emoji）
entry_url: https://example.com    # 默认入口 URL
alt_domains:                      # 备用域名
  - example.com
  - www.example.com
```

### 认证配置

```yaml
auth:
  check_script: auth-check.js     # 登录检测脚本
  login_url: https://example.com/login
  login_hint: 请先登录后再运行任务
```

### 任务配置

```yaml
tasks:
  - id: task_1                    # 任务唯一标识
    name: 任务名称                 # 显示名称
    description: 任务描述          # 描述
    script: task.js               # 脚本文件
    entry_url: https://...        # 任务专属入口（覆盖全局）
    
    # 参数定义（UI 表单）
    params:
      - id: keyword
        type: text
        label: 关键词
        required: true
        placeholder: 输入关键词
        hint: 搜索关键词
    
    # 执行配置
    timeout: 300                  # 超时时间（秒）
    max_retries: 2                # 最大重试次数
    max_pages: 100                # 最大分页数
    page_delay: 2000              # 分页间隔（毫秒）
    
    # 触发方式
    trigger: manual               # manual 或 scheduled
    
    # 输出配置
    output:
      - type: excel               # excel, json, csv, sqlite
        filename: "data_{date}"
        sheet_name: 数据
```

### 参数类型

#### text - 文本输入

```yaml
- id: keyword
  type: text
  label: 关键词
  required: true
  placeholder: 输入关键词
  hint: 提示文字
```

#### number - 数字输入

```yaml
- id: count
  type: number
  label: 数量
  default: 10
  min: 1
  max: 100
```

#### select - 下拉选择

```yaml
- id: status
  type: select
  label: 状态
  default: "all"
  options:
    - value: "all"
      label: 全部
    - value: "active"
      label: 进行中
```

#### radio - 单选按钮

```yaml
- id: mode
  type: radio
  label: 模式
  default: "normal"
  options:
    - value: "normal"
      label: 普通模式
    - value: "fast"
      label: 快速模式
```

#### checkbox - 多选框

```yaml
- id: options
  type: checkbox
  label: 选项
  options:
    - value: "email"
      label: 发送邮件
    - value: "notify"
      label: 发送通知
```

## JavaScript SDK

### 全局变量

```javascript
// 任务参数（来自 UI 表单）
window.__CRAWFISH_PARAMS__ = {
  keyword: "iPhone",
  status: "active"
};

// 当前页码（自动分页）
window.__CRAWFISH_PAGE__ = 1;
```

### 返回值格式

```javascript
return {
  success: true,              // 是否成功
  data: [                     // 数据数组
    { 列1: "值1", 列2: "值2" }
  ],
  meta: {
    has_more: true,           // 是否有下一页
    page: 1,                  // 当前页码
    count: 10                 // 本页数据量
  },
  error: "错误信息"           // success=false 时必填
};
```

### 常用工具函数

```javascript
// 等待函数
const sleep = ms => new Promise(r => setTimeout(r, ms));

// 等待元素
async function waitFor(selector, timeout = 10000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const el = document.querySelector(selector);
    if (el) return el;
    await sleep(200);
  }
  return null;
}

// 等待元素列表
async function waitForAll(selector, timeout = 10000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const els = document.querySelectorAll(selector);
    if (els.length > 0) return els;
    await sleep(200);
  }
  return [];
}
```

### 分页处理

```javascript
;(async () => {
  const page = window.__CRAWFISH_PAGE__ || 1;
  
  // 第一页：初始化
  if (page === 1) {
    // 设置筛选条件等
  }
  
  // 抓取数据
  const data = [];
  // ... 抓取逻辑
  
  // 检查是否有下一页
  const nextBtn = document.querySelector('.next-page');
  const hasMore = nextBtn && !nextBtn.disabled;
  
  // 点击下一页（为下次执行做准备）
  if (hasMore) {
    nextBtn.click();
    await sleep(1500);
  }
  
  return {
    success: true,
    data: data,
    meta: { has_more: hasMore }
  };
})();
```

## 最佳实践

### 1. 错误处理

```javascript
try {
  // 抓取逻辑
} catch (e) {
  return {
    success: false,
    error: `抓取失败: ${e.message}`
  };
}
```

### 2. 页面加载检测

```javascript
async function waitForPageLoad() {
  // 方法1: 等待特定元素
  await waitFor('.product-list', 15000);
  
  // 方法2: 检查 loading 消失
  while (document.querySelector('.loading')) {
    await sleep(500);
  }
}
```

### 3. 动态内容处理

```javascript
// 滚动触发懒加载
async function scrollToLoad() {
  const totalHeight = document.body.scrollHeight;
  for (let i = 1; i <= 5; i++) {
    window.scrollTo(0, (totalHeight / 5) * i);
    await sleep(300);
  }
}
```

### 4. 登录检测脚本

```javascript
// auth-check.js
;(async () => {
  // 检查登录标记
  const userEl = document.querySelector('.user-name');
  const avatarEl = document.querySelector('.user-avatar');
  
  if (userEl || avatarEl) {
    return {
      is_logged_in: true,
      message: "已登录"
    };
  }
  
  // 检查是否在登录页
  if (location.href.includes('login')) {
    return {
      is_logged_in: false,
      message: "当前在登录页面",
      login_url: location.href
    };
  }
  
  return {
    is_logged_in: false,
    message: "未登录"
  };
})();
```

## 示例

### 示例1: 简单列表抓取

```javascript
;(async () => {
  const items = document.querySelectorAll('.product-item');
  const data = [];
  
  items.forEach(el => {
    data.push({
      名称: el.querySelector('.title')?.textContent?.trim(),
      价格: el.querySelector('.price')?.textContent?.trim()
    });
  });
  
  return {
    success: true,
    data: data,
    meta: { has_more: false }
  };
})();
```

### 示例2: 分页列表

```javascript
;(async () => {
  const page = window.__CRAWFISH_PAGE__ || 1;
  const data = [];
  
  // 抓取当前页
  const items = document.querySelectorAll('tr');
  items.forEach(el => {
    const cells = el.querySelectorAll('td');
    if (cells.length >= 3) {
      data.push({
        列1: cells[0].textContent.trim(),
        列2: cells[1].textContent.trim(),
        列3: cells[2].textContent.trim()
      });
    }
  });
  
  // 检查下一页
  const nextBtn = document.querySelector('.next');
  const hasMore = nextBtn && !nextBtn.classList.contains('disabled');
  
  if (hasMore) {
    nextBtn.click();
    await new Promise(r => setTimeout(r, 1500));
  }
  
  return {
    success: true,
    data: data,
    meta: { has_more: hasMore, page: page }
  };
})();
```

### 示例3: API 调用

```javascript
;(async () => {
  const params = window.__CRAWFISH_PARAMS__ || {};
  
  try {
    const resp = await fetch('/api/products?page=1', {
      credentials: 'include'
    });
    const result = await resp.json();
    
    return {
      success: true,
      data: result.data.map(item => ({
        ID: item.id,
        名称: item.name,
        价格: item.price
      })),
      meta: { has_more: result.has_more }
    };
  } catch (e) {
    return {
      success: false,
      error: e.message
    };
  }
})();
```

## 调试技巧

### 1. 浏览器控制台测试

在 Chrome DevTools 控制台直接运行脚本片段。

### 2. 使用 console.log

```javascript
console.log('当前页:', window.__CRAWFISH_PAGE__);
console.log('参数:', window.__CRAWFISH_PARAMS__);
```

### 3. 单页测试

将脚本最后一行的 `return` 改为直接输出：

```javascript
// return { success: true, data: data };
console.log(data);
```

## 发布适配包

### 方法1: ZIP 文件

```bash
cd adapters
zip -r my-adapter.zip my-adapter/
```

然后在 GUI 中「安装适配包」选择 ZIP 文件。

### 方法2: Git 仓库

将适配包推送到 GitHub，用户可直接克隆到 adapters 目录。
