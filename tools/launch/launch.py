#!/usr/bin/env python3
"""출시 날 스위치 — 한 번 실행하면 홈페이지 쪽 '출시 날 할 일'이 한꺼번에 끝난다.

  python3 tools/launch/launch.py --tongsin "2026-서울강남-01234"            # 지금 바로 Pro 개방 종료
  python3 tools/launch/launch.py --tongsin "..." --until 2026-12-20T00:00   # 그 시각에 자동으로 종료
  python3 tools/launch/launch.py --check                                   # 바꾸지 않고 현재 상태만 확인

하는 일
  1) plans.json : 테스트 기간 'Pro 전체 개방'을 끈다 (--until 이면 그 시각에 PC 앱들이 알아서 끈다)
  2) terms.html : 통신판매업 신고번호를 채운다 (사업자등록번호는 이미 들어 있음)
  3) ads.json   : 테스트 기간 광고 문구(PC 배너·갤러리 배너)를 출시 문구로 바꾼다 (피클 PK-026)
  4) --android-public : 구글 플레이 정식 공개 날 함께 주면 plans.json android_public=true(홈페이지 안드로이드 버튼 → 플레이),
                        ads.json android.test_mode=false(실제 광고). 플레이 공개 전에는 주지 마세요.
  5) 마이크로소프트 스토어 공개 날은 이 파일 대신 python3 tools/launch/store_soon.py --launch
     (exe 링크 24곳 → 스토어 버튼 + store_live=true까지 한 번에, 12/18 리허설 통과).
     --store-live는 store_live 값만 켬 — 버튼 글자는 안 바뀌므로 단독으로 쓰지 않음
그다음 main·gh-pages에 올리면 끝 (올리는 일은 평소 배포 순서 그대로).
"""
import argparse, json, re, sys, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]
PLANS, TERMS, ADS, MKT = ROOT / "plans.json", ROOT / "terms.html", ROOT / "ads.json", ROOT / "marketing.json"
# 12/18 루피 결정: 홈페이지 광고 측정은 출시 날 켬 (그 전까지 marketing.json은 빈 값)
MARKETING_IDS = {"meta_pixel": "1638321467981444", "google_ads": "AW-18634720466", "google_ads_pc_label": "KsBdCNSpgc0dENKJ3bVF", "google_ads_play_label": "hHWcCM6pgc0dENKJ3bVF", "google_ads_store_label": "jed2CNGpgc0dENKJ3bVF"}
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
        "android_public": plans.get("android_public"),
        "store_live": plans.get("store_live"),
        "marketing_on": bool(json.loads(MKT.read_text(encoding="utf-8")).get("meta_pixel")),
        "ads_test_mode": json.loads(ADS.read_text(encoding="utf-8")).get("android", {}).get("test_mode"),
        "ads_beta_text": any(k in json.dumps({k2: v for k2, v in json.loads(ADS.read_text(encoding="utf-8")).items() if k2 != "_설명"} | {"android": {}}, ensure_ascii=False)
                             for k in ("테스트 기간", "준비 중", "test period", "Coming soon")),
    }


