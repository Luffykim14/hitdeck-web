/* 히트덱 인터넷 중계 종단간 암호화 (폰 쪽, PC v0.32.0 이상과 짝)
   중계 서버는 넘겨 주기만 하고 내용(버튼 요청·답, 트랙패드, PC 화면)을 읽지 못한다.
   표준 암호만 쓴다 (WebCrypto): ECDH P-256(세션마다 새 키) + HKDF-SHA256 + AES-256-GCM, PC 장기 키 서명은 ECDSA P-256.
   PC 쪽 같은 규칙: src/HitDeck/Services/E2eCrypto.cs. 두 쪽이 같은 값을 내는지는 tests/e2e-crypto 고정 벡터로 확인한다.

   인사:  폰 → PC  E{"v":1,"k":폰 임시 공개키,"n":폰 난수}
          PC → 폰  E{"v":1,"k":PC 임시 공개키,"n":PC 난수,"id":PC 장기 공개키,"sig":서명}
   T = "HDE2E1" ‖ 폰k ‖ 폰n ‖ PCk ‖ PCn ‖ id,  sig = ECDSA(id, T),  h = SHA-256(T)
   키 = HKDF(ECDH x 좌표, salt=h, info="hitdeck e2e v1", 64바이트) → 앞 32 폰→PC, 뒤 32 PC→폰
   한 덩어리 = [0xE1][번호 8][AES-GCM 암호문+태그], 논스 = 0000 ‖ 번호, 추가 인증 = 앞 9바이트
   PC가 보낸 것의 안: 'T'+글자 한 줄 또는 'F'+[그림 번호 4][내용]
   직접 연결: answer의 fs = ECDSA(id, "HDDTLS1" ‖ h ‖ 폰 DTLS 지문 ‖ "\n" ‖ PC DTLS 지문)

   PC 장기 공개키 기억(고정): 계정별로 이 기기에 저장. 계정 연결 정보(PC가 계정에 올린 것) > 이미 기억한 키 > 연결 주소(#e=) > 처음 본 키.
   한 번 종단간으로 이어진 계정은 그 뒤로 암호화 없는 연결을 하지 않는다 (중계가 암호화를 벗겨 내는 것 막기). */
