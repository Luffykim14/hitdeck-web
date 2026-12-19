#!/usr/bin/env python3
"""2027-04-01 정상가 전환 — 출시 기념가 문구·금액을 한 번에 정상가로 바꾸는 스크립트 (12/19 대기열 R5 초안)

피클 R5 조건 (이슈 #4 7860898501)
  1) 자동 예약 없음. 4월에 루피 OK를 받은 뒤 사람이 손으로 돌림
  2) 두 번 돌려도 결과가 같음 (이미 바뀐 곳은 건너뜀)
  3) 바꿀 자리를 하나라도 못 찾으면 아무 파일도 쓰지 않고 멈춤

쓰는 법
  python3 tools/launch/regular_price.py --web <hitdeck-web 폴더> --app <hitdeck 폴더>          # 미리 보기만 (아무것도 안 씀)
  python3 tools/launch/regular_price.py --web <hitdeck-web 폴더> --app <hitdeck 폴더> --apply  # 실제로 씀

이 스크립트 밖에서 할 일 (같은 준비 목록: hitdeck 저장소 docs/launch/2027-04-01-정상가-전환.md)
  - 3월 2일까지: 약관 '요금 변경' 조항대로 홈페이지·앱·이메일 공지 + 기존 구독자 동의 절차
  - 플레이 콘솔: 구독 가격 변경 (기존 구독자는 구글 동의 절차), 스토어 설명 한국어 금액 줄
  - 앱스토어 가격, 웹 결제 서버 설정의 prices (pay.html은 서버 값이 먼저)
  - releases.json 1.0.0·notice.json은 그날의 기록이라 건드리지 않음
"""
import argparse, json, os, sys

