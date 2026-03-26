// 抖音小店商品列表抓取

;(async () => {
  const params = window.__CRAWFISH_PARAMS__ || {};
  const page = window.__CRAWFISH_PAGE__ || 1;
  const status = params.status || "0";
  const keyword = params.keyword || "";

  function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

  // 第1页：设置筛选条件
  if (page === 1) {
    // 设置商品状态
    if (status !== "0") {
      const statusSelect = document.querySelector('[data-testid="status-select"]') ||
                          document.querySelector('.status-filter select');
      if (statusSelect) {
        statusSelect.value = status;
        statusSelect.dispatchEvent(new Event('change', { bubbles: true }));
        await sleep(500);
      }
    }

    // 设置关键词
    if (keyword) {
      const searchInput = document.querySelector('input[placeholder*="搜索"]') ||
                         document.querySelector('.search-input input');
      if (searchInput) {
        searchInput.value = keyword;
        searchInput.dispatchEvent(new Event('input', { bubbles: true }));
        await sleep(300);
        
        const searchBtn = document.querySelector('.search-btn') ||
                         document.querySelector('button[type="submit"]');
        if (searchBtn) searchBtn.click();
        await sleep(2000);
      }
    }
  }

  // 等待表格加载
  async function waitForTable(timeout = 15000) {
    const start = Date.now();
    while (Date.now() - start < timeout) {
      const rows = document.querySelectorAll('table tbody tr, .product-list .product-item');
      if (rows.length > 0) return rows.length;
      await sleep(800);
    }
    return 0;
  }

  const tableLoaded = await waitForTable(15000);
  if (tableLoaded === 0) {
    return {
      success: false,
      error: "商品列表未加载，请检查页面"
    };
  }

  // 抓取数据
  const data = [];
  const rows = document.querySelectorAll('table tbody tr, .product-list .product-item');

  rows.forEach(row => {
    try {
      // 尝试多种选择器
      const nameEl = row.querySelector('.product-name, .name, [class*="name"]');
      const priceEl = row.querySelector('.price, [class*="price"]');
      const stockEl = row.querySelector('.stock, [class*="stock"]');
      const statusEl = row.querySelector('.status, [class*="status"]');
      const idEl = row.querySelector('.product-id, [class*="id"]');

      const item = {
        商品名称: nameEl?.textContent?.trim() || '',
        价格: priceEl?.textContent?.trim() || '',
        库存: stockEl?.textContent?.trim() || '',
        状态: statusEl?.textContent?.trim() || '',
        商品ID: idEl?.textContent?.trim() || ''
      };

      // 只有有数据的才添加
      if (item.商品名称 || item.商品ID) {
        data.push(item);
      }
    } catch (e) {
      console.error('Parse row error:', e);
    }
  });

  // 检查下一页
  const nextBtn = document.querySelector('.pagination-next, .next-page, [class*="next"]');
  const hasMore = nextBtn && !nextBtn.disabled && !nextBtn.classList.contains('disabled');

  // 点击下一页为下次做准备
  if (hasMore) {
    nextBtn.click();
    await sleep(1500);
  }

  return {
    success: true,
    data: data,
    meta: {
      page: page,
      has_more: hasMore,
      count: data.length
    }
  };
})();
