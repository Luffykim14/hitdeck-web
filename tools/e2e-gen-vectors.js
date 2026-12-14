/* 종단간 암호화 고정 시험 벡터 만들기 (한 번만 돌려 e2e-vectors.json 을 만든다, 다시 돌리면 키가 바뀐다)
   사용: node tools/e2e-gen-vectors.js > tools/e2e-vectors.json
   여기 든 비밀키는 시험용으로 방금 만든 것이며 어디에도 쓰이지 않는다. */
const E = require('../e2e.js');
const { b64u, transcript, deriveKeys, seal } = E._t;
const subtle = globalThis.crypto.subtle;
const hex = (u) => Buffer.from(u).toString('hex');

(async () => {
  const ecdh = { name: 'ECDH', namedCurve: 'P-256' }, ecdsa = { name: 'ECDSA', namedCurve: 'P-256' };
  const phone = await subtle.generateKey(ecdh, true, ['deriveBits']);
  const pc = await subtle.generateKey(ecdh, true, ['deriveBits']);
  const id = await subtle.generateKey(ecdsa, true, ['sign', 'verify']);
  const jwk = async (k) => { const j = await subtle.exportKey('jwk', k); return { d: j.d, x: j.x, y: j.y }; };
  const raw = async (k) => new Uint8Array(await subtle.exportKey('raw', k));
  const phoneK = await raw(phone.publicKey), pcK = await raw(pc.publicKey), idK = await raw(id.publicKey);
  const phoneN = new Uint8Array(16).map((_, i) => i + 1), pcN = new Uint8Array(16).map((_, i) => 0xA0 + i);
  const T = transcript(phoneK, phoneN, pcK, pcN, idK);
  const h = new Uint8Array(await subtle.digest('SHA-256', T));
  const z = new Uint8Array(await subtle.deriveBits({ name: 'ECDH', public: pc.publicKey }, phone.privateKey, 256));
  const keys = await deriveKeys(z, h);
  const sig = new Uint8Array(await subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, id.privateKey, T));
  const enc = new TextEncoder();
  const up = 'R{"q":1,"p":"/state"}';
  const down = enc.encode('T' + 'R{"r":"1","s":200,"t":"application/json","e":"","b":"{\\"ok\\":1}"}');
  const frame = new Uint8Array([0x46, 0, 0, 0, 7, 0xFF, 0xD8, 0xFF, 0xD9]);
  const upCt = await seal(keys.tx, 1, enc.encode(up));
  const downCt = await seal(keys.rx, 1, down);
  const frameCt = await seal(keys.rx, 2, frame);
  const offerFp = 'AB:CD:EF:01:23:45:67:89:AB:CD:EF:01:23:45:67:89:AB:CD:EF:01:23:45:67:89:AB:CD:EF:01:23:45:67:89';
  const answerFp = '10:32:54:76:98:BA:DC:FE:10:32:54:76:98:BA:DC:FE:10:32:54:76:98:BA:DC:FE:10:32:54:76:98:BA:DC:FE';
  const offer = 'v=0\r\na=fingerprint:sha-256 ' + offerFp.toLowerCase() + '\r\n';
  const answer = 'v=0\r\na=fingerprint:sha-256 ' + answerFp + '\r\n';
  const fs = new Uint8Array(await subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, id.privateKey, E._t.dtlsInput(h, offerFp, answerFp)));
  const out = {
    note: '시험용 고정 벡터 (키는 시험 전용으로 만든 것, 실제로 쓰지 않음). C# tests/e2e-crypto 와 홈페이지 tools/e2e-test.js 가 같은 파일을 쓴다',
    phoneEph: await jwk(phone.privateKey), pcEph: await jwk(pc.privateKey), id: await jwk(id.privateKey),
    phoneN: hex(phoneN), pcN: hex(pcN),
    phoneK: b64u(phoneK), pcK: b64u(pcK), idK: b64u(idK),
    transcript: hex(T), h: hex(h), z: hex(z), okm: hex(keys.raw),
    sig: b64u(sig),
    up: { counter: 1, plain: up, sealed: hex(upCt) },
    down: { counter: 1, plain: hex(down), sealed: hex(downCt) },
    frame: { counter: 2, plain: hex(frame), sealed: hex(frameCt) },
    dtls: { offer, answer, offerFp, answerFp, fs: b64u(fs) },
  };
  process.stdout.write(JSON.stringify(out, null, 2) + '\n');
})();
