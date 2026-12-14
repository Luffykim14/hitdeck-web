/* 종단간 암호화(e2e.js) 시험 — 고정 벡터가 PC 쪽(C#)과 같은 값을 내는지, 왕복·되보내기·서명·기억 규칙까지.
   사용: node tools/e2e-test.js [벡터 파일] [C# 시험이 만든 cs-out.json(있으면 C# 서명도 확인)] */
const fs = require('fs');
const path = require('path');
const E = require('../e2e.js');
const T = E._t;
const subtle = globalThis.crypto.subtle;
const V = JSON.parse(fs.readFileSync(process.argv[2] || path.join(__dirname, 'e2e-vectors.json'), 'utf8'));
const csOut = process.argv[3] && fs.existsSync(process.argv[3]) ? JSON.parse(fs.readFileSync(process.argv[3], 'utf8')) : null;
const unhex = (s) => new Uint8Array(Buffer.from(s, 'hex'));
const hex = (u) => Buffer.from(u).toString('hex');
let fail = 0, pass = 0;
function ok(cond, name) { if (cond) pass++; else { fail++; console.log('FAIL ' + name); } }

async function priv(j, alg, uses) { return subtle.importKey('jwk', { kty: 'EC', crv: 'P-256', d: j.d, x: j.x, y: j.y, ext: true }, alg, false, uses); }
async function pub(j, alg, uses) { return subtle.importKey('jwk', { kty: 'EC', crv: 'P-256', x: j.x, y: j.y, ext: true }, alg, true, uses); }

