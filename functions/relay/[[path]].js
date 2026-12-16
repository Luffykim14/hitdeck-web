// r33 중계 입구: hitdeck.sinabroad.com/relay/v1/... → 중계 워커(hitdeck-relay)의 /v1/...
// 까닭: workers.dev 주소를 막는 회사·학교망에서도 우리 도메인으로는 이어지게 (sinabroad.com DNS가 카페24라 워커에 직접 도메인을 못 붙임)
// 서비스 바인딩(RELAY)으로만 넘긴다. 바인딩이 없으면 503 → 앱은 예전 workers.dev 주소로 다시 시도
//   (일반 fetch로 넘기면 중계가 보는 IP가 모두 같아져서 IP별 속도 제한이 모든 사용자에게 한꺼번에 걸림)
// 정적 페이지는 이 함수를 거치지 않음 (functions/relay 아래 주소만)
export async function onRequest({ request, env }) {
  const u = new URL(request.url);
  const path = u.pathname.replace(/^\/relay/, '');
  if (!path.startsWith('/v1/') && path !== '/health') return new Response('not found', { status: 404 });
  if (!env.RELAY) return new Response('relay entry not ready', { status: 503, headers: { 'retry-after': '5' } });
  const target = new URL(path + u.search, 'https://hitdeck-relay.luffykim14.workers.dev');
  return env.RELAY.fetch(new Request(target, request));
}
