/* 광고 측정 (메타·구글 광고) — marketing.json에 아이디가 비어 있으면 아무것도 불러오지 않는다.
   1) 광고로 들어온 경로(utm_*, fbclid, gclid)를 이 브라우저에 기억한다 (처음 온 경로 + 마지막 경로)
   2) 아이디가 있으면 메타 픽셀 / 구글 광고 태그를 불러온다
   3) 설치 파일 받기·스토어 버튼을 누르면 전환으로 알린다
   개인정보처리방침에 광고 측정 안내를 넣은 뒤에만 marketing.json에 아이디를 넣을 것 */
(function () {
  var KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term', 'fbclid', 'gclid'];
  function src() {
    try {
      var q = new URLSearchParams(location.search), o = {}, any = false;
      KEYS.forEach(function (k) { var v = q.get(k); if (v) { o[k] = v.slice(0, 200); any = true; } });
      if (any) {
        o.at = Date.now(); o.page = location.pathname;
        if (!localStorage.getItem('hd_src_first')) localStorage.setItem('hd_src_first', JSON.stringify(o));
        localStorage.setItem('hd_src_last', JSON.stringify(o));
      }
      return JSON.parse(localStorage.getItem('hd_src_last') || 'null');
    } catch (e) { return null; }
  }
  var last = null;   /* 광고 아이디가 하나라도 있을 때만 경로를 기억한다 (뮤즈 N-14: 고지 전에는 아무것도 저장하지 않게) */
  var cfg = null;
  function load(u) { var s = document.createElement('script'); s.async = true; s.src = u; document.head.appendChild(s); }
  function startMeta(id) {
    /* 메타 픽셀 기본 코드 (공식 코드와 같은 동작: 대기열을 만들고 fbevents.js를 불러옴) */
    if (window.fbq) return;
    var n = window.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
    if (!window._fbq) window._fbq = n;
    n.push = n; n.loaded = true; n.version = '2.0'; n.queue = [];
    load('https://connect.facebook.net/en_US/fbevents.js');
    window.fbq('init', id);
    window.fbq('track', 'PageView');
  }
  function startGoogle(id) {
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    load('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id));
    window.gtag('js', new Date());
    window.gtag('config', id);
  }
  function kind(a) {
    var h = a.getAttribute('href') || '';
    if (/releases\/(latest\/)?download\/HitDeck\.exe/.test(h)) return 'pc';
    if (/apps\.microsoft\.com|microsoft\.com\/store/.test(h)) return 'msstore';
    if (/apps\.apple\.com\//.test(h)) return 'macstore';
    if (/play\.google\.com\/store\/apps/.test(h)) return 'play';
    return '';
  }
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a || !cfg) return;
    var k = kind(a); if (!k) return;
    var p = { where: k, source: (last && last.utm_source) || '', campaign: (last && last.utm_campaign) || '' };
    /* 피클 R2: 설치 목표 캠페인에 표준 Lead를 쓰면 '신청서 쓰는 사람'으로 최적화됨 → 커스텀 이벤트만, PC 다운로드와 스토어 클릭을 나눔 */
    try { if (window.fbq && cfg.meta_pixel) window.fbq('trackCustom', k === 'pc' ? 'HitDeckDownload' : 'StoreClick', p); } catch (x) { }
    var label = k === 'pc' ? (cfg.google_ads_pc_label || cfg.google_ads_download_label) : k === 'play' ? cfg.google_ads_play_label : cfg.google_ads_store_label;
    try { if (window.gtag && cfg.google_ads && label) window.gtag('event', 'conversion', { send_to: cfg.google_ads + '/' + label }); } catch (x) { }
  }, true);
  fetch('/marketing.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (c) {
    if (!c) return;
    cfg = c;
    if (c.meta_pixel && /^\d{5,20}$/.test(c.meta_pixel)) startMeta(c.meta_pixel); else cfg.meta_pixel = '';
    if (c.google_ads && /^AW-\d{5,15}$/.test(c.google_ads)) startGoogle(c.google_ads); else cfg.google_ads = '';
    if (cfg.meta_pixel || cfg.google_ads) last = src();
  }).catch(function () { });
})();
