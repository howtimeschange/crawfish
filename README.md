# 🦐 Crawfish - 开箱即用的网页自动化底座

> 基于 [pydoll](https://github.com/autoscrape-labs/pydoll) 的浏览器自动化底座，用户只需编写 JavaScript 脚本即可实现网页数据抓取。

## ✨ 核心特性

- **🎯 开箱即用** - 安装即运行，无需复杂配置
- **🔌 插件化适配包** - 每个平台一个适配包，安装即可使用
- **🌐 CDP 直连浏览器** - 复用你的 Chrome 登录态，无需重新登录
- **💉 纯 JS 脚本** - 用户只需懂 JavaScript，无需 Python
- **📊 自动导出** - Excel/JSON/CSV/SQLite 全自动导出
- **🖥 内置 GUI** - Streamlit 图形界面，点选操作
- **⏰ 定时任务** - 支持 Cron 表达式调度

## 🚀 快速开始

### 1. 安装

```bash
git clone https://github.com/howtimeschange/crawfish.git
cd crawfish

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 启动 Chrome（远程调试模式）

**macOS:**
```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --remote-debugging-port=9222 \
  --user-data-dir=/tmp/chrome-crawfish
```

**Windows:**
```powershell
chrome.exe --remote-debugging-port=9222 --user-data-dir=%TEMP%\chrome-crawfish
```

**Linux:**
```bash
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-crawfish
```

> 💡 提示：启动后在浏览器里登录你需要抓取的平台

### 3. 启动 Crawfish

```bash
# GUI 模式（推荐）
streamlit run ui/app.py

# 或
python main.py

# CLI 模式
python main.py --run douyin-shop/product_list
```

## 📦 适配包开发

### 创建适配包

```bash
python main.py --create-adapter
```

### 适配包结构

```
my-adapter/
├── manifest.yaml       # 适配包配置
├── task.js            # 任务脚本
└── auth-check.js      # 登录检测（可选）
```

### manifest.yaml 示例

```yaml
id: my-shop
name: 我的店铺
version: "1.0.0"
author: your-name
description: 抓取店铺数据
icon: 🏪
entry_url: https://shop.example.com

auth:
  check_script: auth-check.js
  login_url: https://shop.example.com/login
  login_hint: 请先登录店铺

tasks:
  - id: product_list
    name: 商品列表
    description: 抓取商品数据
    script: task.js
    params:
      - id: category
        type: select
        label: 商品分类
        default: "all"
        options:
          - value: "all"
            label: 全部
          - value: "electronics"
            label: 电子产品
    trigger: manual
    output:
      - type: excel
        filename: "商品_{date}.xlsx"
```

### JS 脚本 SDK

Crawfish 会自动注入以下全局变量：

```javascript
// 任务参数（来自 UI 表单）
window.__CRAWFISH_PARAMS__ = {
  category: "electronics"
};

// 当前页码（自动分页）
window.__CRAWFISH_PAGE__ = 1;
```

脚本需要返回标准格式：

```javascript
return {
  success: true,           // 是否成功
  data: [                  // 数据数组
    { 商品名: "xxx", 价格: "99" },
    { 商品名: "yyy", 价格: "199" }
  ],
  meta: {
    has_more: true,        // 是否有下一页
    page: 1,               // 当前页码
    count: 2               // 本页数据量
  }
};
```

### 完整脚本示例

```javascript
// task.js
;(async () => {
  const params = window.__CRAWFISH_PARAMS__ || {};
  const page = window.__CRAWFISH_PAGE__ || 1;
  const category = params.category || "all";

  // 等待函数
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  // 第1页：设置筛选
  if (page === 1 && category !== "all") {
    const select = document.querySelector('#category');
    if (select) {
      select.value = category;
      select.dispatchEvent(new Event('change'));
      await sleep(1000);
    }
  }

  // 抓取数据
  const data = [];
  const items = document.querySelectorAll('.product-item');
  
  items.forEach(el => {
    data.push({
      商品名: el.querySelector('.name')?.textContent?.trim(),
      价格: el.querySelector('.price')?.textContent?.trim(),
      链接: el.querySelector('a')?.href
    });
  });

  // 检查下一页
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
    meta: { has_more: hasMore, page: page }
  };
})();
```

## 🛠 参数类型说明

| 类型 | 说明 | 示例 |
|-----|------|------|
| `text` | 文本输入 | 关键词、URL |
| `number` | 数字输入 | 数量、页数 |
| `select` | 下拉选择 | 状态筛选 |
| `radio` | 单选按钮 | 模式选择 |
| `checkbox` | 多选框 | 选项列表 |
| `textarea` | 多行文本 | 备注 |
| `date` | 日期选择 | 开始日期 |

## 📊 与 crawshrimp 的对比

| 特性 | Crawfish | crawshrimp |
|-----|----------|-----------|
| 架构 | Python + Streamlit | Electron + Vue3 + Python |
| CDP 库 | pydoll | websockets |
| 脚本语言 | JavaScript | JavaScript |
| 部署 | 轻量（服务器友好） | 桌面应用 |
| 依赖 | 较少 | 较多（Electron）|
| 开发门槛 | 低 | 中 |

## 📁 项目结构

```
crawfish/
├── core/                    # 核心模块
│   ├── models.py           # 数据模型
│   ├── adapter_manager.py  # 适配包管理
│   ├── js_runner.py        # JS 执行引擎
│   ├── browser_manager.py  # 浏览器管理
│   ├── task_executor.py    # 任务执行器
│   └── data_exporter.py    # 数据导出
├── ui/                      # GUI 界面
│   └── app.py              # Streamlit 应用
├── adapters/                # 适配包目录
│   ├── douyin-shop/        # 抖音小店示例
│   └── jd-price/           # 京东价格监控示例
├── main.py                  # CLI 入口
└── requirements.txt
```

## 🔧 API 模式

```bash
# 启动 API 服务
python main.py --api

# API 端点
GET  /api/adapters           # 列出适配包
POST /api/adapters/{id}/tasks/{task_id}/run  # 运行任务
GET  /api/tasks/running      # 运行中任务
GET  /api/data/files         # 数据文件列表
```

## 📄 许可证

MIT License
