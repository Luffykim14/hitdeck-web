/* r33 계정 자동 연결 (루피 결정 2026-12-14: 같은 계정 로그인 = 자동 연결, 1PC = 1폰).
 * 서버 함수 hd_link_claim (supabase/migrations/20261215_account_link.sql)로 "이 폰이 계정의 지금 폰인지" 확인한다.
 *  - 이 폰에서 막 로그인했으면 take=true → 이 폰이 지금 폰이 되고, 다른 폰은 다음 확인 때 끊긴다.
 *  - 그 밖에는 take=false → 확인만 한다 (빼앗지 않는다).
 * 히트덱 패드 앱 안에서는 앱이 주는 폰 값(HitDeckApp.phoneId)을 써서 앱과 같은 폰으로 센다. 앱이 그 기능이 없는 예전 버전이면 확인하지 않는다.
 * 서버에 함수가 없거나(아직 SQL을 안 돌림) 인터넷이 안 되면 null → 페이지는 예전처럼 동작한다 (막지 않는다).
 * 답에 지금 PC의 공개 정보가 실려 온다: window.HD_LINK = { active, by, pc: { name, pub: { tls: 인증서 지문, e2e: 종단간 암호화 공개키 } } }.
 * 비밀값(연결 키·토큰)은 들어 있지 않다. 중계 종단간 암호화(W5)가 PC 공개키를 확인할 때 window.HD_LINK.pc.pub 를 쓰면 된다. */
(function () {
  var SB_URL = 'https://oahaxkyxdwudkqyojzty.supabase.co';
  var SB_KEY = 'sb_publishable_ajc97SWDGjNJJTI3UwGaUw_zPIsPGOS';
  var A = window.HitDeckApp;
  var IN_APP = /HitDeckPad/.test(navigator.userAgent);
  var last = null, lastAt = 0, lastUid = '';

  function phoneId() {
    if (IN_APP) {
      try { if (A && typeof A.phoneId === 'function') return A.phoneId() || ''; } catch (e) { }
      return '';
    }
    var v = '';
    try { v = localStorage.getItem('hd_phone_id') || ''; } catch (e) { }
    if (!/^[0-9a-f]{16,80}$/.test(v)) {
      var b = new Uint8Array(16);
      try { crypto.getRandomValues(b); } catch (e) { for (var i = 0; i < 16; i++) b[i] = Math.floor(Math.random() * 256); }
      v = Array.prototype.map.call(b, function (x) { return ('0' + x.toString(16)).slice(-2); }).join('');
      try { localStorage.setItem('hd_phone_id', v); } catch (e) { }
    }
    return v;
  }
  function phoneName() {
    var u = navigator.userAgent || '';
    var kind = /iPhone/.test(u) ? 'iPhone' : /iPad/.test(u) ? 'iPad' : /Android/.test(u) ? 'Android' : 'PC';
    return kind + (IN_APP ? '' : ' (web)');
  }

  /* token: 접속 토큰, uid: 사용자 id, take: 이 폰을 지금 폰으로 만들지. 1분 안에 다시 부르면 마지막 답을 쓴다 (take 제외) */
  async function claim(token, uid, take) {
    var id = phoneId();
    if (!id || !token) return null;
    if (!take && last && lastUid === uid && Date.now() - lastAt < 60000) return last;
    try {
      var r = await fetch(SB_URL + '/rest/v1/rpc/hd_link_claim', {
        method: 'POST', cache: 'no-store',
        headers: { apikey: SB_KEY, Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
        body: JSON.stringify({ p_kind: 'phone', p_device: id, p_name: phoneName(), p_take: !!take })
      });
      if (!r.ok) return null;
      var j = await r.json();
      if (!j || !j.ok) return null;
      last = { active: j.active !== false, by: j.active === false ? String(j.by || '') : '', pc: j.pc || null };
      lastAt = Date.now(); lastUid = uid || '';
      window.HD_LINK = last;
      return last;
    } catch (e) { return null; }
  }
  /* 이 폰에서 로그아웃할 때 (브라우저): 지금 폰 자리를 내려놓는다. 실패해도 괜찮다 */
  async function release(token) {
    var id = phoneId();
    last = null; lastAt = 0;
    if (!id || !token) return;
    try {
      await fetch(SB_URL + '/rest/v1/rpc/hd_link_release', {
        method: 'POST', cache: 'no-store',
        headers: { apikey: SB_KEY, Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
        body: JSON.stringify({ p_kind: 'phone', p_device: id })
      });
    } catch (e) { }
  }
  window.HDLink = { claim: claim, release: release, phoneId: phoneId };
})();
