"""한국어 페이지 → en/, ja/ 페이지 생성 + 언어 전환 링크.  python3 build.py <webdir>"""
import re, json, sys, os, copy
from bs4 import BeautifulSoup, NavigableString, Comment
sys.path.insert(0, os.path.dirname(__file__))
WEB=sys.argv[1]; HERE=os.path.dirname(os.path.abspath(__file__))
KO=re.compile(r'[가-힣]')
INLINE={'b','i','em','strong','br','span','small','a','code','u','mark','sup','sub','kbd','img','svg','use','s'}
KEYSRC=json.load(open(HERE+'/keys.json',encoding='utf-8')); keys=list(KEYSRC)
ns={}; exec(open(HERE+'/tr_site.py',encoding='utf-8').read(),ns); T=ns['T']
VER=json.load(open(WEB+('/update.json' if os.path.exists(WEB+'/update.json') else '/version.json'),encoding='utf-8'))['version']  # v0.15.1~: PC 최신 버전은 update.json
SIZE=os.environ.get('HD_SIZE_MB') or str(round(os.path.getsize(WEB+'/download/HitDeck.exe')/1048576))
REL='https://github.com/Luffykim14/hitdeck-web/releases/latest/download/HitDeck.exe'  # v0.15.1~ 설치 파일은 깃허브 릴리스
def norm(s):
    s=s.replace(REL,'download/HitDeck.exe')
    s=re.sub(r'v\d+\.\d+\.\d+(?!\.\d)','v0.0.0',s)
    s=re.sub(r'약 \d+MB','약 00MB',s); s=re.sub(r'about \d+MB','about 00MB',s)
    return s
def denorm(s): return s.replace('v0.0.0','v'+VER).replace('00MB',SIZE+'MB').replace('"download/HitDeck.exe"','"'+REL+'"')
DICT={'en':{},'ja':{}}
for k,(en,ja) in zip(keys,T):
    if KEYSRC[k].endswith('@js'):   # 스크립트 안 문자열: 영어 아포스트로피가 따옴표를 깨지 않게
        en=re.sub(r"(?<=[A-Za-z])'(?=[A-Za-z])","\u2019",en)
    DICT['en'][norm(k)]=en; DICT['ja'][norm(k)]=ja
# 추출기가 못 잡는 중첩 템플릿 문자열 (직접 등록)
EXTRA_JS={
 "<span>${d.downloads}명이 받아갔어요</span>":("<span>${d.downloads} downloads</span>","<span>${d.downloads}人が入手</span>"),
 "'${esc(q)}'에 맞는 덱이 아직 없어요":("No decks match '${esc(q)}' yet","「${esc(q)}」に合うデッキはまだありません"),
}
for k,(en,ja) in EXTRA_JS.items():
    DICT['en'][k]=en; DICT['ja'][k]=ja
PAGES=['index.html','gallery.html','icons.html']
LABEL={'ko':'한국어','en':'English','ja':'日本語'}
ICON_NAMES={}
lj=json.load(open(HERE+'/lang.json',encoding='utf-8'))
def switcher(lang,page):
    pg='' if page=='index.html' else page
    href={'ko':('./' if lang=='ko' else '')+pg or './','en':'en/'+pg,'ja':'ja/'+pg}
    if lang=='ko': href={'ko':'./'+pg,'en':'en/'+pg,'ja':'ja/'+pg}
    parts=[]
    for l in ('ko','en','ja'):
        cls=' class="on"' if l==lang else ''
        parts.append(f'<a{cls} href="{href[l]}" hreflang="{l}" onclick="try{{localStorage.setItem(\'hd_lang\',\'{l}\')}}catch(e){{}}">{LABEL[l]}</a>')
    return '<span class="lang-sw">'+'<i>·</i>'.join(parts)+'</span>'
SW_CSS='<style>.lang-sw{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:700;margin-left:14px;white-space:nowrap}.lang-sw a{color:var(--sub,#8A8694);text-decoration:none}.lang-sw a.on{color:var(--ink,#2B2B33)}.lang-sw i{font-style:normal;color:var(--line,#ddd)}@media(max-width:720px){.lang-sw{margin-left:8px;font-size:11.5px}}</style>'
def add_switcher(soup,lang,page):
    nav=soup.find(class_='nav-menu') or soup.find('nav')
    if nav is None: return
    old=soup.find(class_='lang-sw')
    if old: old.decompose()
    frag=BeautifulSoup(switcher(lang,page),'html.parser')
    nav.insert_after(frag)
    if not soup.find('style',string=re.compile(r'\.lang-sw')):
        soup.head.append(BeautifulSoup(SW_CSS,'html.parser'))
def hreflang(soup,page):
    for l in soup.find_all('link',rel='alternate'): l.decompose()
    base='https://hitdeck.sinabroad.com/'
    pg='' if page=='index.html' else page
    for l,u in (('ko',base+pg),('en',base+'en/'+pg),('ja',base+'ja/'+pg),('x-default',base+pg)):
        soup.head.append(BeautifulSoup(f'<link rel="alternate" hreflang="{l}" href="{u}">','html.parser'))