# (repo, 파일, 지금 글, 바뀔 글). 바뀔 글이 ''이면 지움
SPEC = [
    # ── 홈페이지 요금표 ko ──
    ('web', 'index.html', '<p class="promo">출시 기념가 · 2027년 3월 31일까지</p>', ''),
    ('web', 'index.html',
     '<span class="reg"><s><span class="mo">월 6,500원</span><span class="yr">연 70,200원</span></s> <span class="regd">2027년 4월 1일부터</span></span><span class="mo">월 4,800원</span><span class="yr">연 51,840원</span></div><p class="who yr">월 4,320원꼴</p>',
     '<span class="mo">월 6,500원</span><span class="yr">연 70,200원</span></div><p class="who yr">월 5,850원꼴</p>'),
    ('web', 'index.html',
     '<span class="reg"><s><span class="mo">월 11,500원</span><span class="yr">연 124,200원</span></s> <span class="regd">2027년 4월 1일부터</span></span><span class="mo">월 8,800원</span><span class="yr">연 95,040원</span></div><p class="who yr">월 7,920원꼴</p>',
     '<span class="mo">월 11,500원</span><span class="yr">연 124,200원</span></div><p class="who yr">월 10,350원꼴</p>'),
    ('web', 'index.html', '<small>월 4,800원</small>', '<small>월 6,500원</small>'),
    ('web', 'index.html', '<small>월 8,800원</small>', '<small>월 11,500원</small>'),
    ('web', 'index.html',
     '지금 요금은 출시 기념가이고, 2027년 4월 1일부터 정상가(스탠다드 월 6,500원·프로 월 11,500원)가 적용돼요. 이미 구독 중이라면 바뀌기 30일 전에 알려 드리고, 동의를 받은 뒤 적용해요. ',
     '출시 기념가는 2027년 3월 31일에 끝났어요. 출시 기념가로 구독 중인 분은 미리 알려 드리고 동의를 받은 뒤 다음 갱신부터 정상가가 적용돼요. '),
    # ── 홈페이지 요금표 en ──
    ('web', 'en/index.html', '<p class="promo">Launch price · until March 31, 2027</p>', ''),
    ('web', 'en/index.html',
     '<span class="reg"><s><span class="mo">₩6,500 / month</span><span class="yr">₩70,200 / year</span></s> <span class="regd">from April 1, 2027</span></span><span class="mo">₩4,800 / month</span><span class="yr">₩51,840 / year</span></div><p class="who yr">about ₩4,320 a month</p>',
     '<span class="mo">₩6,500 / month</span><span class="yr">₩70,200 / year</span></div><p class="who yr">about ₩5,850 a month</p>'),
    ('web', 'en/index.html',
     '<span class="reg"><s><span class="mo">₩11,500 / month</span><span class="yr">₩124,200 / year</span></s> <span class="regd">from April 1, 2027</span></span><span class="mo">₩8,800 / month</span><span class="yr">₩95,040 / year</span></div><p class="who yr">about ₩7,920 a month</p>',
     '<span class="mo">₩11,500 / month</span><span class="yr">₩124,200 / year</span></div><p class="who yr">about ₩10,350 a month</p>'),
    ('web', 'en/index.html', '<small>₩4,800 / month</small>', '<small>₩6,500 / month</small>'),
    ('web', 'en/index.html', '<small>₩8,800 / month</small>', '<small>₩11,500 / month</small>'),
    ('web', 'en/index.html',
     'Current prices are launch prices, and the regular prices (Standard ₩6,500, Pro ₩11,500 a month) apply from April 1, 2027; current subscribers are told 30 days ahead and asked to agree first. ',
     'Launch prices ended on March 31, 2027. Subscribers who joined at a launch price were told ahead and move to the regular price from their next renewal after they agree. '),
    # ── 홈페이지 요금표 ja ──
    ('web', 'ja/index.html', '<p class="promo">発売記念価格 · 2027年3月31日まで</p>', ''),
    ('web', 'ja/index.html',
     '<span class="reg"><s><span class="mo">月額 ₩6,500</span><span class="yr">年額 ₩70,200</span></s> <span class="regd">2027年4月1日から</span></span><span class="mo">月額 ₩4,800</span><span class="yr">年額 ₩51,840</span></div><p class="who yr">月あたり約₩4,320</p>',
     '<span class="mo">月額 ₩6,500</span><span class="yr">年額 ₩70,200</span></div><p class="who yr">月あたり約₩5,850</p>'),
    ('web', 'ja/index.html',
     '<span class="reg"><s><span class="mo">月額 ₩11,500</span><span class="yr">年額 ₩124,200</span></s> <span class="regd">2027年4月1日から</span></span><span class="mo">月額 ₩8,800</span><span class="yr">年額 ₩95,040</span></div><p class="who yr">月あたり約₩7,920</p>',
     '<span class="mo">月額 ₩11,500</span><span class="yr">年額 ₩124,200</span></div><p class="who yr">月あたり約₩10,350</p>'),
    ('web', 'ja/index.html', '<small>月額 ₩4,800</small>', '<small>月額 ₩6,500</small>'),
    ('web', 'ja/index.html', '<small>月額 ₩8,800</small>', '<small>月額 ₩11,500</small>'),
    ('web', 'ja/index.html',
     '現在の料金は発売記念価格で、2027年4月1日から通常価格（スタンダード月額 ₩6,500・プロ月額 ₩11,500）が適用されます。ご契約中の方には30日前にお知らせし、同意をいただいてから適用します。',
     '発売記念価格は2027年3月31日で終了しました。発売記念価格でご契約中の方には事前にお知らせし、同意をいただいてから次回の更新より通常価格を適用します。'),
    # ── 웹 결제 화면 (서버 설정 prices가 먼저, 이건 못 받을 때 쓰는 값) ──
    ('web', 'pay.html',
     'var PRICES = { standard: { month: 4800, year: 51840 }, pro: { month: 8800, year: 95040 } };',
     'var PRICES = { standard: { month: 6500, year: 70200 }, pro: { month: 11500, year: 124200 } };'),
    ('web', 'pay.html',
     '\n    <p class="launchp" data-t="launch_note" style="margin:8px 0 0;font-size:13px;color:#B4261A;font-weight:600"></p>', ''),
    ('web', 'webpay.js', "launch_note: '출시 기념가 · 2027년 3월 31일까지, 4월 1일부터 정상가 스탠다드 월 6,500원 · 프로 월 11,500원 (모두 부가세 포함)'", "launch_note: ''"),
    ('web', 'webpay.js', "launch_note: 'Launch price until March 31, 2027, regular price from April 1: Standard ₩6,500, Pro ₩11,500 a month (VAT included)'", "launch_note: ''"),
    ('web', 'webpay.js', "launch_note: '発売記念価格 · 2027年3月31日まで、4月1日から通常価格 スタンダード月額 ₩6,500・プロ月額 ₩11,500（いずれも税込み）'", "launch_note: ''"),
    # ── 데모 패드 (스토어 가격을 못 받을 때 보여 주는 값) ──
    *[('web', f'demo/pad-{lg}.html',
       "const PRICE = { std_monthly: '₩4,800', pro_monthly: '₩8,800', std_yearly: '₩51,840', pro_yearly: '₩95,040' };",
       "const PRICE = { std_monthly: '₩6,500', pro_monthly: '₩11,500', std_yearly: '₩70,200', pro_yearly: '₩124,200' };") for lg in ('ko', 'en', 'ja')],
    # ── 약관의 '바뀔 예정' 문장 (조항 자체는 그대로) ──
    ('web', 'terms.html', '지금 요금은 출시 기념가이며 2027년 4월 1일부터 정상가(스탠다드 월 6,500원·프로 월 11,500원)로 바뀔 예정입니다',
     '2027년 4월 1일부터 정상가(스탠다드 월 6,500원·프로 월 11,500원)가 적용됩니다'),
    ('web', 'terms.html', 'Current prices are launch prices and are planned to change to the regular prices (Standard ₩6,500, Pro ₩11,500 a month) from April 1, 2027. Until January 19, 2027, plans renew at the same price.',
     'The regular prices (Standard ₩6,500, Pro ₩11,500 a month) apply from April 1, 2027.'),   # 피클 R5 후속 2: 지난 날짜 문장도 같이 지움
    ('web', 'terms.html', '現在の料金は発売記念価格で、2027年4月1日から通常価格（スタンダード月額 ₩6,500・プロ月額 ₩11,500）に変更する予定です。2027年1月19日までは同じ料金で自動更新されます。',
     '2027年4月1日から通常価格（スタンダード月額 ₩6,500・プロ月額 ₩11,500）が適用されます。'),
    # ── 스마트폰 패드 (PC 프로그램 안, 다음 PC 판에 실림) ──
    ('app', 'src/HitDeck/Services/PhonePadServer.cs',
     "const PRICE = { std_monthly: '₩4,800', pro_monthly: '₩8,800', std_yearly: '₩51,840', pro_yearly: '₩95,040' };",
     "const PRICE = { std_monthly: '₩6,500', pro_monthly: '₩11,500', std_yearly: '₩70,200', pro_yearly: '₩124,200' };"),
    ('app', 'src/HitDeck/Services/PhonePadServer.cs',
     "  if (!prices || /₩/.test(prices.std_monthly || '₩')) h += '<div class=\"shpromo\"><b>출시 기념가 · 2027년 3월 31일까지</b><br>4월 1일부터 정상가 스탠다드 월 6,500원 · 프로 월 11,500원<br>구독 중이라면 바뀌기 30일 전에 알려 드리고, 동의를 받은 뒤 적용해요<br>표시된 금액은 부가세 포함이에요</div>';",
     "  if (!prices || /₩/.test(prices.std_monthly || '₩')) h += '<div class=\"shpromo\">표시된 금액은 부가세 포함이에요</div>';"),
]

