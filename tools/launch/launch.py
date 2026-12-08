#!/usr/bin/env python3
"""출시 날 스위치 — 한 번 실행하면 홈페이지 쪽 '출시 날 할 일'이 한꺼번에 끝난다.

  python3 tools/launch/launch.py --tongsin "2026-서울강남-01234"            # 지금 바로 Pro 개방 종료
  python3 tools/launch/launch.py --tongsin "..." --until 2026-12-20T00:00   # 그 시각에 자동으로 종료
  python3 tools/launch/launch.py --check                                   # 바꾸지 않고 현재 상태만 확인

하는 일
  1) plans.json : 테스트 기간 'Pro 전체 개방'을 끈다 (--until 이면 그 시각에 PC 앱들이 알아서 끈다)
  2) terms.html : 통신판매업 신고번호를 채운다 (사업자등록번호는 이미 들어 있음)
그다음 main·gh-pages에 올리면 끝 (올리는 일은 평소 배포 순서 그대로).
"""
import argparse, json, re, sys, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]
PLANS, TERMS = ROOT / "plans.json", ROOT / "terms.html"
PLACEHOLDER = re.compile(r'통신판매업 신고번호: <span style="color:#C2426E">\([^)]*\)</span>')
TONGSIN_OK = re.compile(r"^(제\s*)?\d{4}-[가-힣A-Za-z0-9]+-\d{3,6}\s*호?$")


def status():
    plans = json.loads(PLANS.read_text(encoding="utf-8"))
    terms = TERMS.read_text(encoding="utf-8")
    m = re.search(r"통신판매업 신고번호: ([^<·]+)<br>", terms)
    return {
        "pro_open": plans.get("pro_open"),
        "pro_open_until": plans.get("pro_open_until"),
        "terms_tongsin": "아직 비어 있음" if PLACEHOLDER.search(terms) else (m.group(1).strip() if m else "?"),
        "terms_bizno": bool(re.search(r"사업자등록번호: \d{3}-\d{2}-\d{5}", terms)),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tongsin", help="통신판매업 신고번호 (예: 2026-서울강남-01234)")
    ap.add_argument("--until", help="이 시각(한국 시간, 2026-12-20T00:00)에 Pro 개방을 자동으로 끝냄")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    if a.check:
        print(json.dumps(status(), ensure_ascii=False, indent=1)); return
    if not a.tongsin:
        sys.exit("통신판매업 신고번호가 필요해요:  --tongsin \"2026-서울강남-01234\"")
    if not TONGSIN_OK.match(a.tongsin.strip()):
        sys.exit("통신판매업 신고번호 모양이 이상해요 (예: 2026-서울강남-01234): " + a.tongsin)
    if not status()["terms_bizno"]:
        sys.exit("terms.html에 사업자등록번호가 없어요 — 먼저 채워 주세요.")

    plans = json.loads(PLANS.read_text(encoding="utf-8"))
    if a.until:
        when = datetime.datetime.fromisoformat(a.until)   # 모양이 틀리면 여기서 멈춘다
        plans["pro_open"] = True
        plans["pro_open_until"] = when.strftime("%Y-%m-%dT%H:%M:%S+09:00") if when.tzinfo is None else when.isoformat()
        plans["note"] = "정식 출시 — pro_open_until 시각부터 무료/Pro 구분이 적용됩니다."
    else:
        plans["pro_open"] = False
        plans.pop("pro_open_until", None)
        plans["note"] = "정식 출시 — 무료/Pro 구분이 적용됩니다."
    PLANS.write_text(json.dumps(plans, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    terms = TERMS.read_text(encoding="utf-8")
    if PLACEHOLDER.search(terms):
        terms = PLACEHOLDER.sub("통신판매업 신고번호: " + a.tongsin.strip(), terms, count=1)
        TERMS.write_text(terms, encoding="utf-8")
    print(json.dumps(status(), ensure_ascii=False, indent=1))
    print("→ 이제 main·gh-pages에 올리고, 라이브에서 plans.json·terms.html을 확인하세요.")


if __name__ == "__main__":
    main()
