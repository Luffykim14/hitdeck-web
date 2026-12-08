import json, uuid, urllib.parse
I,Y,M,C,K_,P='#4F5BFF','#FFC531','#2ED3A3','#FF633D','#2B2B33','#7B4FBF'
def hk(spec):
    mods={'Ctrl':2,'Alt':1,'Shift':4,'Win':8}
    names={'Enter':13,'Esc':27,'Space':32,'Tab':9,'Delete':46,'Home':36,'End':35,'←':37,'↑':38,'→':39,'↓':40,'PrtSc':44,
           '=':187,',':188,'-':189,'.':190,'/':191,';':186,'[':219,']':221,"'":222,'`':192,'\\':220}
    m=0; parts=spec.split('+'); key=parts[-1]
    for x in parts[:-1]: m|=mods[x]
    if key in names: vk=names[key]
    elif len(key)==1 and key.isalnum(): vk=ord(key.upper())
    elif key.startswith('F') and key[1:].isdigit(): vk=111+int(key[1:])
    else: raise ValueError(spec)
    return f'{m}|{vk}|{spec}'
def B(title,typ,payload,icon,color,**kw):
    b={"Id":uuid.uuid4().hex,"Title":title,"Type":typ,"Payload":payload,"Args":"","ColorHex":color,"Icon":icon,
       "PressEnter":False,"UsePaste":False,"ImageBase64":"","HotkeyVk":0,"HotkeyModifiers":0,"HotkeyDisplay":""}
    b.update(kw); return b
def key(t,s,ic,c=I): return B(t,'SendKeys',hk(s),ic,c)
def url(t,u,ic,c=M): return B(t,'OpenUrl',u,ic,c)
def app(t,exe,ic,c=Y): return B(t,'RunApp',exe,ic,c)
def text(t,s,ic,c=P,enter=False): return B(t,'TypeText',s,ic,c,UsePaste=len(s)>20 or any(ord(ch)>127 for ch in s),PressEnter=enter)
def timer(t,sec,ic='ph-timer-bold',c=C): return B(t,'Timer',f'timer|{sec}',ic,c)
def sw(t='스톱워치'): return B(t,'Timer','stopwatch','ph-timer-bold',C)
def media(t,p,ic,c=C): return B(t,'MediaKey',p,ic,c)
def info(t,p,ic,c=K_): return B(t,'Info',p,ic,c)
def nsearch(q): return 'https://search.naver.com/search.naver?query='+urllib.parse.quote(q)

LOCK=key('화면 잠금','Win+L','ph-lock-simple-bold',K_)
CAP=key('화면 캡처','Win+Shift+S','ph-scissors-bold',I)
CLIP=key('클립보드 기록','Win+V','ph-clipboard-text-bold',I)
CALC=app('계산기','calc.exe','ph-calculator-bold',Y)
EXCEL=app('엑셀','excel.exe','ph-microsoft-excel-logo-bold',M)
WORD=app('워드','winword.exe','ph-microsoft-word-logo-bold',I)
PPT=app('파워포인트','powerpnt.exe','ph-microsoft-powerpoint-logo-bold',C)
NOTE=app('메모장','notepad.exe','ph-note-pencil-bold',Y)
DESK=key('바탕화면 보기','Win+D','ph-desktop-bold',K_)
SPELL=url('맞춤법 검사','https://nara-speller.co.kr/speller/','ph-text-aa-bold',M)
STDICT=url('표준국어대사전','https://stdict.korean.go.kr','ph-book-open-text-bold',M)
PAPAGO=url('파파고','https://papago.naver.com','ph-translate-bold',M)
HOMETAX=url('홈택스','https://www.hometax.go.kr','ph-bank-bold',M)
LAW=url('국가법령정보','https://www.law.go.kr','ph-scales-bold',M)
GCAL=url('구글 캘린더','https://calendar.google.com','ph-calendar-bold',M)
MUTEZ=key('줌 마이크 끄기','Alt+A','ph-microphone-slash-bold',C)
CLOCK=info('시계','clock','ph-clock-bold')

D=[]
def deck(job,title,desc,btns,feat=False): D.append(dict(job=job,title=title,desc=desc,btns=btns,feat=feat))

