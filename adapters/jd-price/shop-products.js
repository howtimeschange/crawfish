// 京东店铺商品抓取

;(async () => {
  const params = window.__CRAWFISH_PARAMS__ || {};
  const page = window.__CRAWFISH_PAGE__ || 1;
  const shopUrl = params.shop_url || '';
  const useApi = (params.check_price || []).includes('use_api');

  function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

  // 解析店铺ID
  function parseShopId(url) {
    const m1 = url.match(/index-(\d+)/);
    if (m1) return m1[1];
    const m2 = url.match(/shop_id=(\d+)/);
    if (m2) return m2[1];
    return null;
  }

  // 第1页：导航到店铺
  if (page === 1) {
    const shopId = parseShopId(shopUrl);
    if (!shopId) {
      return {
        success: false,
        error: '无法从链接解析店铺ID，请检查URL格式'
      };
    }

    const searchUrl = `https://mall.jd.com/advance_search-${shopId}-${shopId}-${shopId}-0-0-0-1-1-60.html`;
    
    if (!location.href.includes('advance_search')) {
      location.href = searchUrl;
      await sleep(4000);
    }
  }

  // 等待商品加载
  async function waitForProducts(timeout = 20000) {
    const start = Date.now();
    while (Date.now() - start < timeout) {
      const items = document.querySelectorAll('li.jSubObject');
      if (items.length > 0) {
        await sleep(2000); // 等待价格渲染
        return items.length;
      }
      await sleep(800);
    }
    return 0;
  }

  const loaded = await waitForProducts(20000);
  if (loaded === 0) {
    return {
      success: false,
      error: '商品列表加载超时'
    };
  }

  // 滚动触发懒加载
  for (let i = 1; i <= 5; i++) {
    window.scrollTo(0, (document.body.scrollHeight / 5) * i);
    await sleep(300);
  }
  await sleep(500);

  // 抓取数据
  const data = [];
  const items = document.querySelectorAll('li.jSubObject');

  items.forEach(item => {
    try {
      const priceEl = item.querySelector('span.jdNum');
      const nameEl = item.querySelector('.jDesc a');
      const linkEl = item.querySelector('a[href*="item.jd.com"]');
      
      const skuId = priceEl?.getAttribute('jdprice') || '';
      const price = priceEl?.textContent?.trim() || '';
      const name = nameEl?.textContent?.trim() || '';
      const link = linkEl?.href?.split('?')[0] || (skuId ? `https://item.jd.com/${skuId}.html` : '');

      if (skuId || name) {
        data.push({
          SKU: skuId,
          商品名称: name,
          价格: price,
          链接: link
        });
      }
    } catch (e) {
      console.error('Parse error:', e);
    }
  });

  // 使用 API 补查价格
  if (useApi && data.length > 0) {
    const missingSkus = data.filter(d => !d.价格).map(d => d.SKU).filter(Boolean);
    
    if (missingSkus.length > 0) {
      const skuParam = missingSkus.map(id => 'J_' + id).join(',');
      
      try {
        const priceMap = await new Promise((resolve) => {
          const xhr = new XMLHttpRequest();
          xhr.open('GET', `https://p.3.cn/prices/mgets?skuIds=${skuParam}&type=1`, true);
          xhr.timeout = 8000;
          xhr.onload = () => {
            try {
              const result = {};
              JSON.parse(xhr.responseText).forEach(item => {
                result[item.id.replace('J_', '')] = {
                  price: item.p,
                  original: item.op || item.m
                };
              });
              resolve(result);
            } catch (e) {
              resolve({});
            }
          };
          xhr.onerror = xhr.ontimeout = () => resolve({});
          xhr.send();
        });

        data.forEach(item => {
          if (!item.价格 && priceMap[item.SKU]) {
            item.价格 = priceMap[item.SKU].price;
            item.吊牌价 = priceMap[item.SKU].original;
            item.价格来源 = 'API补查';
          }
        });
      } catch (e) {
        console.error('API fetch error:', e);
      }
    }
  }

  // 检查下一页
  const nextLink = [...document.querySelectorAll('a')].find(a => 
    a.textContent.trim() === '下一页' || a.textContent.trim() === '下一页>'
  );
  const hasMore = nextLink && !nextLink.classList.contains('disabled');

  if (hasMore && nextLink.href) {
    location.href = nextLink.href;
    await sleep(1000);
  }

  return {
    success: true,
    data: data,
    meta: {
      page: page,
      has_more: hasMore,
      count: data.length,
      with_price: data.filter(d => d.价格).length
    }
  };
})();