def translate(soup,lang,page):
    D=DICT[lang]
    def inline_only(el):
        return all(isinstance(c,NavigableString) or (c.name in INLINE and inline_only(c)) for c in el.children)
    done=set()
    for el in soup.find_all(True):
        if el.name in ('script','style','head','title','svg'): continue
        if any(p.name in ('script','style') for p in el.parents): continue
        if any(id(p) in done for p in el.parents): continue
        txt=''.join(t for t in el.find_all(string=True) if not isinstance(t,Comment))
        if not KO.search(txt) or not inline_only(el): continue
        key=norm(el.decode_contents().strip())
        if key in D:
            new=BeautifulSoup(denorm(D[key]),'html.parser')
            el.clear()
            for c in list(new.contents): el.append(c)
            done.add(id(el))
        else: print('  !! 번역 없음',page,lang,key[:60])
    for el in soup.find_all(True):
        for a in ('alt','title','placeholder','aria-label','content','data-tip'):
            v=el.get(a)
            if isinstance(v,str) and KO.search(v):
                if v in D: el[a]=D[v]
                else: print('  !! 속성 번역 없음',a,v[:50])
    t=soup.find('title')
    if t and t.string and t.string in D: t.string=D[t.string]
    for sc in soup.find_all('script'):
        s=sc.string
        if not s or not KO.search(s): continue
        for k in sorted([k for k in D if k in s], key=len, reverse=True):
            s=s.replace(k,D[k])
        sc.string=s
    soup.html['lang']=lang
def fix_links(soup,lang,page):
    pg='' if page=='index.html' else page
    head=soup.head
    head.insert(0,BeautifulSoup('<base href="../">','html.parser'))
    for a in soup.find_all('a',href=True):
        h=a['href']
        if a.find_parent(class_='lang-sw'): continue
        if h.startswith('#'): a['href']=f'{lang}/{pg}{h}'
        elif h in ('./','index.html','./index.html'): a['href']=f'{lang}/'
        elif h.startswith('./#'): a['href']=f'{lang}/'+h[2:]
        elif h in ('gallery.html','./gallery.html'): a['href']=f'{lang}/gallery.html'
        elif h in ('icons.html','./icons.html'): a['href']=f'{lang}/icons.html'
        elif h in ('privacy.html','./privacy.html'): a['href']=f'{lang}/privacy.html'
def icons_patch(soup,lang):
    if lang=='ko': return
    names={}
    for k,v in lj.items():
        if v.get(lang): names[k]=v[lang]
    for sc in soup.find_all('script'):
        s=sc.string or ''
        if "icons=j;" in s:
            s=s.replace("icons=j;","icons=j.map(i=>({...i,ko:(HD_NAMES[i.ko]||i.en),catKo:(HD_NAMES[i.catKo]||i.catKo)}));")
            s='const HD_NAMES='+json.dumps(names,ensure_ascii=False)+';\n'+s
            sc.string=s
AUTO=("<script>(function(){try{if(localStorage.getItem('hd_lang'))return;if(/bot|crawl|spider|slurp/i.test(navigator.userAgent))return;"
      "var l=(navigator.language||'').slice(0,2).toLowerCase();if(!l||l==='ko')return;"
      "location.replace((l==='ja'?'ja/':'en/')+location.pathname.split('/').pop().replace('index.html','')+location.hash);}catch(e){}})();</script>")
for page in PAGES:
    src=open(f'{WEB}/{page}',encoding='utf-8').read()
    ko=BeautifulSoup(src,'html.parser')
    add_switcher(ko,'ko',page); hreflang(ko,page)
    old=ko.find('script',string=re.compile('hd_lang'))
    if old and 'location.replace' in (old.string or ''): old.decompose()
    ko.head.insert(1,BeautifulSoup(AUTO,'html.parser'))
    open(f'{WEB}/{page}','w',encoding='utf-8').write(str(ko))
    for lang in ('en','ja'):
        soup=BeautifulSoup(str(ko),'html.parser')
        a=soup.find('script',string=re.compile('hd_lang'))
        if a and 'location.replace' in (a.string or ''): a.decompose()
        translate(soup,lang,page)
        add_switcher(soup,lang,page)
        fix_links(soup,lang,page)
        icons_patch(soup,lang)
        os.makedirs(f'{WEB}/{lang}',exist_ok=True)
        open(f'{WEB}/{lang}/{page}','w',encoding='utf-8').write(str(soup))
        left=[m for m in re.findall(r'[가-힣][^<>"\'\n]{0,30}',re.sub(r'<script.*?</script>','',str(soup),flags=re.S))]
        print(page,lang,'남은 한국어 조각:',len(left), left[:6])
