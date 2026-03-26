// 抖音小店登录检测

;(async () => {
  // 检查 URL 是否在抖音域名
  const isDouyinDomain = location.hostname.includes('jinritemai.com') || 
                         location.hostname.includes('fxg.jinritemai.com');
  
  if (!isDouyinDomain) {
    return {
      is_logged_in: false,
      message: "请先访问抖音小店",
      login_url: "https://fxg.jinritemai.com"
    };
  }

  // 检查登录标记
  const userNameEl = document.querySelector('.user-name');
  const avatarEl = document.querySelector('.user-avatar');
  const logoutBtn = document.querySelector('a[href*="logout"]');
  
  // 检查是否在登录页
  if (location.href.includes('/login')) {
    return {
      is_logged_in: false,
      message: "当前在登录页面，请完成登录",
      login_url: location.href
    };
  }
  
  // 检查是否有登录态
  if (userNameEl || avatarEl || logoutBtn) {
    return {
      is_logged_in: true,
      message: "已登录"
    };
  }
  
  // 检查是否有店铺选择页面
  const shopSelect = document.querySelector('.shop-select') || 
                     document.querySelector('[class*="shop-list"]');
  if (shopSelect) {
    return {
      is_logged_in: true,
      message: "已登录，请选择一个店铺",
      needs_shop_select: true
    };
  }
  
  return {
    is_logged_in: null,
    message: "无法确认登录状态，请确保已登录抖音小店",
    login_url: "https://fxg.jinritemai.com/login"
  };
})();