deck('회사원','회사원 하루 업무 덱','출근해서 퇴근까지 가장 많이 누르는 것들. 메일, 일정, 회의, 캡처, 자리 비울 때 잠금까지 한 판에 모았어요.',[
 app('아웃룩','outlook.exe','ph-envelope-simple-bold',I),GCAL,EXCEL,PPT,CAP,CLIP,
 key('다음 데스크톱 →','Win+Ctrl+→','ph-arrow-square-right-bold',K_),key('← 이전 데스크톱','Win+Ctrl+←','ph-arrow-square-left-bold',K_),
 key('팀즈 마이크','Ctrl+Shift+M','ph-microphone-slash-bold',C),MUTEZ,DESK,LOCK])
deck('은행원','은행 창구 덱','자리를 뜰 때 바로 잠그고, 자주 쓰는 안내 문구와 환율·금리 조회를 한 번에. 숫자 작업은 계산기와 엑셀로.',[
 LOCK,CALC,EXCEL,url('환율 조회',nsearch('환율'),'ph-currency-krw-bold'),url('한국은행 경제통계','https://ecos.bok.or.kr','ph-chart-line-up-bold'),
 url('금융감독원','https://www.fss.or.kr','ph-shield-check-bold'),
 text('대기 안내','고객님, 잠시만 기다려 주시면 바로 도와드리겠습니다.','ph-hourglass-bold'),
 text('서류 안내','방문하실 때 신분증과 도장(또는 서명)을 꼭 챙겨 주세요.','ph-identification-card-bold'),
 text('마무리 인사','오늘도 저희 은행을 찾아 주셔서 감사합니다. 좋은 하루 보내세요.','ph-hand-waving-bold'),
 key('인쇄','Ctrl+P','ph-printer-bold',K_),CLOCK,CAP])
deck('회계·세무','회계·세무 엑셀 덱','홈택스·위택스 바로가기와 엑셀에서 손이 제일 많이 가는 단축키. 자동 합계, 절대 참조, 값만 붙여넣기까지.',[
 HOMETAX,url('위택스','https://www.wetax.go.kr','ph-buildings-bold'),url('국세법령정보','https://taxlaw.nts.go.kr','ph-scales-bold'),EXCEL,
 key('자동 합계','Alt+=','ph-sigma-bold',I),key('절대 참조','F4','ph-lock-key-bold',I),key('셀 서식','Ctrl+1','ph-table-bold',I),
 key('값만 붙여넣기','Ctrl+Alt+V','ph-clipboard-bold',I),key('오늘 날짜','Ctrl+;','ph-calendar-check-bold',I),
 key('필터 켜기/끄기','Ctrl+Shift+L','ph-funnel-bold',I),CALC,LOCK])
deck('법무','법무·계약 검토 덱','법령·판례 검색과 등기 조회, 워드 변경 내용 추적과 바꾸기까지. 계약서 검토할 때 쓰기 좋아요.',[
 LAW,url('대법원 종합법률정보','https://glaw.scourt.go.kr','ph-gavel-bold'),url('전자소송','https://ecfs.scourt.go.kr','ph-file-text-bold'),
 url('인터넷등기소','https://www.iros.go.kr','ph-house-line-bold'),WORD,key('변경 내용 추적','Ctrl+Shift+E','ph-pencil-line-bold',I),
 key('찾기','Ctrl+F','ph-magnifying-glass-bold',I),key('바꾸기','Ctrl+H','ph-swap-bold',I),key('단어 수 세기','Ctrl+Shift+G','ph-hash-bold',I),
 text('검토 메모','[검토 의견] ','ph-chat-text-bold'),key('인쇄','Ctrl+P','ph-printer-bold',K_),LOCK])
deck('의사·간호사','병원 진료실 덱','자리 비울 때 화면 잠금, 투약 정보 조회, 처치 시간 재는 스톱워치. 진료 프로그램 옆에 두고 써요.',[
 LOCK,url('약학정보원','https://www.health.kr','ph-pill-bold'),url('의약품안전나라','https://nedrug.mfds.go.kr','ph-first-aid-kit-bold'),
 url('심평원','https://www.hira.or.kr','ph-hospital-bold'),url('질병관리청','https://www.kdca.go.kr','ph-virus-bold'),
 sw(),timer('타이머 1분',60),timer('타이머 5분',300),CLOCK,CAP,CALC,key('인쇄','Ctrl+P','ph-printer-bold',K_)])
