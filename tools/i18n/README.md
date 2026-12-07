# 홈페이지 다국어 (v0.13.0)

한국어 페이지(index·gallery·icons)가 원본이고, `en/`·`ja/`는 여기 도구로 만들어요.

1. 한국어 페이지를 고친다
2. `python3 tools/i18n/extract.py index.html gallery.html icons.html` → 새 문장이 있으면 `keys.json`에 추가됨
3. 새 문장의 영어·일본어를 `tr_site.py`에 같은 순서로 추가
4. `python3 tools/i18n/build.py .` → `en/`, `ja/` 다시 생성 (버전·용량은 자동으로 맞춰짐)

`connect.html`은 페이지 안에서 폰 언어에 맞춰 바뀌어요. 개인정보처리방침은 한국어만 둬요.