# 홈페이지 덱 갤러리 배너 (출시 날 launch.py가 기념가 문구로 바꿔 둔 것) → 정상가 문구
ADS_OLD_KO = '출시 기념가 스탠다드 월 4,800원 · 프로 월 8,800원 (2027년 3월 31일까지), 연간은 10% 할인돼요'
ADS_NEW = {'text': '스탠다드 월 6,500원 · 프로 월 11,500원, 연간은 10% 할인돼요',
           'text_en': 'Standard ₩6,500 / month · Pro ₩11,500 / month, 10% off yearly',
           'text_ja': 'スタンダード月額 ₩6,500・プロ月額 ₩11,500、年額は10%割引'}


def ads_change(text):
    """ads.json 글 → (바뀐 글, 상태). 상태: 바꿈 / 이미 바뀜 / 문제: …"""
    ads = json.loads(text); n = 0; done = 0
    for it in ads.get('web', {}).get('slots', {}).get('gallery', []):
        if '테스트 기간' in it.get('text', ''):
            return text, '문제: 갤러리 배너가 아직 테스트 기간 문구예요 (출시 날 launch.py가 먼저)'
        if it.get('text') == ADS_OLD_KO: it.update(ADS_NEW); n += 1
        elif it.get('text') == ADS_NEW['text']: done += 1
    if n: return json.dumps(ads, ensure_ascii=False, indent=2) + '\n', '바꿈'
    if done: return text, '이미 바뀜'
    return text, '문제: 갤러리 배너에서 기념가 문구를 못 찾았어요'


