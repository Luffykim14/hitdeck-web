"""홈페이지 exe 직접 다운로드 막기 (루피 결정 2026-12-15)
- 지금(출시 전): exe 링크를 모두 '공개 준비 중' 버튼으로 (href 없음 → 눌러도 안 받아짐)
- 출시 날: `python3 tools/launch/store_soon.py --launch` → exe 링크 24곳이 한 번에 Microsoft 스토어 버튼으로 + plans.json store_live=true
  (12/18 리허설: 그날 main에서 24곳 전환, 남은 exe 링크는 pc.js(store_live 보고 스스로 바뀜)·tester.html(12/19 피클 S3-c: --launch 때 문장 바꾸기로 같이 스토어로))
- PR #6을 병합하지 않고 이 파일 하나로 끝냄 (PR #6 브랜치는 12/15 기준이라 그 뒤 홈페이지와 충돌)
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

# 12/19: 출시 날(--launch / --open) exe 시절 문장을 스토어 문장으로 (FAQ 코드서명·백신, 시작하는 방법, 보안 페이지)
LAUNCH_TEXT = {
 'index.html': [
  ('<summary>PC 프로그램 실행 시 Windows 경고가 뜰 때</summary>\n<p>히트덱 PC 프로그램은 아직 코드서명 전이에요. 처음 실행할 때 Windows ‘알 수 없는 게시자’ 경고가 뜨면 <b>[추가 정보] → [실행]</b>을 눌러 주세요. 그다음부터는 프로그램 안에서 업데이트돼요</p>',
   '<summary>PC 프로그램은 어디서 받나요?</summary>\n<p>Microsoft 스토어에서 받아 주세요. 설치와 새 버전 업데이트는 스토어가 알아서 해요</p>'),
  ('서명되지 않은 새 프로그램이라 일부 백신에서 막을 수 있어요. 홈페이지에서 받은 HitDeck.exe라면 백신의 [허용]이나 [예외]에 넣어 주세요.',
   '새 프로그램이라 일부 백신에서 막을 수 있어요. Microsoft 스토어에서 받은 히트덱이라면 백신의 [허용]이나 [예외]에 넣어 주세요.'),
  ('설치 과정 없이 파일 하나로 바로 실행하고, 새 버전도 프로그램이 알아서 받아요.', 'Microsoft 스토어에서 설치하고, 새 버전도 스토어가 알아서 받아요.'),
  ('>그래도 받기</a>', '>Windows PC용 Microsoft 스토어에서 받기</a>')],   # 12/19 대기열 Q23 피클·뮤즈 승인
 'en/index.html': [
  ("<summary>Windows shows a warning when I run it</summary>\n<p>The PC program isn't code-signed yet, so Windows may show an ‘unknown publisher’ warning the first time. Click <b>[More info] → [Run anyway]</b> to run it. After that, updates come from inside the program.</p>",
   '<summary>Where do I get the PC program?</summary>\n<p>Get it from Microsoft Store. The Store installs it and keeps it up to date.</p>'),
  ("Because it's a new, unsigned program, some antivirus software may block it. If you downloaded HitDeck.exe from this site, add it",
   "Because it's a new program, some antivirus software may block it. If you installed HitDeck from Microsoft Store, add it"),
  ('It runs from a single file, no installer. New versions download by themselves.', 'Install it from Microsoft Store, and the Store keeps it up to date.'),
  ('>Download anyway</a>', '>Get it from the Microsoft Store on a Windows PC</a>')],   # 12/19 대기열 Q23
 'ja/index.html': [
  ('<summary>PCで実行するとWindowsの警告が出ます</summary>\n<p>PCソフトにはまだコード署名がないため、初回の実行時にWindowsが「不明な発行元」の警告を出すことがあります。<b>［詳細情報］→［実行］</b>を押すと実行できます。その後は、ソフトの中でアップデートを受け取ります</p>',
   '<summary>PCソフトはどこで入手できますか？</summary>\n<p>Microsoft Storeから入手してください。インストールとアップデートはStoreが自動で行います</p>'),
  ('署名のない新しいソフトのため、一部のウイルス対策ソフトがブロックすることがあります。このサイトから入手したHitDeck.exeなら、',
   '新しいソフトのため、一部のウイルス対策ソフトがブロックすることがあります。Microsoft Storeから入手したHitDeckなら、'),
  ('インストール作業なしで、ファイルひとつで動きます。新しいバージョンは自動で受け取ります。', 'Microsoft Storeからインストールし、新しいバージョンもStoreが自動で受け取ります。'),
  ('>それでもダウンロード</a>', '>Windows PCのMicrosoft Storeから入手</a>')],   # 12/19 대기열 Q23
 'security.html': [('<li><b>PC 프로그램은 아직 코드서명 전이에요</b> 그래서 처음 실행할 때 Windows 경고가 뜰 수 있어요. 프로그램은 이 홈페이지에서만 받아 주세요</li>',
   '<li><b>PC 프로그램은 Microsoft 스토어에서 받아 주세요</b> 다른 곳에서 받은 HitDeck.exe는 우리가 만든 파일인지 확인할 수 없어요</li>')],
 'en/security.html': [("<li><b>The PC program isn't code-signed yet.</b> So Windows may show a warning the first time you run it. Download it only from this site.</li>",
   "<li><b>Get the PC program from Microsoft Store.</b> We can't vouch for a HitDeck.exe you got anywhere else.</li>")],
 # 12/19 피클 S3-c: 테스터 페이지도 출시 날 exe 직접 받기 → 스토어, 테스트 기간 문장·PC 보호 안내 빼기
 'tester.html': [
  ('<p class="lead" id="lead">출시 전 테스트 기간이라 이 초대 링크로 가입한 계정만 히트덱을 쓸 수 있어요</p>',
   '<p class="lead" id="lead">정식으로 출시했어요, 초대 없이 누구나 히트덱을 쓸 수 있어요</p>'),
  ('<a class="btn primary" id="dlBtn" href="https://github.com/Luffykim14/hitdeck-web/releases/latest/download/HitDeck.exe" download>Windows PC 프로그램 받기</a>',
   '<a class="btn primary" id="dlBtn" href="' + STORE + '" target="_blank" rel="noopener">Microsoft 스토어에서 받기</a>'),
  ("설치한 뒤 PC 히트덱 오른쪽 위 [로그인]에서 같은 계정으로 로그인해 주세요. 처음 실행할 때 'Windows의 PC 보호' 창이 뜨면 [추가 정보] → [실행]을 누르면 돼요</p>",
   '설치한 뒤 PC 히트덱 오른쪽 위 [로그인]에서 같은 계정으로 로그인해 주세요</p>'),
  ("lead:'Pre-launch test period. Only accounts that join through this invite link can use HitDeck.'",
   "lead:'HitDeck is officially out, anyone can use it without an invite'"),
  ("dlBtn:'Download for Windows PC'",
   "dlBtn:'Get it from Microsoft Store'"),
  ('fine1:"After installing, sign in with the same account from [Sign in] at the top right of HitDeck on your PC. If \'Windows protected your PC\' appears the first time, choose [More info] → [Run anyway]."',
   'fine1:"After installing, sign in with the same account from [Sign in] at the top right of HitDeck on your PC"'),
  ("lead:'リリース前のテスト期間のため、この招待リンクで登録したアカウントだけがHitDeckを使えます'",
   "lead:'正式リリースしました、招待なしで誰でもHitDeckを使えます'"),
  ("dlBtn:'Windows PCアプリをダウンロード'",
   "dlBtn:'Microsoft Storeで入手'"),
  ("fine1:'インストール後、PCのHitDeck右上の[ログイン]から同じアカウントでログインしてください。初回に「WindowsによってPCが保護されました」と出たら、[詳細情報]→[実行]を押してください'",
   "fine1:'インストール後、PCのHitDeck右上の[ログイン]から同じアカウントでログインしてください'"),
 ],
 'ja/security.html': [('<li><b>PCソフトにはまだコード署名がありません。</b>そのため初回の実行時にWindowsが警告を出すことがあります。ソフトはこのサイトからだけ入手してください</li>',
   '<li><b>PCソフトはMicrosoft Storeから入手してください</b>ほかの場所で入手したHitDeck.exeは、私たちが作ったものか確認できません</li>')],
}
def launch_text():
    for p, pairs in LAUNCH_TEXT.items():
        s = open(p, encoding='utf-8').read(); n = 0
        for a, b in pairs:
            if a in s: s = s.replace(a, b, 1); n += 1
            elif b in s: n += 1   # 이미 바뀜
            else: sys.exit(f'  ! {p}: 못 찾음 → {a[:40]} (멈춤, 12/19 뮤즈 S3: 못 찾으면 성공으로 끝내지 않음)')
        open(p, 'w', encoding='utf-8').write(s); print(p, '문장', n, '/', len(pairs))


# 12/19 뮤즈 S3: 중간에 멈추면 이 스크립트가 바꾼 파일을 모두 처음대로 되돌린다 (일부만 바뀐 채 남지 않게)
import os as _os
_SNAP = {}
def _snap(paths):
    for p in paths:
        p = str(p); _SNAP[p] = open(p, 'rb').read() if _os.path.exists(p) else None
def _restore():
    for p, b in _SNAP.items():
        if b is None:
            if _os.path.exists(p): _os.remove(p)
        else: open(p, 'wb').write(b)

def _main():
    # 12/19 S3 리허설: 예전엔 인자가 없거나 틀려도(--help 포함) 'soon'으로 바로 파일을 고쳤음 → 모드를 꼭 하나 적게
    args = sys.argv[1:]
    if len(args) != 1 or args[0] not in ('--soon', '--launch', '--open'):
        sys.exit('쓰는 법: store_soon.py --launch (출시 날) | --soon (준비 중 버튼으로) | --open (준비 중 → 스토어). 아무 파일도 안 고쳤어요')
    mode = 'soon' if args[0] == '--soon' else args[0]
    if mode == '--open' and 'data-soon=""' not in open('index.html', encoding='utf-8').read():
        sys.exit('--open은 준비 중(soon) 상태 페이지에서만 써요, 지금 저장소처럼 exe 링크가 그대로면 출시 날은 --launch 하나로')
    total = 0
    for p, L in PAGES.items():
        s = open(p, encoding='utf-8').read()
        if mode == '--launch':
            s, n = soon(s, L); s, n2 = open_(s, L)
            if n != n2: sys.exit(f'{p}: 바꾼 링크 수가 다름 ({n} → {n2}), 멈춤')
        else:
            s, n = (open_ if mode == '--open' else soon)(s, L)
        open(p, 'w', encoding='utf-8').write(s); total += n
        print(p, n)
    if mode in ('--open', '--launch'):
        launch_text()
    if mode == '--launch':   # 뮤즈 덧붙임 1 낮음 3: 1.0.0 글에 '스마트폰 앱은 구글 플레이에서'가 있어 스토어만 여는 --open에서는 공개하지 않음
        try:   # 12/19: 업데이트 기록 1.0.0 공개 (날짜는 오늘, 내용은 출시 날 실기기 ✅만 남겼는지 먼저 확인)
            import datetime
            rj = json.load(open('releases.json', encoding='utf-8'))
            for it in rj.get('items', []):
                if it.get('version') == '1.0.0' and not it.get('published'):
                    it['published'] = True; it['date'] = it.get('date') or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()   # 한국 날짜 (아침 9시 전 UTC 전날 방지)
            open('releases.json', 'w', encoding='utf-8').write(json.dumps(rj, ensure_ascii=False, indent=2) + '\n'); print('releases.json 1.0.0 공개')
        except FileNotFoundError: pass
    if mode in ('--open', '--launch'):
        pj = json.load(open('plans.json', encoding='utf-8')); pj['store_live'] = True
        open('plans.json', 'w', encoding='utf-8').write(json.dumps(pj, ensure_ascii=False, indent=2) + '\n')
    print('total', total)

if __name__ == '__main__':
    _snap(list(PAGES) + list(LAUNCH_TEXT) + ['releases.json', 'plans.json'])
    try:
        _main()
    except BaseException as e:
        if isinstance(e, SystemExit) and not e.code: raise
        _restore(); print('멈춤 → 바꾼 파일을 모두 처음대로 되돌렸어요', file=sys.stderr); raise
