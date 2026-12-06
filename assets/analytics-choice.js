(() => {
  'use strict';
  if (location.protocol !== 'https:' || location.hostname !== 'dogcowai.com') return;
  const panel = document.querySelector('[data-site-analytics]');
  const canonical = document.querySelector('link[rel="canonical"]');
  if (!panel || !canonical) return;
  const id = 'G-LRPXYD91L0';
  const policy = /^\/privacy\/(?:index\.html)?$/.test(new URL(canonical.href).pathname);
  const key = 'dogcow.analytics.choice.v1';
  const disabled = 'ga-disable-' + id;
  const status = panel.querySelector('[role="status"]');
  const allow = panel.querySelector('[data-analytics-allow]');
  const reject = panel.querySelector('[data-analytics-reject]');
  let loaded = false;
  function saved() { try { return localStorage.getItem(key); } catch (_) { return null; } }
  function store(value) {
    try { localStorage.setItem(key, value); return localStorage.getItem(key) === value; }
    catch (_) { return false; }
  }
  function start() {
    if (policy || loaded || saved() !== 'allow' || navigator.globalPrivacyControl === true) return;
    const address = new URL(canonical.href);
    if (address.origin !== location.origin) return;
    address.search = '';
    address.hash = '';
    const current = new URL(location.href).searchParams;
    const values = {utm_source: 'instagram', utm_medium: 'social', utm_campaign: 'bio'};
    if (Object.entries(values).every(([name, value]) => current.get(name) === value)) {
      Object.entries(values).forEach(([name, value]) => address.searchParams.set(name, value));
    }
    let referrer = '';
    try {
      const u = new URL(document.referrer);
      if (u.protocol === 'https:' || u.protocol === 'http:') referrer = u.origin + '/';
    } catch (_) {}
    loaded = true;
    window[disabled] = false;
    window.dataLayer = window.dataLayer || [];
    const gtag = function () { window.dataLayer.push(arguments); };
    gtag('consent', 'default', {analytics_storage:'granted', ad_storage:'denied',
      ad_user_data:'denied', ad_personalization:'denied'});
    gtag('js', new Date());
    gtag('config', id, {
      cookie_expires: 5184000, cookie_update: false,
      allow_google_signals:false,
      allow_ad_personalization_signals:false,
      send_page_view:false,
      page_location:address.href,
      page_referrer:referrer
    });
    gtag('event', 'page_view', {page_location:address.href, page_referrer:referrer});
    const tag = document.createElement('script');
    tag.id = 'dogcow-ga4';
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
    tag.referrerPolicy = 'strict-origin';
    tag.async = true;
    document.head.appendChild(tag);
  }
  function removeCookies() {
    for (const piece of document.cookie.split(';')) {
      const name = piece.split('=')[0].trim();
      if (!/^_ga(?:_[A-Z0-9]+)?$/i.test(name)) continue;
      for (const domain of ['', '; Domain=dogcowai.com']) {
        document.cookie = name + '=; Max-Age=0; Path=/; Secure; SameSite=Lax' + domain;
      }
    }
  }
  function stop() {
    window[disabled] = true;
    document.getElementById('dogcow-ga4')?.remove();
    removeCookies();
  }
  window[disabled] = true;
  window.addEventListener('storage', e => { if ((e.key === key || e.key === null) && e.newValue !== 'allow') {
    stop(); if (loaded) location.reload();
  }});
  if (navigator.globalPrivacyControl === true) {
    stop();
    allow.disabled = true;
    status.textContent = '브라우저의 개인정보 보호 선택에 따라 분석이 꺼져 있습니다.';
    return;
  }
  allow.addEventListener('click', () => {
    if (!store('allow')) {
      status.textContent = '브라우저에 선택을 저장할 수 없어 분석을 시작하지 않았습니다.';
      return;
    }
    status.textContent = '방문 통계 수집을 허용했습니다.';
    start();
  });
  reject.addEventListener('click', () => {
    const remembered = store('deny');
    stop();
    status.textContent = remembered ? '방문 통계 수집을 사용하지 않습니다.' :
      '선택을 저장할 수 없어 현재 페이지에서 분석을 껐습니다.';
    if (loaded) location.reload();
  });
  if (saved() === 'allow') { status.textContent = '방문 통계 수집을 허용한 상태입니다.'; start(); }
  else { status.textContent = '방문 통계 수집은 기본으로 꺼져 있습니다.'; }
})();