(async () => {
  const ecdh = { name: 'ECDH', namedCurve: 'P-256' }, ecdsa = { name: 'ECDSA', namedCurve: 'P-256' };
  const phonePriv = await priv(V.phoneEph, ecdh, ['deriveBits']);
  const phonePub = await pub(V.phoneEph, ecdh, []);
  const pcPriv = await priv(V.pcEph, ecdh, ['deriveBits']);
  const pcPub = await pub(V.pcEph, ecdh, []);
  const idPriv = await priv(V.id, ecdsa, ['sign']);

  // 1. 고정 벡터 그대로
  const { msg, st } = await E.hello({ kp: { publicKey: phonePub, privateKey: phonePriv }, n: unhex(V.phoneN) });
  const hello = JSON.parse(msg.slice(1));
  ok(msg[0] === 'E' && hello.v === 1 && hello.k === V.phoneK && hello.n === T.b64u(unhex(V.phoneN)), '인사 형식');
  const t = T.transcript(T.fromB64u(V.phoneK), unhex(V.phoneN), T.fromB64u(V.pcK), unhex(V.pcN), T.fromB64u(V.idK));
  ok(hex(t) === V.transcript, '기록(T)');
  const h = new Uint8Array(await subtle.digest('SHA-256', t));
  ok(hex(h) === V.h, 'h');
  const z = new Uint8Array(await subtle.deriveBits({ name: 'ECDH', public: pcPub }, phonePriv, 256));
  const z2 = new Uint8Array(await subtle.deriveBits({ name: 'ECDH', public: phonePub }, pcPriv, 256));
  ok(hex(z) === V.z && hex(z2) === V.z, 'ECDH 두 쪽 같음');
  const keys = await T.deriveKeys(z, h);
  ok(hex(keys.raw) === V.okm, 'HKDF 키');
  ok(hex(await T.seal(keys.tx, V.up.counter, new TextEncoder().encode(V.up.plain))) === V.up.sealed, '폰→PC 암호문 고정값');
  ok(hex(await T.seal(keys.rx, V.down.counter, unhex(V.down.plain))) === V.down.sealed, 'PC→폰 글자 암호문 고정값');
  ok(hex(await T.seal(keys.rx, V.frame.counter, unhex(V.frame.plain))) === V.frame.sealed, 'PC→폰 그림 암호문 고정값');

  // 2. PC 답을 받아 세션 만들기 (벡터의 서명)
  const reply = { v: 1, k: V.pcK, n: T.b64u(unhex(V.pcN)), id: V.idK, sig: V.sig };
  const s = await E.finish(st, reply);
  ok(hex(s.h) === V.h && s.id === V.idK, '세션 h·id');
  const x = await s.sealText(V.up.plain);
  ok(x === 'X' + T.b64u(unhex(V.up.sealed)), '세션 sealText = 고정 암호문');
  const d1 = await s.open(unhex(V.down.sealed));
  ok(d1 && d1.t === 'T' && d1.s === new TextDecoder().decode(unhex(V.down.plain).subarray(1)), 'PC 글자 풀기');
  const d2 = await s.open(unhex(V.frame.sealed));
  ok(d2 && d2.t === 'F' && hex(new Uint8Array(d2.b)) === V.frame.plain.slice(2), 'PC 그림 풀기');
  ok((await s.open(unhex(V.down.sealed))) === null, '같은 암호문 두 번은 버림');
  const bad = unhex(V.frame.sealed); bad[bad.length - 1] ^= 1;
  ok((await T.open(keys.rx, bad)) === null, '한 비트 바뀐 암호문은 버림');
  const badH = unhex(V.frame.sealed); badH[8] ^= 1;
  ok((await T.open(keys.rx, badH)) === null, '번호를 바꾼 암호문은 버림');
  ok((await T.open(keys.tx, unhex(V.down.sealed))) === null, '반대 방향 키로는 안 풀림');

  // 3. 서명 틀림·키 바꿔치기
  const badSig = Object.assign({}, reply, { sig: V.sig.slice(0, -2) + (V.sig.slice(-2) === 'AA' ? 'AB' : 'AA') });
  let err = ''; try { await E.finish(st, badSig); } catch (e) { err = e.message; } ok(err === 'sig', '틀린 서명 거절');
  const other = await subtle.generateKey(ecdsa, true, ['sign']);
  const otherRaw = new Uint8Array(await subtle.exportKey('raw', other.publicKey));
  err = ''; try { await E.finish(st, Object.assign({}, reply, { id: T.b64u(otherRaw) })); } catch (e) { err = e.message; } ok(err === 'sig', '다른 장기 키로 바꿔치기 거절');
  const mitmEph = await subtle.generateKey(ecdh, true, ['deriveBits']);
  const mitmK = new Uint8Array(await subtle.exportKey('raw', mitmEph.publicKey));
  err = ''; try { await E.finish(st, Object.assign({}, reply, { k: T.b64u(mitmK) })); } catch (e) { err = e.message; } ok(err === 'sig', '임시 키 바꿔치기 거절');

  // 4. DTLS 지문 서명
  ok(T.dtlsFp(V.dtls.offer) === V.dtls.offerFp && T.dtlsFp(V.dtls.answer) === V.dtls.answerFp, 'SDP 지문 꺼내기');
  ok(await s.verifyDtls(V.dtls.offer, V.dtls.answer, V.dtls.fs), 'DTLS 지문 서명 확인');
  ok(!(await s.verifyDtls(V.dtls.offer, V.dtls.answer.replace('10:32', '10:33'), V.dtls.fs)), '바뀐 PC 지문 거절');
  ok(!(await s.verifyDtls(V.dtls.offer.replace('ab:cd', 'ab:ce'), V.dtls.answer, V.dtls.fs)), '바뀐 폰 지문 거절');
  ok(!(await s.verifyDtls(V.dtls.offer, V.dtls.answer, undefined)), '서명 없으면 거절');

  // 5. 새 키로 왕복 (임의 키, 양쪽을 이 쪽에서 흉내)
  {
    const h2 = await E.hello();
    const pcE = await subtle.generateKey(ecdh, true, ['deriveBits']);
    const pcKr = new Uint8Array(await subtle.exportKey('raw', pcE.publicKey));
    const n2 = globalThis.crypto.getRandomValues(new Uint8Array(16));
    const idRaw = T.fromB64u(V.idK);
    const tt = T.transcript(h2.st.k, h2.st.n, pcKr, n2, idRaw);
    const sg = new Uint8Array(await subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, idPriv, tt));
    const ses = await E.finish(h2.st, { v: 1, k: T.b64u(pcKr), n: T.b64u(n2), id: V.idK, sig: T.b64u(sg) });
    const phPub = await subtle.importKey('raw', h2.st.k, ecdh, false, []);
    const zz = new Uint8Array(await subtle.deriveBits({ name: 'ECDH', public: phPub }, pcE.privateKey, 256));
    const kk = await T.deriveKeys(zz, new Uint8Array(await subtle.digest('SHA-256', tt)));
    const big = 'C' + 'm 1 2 '.repeat(20000);
    const up = await ses.sealText(big);
    const o = await T.open(kk.tx, T.fromB64u(up.slice(1)));
    ok(o && new TextDecoder().decode(o.p) === big && o.c === 1, '새 키 폰→PC 왕복 (큰 글자)');
    const jpg = new Uint8Array(700000).map((_, i) => i & 255);
    const ptF = new Uint8Array(5 + jpg.length); ptF[0] = 0x46; ptF[4] = 9; ptF.set(jpg, 5);
    const r = await ses.open(await T.seal(kk.rx, 5, ptF));
    ok(r && r.t === 'F' && new Uint8Array(r.b).length === 4 + jpg.length && new Uint8Array(r.b)[3] === 9, '새 키 PC→폰 큰 그림 왕복');
    ok((await ses.open(await T.seal(kk.rx, 3, new Uint8Array([0x54, 0x41])))) !== null, '조금 늦게 온 번호(창 안)는 받음');
    ok((await ses.open(await T.seal(kk.rx, 3, new Uint8Array([0x54, 0x41])))) === null, '같은 번호 다시는 버림');
  }

  // 6. 되보내기 창
  {
    const w = T.replay();
    ok(w(1) && w(2) && !w(2) && w(100) && !w(36) && w(37) && !w(37) && !w(0) && !w(-1), '되보내기 창');
  }

  // 7. 기억 규칙
  {
    const mem = { v: {}, getItem(k) { return this.v[k] || null; }, setItem(k, v) { this.v[k] = v; } };
    const A = V.idK, B = T.b64u(otherRaw);
    ok(E.decide(A, null, null, null).ok && E.decide(A, null, null, null).src === 'tofu', '처음 본 키는 기억');
    ok(!E.decide(A, B, null, null).ok && E.decide(A, B, null, null).why === 'acct', '계정 정보와 다르면 거절');
    ok(E.decide(B, B, { k: A, src: 'tofu' }, null).ok, '계정 정보가 새 PC 키면 기억을 바꿈');
    ok(!E.decide(B, null, { k: A, src: 'acct' }, null).ok, '기억과 다르고 계정 정보가 없으면 거절');
    ok(!E.decide(B, null, null, A).ok && E.decide(A, null, null, A).src === 'link', '주소 #e= 키');
    ok(E.decide(A, null, { k: A, src: 'acct' }, B).ok, '기억이 주소 #e= 보다 앞섬');
    ok(!E.required('u1', null, mem), '처음엔 꼭 필요하지 않음');
    E.pinSet('u1', A, 'tofu', mem);
    ok(E.required('u1', null, mem) && E.pinGet('u1', mem).k === A && !E.required('u2', null, mem), '한 번 이어지면 그 계정만 꼭 필요');
    ok(E.required('u3', A, mem), '계정 정보에 PC 키가 있으면 꼭 필요');
    ok(E.keyFromRow({ url: 'http://1.2.3.4:51740/?k=a&tls=b#s=xyz&e=' + A }) === A, '패드 주소 # 뒤 e=');
    ok(E.keyFromRow({ url: 'http://1.2.3.4:51740/?k=a&tls=b#s=xyz' }) === null, '키 없는 패드 주소');
    ok(E.keyFromRow({ url: 'http://x/?e=' + A }) === null, '? 쪽 e= 는 안 씀');
    ok(E.keyFromRow({ url: '', e2e_pk: B }) === B, '계정 기기 정보 칸(e2e_pk)');
  }

  // 8. C# 시험이 만든 값 (있으면)
  if (csOut) {
    const cs = await E.finish(st, { v: 1, k: V.pcK, n: T.b64u(unhex(V.pcN)), id: V.idK, sig: csOut.sig });
    ok(!!cs, 'C#이 만든 인사 서명을 JS가 확인');
    ok(await cs.verifyDtls(V.dtls.offer, V.dtls.answer, csOut.fs), 'C#이 만든 DTLS 서명을 JS가 확인');
    const r = await cs.open(unhex(csOut.downSealed));
    ok(r && r.t === 'T' && r.s === csOut.downText, 'C# E2eSession.Seal → JS 풀기');
  }

  console.log((fail ? 'FAILED' : 'OK') + ' ' + pass + ' passed, ' + fail + ' failed' + (csOut ? ' (C# 결과 포함)' : ''));
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
