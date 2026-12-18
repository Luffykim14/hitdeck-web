"""12/19 피클 대기열 Q4: 약관 새 조항 공지일을 '실제 배포일'로 맞추는 도구.
배포하는 날: python3 tools/launch/notice_dates.py 2026-12-20   (날짜 생략 = 오늘, 한국 시간)
- 공지일 = 배포일
- 적용일 = 원래 계획한 날(만 14세 12/26, 스마트폰 1대 12/28)과 '배포일 + 7일' 중 늦은 날
- 바꾸는 곳: terms.html 날짜 줄 ko·en·ja 6줄, notice.json 본문 ko·en·ja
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
for pat, f in rules:
    s, n = re.subn(pat, f, s)
    if n != 1: sys.exit(f'terms.html 못 찾음: {pat[:40]}')
open('terms.html', 'w', encoding='utf-8').write(s)

nj = json.load(open('notice.json', encoding='utf-8'))
b = next(x for x in nj['notices'] if x['id'] == '2026-12-18-terms-operator')['body']
b['ko'], n1 = re.subn(r"만 14세 미만·미성년자 결제 조항은 \d+월 \d+일부터, '한 계정에 스마트폰 1대' 조항은 \d+월 \d+일부터",
                      f"만 14세 미만·미성년자 결제 조항은 {ko(EFF['u14'])}부터, '한 계정에 스마트폰 1대' 조항은 {ko(EFF['phone'])}부터", b['ko'])
b['en'], n2 = re.subn(r"The under-14 and payments-by-minors clauses apply from \w+ \d+, and 'one smartphone per account' from \w+ \d+",
                      f"The under-14 and payments-by-minors clauses apply from {en(EFF['u14'])}, and 'one smartphone per account' from {en(EFF['phone'])}", b['en'])
b['ja'], n3 = re.subn(r"14歳未満・未成年者の支払いの条項は\d+月\d+日から、「1アカウントにスマートフォン1台」の条項は\d+月\d+日から",
                      f"14歳未満・未成年者の支払いの条項は{ja(EFF['u14'])}から、「1アカウントにスマートフォン1台」の条項は{ja(EFF['phone'])}から", b['ja'])
if (n1, n2, n3) != (1, 1, 1): sys.exit(f'notice.json 못 찾음 {n1}{n2}{n3}')
json.dump(nj, open('notice.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); open('notice.json', 'a', encoding='utf-8').write('\n')
print(f"배포일 {D} → 만 14세 {EFF['u14']} 적용, 스마트폰 1대 {EFF['phone']} 적용 (둘 다 {D} 공지)")