# 다 바꾼 뒤 남아 있으면 안 되는 말 (빠진 자리 찾기). 기록 파일은 뺌
LEFTOVER = ['4,800', '8,800', '51,840', '95,040', '4,320', '7,920', '2027년 3월 31일까지', 'until March 31, 2027', '2027年3月31日まで', '로 바뀔 예정입니다', 'planned to change to the regular', '変更する予定です', 'Until January 19, 2027, plans renew', '2027年1月19日までは同じ料金']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--web', required=True); ap.add_argument('--app', required=True)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    roots = {'web': a.web, 'app': a.app}
    texts, plan, bad = {}, [], []
    for repo, rel, old, new in SPEC:
        p = os.path.join(roots[repo], rel)
        if p not in texts:
            if not os.path.exists(p): bad.append(f'파일 없음: {repo}/{rel}'); continue
            texts[p] = open(p, encoding='utf-8').read()
        t = texts[p]; n = t.count(old)
        if n == 1:
            texts[p] = t.replace(old, new); plan.append(('바꿈', repo, rel, old))
        elif n == 0 and (new == '' or new in t):
            plan.append(('이미 바뀜', repo, rel, old))
        else:
            bad.append(f'{repo}/{rel}: 지금 글 {n}곳 (1곳이어야 함) — {old[:60]}')
    ap_ = os.path.join(roots['web'], 'ads.json')
    if os.path.exists(ap_):
        t, st = ads_change(open(ap_, encoding='utf-8').read())
        if st.startswith('문제'): bad.append('web/ads.json: ' + st[4:])
        else: texts[ap_] = t; plan.append((st, 'web', 'ads.json', '덱 갤러리 배너 (web.slots.gallery)'))
    else: bad.append('파일 없음: web/ads.json')
    for st, repo, rel, old in plan:
        print(f'{st:6} {repo}/{rel}: {old[:70].strip()}')
    if bad:
        print('\n멈춤: 아무 파일도 쓰지 않았어요'); [print(' - ' + b) for b in bad]; sys.exit(1)
    # 남은 말 검사 (바뀐 내용 기준, 쓰기 전에)
    left = []
    for repo, root in roots.items():
        files = {os.path.join(root, r) for rp, r, _, _ in SPEC if rp == repo}
        for p in sorted(files):
            for i, line in enumerate(texts[p].split('\n'), 1):
                for w in LEFTOVER:
                    if w in line and not line.lstrip().startswith(('//', '#', '/*', '<!--')):
                        left.append(f'{os.path.relpath(p, root)}:{i} "{w}"')
    if left:
        print('\n바꿀 파일 안에 옛 금액·기념가 말이 남아요 (확인 필요):'); [print(' - ' + x) for x in left]
    if not a.apply:
        print(f'\n미리 보기만 했어요. 바꿀 곳 {sum(1 for x in plan if x[0] == "바꿈")}곳, 이미 바뀐 곳 {sum(1 for x in plan if x[0] != "바꿈")}곳'); return
    if left:
        print('\n남은 말이 있어 쓰지 않았어요'); sys.exit(1)
    for p, t in texts.items():
        if open(p, encoding='utf-8').read() != t:
            open(p, 'w', encoding='utf-8').write(t)
    print('\n다 바꿨어요. 홈페이지 커밋 → 패드는 다음 PC 판에 실림')


if __name__ == '__main__':
    main()
