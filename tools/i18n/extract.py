import re, json, sys
from bs4 import BeautifulSoup, NavigableString, Comment
KO=re.compile(r'[가-힣]')
INLINE={'b','i','em','strong','br','span','small','a','code','u','mark','sup','sub','kbd','img','svg','use','s'}
def blocks(soup):
    out=[]
    def inline_only(el):
        return all((isinstance(c,NavigableString)) or (c.name in INLINE and inline_only(c)) for c in el.children)
    for el in soup.find_all(True):
        if el.name in ('script','style','head','title','svg'): continue
        if any(p.name in ('script','style') for p in el.parents): continue
        txt=''.join(t for t in el.find_all(string=True, recursive=True) if not isinstance(t,Comment))
        if not KO.search(txt): continue
        if inline_only(el) and not (el.parent and el.parent.name!='[document]' and el.parent.get('data-i18n-done')):
            # 가장 바깥의 inline-only 요소 하나만
            if any(getattr(p,'_i18n',False) for p in el.parents): continue
            el._i18n=True
            out.append(el.decode_contents().strip())
    return out
keys={}
for f in sys.argv[1:]:
    soup=BeautifulSoup(open(f,encoding='utf-8').read(),'html.parser')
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
json.dump(keys,open('/home/claude/i18n/site/keys.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print(len(keys))