deck('약사','약국 덱','의약품 정보 조회와 복약 안내 문구를 버튼 하나로. 바쁠 때 같은 말을 여러 번 치지 않아도 돼요.',[
 url('약학정보원','https://www.health.kr','ph-pill-bold'),url('의약품안전나라','https://nedrug.mfds.go.kr','ph-first-aid-kit-bold'),url('심평원','https://www.hira.or.kr','ph-hospital-bold'),
 text('식후 복용','식사하시고 30분 뒤에 드세요.','ph-bowl-food-bold'),text('하루 세 번','하루 세 번, 아침·점심·저녁으로 드세요.','ph-sun-horizon-bold'),
 text('졸림 주의','이 약은 졸릴 수 있으니 운전은 피해 주세요.','ph-warning-bold'),text('보관 안내','서늘한 곳에 두고, 아이 손이 닿지 않게 보관해 주세요.','ph-thermometer-cold-bold'),
 CALC,LOCK,key('인쇄','Ctrl+P','ph-printer-bold',K_)])
deck('교사','교실 수업 덱','발표 시작·검은 화면·펜, 수업 타이머까지. 교탁에서 폰으로 누르면 칠판 앞을 떠나지 않아도 돼요.',[
 key('발표 시작','F5','ph-presentation-chart-bold',C),key('다음','→','ph-arrow-right-bold',I),key('이전','←','ph-arrow-left-bold',I),
 key('검은 화면','B','ph-moon-bold',K_),key('펜','Ctrl+P','ph-pen-bold',Y),key('잉크 지우기','E','ph-eraser-bold',Y),
 timer('활동 3분',180),timer('활동 10분',600),url('에듀넷','https://www.edunet.net','ph-graduation-cap-bold'),
 url('구글 클래스룸','https://classroom.google.com','ph-chalkboard-teacher-bold'),media('음소거','mute','ph-speaker-slash-bold'),key('발표 끝내기','Esc','ph-x-bold',K_)])
deck('학생·수험생','공부 집중 덱','25분 집중하고 5분 쉬는 뽀모도로 타이머, 사전과 번역, 인강 사이트. 공부 흐름이 끊기지 않게.',[
 timer('집중 25분',1500),timer('휴식 5분',300),timer('집중 50분',3000),url('EBSi','https://www.ebsi.co.kr','ph-television-bold'),
 url('네이버 사전','https://dict.naver.com','ph-book-open-bold'),PAPAGO,url('구글 클래스룸','https://classroom.google.com','ph-chalkboard-teacher-bold'),
 NOTE,CALC,CAP,media('재생/정지','playpause','ph-play-pause-bold'),LOCK])
deck('개발자','개발자 VS Code 덱','명령 팔레트, 터미널, 주석, 전체 검색, 디버그 시작. VS Code 창이 앞에 있을 때 누르면 돼요.',[
 key('명령 팔레트','Ctrl+Shift+P','ph-terminal-window-bold',I),key('파일 빨리 열기','Ctrl+P','ph-file-magnifying-glass-bold',I),
 key('터미널','Ctrl+`','ph-terminal-bold',K_),key('주석','Ctrl+/','ph-code-bold',I),key('전체 검색','Ctrl+Shift+F','ph-magnifying-glass-bold',I),
 key('정의로 이동','F12','ph-arrow-bend-down-right-bold',I),key('이름 바꾸기','F2','ph-text-aa-bold',I),key('디버그 시작','F5','ph-bug-bold',C),
 app('윈도우 터미널','wt.exe','ph-terminal-window-bold',Y),url('GitHub','https://github.com','ph-github-logo-bold'),
 url('Stack Overflow','https://stackoverflow.com','ph-stack-overflow-logo-bold'),key('저장','Ctrl+S','ph-floppy-disk-bold',I)])
