/* PC 다운로드 페이지 (스마트폰 앱 [PC 링크 보내기]가 보내는 주소) — 루피 결정, 이슈 #4 댓글 7722930292
   - 버튼은 "Microsoft 스토어"와 "Mac 앱스토어" 두 개만, 설명 문구 없음
   - PC에서 열면 그 PC에 맞는 쪽을 앞에 크게, 다른 쪽은 뒤에 작게 (둘 다 누를 수 있음)
   - 맥 버튼은 plans.json의 mac_live가 true이고 mac_store_url이 애플 앱스토어 주소일 때만 보임
     (맥 버전 준비된 날: "mac_live": true, "mac_store_url": "https://apps.apple.com/app/id..." 두 칸만 채우기) */
(function () {
  var MS = document.getElementById('ms'), MAC = document.getElementById('mac'), BOX = document.getElementById('btns');
  function isMac() {
    var p = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || '';
    var mac = /mac/i.test(p) || /Macintosh/.test(navigator.userAgent);
    return mac && !(navigator.maxTouchPoints > 1);   /* 아이패드는 맥처럼 보이므로 빼기 */
  }
  function layout(macOn) {
    var macFirst = macOn && isMac();
    MS.className = 'btn ' + (macFirst ? 'small' : 'big');
    MAC.className = 'btn ' + (macFirst ? 'big' : 'small');
    MAC.hidden = !macOn;
    if (macFirst) BOX.insertBefore(MAC, MS); else BOX.insertBefore(MS, MAC);
  }
  layout(false);
  /* 12/15: 마이크로소프트 스토어 공개(plans.json store_live) 전에는 스토어 주소가 열리지 않으므로 같은 자리에 PC 프로그램 직접 받기.
     공개 날 store_live가 true가 되면 HTML 그대로(스토어 버튼) */
  var EXE = 'https://github.com/Luffykim14/hitdeck-web/releases/latest/download/HitDeck.exe';
  var MS_HREF = MS.getAttribute('href'), MS_HTML = MS.innerHTML;
  function preStore() {
    MS.href = EXE; MS.removeAttribute('target');
    var label = MS.getAttribute('data-pre');
    if (label) MS.innerHTML = MS_HTML.replace(/<\/svg>[\s\S]*$/, '</svg>' + label);
  }
  function storeLive() { MS.href = MS_HREF; MS.setAttribute('target', '_blank'); MS.innerHTML = MS_HTML; }
  /* 뮤즈 잔여: plans.json을 읽기 전 잠깐 스토어 버튼이 보여 느린 망에서 비공개 스토어로 가던 것 → 처음부터 직접 받기로 두고, 공개 날에만 스토어로 */
  preStore();
  fetch('/plans.json?v=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (p) {
    if (p.store_live === true) storeLive();
    var u = typeof p.mac_store_url === 'string' ? p.mac_store_url : '';
    if (p.mac_live === true && /^https:\/\/apps\.apple\.com\//.test(u)) { MAC.href = u; layout(true); }
  }).catch(function () { preStore(); });   /* plans.json을 못 읽으면 공개 전으로 본다 */
})();
