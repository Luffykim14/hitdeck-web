/* v0.30.10 C-001: 히트덱 패드 앱 안에서는 로그인 세션을 앱이 혼자 관리한다.
 * 갱신 토큰(refresh token)은 한 번만 쓸 수 있어서, 앱과 이 페이지가 따로 갱신하면 한쪽 토큰이 죽는다
 * (그러면 앱의 결제 확인·로그아웃이 조용히 실패한다). 그래서 앱(c36 이상) 안에서는
 *  - 페이지는 세션을 저장하지 않고 스스로 갱신하지도 않는다
 *  - 접속 토큰은 앱에 그때그때 물어본다 (HitDeckApp.authSession)
 * 앱 밖(일반 브라우저)이나 예전 앱에서는 지금까지처럼 supabase-js가 세션을 관리한다. */
(function () {
  var A = window.HitDeckApp;
  var on = /HitDeckPad/.test(navigator.userAgent) && !!A && typeof A.authSession === 'function';
  function tok(force) {
    try { var j = JSON.parse(A.authSession(!!force) || 'null'); return j && j.at ? j.at : null; } catch (e) { return null; }
  }
  function user(at) {
    try {
      var b = at.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
      while (b.length % 4) b += '=';
      var p = JSON.parse(decodeURIComponent(escape(atob(b))));
      if (!p.sub) return null;
      return { id: p.sub, email: p.email || '', user_metadata: p.user_metadata || {}, app_metadata: p.app_metadata || {} };
    } catch (e) { return null; }
  }
  window.HDAuth = {
    app: on,
    token: tok,
    user: user,
    /* supabase-js 세션과 같은 모양 { access_token, user } 또는 null */
    session: function (force) { var at = tok(force); var u = at && user(at); return u ? { access_token: at, user: u } : null; },
    /* 앱 안: 요청마다 앱의 접속 토큰을 쓰는 클라이언트 (sb.auth는 못 씀). 앱 밖: 원래 설정 그대로 */
    client: function (url, key, opts) {
      if (!on) return window.supabase.createClient(url, key, opts);
      try { Object.keys(localStorage).forEach(function (k) { if (/^sb-.+-auth-token/.test(k)) localStorage.removeItem(k); }); } catch (e) { }
      return window.supabase.createClient(url, key, { accessToken: async function () { return tok(false); } });
    }
  };
})();