deck('UI 디자이너','피그마 디자인 덱','프레임, 오토 레이아웃, 컴포넌트, 내보내기. 피그마에서 제일 자주 쓰는 걸 왼손 대신 버튼으로.',[
 key('프레임','F','ph-frame-corners-bold',I),key('사각형','R','ph-square-bold',I),key('텍스트','T','ph-text-t-bold',I),key('펜','P','ph-pen-nib-bold',I),
 key('오토 레이아웃','Shift+A','ph-rows-bold',C),key('컴포넌트 만들기','Ctrl+Alt+K','ph-diamonds-four-bold',P),key('그룹','Ctrl+G','ph-selection-all-bold',Y),
 key('그룹 풀기','Ctrl+Shift+G','ph-selection-slash-bold',Y),key('화면에 맞추기','Shift+1','ph-arrows-out-bold',K_),key('색 뽑기','I','ph-eyedropper-bold',M),
 key('내보내기','Ctrl+Shift+E','ph-export-bold',C),url('피그마','https://www.figma.com','ph-figma-logo-bold')])
deck('마케터','퍼포먼스 마케터 덱','네이버·메타·구글 광고 관리자와 데이터랩, 캔바까지. UTM 꼬리표는 버튼으로 붙여요.',[
 url('네이버 광고','https://searchad.naver.com','ph-megaphone-bold'),url('메타 광고 관리자','https://adsmanager.facebook.com','ph-meta-logo-bold'),
 url('구글 애널리틱스','https://analytics.google.com','ph-chart-bar-bold'),url('구글 애즈','https://ads.google.com','ph-google-logo-bold'),
 url('네이버 데이터랩','https://datalab.naver.com','ph-trend-up-bold'),url('캔바','https://www.canva.com','ph-paint-brush-bold'),
 text('UTM 꼬리표','?utm_source=&utm_medium=&utm_campaign=','ph-link-bold'),EXCEL,CAP,CLIP,CALC,GCAL])
deck('쇼핑몰 운영자','스마트스토어·쿠팡 운영 덱','판매자 센터, 택배 조회, 고객 문의 답변 문구까지. 주문 많은 날 손이 훨씬 덜 가요.',[
 url('스마트스토어센터','https://sell.smartstore.naver.com','ph-storefront-bold'),url('쿠팡 윙','https://wing.coupang.com','ph-shopping-cart-bold'),
 url('택배 조회',nsearch('택배 조회'),'ph-truck-bold'),
 text('배송 안내','주문 감사합니다. 오늘 출고되어 1~2일 안에 받아 보실 수 있어요.','ph-package-bold'),
 text('지연 사과','배송이 늦어져 죄송합니다. 확인하는 대로 바로 다시 안내드릴게요.','ph-clock-countdown-bold'),
 text('교환·반품','교환·반품은 받으신 날부터 7일 안에 신청해 주시면 됩니다.','ph-arrows-clockwise-bold'),
 text('리뷰 감사','소중한 리뷰 감사합니다. 더 좋은 상품으로 보답할게요!','ph-heart-bold'),
 url('네이버 데이터랩','https://datalab.naver.com','ph-trend-up-bold'),EXCEL,CALC,CAP,LOCK])
deck('유튜버','유튜버·크리에이터 덱','유튜브 스튜디오, 썸네일 도구, 화면 녹화와 캡처. 업로드하는 날 쓰기 좋은 버튼들이에요.',[
 url('유튜브 스튜디오','https://studio.youtube.com','ph-youtube-logo-bold',C),url('캔바','https://www.canva.com','ph-paint-brush-bold'),
 url('미리캔버스','https://www.miricanvas.com','ph-image-square-bold'),key('화면 녹화','Win+Alt+R','ph-record-bold',C),
 key('방금 30초 저장','Win+Alt+G','ph-film-strip-bold',C),key('게임 바','Win+G','ph-game-controller-bold',K_),CAP,
 text('구독 부탁','영상이 도움이 되셨다면 구독과 좋아요 부탁드려요!','ph-thumbs-up-bold'),
 media('재생/정지','playpause','ph-play-pause-bold'),media('음소거','mute','ph-speaker-slash-bold'),key('파일 탐색기','Win+E','ph-folder-open-bold',Y),LOCK])
