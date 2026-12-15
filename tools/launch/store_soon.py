"""홈페이지 exe 직접 다운로드 막기 (루피 결정 2026-12-15)
- 지금(출시 전): exe 링크를 모두 '공개 준비 중' 버튼으로 (href 없음 → 눌러도 안 받아짐)
- 출시 날 (저장소 맨 위에서): `python3 tools/launch/store_soon.py --open` → 같은 버튼이 Microsoft 스토어로, exe 직접 받기 링크 없음
문자열 치환만 씀 (tools/i18n build는 쓰지 않음)."""
import re, sys, json
STORE = 'https://apps.microsoft.com/detail/9P21WMR5WHL8'
PAGES = {'index.html': 'ko', 'gallery.html': 'ko', 'icons.html': 'ko', 'en/index.html': 'en', 'en/gallery.html': 'en',
         'en/icons.html': 'en', 'ja/index.html': 'ja', 'ja/gallery.html': 'ja', 'ja/icons.html': 'ja'}
TX = {
 'ko': dict(bt='Microsoft 스토어 공개 준비 중', bs='Windows 10·11 · 정식 출시 날 공개', nav='출시 준비 중',
            live_bt='Microsoft 스토어에서 받기', live_bs='Microsoft Store · Windows 10·11 · 무료'),
 'en': dict(bt='Coming soon to Microsoft Store', bs='Windows 10/11 · available on launch day', nav='Coming soon',
            live_bt='Get it from Microsoft Store', live_bs='Microsoft Store · Windows 10/11 · Free'),
 'ja': dict(bt='Microsoft Storeで公開準備中', bs='Windows 10・11 · 正式リリース日に公開', nav='公開準備中',
            live_bt='Microsoft Storeで入手', live_bs='Microsoft Store · Windows 10・11 · 無料'),
}
EXE = r'https://github\.com/Luffykim14/hitdeck-web/releases/latest/download/HitDeck\.exe'
CSS = '<style id="win-soon">a[data-soon]{opacity:.55;cursor:default}</style>'
def esc(t): return t.replace('&', '&amp;').replace('"', '&quot;')

def soon(s, L):
    t = TX[L]
    def rep(m):
        attrs, inner = m.group(1), m.group(2)
        attrs = re.sub(r'\s*download=""', '', attrs); attrs = re.sub(r'\s*href="' + EXE + '"', '', attrs)
        if '<div class="bt">' in inner:
            bt = re.search(r'<div class="bt">(.*?)</div>', inner).group(1)
            live = t['live_bt'] if ('Windows' in bt or 'ダウンロード' in bt or '다운로드' in bt) else bt
            new = f'<div class="bt">{t["bt"]}</div><div class="bs">{t["bs"]}</div>'
            extra = f' data-live="{esc(live)}" data-live-bs="{esc(t["live_bs"])}"'
        else:
            new = t['nav']; extra = f' data-live="{esc(inner)}"'
        return f'<a{attrs} data-win="" data-soon="" aria-disabled="true"{extra}>{new}</a>'
    s, n = re.subn(r'<a((?:\s[\w-]+="[^"]*")*?\s(?:download=""\s)?href="' + EXE + r'"(?:\s[\w-]+="[^"]*")*)>(.*?)</a>', rep, s, flags=re.S)
    if CSS not in s: s = s.replace('</head>', CSS + '</head>', 1)
    # 클릭 처리: exe 대신 data-win, 준비 중이면 아무 일도 안 함 (스마트폰에서는 지금처럼 PC 링크 보내기)
    s = s.replace("closest('a[href*=\"HitDeck.exe\"],a[data-store]');if(!a)return;\nif(mob){e.preventDefault();share();return}",
                  "closest('a[data-win],a[data-store]');if(!a)return;\nif(mob){e.preventDefault();share();return}\nif(a.hasAttribute('data-soon')){e.preventDefault();return}")
    # 예전 store_live JS(스토어 버튼 + exe 작은 링크) 제거 → 출시 날은 이 스크립트 --open으로 정적 전환
    s = re.sub(r"/\* store_live=true\(마이크로소프트 스토어 공개 날\).*?h\.insertAdjacentElement\('afterend',q\)\}\)\}\n?", '', s, flags=re.S)
    return s, n

def open_(s, L):
    def rep(m):
        a = m.group(0)
        live = re.search(r'data-live="([^"]*)"', a).group(1)
        lbs = re.search(r'data-live-bs="([^"]*)"', a)
        head = re.match(r'<a([^>]*)>', a).group(1)
        head = re.sub(r'\s*(data-soon=""|aria-disabled="true"|data-live="[^"]*"|data-live-bs="[^"]*")', '', head)
        head += f' href="{STORE}" target="_blank" rel="noopener" data-store=""'
        inner = f'<div class="bt">{live}</div><div class="bs">{lbs.group(1)}</div>' if lbs else live
        return f'<a{head}>{inner}</a>'
    s, n = re.subn(r'<a[^>]*data-soon=""[^>]*>.*?</a>', rep, s, flags=re.S)
    return s, n

EXPECT = 24   # 9개 페이지의 Windows 받기 버튼 수 (페이지가 바뀌면 이 숫자도 같이)

if __name__ == '__main__':
    import os
    if not os.path.exists('index.html') or not os.path.exists('plans.json'):
        sys.exit('저장소 맨 위(hitdeck-web)에서 실행 필요')
    mode = '--open' if '--open' in sys.argv else 'soon'
    total = 0; out = {}
    for p, L in PAGES.items():
        s = open(p, encoding='utf-8').read()
        s, n = (open_ if mode == '--open' else soon)(s, L)
        out[p] = s; total += n
        print(p, n)
    # 뮤즈 7726883790: 바꾼 곳이 24곳이 아니면 아무 파일도 쓰지 않고 멈춤 (일부만 스토어로 바뀐 채 출시되지 않게)
    if total != EXPECT:
        sys.exit(f'바꿀 곳이 {total}곳 (예상 {EXPECT}곳) → 아무것도 안 바꾸고 멈춤. 페이지 버튼 수를 확인할 것')
    for p, s in out.items():
        open(p, 'w', encoding='utf-8').write(s)
    if mode == '--open':
        pj = json.load(open('plans.json', encoding='utf-8')); pj['store_live'] = True
        open('plans.json', 'w', encoding='utf-8').write(json.dumps(pj, ensure_ascii=False, indent=2) + '\n')
    print('total', total)