def launch_marketing():
    m = json.loads(MKT.read_text(encoding="utf-8"))
    m.update(MARKETING_IDS)
    MKT.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def launch_ads(android_public):
    """PK-026: 테스트 기간 문구를 출시 문구로. android_public이면 실제 광고로."""
    ads = json.loads(ADS.read_text(encoding="utf-8"))
    for it in ads.get("pc", {}).get("items", []):
        if "준비 중" in it.get("title", "") or "테스트 기간" in it.get("text", ""):
            it["title"] = "스탠다드 · 프로 요금제"
            it["text"] = "스탠다드 버튼 160개, 프로는 무제한에 스마트폰으로 PC 화면 보기까지, 스마트폰 앱에서 구독할 수 있어요"
            # 12/18: PC v0.34부터 영어·일본어 화면은 _en·_ja를 씀 (없으면 그 언어엔 배너 없음)
            it["title_en"], it["text_en"] = "Standard · Pro plans", "Standard: 160 buttons. Pro: unlimited, and see your PC screen on your smartphone. Subscribe in the smartphone app"
            it["title_ja"], it["text_ja"] = "スタンダード・プロ", "スタンダードはボタン160個、プロは無制限でスマートフォンからPC画面も見られます。スマートフォンアプリで購読できます"
            it["href_en"], it["href_ja"] = "https://hitdeck.sinabroad.com/en/#pricing", "https://hitdeck.sinabroad.com/ja/#pricing"
    for it in ads.get("web", {}).get("slots", {}).get("gallery", []):
        if "테스트 기간" in it.get("text", ""):
            it["label"] = "요금"
            it["text"] = "출시 기념가 스탠다드 월 4,800원 · 프로 월 8,800원 (2027년 3월 31일까지), 연간은 10% 할인돼요"
            it["label_en"], it["text_en"] = "Plans", "Launch price until March 31, 2027: Standard ₩4,800 / month · Pro ₩8,800 / month, 10% off yearly"
            it["label_ja"], it["text_ja"] = "料金", "発売記念価格（2027年3月31日まで）スタンダード月額 ₩4,800・プロ月額 ₩8,800、年額は10%割引"
            it["title_en"], it["title_ja"] = "HitDeck Standard · Pro", "HitDeck スタンダード・プロ"
    if android_public:
        ads.setdefault("android", {})["test_mode"] = False
    ADS.write_text(json.dumps(ads, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tongsin", help="통신판매업 신고번호 (예: 2026-서울강남-01234)")
    ap.add_argument("--until", help="이 시각(한국 시간, 2026-12-20T00:00)에 Pro 개방을 자동으로 끝냄")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--android-public", action="store_true", help="구글 플레이 정식 공개 날에만")
    ap.add_argument("--store-live", action="store_true", help="마이크로소프트 스토어 공개 날에만")
    a = ap.parse_args()

    if a.check:
        print(json.dumps(status(), ensure_ascii=False, indent=1)); return
    if a.store_live:
        plans = json.loads(PLANS.read_text(encoding="utf-8"))
        plans["store_live"] = True
        PLANS.write_text(json.dumps(plans, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not a.tongsin:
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
    if a.android_public:
        plans["android_public"] = True
    PLANS.write_text(json.dumps(plans, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    launch_ads(a.android_public)
    launch_marketing()   # 12/18: 홈페이지 광고 측정 켜기

    terms = TERMS.read_text(encoding="utf-8")
    if PLACEHOLDER.search(terms):
        terms = PLACEHOLDER.sub("통신판매업 신고번호: " + a.tongsin.strip(), terms, count=1)
        TERMS.write_text(terms, encoding="utf-8")
    print(json.dumps(status(), ensure_ascii=False, indent=1))
    print("→ 이제 main·gh-pages에 올리고, 라이브에서 plans.json·terms.html을 확인하세요.")



# 12/19 뮤즈 S3: 중간에 멈추면 이 스크립트가 바꾼 파일을 모두 처음대로 되돌린다 (일부만 바뀐 채 남지 않게)
import os as _os
_SNAP = {}
def _snap(paths):
    for p in paths:
        p = str(p); _SNAP[p] = open(p, 'rb').read() if _os.path.exists(p) else None
def _restore():
    for p, b in _SNAP.items():
        if b is None:
            if _os.path.exists(p): _os.remove(p)
        else: open(p, 'wb').write(b)

if __name__ == "__main__":
    _snap([PLANS, ADS, MKT, TERMS])
    try:
        main()
    except BaseException as e:
        if isinstance(e, SystemExit) and not e.code: raise
        _restore(); print("멈춤 → 바꾼 파일을 모두 처음대로 되돌렸어요", file=sys.stderr); raise
