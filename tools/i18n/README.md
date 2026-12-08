# 홈페이지 다국어 (v0.13.0)

한국어 페이지(index·gallery·icons)가 원본이고, `en/`·`ja/`는 여기 도구로 만들어요.

1. 한국어 페이지를 고친다
2. `python3 tools/i18n/extract.py index.html gallery.html icons.html` → 새 문장이 있으면 `keys.json`에 추가됨
3. 새 문장의 영어·일본어를 `tr_site.py`에 같은 순서로 추가
4. `python3 tools/i18n/build.py .` → `en/`, `ja/` 다시 생성 (버전·용량은 자동으로 맞춰짐)

`connect.html`은 페이지 안에서 폰 언어에 맞춰 바뀌어요. 개인정보처리방침은 한국어만 둬요.

## v0.23.2부터: sync.py (문장으로 짝 맞추기)

페이지를 크게 고쳤을 때는 위 2~3번 대신 이렇게 해요.

1. 한국어 페이지를 고친다
2. `python3 tools/i18n/sync.py` → 번역이 없는 문장 목록이 나옴
3. 그 문장의 영어·일본어를 `tools/i18n/new_tr.json`에 추가 (`{"한국어 문장": ["English", "日本語"]}`)
4. `python3 tools/i18n/sync.py --write` → `keys.json`·`tr_site.py`를 지금 페이지 순서로 다시 씀
5. `HD_SIZE_MB=82 python3 tools/i18n/build.py .`

글자와 아이콘이 한 줄에 섞이는 곳은, 글자를 따로 `<span>`에 넣고 아이콘은 `<picture>`로 감싸면 문장만 깔끔하게 뽑혀요.