deck('사진작가','라이트룸 사진 셀렉 덱','라이트룸 클래식에서 사진 고르고 별점 주고 내보내기까지. 한 손으로 넘기면서 셀렉해요.',[
 key('그리드','G','ph-squares-four-bold',K_),key('크게 보기','E','ph-image-bold',K_),key('현상','D','ph-sliders-horizontal-bold',I),
 key('골라두기','P','ph-flag-bold',M),key('제외','X','ph-x-circle-bold',C),key('표시 지우기','U','ph-flag-banner-bold',Y),
 key('별 3개','3','ph-star-bold',Y),key('별 5개','5','ph-star-fill',Y),key('자르기','R','ph-crop-bold',I),
 key('전/후 비교','\\','ph-columns-bold',I),key('다음 사진','→','ph-arrow-right-bold',I),key('내보내기','Ctrl+Shift+E','ph-export-bold',C)])
deck('번역가','번역가 덱','번역기 세 곳과 사전, 맞춤법 검사, 워드 단어 수까지. 원문과 번역문 사이를 오가며 써요.',[
 PAPAGO,url('구글 번역','https://translate.google.com','ph-google-logo-bold'),url('DeepL','https://www.deepl.com/translator','ph-translate-bold'),
 url('네이버 영어사전','https://en.dict.naver.com','ph-book-open-bold'),STDICT,SPELL,WORD,key('단어 수 세기','Ctrl+Shift+G','ph-hash-bold',I),
 key('찾기','Ctrl+F','ph-magnifying-glass-bold',I),key('바꾸기','Ctrl+H','ph-swap-bold',I),CLIP,timer('집중 50분',3000)])
deck('작가·블로거','글쓰기 덱','블로그 바로가기, 맞춤법 검사와 국어사전, 글쓰기 집중 타이머. 문장 서식 단축키도 같이 넣었어요.',[
 url('네이버 블로그','https://blog.naver.com','ph-article-bold'),url('브런치','https://brunch.co.kr','ph-pen-nib-bold'),SPELL,STDICT,
 key('굵게','Ctrl+B','ph-text-b-bold',I),key('기울임','Ctrl+I','ph-text-italic-bold',I),key('링크','Ctrl+K','ph-link-bold',I),
 key('저장','Ctrl+S','ph-floppy-disk-bold',I),timer('집중 50분',3000),NOTE,CAP,media('재생/정지','playpause','ph-play-pause-bold')])
deck('공무원','공무원 한글 문서 덱','한글(HWP)에서 많이 쓰는 글자 모양·문단 모양·쪽 나누기와 정부 사이트 바로가기.',[
 key('글자 모양','Alt+L','ph-text-aa-bold',I),key('문단 모양','Alt+T','ph-paragraph-bold',I),key('편집 용지','F7','ph-file-bold',I),
 key('쪽 나누기','Ctrl+Enter','ph-file-dashed-bold',I),key('문자표','Ctrl+F10','ph-asterisk-bold',I),key('한글 저장','Alt+S','ph-floppy-disk-bold',Y),
 key('한글 인쇄','Alt+P','ph-printer-bold',K_),url('정부24','https://www.gov.kr','ph-buildings-bold'),LAW,
 url('나라장터','https://www.g2b.go.kr','ph-handshake-bold'),text('공문 붙임','붙임  1부.  끝.','ph-paperclip-bold'),LOCK])
deck('부동산 중개사','부동산 중개 덱','실거래가, 등기, 토지이용계획 조회를 버튼 하나로. 손님 문의에 쓰는 답장 문구도 넣었어요.',[
 url('실거래가','https://rt.molit.go.kr','ph-chart-line-bold'),url('인터넷등기소','https://www.iros.go.kr','ph-house-line-bold'),
 url('토지이음','https://www.eum.go.kr','ph-map-trifold-bold'),url('네이버 부동산','https://land.naver.com','ph-buildings-bold'),
 url('카카오맵','https://map.kakao.com','ph-map-pin-bold'),url('정부24','https://www.gov.kr','ph-identification-badge-bold'),
 text('방문 예약','문의 주셔서 감사합니다. 편하신 날짜와 시간을 알려 주시면 방문 일정 잡아 드릴게요.','ph-calendar-plus-bold'),
 text('매물 안내','말씀하신 조건에 맞는 매물 정리해서 곧 보내 드리겠습니다.','ph-house-bold'),CALC,CAP,GCAL,LOCK])
