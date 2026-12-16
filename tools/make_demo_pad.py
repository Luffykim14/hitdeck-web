"""히트덱 체험 화면용 패드 HTML 만들기 (시트 117)
PC 프로그램의 PhonePadServer.PadHtml을 그대로 꺼내 ko/en/ja로 번역해 hitdeck-web/demo/pad-<lang>.html로 저장.
PC의 L.Html과 같은 방식: lang.json에서 긴 문구부터 바꾸고, 값의 작은따옴표는 ’로."""
import json, re, sys, pathlib
hd = pathlib.Path(sys.argv[1]); web = pathlib.Path(sys.argv[2])
src = (hd/'src/HitDeck/Services/PhonePadServer.cs').read_text(encoding='utf-8')
m = re.search(r'const string PadHtml = """\n(.*?)\n"""', src, re.S)
html = m.group(1)
ver = re.search(r'<Version>([^<]+)</Version>', (hd/'src/HitDeck/HitDeck.csproj').read_text(encoding='utf-8'))
ver = ver.group(1) if ver else 'demo'
html = html.replace('%%VER%%', ver)
lang = json.loads((hd/'src/HitDeck/Assets/lang.json').read_text(encoding='utf-8'))
out = web/'demo'; out.mkdir(exist_ok=True)
for lg in ['ko','en','ja']:
    h = html
    if lg != 'ko':
        mp = {k: v[lg] for k, v in lang.items() if isinstance(v, dict) and v.get(lg)}
        for k in sorted((k for k in mp if k in html), key=len, reverse=True):
            h = h.replace(k, mp[k].replace("'", "’"))
        h = h.replace('<html lang="ko"', f'<html lang="{lg}"')
    (out/f'pad-{lg}.html').write_text(h, encoding='utf-8')
    print(lg, len(h))
print('ver', ver)