(function (root) {
  'use strict';
  const C = root.crypto, subtle = C && C.subtle;
  const te = new TextEncoder(), td = new TextDecoder();
  const LABEL = te.encode('HDE2E1'), DTLS = te.encode('HDDTLS1'), INFO = te.encode('hitdeck e2e v1');
  const KEY_RE = /^[A-Za-z0-9_-]{87}$/;

  function b64u(u8) {
    let s = '';
    for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
    return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function fromB64u(s) {
    if (typeof s !== 'string' || s.length > 2000000 || !/^[A-Za-z0-9_-]*$/.test(s)) return null;
    let t = s.replace(/-/g, '+').replace(/_/g, '/');
    while (t.length % 4) t += '=';
    try { const b = atob(t), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; } catch (e) { return null; }
  }
  function cat() {
    let n = 0; for (const a of arguments) n += a.length;
    const r = new Uint8Array(n); let o = 0;
    for (const a of arguments) { r.set(a, o); o += a.length; }
    return r;
  }
  function eq(a, b) { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i]; return d === 0; }

  function transcript(phoneK, phoneN, pcK, pcN, id) {
    if (phoneK.length !== 65 || pcK.length !== 65 || id.length !== 65 || phoneN.length !== 16 || pcN.length !== 16) throw new Error('bad');
    return cat(LABEL, phoneK, phoneN, pcK, pcN, id);
  }
  async function deriveKeys(z, h) {
    const ikm = await subtle.importKey('raw', z, 'HKDF', false, ['deriveBits']);
    const okm = new Uint8Array(await subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt: h, info: INFO }, ikm, 512));
    const imp = (b) => subtle.importKey('raw', b, 'AES-GCM', false, ['encrypt', 'decrypt']);
    return { tx: await imp(okm.slice(0, 32)), rx: await imp(okm.slice(32, 64)), raw: okm };   // 폰 기준: tx = 폰→PC, rx = PC→폰
  }
  function header(counter) {
    const h = new Uint8Array(9); h[0] = 0xE1;
    const dv = new DataView(h.buffer);
    dv.setUint32(1, Math.floor(counter / 4294967296)); dv.setUint32(5, counter >>> 0);
    return h;
  }
  async function seal(key, counter, plain) {
    const h = header(counter), iv = new Uint8Array(12); iv.set(h.subarray(1), 4);
    const ct = new Uint8Array(await subtle.encrypt({ name: 'AES-GCM', iv, additionalData: h, tagLength: 128 }, key, plain));
    return cat(h, ct);
  }
  /* 풀기: { c: 번호, p: 내용 } 또는 null */
  async function open(key, u8) {
    if (u8.length < 25 || u8[0] !== 0xE1) return null;
    const dv = new DataView(u8.buffer, u8.byteOffset, 9);
    const c = dv.getUint32(1) * 4294967296 + dv.getUint32(5);
    const iv = new Uint8Array(12); iv.set(u8.subarray(1, 9), 4);
    try { return { c, p: new Uint8Array(await subtle.decrypt({ name: 'AES-GCM', iv, additionalData: u8.subarray(0, 9), tagLength: 128 }, key, u8.subarray(9))) }; }
    catch (e) { return null; }
  }
  /* 같은 번호를 두 번 받지 않기: 가장 큰 번호와 그 아래 64개 */
  function replay() {
    let hi = 0; const seen = new Set();
    return (c) => {
      if (!(c > 0) || !Number.isSafeInteger(c)) return false;
      if (c > hi) { hi = c; seen.add(c); for (const x of seen) if (x <= hi - 64) seen.delete(x); return true; }
      if (hi - c >= 64 || seen.has(c)) return false;
      seen.add(c); return true;
    };
  }
  function dtlsFp(sdp) {
    const m = /a=fingerprint:sha-256\s+([0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){31})/i.exec(String(sdp || ''));
    return m ? m[1].toUpperCase() : null;
  }
  function dtlsInput(h, phoneFp, pcFp) { return cat(DTLS, h, te.encode(phoneFp + '\n' + pcFp)); }
  async function verify(idRaw, data, sig) {
    try {
      if (!sig || sig.length !== 64) return false;
      const k = await subtle.importKey('raw', idRaw, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['verify']);
      return await subtle.verify({ name: 'ECDSA', hash: 'SHA-256' }, k, sig, data);
    } catch (e) { return false; }
  }

  /* 세션 (인사를 마친 뒤). 보내는 번호는 부를 때 바로 정해지므로, 부른 순서대로 보내면 순서가 맞는다 */
  function session(keys, h, idRaw) {
    let ctr = 0; const ok = replay();
    return {
      id: b64u(idRaw), h,
      /* 폰 → PC 글자 한 줄 → "X..." */
      sealText(s) { const c = ++ctr; return seal(keys.tx, c, te.encode(s)).then(u => 'X' + b64u(u)); },
      /* PC → 폰 바이너리 → { t:'T', s } | { t:'F', b: ArrayBuffer([번호 4][내용]) } | null */
      async open(buf) {
        const r = await open(keys.rx, buf instanceof Uint8Array ? buf : new Uint8Array(buf));
        if (!r || !ok(r.c) || r.p.length < 1) return null;
        if (r.p[0] === 0x54) { try { return { t: 'T', s: new TextDecoder('utf-8', { fatal: true }).decode(r.p.subarray(1)) }; } catch (e) { return null; } }
        if (r.p[0] === 0x46 && r.p.length >= 5) return { t: 'F', b: r.p.slice(1).buffer };
        return null;
      },
      /* 직접 연결 answer의 서명 확인 */
      async verifyDtls(offerSdp, answerSdp, fs) {
        const a = dtlsFp(offerSdp), b = dtlsFp(answerSdp), sig = fromB64u(fs);
        if (!a || !b || !sig) return false;
        return verify(idRaw, dtlsInput(h, a, b), sig);
      },
    };
  }

  const api = {
    supported: !!(subtle && C.getRandomValues && root.TextEncoder),
    keyOk: (k) => typeof k === 'string' && KEY_RE.test(k),
    /* 인사 시작: { msg: 'E{...}', st } */
    async hello(fixed) {
      const kp = fixed ? fixed.kp : await subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, false, ['deriveBits']);
      const k = new Uint8Array(await subtle.exportKey('raw', kp.publicKey));
      const n = fixed ? fixed.n : C.getRandomValues(new Uint8Array(16));
      return { msg: 'E' + JSON.stringify({ v: 1, k: b64u(k), n: b64u(n) }), st: { kp, k, n } };
    },
    /* PC 답 확인 → 세션. 서명이 틀리면 Error('sig'), 형식이 이상하면 Error('bad') */
    async finish(st, reply) {
      if (!reply || reply.v !== 1) throw new Error('bad');
      const pcK = fromB64u(reply.k), pcN = fromB64u(reply.n), id = fromB64u(reply.id), sig = fromB64u(reply.sig);
      if (!pcK || !pcN || !id || !sig || pcK.length !== 65 || pcN.length !== 16 || id.length !== 65) throw new Error('bad');
      const t = transcript(st.k, st.n, pcK, pcN, id);
      if (!(await verify(id, t, sig))) throw new Error('sig');
      let z;
      try {
        const pub = await subtle.importKey('raw', pcK, { name: 'ECDH', namedCurve: 'P-256' }, false, []);
        z = new Uint8Array(await subtle.deriveBits({ name: 'ECDH', public: pub }, st.kp.privateKey, 256));
      } catch (e) { throw new Error('bad'); }
      const h = new Uint8Array(await subtle.digest('SHA-256', t));
      const keys = await deriveKeys(z, h);
      z.fill(0);
      return session(keys, h, id);
    },

    /* ── PC 장기 공개키 기억 (계정별) ── */
    pinGet(uid, store) {
      try { const all = JSON.parse((store || root.localStorage).getItem('hd_e2e') || '{}'); const p = all[uid]; return p && api.keyOk(p.k) ? p : null; } catch (e) { return null; }
    },
    pinSet(uid, k, src, store) {
      if (!uid || !api.keyOk(k)) return;
      try {
        const s = store || root.localStorage;
        const all = JSON.parse(s.getItem('hd_e2e') || '{}');
        all[uid] = { k, src, at: Date.now(), e2e: true };
        s.setItem('hd_e2e', JSON.stringify(all));
      } catch (e) { }
    },
    /* 받은 PC 장기 키(got)를 받아들일지. acct: 계정 연결 정보의 키(없으면 null), pin: 기억한 것, link: 주소 #e= 로 온 것
       → { ok, why('acct'|'pin'|'link'), src } — ok면 기억을 src로 새로 적는다 */
    decide(got, acct, pin, link) {
      if (!api.keyOk(got)) return { ok: false, why: 'bad' };
      if (api.keyOk(acct)) return got === acct ? { ok: true, src: 'acct' } : { ok: false, why: 'acct' };
      if (pin) return got === pin.k ? { ok: true, src: pin.src || 'pin' } : { ok: false, why: 'pin' };
      if (api.keyOk(link)) return got === link ? { ok: true, src: 'link' } : { ok: false, why: 'link' };
      return { ok: true, src: 'tofu' };
    },
    /* 이 계정은 종단간이 꼭 필요한지 (한 번 이어졌거나, 계정 연결 정보에 PC 키가 있으면) */
    required(uid, acct, store) { return !!api.pinGet(uid, store) || api.keyOk(acct); },
    /* 계정 연결 정보(PC가 올린 패드 주소)에서 PC 키 꺼내기: 칸(e2e_pk 등)이 있으면 그것, 아니면 주소 # 뒤의 e= */
    keyFromRow(row) {
      if (!row || typeof row !== 'object') return undefined;
      for (const f of ['e2e_pk', 'pc_e2e_key', 'e2e_key']) if (api.keyOk(row[f])) return row[f];
      const u = typeof row.url === 'string' ? row.url : '';
      const m = /[#&]e=([A-Za-z0-9_-]{87})(?:&|$)/.exec(u.indexOf('#') >= 0 ? u.slice(u.indexOf('#')) : '');
      return m ? m[1] : null;
    },
    _t: { b64u, fromB64u, transcript, deriveKeys, seal, open, replay, dtlsFp, dtlsInput, verify, session, eq },
  };
  root.HDE2E = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