deck('보험설계사','보험설계사 덱','보험 비교·조회 사이트와 고객 안내 문구, 일정까지. 상담 전후로 자주 쓰는 것들이에요.',[
 url('보험다모아','https://e-insmarket.or.kr','ph-umbrella-bold'),url('내보험찾아줌','https://cont.insure.or.kr','ph-magnifying-glass-bold'),
 url('금융감독원','https://www.fss.or.kr','ph-shield-check-bold'),GCAL,
 text('상담 감사','오늘 시간 내주셔서 감사합니다. 말씀 나눈 내용 정리해서 보내 드릴게요.','ph-handshake-bold'),
 text('서류 요청','청구에 필요한 서류는 진단서와 영수증이에요. 사진으로 보내 주셔도 됩니다.','ph-files-bold'),
 text('생일 축하','생일 진심으로 축하드려요! 건강하고 행복한 한 해 보내세요.','ph-cake-bold'),
 CALC,EXCEL,CAP,LOCK,CLIP])
deck('영업직','외근 영업 덱','지도, 일정, 회의 마이크, 자주 보내는 메일 문구. 노트북 하나로 다니는 영업에 맞췄어요.',[
 url('카카오맵','https://map.kakao.com','ph-map-pin-bold'),url('네이버 지도','https://map.naver.com','ph-navigation-arrow-bold'),GCAL,
 url('리멤버','https://rememberapp.co.kr','ph-address-book-bold'),
 text('미팅 감사','오늘 미팅 감사했습니다. 말씀드린 자료는 오늘 안에 보내 드리겠습니다.','ph-envelope-open-bold'),
 text('일정 확인','다음 미팅 일정 확인 부탁드립니다. 편하신 시간 알려 주세요.','ph-calendar-check-bold'),
 PPT,EXCEL,MUTEZ,key('팀즈 마이크','Ctrl+Shift+M','ph-microphone-slash-bold',C),CALC,LOCK])
deck('인사 담당','인사·채용 덱','채용 사이트와 고용노동부, 4대보험, 면접 안내 문구까지. 채용 시즌에 특히 편해요.',[
 url('사람인','https://www.saramin.co.kr','ph-user-list-bold'),url('잡코리아','https://www.jobkorea.co.kr','ph-briefcase-bold'),
 url('원티드','https://www.wanted.co.kr','ph-user-plus-bold'),url('고용노동부','https://www.moel.go.kr','ph-buildings-bold'),
 url('4대보험 정보연계센터','https://www.4insure.or.kr','ph-shield-bold'),
 text('면접 안내','서류 전형에 합격하셨습니다. 면접 가능한 일정을 알려 주세요.','ph-calendar-plus-bold'),
 text('불합격 안내','지원해 주셔서 감사합니다. 아쉽게도 이번에는 함께하지 못하게 되었습니다.','ph-envelope-simple-bold'),
 EXCEL,GCAL,CAP,CALC,LOCK])
deck('고객상담원','고객 상담 덱','자주 쓰는 응대 문구 여섯 개와 통화 시간 재는 스톱워치. 채팅 상담할 때 바로 붙여 넣어요.',[
 text('첫 인사','안녕하세요, 고객님. 무엇을 도와드릴까요?','ph-hand-waving-bold'),
 text('확인 중','확인해 보고 바로 안내드릴게요. 잠시만 기다려 주세요.','ph-hourglass-bold'),
 text('처리 완료','요청하신 내용 처리됐습니다. 확인 부탁드려요.','ph-check-circle-bold'),
 text('사과','불편을 드려 정말 죄송합니다.','ph-smiley-sad-bold'),
 text('추가 문의','더 궁금하신 점 있으시면 편하게 말씀해 주세요.','ph-chat-circle-dots-bold'),
 text('마무리','이용해 주셔서 감사합니다. 좋은 하루 보내세요!','ph-heart-bold'),
 sw('통화 시간'),CAP,CLIP,media('음소거','mute','ph-speaker-slash-bold'),CLOCK,LOCK])
