#!/bin/bash
# 실패 주입 시험: 복사본에서 한 곳을 깨뜨리고 스크립트가 멈추며 파일을 모두 되돌리는지
# 쓰는 법: bash tools/launch/tests/fail_inject.sh <출시 전 상태 사본 폴더, .git 없이>
S=$(cd "$(dirname "$0")/.." && pwd); R=/tmp/fi; SRC="${1:?사본 폴더}"
run(){ cd /tmp; rm -rf $R && cp -r "$SRC" $R && cp $S/*.py $R/tools/launch/ && cd $R && git init -q && git add -A && git -c user.name=x -c user.email=x@x commit -qm base; }
brk(){ git -c user.name=x -c user.email=x@x commit -qam broke; }
res(){ echo "  → 바뀐 파일 $(git status --short | wc -l)개"; }
echo "## 1 store_soon --launch, ja/security.html 문장 깨뜨림"; run; sed -i 's/PCソフトにはまだコード署名がありません。/PCソフト署名なし/' ja/security.html; brk; python3 -I tools/launch/store_soon.py --launch 2>&1 | tail -2; res
echo "## 2 store_soon --launch, en/security.html 문장 깨뜨림 (tester.html은 이제 통째 바꿔서 문장 대조 없음)"; run; sed -i "s/The PC program isn't code-signed yet./The PC app is not signed./" en/security.html; brk; python3 -I tools/launch/store_soon.py --launch 2>&1 | tail -2; res
echo "## 3 notice_dates, notice.json 본문 깨뜨림"; run; sed -i 's/만 14세 미만·미성년자 결제 조항은/만14세 조항은/' notice.json; brk; python3 -I tools/launch/notice_dates.py 2026-12-21 2>&1 | tail -1; res
echo "## 4 notice_dates, terms.html 깨뜨림"; run; sed -i "s/'만 14세 미만·미성년자 결제' 조항은 /'만14세' 조항은 /" terms.html; brk; python3 -I tools/launch/notice_dates.py 2026-12-21 2>&1 | tail -1; res
echo "## 5 launch.py, terms.html 사업자번호 없앰(검사 단계)"; run; python3 - <<'P'
import re;s=open('terms.html',encoding='utf-8').read();s=re.sub(r'843-14-03395','000',s);open('terms.html','w',encoding='utf-8').write(s)
P
brk; python3 -I tools/launch/launch.py --tongsin "제2026-인천검단-0744호" 2>&1 | tail -1; res
echo "## 6 launch.py, ads.json 망가뜨림(쓰는 도중 실패)"; run; echo '{broken' > ads.json; brk; python3 -I tools/launch/launch.py --tongsin "제2026-인천검단-0744호" 2>&1 | grep -v "^  \|^Traceback\|^    " | tail -2; res
echo "## 7 정상 세 개 연속 두 번 → 두 번째는 변화 없음"; run; for i in 1 2; do python3 -I tools/launch/notice_dates.py 2026-12-21 >/dev/null; python3 -I tools/launch/launch.py --tongsin "제2026-인천검단-0744호" --android-public >/dev/null; python3 -I tools/launch/store_soon.py --launch >/dev/null; [ $i = 1 ] && { git add -A; git -c user.name=x -c user.email=x@x commit -qm one; }; done; res
echo "## 8 git checkout -- . 로 깨끗이"; run; python3 -I tools/launch/store_soon.py --launch >/dev/null; git checkout -q -- .; res
