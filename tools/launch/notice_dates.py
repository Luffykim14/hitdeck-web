"""12/19 피클 대기열 Q4: 약관 새 조항 공지일을 '실제 배포일'로 맞추는 도구.
배포하는 날: python3 tools/launch/notice_dates.py 2026-12-20   (날짜 생략 = 오늘, 한국 시간)
- 공지일 = 배포일
- 적용일 = 원래 계획한 날(만 14세 12/26, 스마트폰 1대 12/28)과 '배포일 + 7일' 중 늦은 날
- 바꾸는 곳: terms.html 날짜 줄 ko·en·ja 6줄 + 2조 본문 '스마트폰 1대' 적용일 ko·en·ja 3곳 (뮤즈 Q4 중요 1), notice.json 본문 ko·en·ja
- 12/21 뒤에 돌리면 공지 첫 줄 '12월 21일부터 새 이용약관이 적용돼요'를 '적용되고 있어요'로 바꿈 (뮤즈 Q4 낮음 1)
- 같은 날 두 번 돌려도 결과 같음. 바꾼 뒤 git diff로 확인하고 커밋"""
import sys, re, json, datetime as dt

KST = dt.timezone(dt.timedelta(hours=9))
D = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.datetime.now(KST).date()
PLAN = {'u14': dt.date(2026, 12, 26), 'phone': dt.date(2026, 12, 28)}
EFF = {k: max(v, D + dt.timedelta(days=7)) for k, v in PLAN.items()}
EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
ko = lambda d: f'{d.month}월 {d.day}일'
en = lambda d: f'{EN[d.month-1]} {d.day}'
ja = lambda d: f'{d.month}月{d.day}日'

s = open('terms.html', encoding='utf-8').read()
rules = [
 (r"(2\. 무료 · 스탠다드 · 프로의 '스마트폰 1대' 조항은 )\d{4}년 \d+월 \d+일(부터 적용 \()\d+월 \d+일( 공지\)\.)", lambda m: f"{m[1]}{EFF['phone'].year}년 {ko(EFF['phone'])}{m[2]}{ko(D)}{m[3]}"),
 (r"(5\. 이용자의 의무의 '만 14세 미만·미성년자 결제' 조항은 )\d{4}년 \d+월 \d+일(부터 적용 \()\d+월 \d+일( 공지\)\.)", lambda m: f"{m[1]}{EFF['u14'].year}년 {ko(EFF['u14'])}{m[2]}{ko(D)}{m[3]}"),
 (r"(The 'one smartphone per account' clause applies from )\w+ \d+, \d{4}( \(announced )\w+ \d+(\)\.)", lambda m: f"{m[1]}{en(EFF['phone'])}, {EFF['phone'].year}{m[2]}{en(D)}{m[3]}"),
 (r"(The 'Under 14' and 'Payments by minors' clauses apply from )\w+ \d+, \d{4}( \(announced )\w+ \d+(\)\.)", lambda m: f"{m[1]}{en(EFF['u14'])}, {EFF['u14'].year}{m[2]}{en(D)}{m[3]}"),
 (r"(「スマートフォン1台」の条項は)\d{4}年\d+月\d+日(から適用（)\d+月\d+日(告知）。)", lambda m: f"{m[1]}{EFF['phone'].year}年{ja(EFF['phone'])}{m[2]}{ja(D)}{m[3]}"),
 (r"(「14歳未満」「未成年者の支払い」の条項は)\d{4}年\d+月\d+日(から適用（)\d+月\d+日(告知）。)", lambda m: f"{m[1]}{EFF['u14'].year}年{ja(EFF['u14'])}{m[2]}{ja(D)}{m[3]}"),
]
P = EFF['phone']
rules += [
 (r"(끊깁니다 \()\d{4}년 \d+월 \d+일(부터 적용\))", lambda m: f"{m[1]}{P.year}년 {ko(P)}{m[2]}"),
 (r"(\(from )\w+ \d+, \d{4}(\)\.)", lambda m: f"{m[1]}{en(P)}, {P.year}{m[2]}"),
 (r"(切れます（)\d{4}年\d+月\d+日(から適用）)", lambda m: f"{m[1]}{P.year}年{ja(P)}{m[2]}"),
]
for pat, f in rules:
    s, n = re.subn(pat, f, s)
    if n != 1: sys.exit(f'terms.html 못 찾음: {pat[:40]} — 아무 파일도 안 고쳤어요')

nj = json.load(open('notice.json', encoding='utf-8'))
b = next(x for x in nj['notices'] if x['id'] == '2026-12-18-terms-operator')['body']
b['ko'], n1 = re.subn(r"만 14세 미만·미성년자 결제 조항은 \d+월 \d+일부터, '한 계정에 스마트폰 1대' 조항은 \d+월 \d+일부터",
                      f"만 14세 미만·미성년자 결제 조항은 {ko(EFF['u14'])}부터, '한 계정에 스마트폰 1대' 조항은 {ko(EFF['phone'])}부터", b['ko'])
b['en'], n2 = re.subn(r"The under-14 and payments-by-minors clauses apply from \w+ \d+, and 'one smartphone per account' from \w+ \d+",
                      f"The under-14 and payments-by-minors clauses apply from {en(EFF['u14'])}, and 'one smartphone per account' from {en(EFF['phone'])}", b['en'])
b['ja'], n3 = re.subn(r"14歳未満・未成年者の支払いの条項は\d+月\d+日から、「1アカウントにスマートフォン1台」の条項は\d+月\d+日から",
                      f"14歳未満・未成年者の支払いの条項は{ja(EFF['u14'])}から、「1アカウントにスマートフォン1台」の条項は{ja(EFF['phone'])}から", b['ja'])
if (n1, n2, n3) != (1, 1, 1): sys.exit(f'notice.json 못 찾음 {n1}{n2}{n3} — 아무 파일도 안 고쳤어요')   # 12/19 뮤즈 S3: 다 찾은 뒤에만 두 파일을 씀
if D > dt.date(2026, 12, 21):   # 뮤즈 Q4 낮음 1: 이미 지난 날짜를 앞으로의 일처럼 말하지 않게
    for k, a, c in [('ko', '12월 21일부터 새 이용약관이 적용돼요', '12월 21일부터 새 이용약관이 적용되고 있어요'),
                    ('en', 'New Terms of Service apply from December 21', 'New Terms of Service have applied since December 21'),
                    ('ja', '12月21日から新しい利用規約が適用されます', '12月21日から新しい利用規約が適用されています')]:
        b[k] = b[k].replace(a, c)
open('terms.html', 'w', encoding='utf-8').write(s)
open('notice.json', 'w', encoding='utf-8').write(json.dumps(nj, ensure_ascii=False, indent=1) + '\n')
print(f"배포일 {D} → 만 14세 {EFF['u14']} 적용, 스마트폰 1대 {EFF['phone']} 적용 (둘 다 {D} 공지)")