deck('카페·식당 사장','카페·식당 사장님 덱','배달 앱 사장님 사이트, 조리 타이머, 매장 음악. 카운터 PC에 띄워 두면 편해요.',[
 url('배민 사장님','https://ceo.baemin.com','ph-moped-bold'),url('쿠팡이츠 스토어','https://store.coupangeats.com','ph-storefront-bold'),
 url('스마트플레이스','https://new.smartplace.naver.com','ph-map-pin-bold'),timer('타이머 3분',180),timer('타이머 5분',300),
 timer('타이머 10분',600),media('음악 재생/정지','playpause','ph-music-notes-bold'),media('다음 곡','next','ph-skip-forward-bold'),
 media('볼륨 +','volup','ph-speaker-high-bold'),media('볼륨 −','voldown','ph-speaker-low-bold'),CALC,CLOCK])
deck('주식 투자자','투자 정보 확인 덱','공시, 시세, 지수, 거래소 통계를 한 번에 열어요. 주문 버튼은 넣지 않았어요. 정보 확인용이에요.',[
 url('전자공시 DART','https://dart.fss.or.kr','ph-file-text-bold'),url('네이버 증권','https://finance.naver.com','ph-chart-line-up-bold'),
 url('KRX 정보데이터','https://data.krx.co.kr','ph-chart-bar-bold'),url('인베스팅','https://kr.investing.com','ph-globe-bold'),
 url('한국은행 경제통계','https://ecos.bok.or.kr','ph-bank-bold'),url('환율',nsearch('환율'),'ph-currency-krw-bold'),
 CLOCK,CALC,EXCEL,CAP,NOTE,LOCK])
deck('게임 스트리머','게임 방송 덱','녹화, 방금 장면 저장, 스크린샷, 방송 플랫폼 바로가기. 게임 중에 폰으로 눌러요.',[
 key('녹화 시작/정지','Win+Alt+R','ph-record-bold',C),key('방금 30초 저장','Win+Alt+G','ph-film-strip-bold',C),
 key('게임 스크린샷','Win+Alt+PrtSc','ph-camera-bold',I),key('게임 바','Win+G','ph-game-controller-bold',K_),
 url('치지직','https://chzzk.naver.com','ph-broadcast-bold'),url('SOOP','https://www.sooplive.co.kr','ph-monitor-play-bold'),
 url('트위치','https://www.twitch.tv','ph-twitch-logo-bold'),url('디스코드','https://discord.com/app','ph-discord-logo-bold'),
 media('음소거','mute','ph-speaker-slash-bold'),media('볼륨 +','volup','ph-speaker-high-bold'),media('볼륨 −','voldown','ph-speaker-low-bold'),
 text('방송 인사','어서 오세요! 오늘도 즐겜해요','ph-hand-waving-bold',P,True)])
deck('음악 프로듀서','에이블톤 라이브 작업 덱','트랙 추가, 자르기, 합치기, 루프, 녹음. 에이블톤 라이브 창이 앞에 있을 때 눌러요.',[
 key('재생/정지','Space','ph-play-pause-bold',C),key('녹음','F9','ph-record-bold',C),key('세션 ↔ 어레인지','Tab','ph-swap-bold',K_),
 key('오디오 트랙','Ctrl+T','ph-waveform-bold',I),key('MIDI 트랙','Ctrl+Shift+T','ph-piano-keys-bold',I),key('자르기','Ctrl+E','ph-scissors-bold',Y),
 key('합치기','Ctrl+J','ph-git-merge-bold',Y),key('복제','Ctrl+D','ph-copy-bold',Y),key('루프 지정','Ctrl+L','ph-repeat-bold',M),
 key('이름 바꾸기','Ctrl+R','ph-text-aa-bold',I),key('저장','Ctrl+S','ph-floppy-disk-bold',I),key('되돌리기','Ctrl+Z','ph-arrow-u-up-left-bold',K_)])
