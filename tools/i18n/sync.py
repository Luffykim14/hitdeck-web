"""keys.json · tr_site.py 를 지금 페이지에 맞춰 다시 만든다.  python3 tools/i18n/sync.py [--write]
- 페이지에서 번역할 문장을 다시 뽑고(extract.py와 같은 규칙), 이미 있는 번역은 그대로 가져온다.
- 새 문장의 번역은 tools/i18n/new_tr.json ({"한국어 문장": ["English", "日本語"]})에서 찾는다.
- 번역이 없는 문장이 남으면 목록만 보여 주고 끝낸다(--write 여도 쓰지 않음).
v0.23.2: 예전에는 문장 순서를 손으로 맞춰야 해서 페이지를 크게 고치면 번역이 밀렸다 → 문장 자체로 짝을 찾도록 바꿈."""
import re, json, sys, os
from bs4 import BeautifulSoup, NavigableString, Comment
HERE=os.path.dirname(os.path.abspath(__file__)); WEB=os.path.dirname(os.path.dirname(HERE))
PAGES=['index.html','gallery.html','icons.html']
KO=re.compile(r'[가-힣]')
INLINE={'b','i','em','strong','br','span','small','a','code','u','mark','sup','sub','kbd','img','svg','use','s'}
REL='https://github.com/Luffykim14/hitdeck-web/releases/latest/download/HitDeck.exe'
def norm(s):
    s=s.replace(REL,'download/HitDeck.exe')
    s=re.sub(r'v\d+\.\d+\.\d+(?!\.\d)','v0.0.0',s)
    s=re.sub(r'약 \d+MB','약 00MB',s); s=re.sub(r'about \d+MB','about 00MB',s)
    return s
def blocks(soup):
    out=[]
    def inline_only(el):
        return all(isinstance(c,NavigableString) or (c.name in INLINE and inline_only(c)) for c in el.children)
    for el in soup.find_all(True):
        if el.name in ('script','style','head','title','svg'): continue
        if any(p.name in ('script','style') for p in el.parents): continue
        txt=''.join(t for t in el.find_all(string=True, recursive=True) if not isinstance(t,Comment))
        if not KO.search(txt): continue
        if inline_only(el):
            if any(getattr(p,'_i18n',False) for p in el.parents): continue
            el._i18n=True
            out.append(el.decode_contents().strip())
    return out
keys={}
for f in PAGES:
    soup=BeautifulSoup(open(os.path.join(WEB,f),encoding='utf-8').read(),'html.parser')
    for sw in soup.find_all(class_='lang-sw'): sw.decompose()
    for b in blocks(soup): keys.setdefault(b,f)
    for el in soup.find_all(True):
        for a in ('alt','title','placeholder','aria-label','content','data-tip'):
            v=el.get(a)
            if isinstance(v,str) and KO.search(v): keys.setdefault(v,f+'@'+a)
    t=soup.find('title')
    if t and KO.search(t.text): keys.setdefault(t.text,f+'@title')
    for sc in soup.find_all('script'):
        for m in re.finditer(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\]|\\.)*)`", sc.string or ''):
            v=m.group(1) or m.group(2) or m.group(3) or ''
            if KO.search(v): keys.setdefault(v,f+'@js')
old=json.load(open(HERE+'/keys.json',encoding='utf-8'))
ns={}; exec(open(HERE+'/tr_site.py',encoding='utf-8').read(),ns)
have={norm(k):tr for k,tr in zip(old,ns['T'])}
newp=HERE+'/new_tr.json'
if os.path.exists(newp):
    for k,v in json.load(open(newp,encoding='utf-8')).items(): have[norm(k)]=tuple(v)
miss=[k for k in keys if norm(k) not in have]
print('문장',len(keys),'· 번역 없음',len(miss))
if miss:
    json.dump(miss,open('/tmp/i18n_missing.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    for i,k in enumerate(miss): print(i,'|',keys[k],'|',k[:110].replace('\n','⏎'))
    sys.exit(1)
if '--write' in sys.argv:
    json.dump(keys,open(HERE+'/keys.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
    with open(HERE+'/tr_site.py','w',encoding='utf-8') as f:
        f.write('# (en, ja) — keys.json 순서대로. 버전은 v0.0.0, 용량은 00MB 자리표시. sync.py가 다시 만든다(직접 고치지 말고 new_tr.json에 추가)\nT = [\n')
        for k in keys:
            en,ja=have[norm(k)]; f.write('(%r,\n %r),\n'%(en,ja))
        f.write(']\n')
    print('keys.json · tr_site.py 다시 씀')