deck('건축·인테리어','오토캐드 명령어 덱','선, 원, 자르기, 간격 띄우기, 치수까지 명령어를 버튼으로 입력해요. 오토캐드 창이 앞에 있을 때 눌러요.',[
 text('선','LINE','ph-line-segment-bold',I,True),text('원','CIRCLE','ph-circle-bold',I,True),text('사각형','RECTANG','ph-rectangle-bold',I,True),
 text('자르기','TRIM','ph-scissors-bold',Y,True),text('간격 띄우기','OFFSET','ph-arrows-out-line-horizontal-bold',Y,True),
 text('복사','COPY','ph-copy-bold',Y,True),text('이동','MOVE','ph-arrows-out-cardinal-bold',Y,True),text('대칭','MIRROR','ph-flip-horizontal-bold',Y,True),
 text('선형 치수','DIMLINEAR','ph-ruler-bold',M,True),text('레이어','LAYER','ph-stack-bold',M,True),
 key('취소','Esc','ph-x-bold',K_),key('되돌리기','Ctrl+Z','ph-arrow-u-up-left-bold',K_)])
deck('강사·발표자','발표·강의 리모컨 덱','파워포인트 발표를 폰으로 넘기고, 펜으로 표시하고, 남은 시간을 재요. 무선 리모컨 대신 쓰기 좋아요.',[
 key('처음부터','F5','ph-presentation-chart-bold',C),key('현재부터','Shift+F5','ph-presentation-bold',C),
 key('다음','→','ph-arrow-right-bold',I),key('이전','←','ph-arrow-left-bold',I),key('검은 화면','B','ph-moon-bold',K_),key('흰 화면','W','ph-sun-bold',Y),
 key('펜','Ctrl+P','ph-pen-bold',Y),key('화살표로','Ctrl+A','ph-cursor-bold',Y),key('잉크 지우기','E','ph-eraser-bold',Y),
 timer('발표 10분',600),timer('질문 5분',300),key('발표 끝내기','Esc','ph-x-bold',K_)])
deck('연구원·대학원생','논문 작업 덱','논문 검색 사이트 네 곳과 워드 각주·미주, 번역, 집중 타이머. 논문 쓰는 시즌에 딱이에요.',[
 url('구글 스칼라','https://scholar.google.com','ph-graduation-cap-bold'),url('RISS','https://www.riss.kr','ph-books-bold'),
 url('DBpia','https://www.dbpia.co.kr','ph-book-bookmark-bold'),url('KCI','https://www.kci.go.kr','ph-article-bold'),
 WORD,key('각주 넣기','Ctrl+Alt+F','ph-text-superscript-bold',I),key('미주 넣기','Ctrl+Alt+D','ph-list-numbers-bold',I),
 key('단어 수 세기','Ctrl+Shift+G','ph-hash-bold',I),PAPAGO,timer('집중 50분',3000),CAP,CLIP])
deck('1인 사업자','1인 사업자·프리랜서 덱','홈택스, 일감 플랫폼, 견적과 입금 안내 문구, 일정. 혼자 다 챙겨야 하는 분들을 위한 덱이에요.',[
 HOMETAX,url('크몽','https://kmong.com','ph-briefcase-bold'),url('숨고','https://soomgo.com','ph-users-three-bold'),
 url('노션','https://www.notion.so','ph-notion-logo-bold'),GCAL,
 text('견적 안내','문의 감사합니다. 작업 범위 확인 후 오늘 안에 견적서 보내 드릴게요.','ph-receipt-bold'),
 text('입금 확인','입금 확인했습니다. 바로 작업 시작할게요. 감사합니다!','ph-check-circle-bold'),
 text('완료 안내','작업 마무리해서 보내 드렸습니다. 확인 부탁드려요.','ph-paper-plane-tilt-bold'),
 CALC,EXCEL,CAP,LOCK])
assert len(D)==30, len(D)
icons=set(x['name'] for x in json.load(open('../../../hitdeck/src/HitDeck/Assets/Icons/icons.json')))
bad=[(d['job'],b['Title'],b['Icon']) for d in D for b in d['btns'] if b['Icon'] not in icons]
print('bad icons',bad)
json.dump(D,open('jobs-ko.json','w'),ensure_ascii=False)
print(len(D), sum(len(d['btns']) for d in D), [len(d['btns']) for d in D])
