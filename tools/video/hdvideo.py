# -*- coding: utf-8 -*-
"""히트덱 홈페이지 사용 영상·광고 영상 만들기 (돈 드는 도구 없이: 파이썬 PIL로 그리고 ffmpeg로 묶기).

  python3 tools/video/hdvideo.py list                       # 만들 수 있는 영상 이름
  python3 tools/video/hdvideo.py render use ko h OUT.mp4    # use | adA | adB | adC,  ko|en|ja,  h(1920x1080)|v(1080x1920)
  python3 tools/video/hdvideo.py frame use ko h 7.5 OUT.png # 한 장면만 그림으로 (검토용)

화면 모양은 실제 앱을 따라 그린다.
  - PC 프로그램: src/HitDeck/MainWindow.xaml, ButtonEditWindow.xaml, Services/ThemeService.cs (주간 테마 색)
  - 폰 패드: src/HitDeck/Services/PhonePadServer.cs 안의 패드 CSS (야간 색 --bg #111318, --tile #222630, --accent #4F5BFF,
             탭 밑줄, 4칸/3칸 격자, 원격 조작 화면의 트랙패드·키보드·PC 화면 탭)
  - 아이콘: 홈페이지 pad-icons/(앱과 같은 Phosphor 아이콘), 로고: logo.svg
글꼴: 한국어·영어 Pretendard(font/), 일본어 Noto Sans JP(OFL, HD_JP_FONT_DIR, 저장소에 넣지 않음).
  일본어 글꼴 받기: npm pack @expo-google-fonts/noto-sans-jp → 안의 NotoSansJP_400Regular.ttf·NotoSansJP_700Bold.ttf를
  한 폴더에 두고 HD_JP_FONT_DIR=그 폴더. 원본 영상(1920x1080·1080x1920)은 크니까 저장소에 넣지 않는다.
  홈페이지용(media/use-*.mp4)은 원본을 ffmpeg로 1280x720·720x1280, CRF 24로 줄인 것.
"""
import os, sys, math, subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from texts import T, URL  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
JP_DIR = os.environ.get("HD_JP_FONT_DIR", "/home/claude/wt/vidcache/fonts")
FPS = 30

# ── 색 (앱과 같은 값) ──
INK = (17, 19, 24)
ACC = (79, 91, 255)
SUB_L = (91, 96, 112)       # 주간 SubTextBrush
LINE_L = (227, 229, 235)
BG_L = (245, 246, 248)
TITLE_L = (236, 238, 242)
TILE_L = (240, 241, 244)
P_BG = (17, 19, 24)          # 패드 --bg
P_TILE = (34, 38, 48)        # --tile
P_BD = (46, 50, 60)          # --bd
P_SUB = (157, 163, 179)      # --sub
P_NM = (215, 218, 226)       # --nm
P_FG = (242, 243, 246)
GREEN = (46, 139, 87)        # .dot
RED = (194, 66, 110)


# ───────────────────────── 기본 도구 ─────────────────────────
@lru_cache(maxsize=None)
def font(lang, bold, px):
    px = max(4, int(round(px)))
    if lang == "ja":
        f = os.path.join(JP_DIR, "NotoSansJP_700Bold.ttf" if bold else "NotoSansJP_400Regular.ttf")
    else:
        f = os.path.join(ROOT, "font", "pretendard-b.ttf" if bold else "pretendard-r.ttf")
    return ImageFont.truetype(f, px)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def eout(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def seg(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else (1.0 if t >= b else 0.0)


def lerp(a, b, k):
    return a + (b - a) * k


def lerpc(c1, c2, k):
    return tuple(int(round(lerp(a, b, k))) for a, b in zip(c1, c2))


def rgba(c, a=1.0):
    return (c[0], c[1], c[2], int(round(255 * clamp(a))))


@lru_cache(maxsize=None)
def icon_src(name):
    p = os.path.join(ROOT, "pad-icons", "white", name + ".png")
    return Image.open(p).convert("RGBA")


@lru_cache(maxsize=4096)
def icon(name, px, color):
    src = icon_src(name).resize((px, px), Image.LANCZOS)
    a = src.getchannel("A")
    out = Image.new("RGBA", (px, px), color + (255,))
    out.putalpha(a)
    return out


@lru_cache(maxsize=None)
def logo(kind, h):
    """kind: light(검은 글자) | white(흰 글자) | mark(정사각 아이콘)"""
    import pymupdf as fitz  # PyMuPDF: svg → png
    if kind == "mark":
        im = Image.open(os.path.join(ROOT, "icon-192.png")).convert("RGBA")
        return im.resize((h, h), Image.LANCZOS)
    path = os.path.join(ROOT, "logo.svg" if kind == "light" else "logo-white.svg")
    doc = fitz.open(path)
    pg = doc[0]
    z = h / pg.rect.height * 2
    pm = pg.get_pixmap(matrix=fitz.Matrix(z, z), alpha=True)
    im = Image.frombytes("RGBA", (pm.width, pm.height), pm.samples)
    w = int(round(im.width * h / im.height))
    return im.resize((w, h), Image.LANCZOS)


def wrap(text, fnt, maxw, lang):
    """글자 폭에 맞춰 줄 나누기 (한·영은 띄어쓰기 기준, 일본어는 글자 기준)"""
    lines, cur = [], ""
    units = list(text) if lang == "ja" else text.split(" ")
    sep = "" if lang == "ja" else " "
    for u in units:
        cand = (cur + sep + u) if cur else u
        if fnt.getlength(cand) <= maxw or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = u
    if cur:
        lines.append(cur)
    return lines


class Cv:
    """논리 좌표 × s 배율로 그리는 화면 (2배로 그려 줄이면 가장자리가 부드럽다)"""

    def __init__(self, w, h, s, bg, lang):
        self.w, self.h, self.s, self.lang = w, h, s, lang
        self.im = Image.new("RGB", (int(w * s), int(h * s)), bg)
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def R(self, v):
        return int(round(v * self.s))

    def rr(self, x, y, w, h, r, fill=None, outline=None, width=1.0):
        if w <= 0 or h <= 0:
            return
        box = [self.R(x), self.R(y), self.R(x + w) - 1, self.R(y + h) - 1]
        self.d.rounded_rectangle(box, radius=max(0, self.R(r)), fill=fill, outline=outline,
                                 width=max(1, self.R(width)) if outline else 0)

    def rect(self, x, y, w, h, fill):
        self.d.rectangle([self.R(x), self.R(y), self.R(x + w) - 1, self.R(y + h) - 1], fill=fill)

    def el(self, cx, cy, r, fill=None, outline=None, width=1.0):
        self.d.ellipse([self.R(cx - r), self.R(cy - r), self.R(cx + r), self.R(cy + r)], fill=fill,
                       outline=outline, width=max(1, self.R(width)) if outline else 0)

    def ln(self, pts, fill, width=1.0):
        self.d.line([(self.R(a), self.R(b)) for a, b in pts], fill=fill, width=max(1, self.R(width)))

    def f(self, px, bold=False):
        return font(self.lang, bold, px * self.s)

    def tw(self, text, px, bold=False):
        return self.f(px, bold).getlength(text) / self.s

    def tx(self, x, y, text, px, fill, bold=False, anchor="la"):
        self.d.text((self.R(x), self.R(y)), text, font=self.f(px, bold), fill=fill, anchor=anchor)

    def ic(self, name, cx, cy, size, color, alpha=1.0):
        im = icon(name, self.R(size), tuple(color[:3]))
        if alpha < 1:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        self.im.paste(im, (self.R(cx) - im.width // 2, self.R(cy) - im.height // 2), im)

    def paste(self, im, x, y, alpha=1.0):
        if im.mode != "RGBA":
            im = im.convert("RGBA")
        if alpha < 1:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        self.im.paste(im, (self.R(x), self.R(y)), im)

    def xmark(self, cx, cy, size, color, width=1.6):
        h = size / 2
        self.ln([(cx - h, cy - h), (cx + h, cy + h)], color, width)
        self.ln([(cx - h, cy + h), (cx + h, cy - h)], color, width)

    def caret_down(self, cx, cy, size, color):
        h = size / 2
        self.d.polygon([(self.R(cx - h), self.R(cy - h / 2)), (self.R(cx + h), self.R(cy - h / 2)),
                        (self.R(cx), self.R(cy + h / 2))], fill=color)

    def cursor(self, x, y, k=1.0, alpha=1.0):
        p = [(2, 2), (2, 19.6), (6.7, 15.2), (10, 22.2), (13.3, 20.7), (10, 13.8), (16.6, 13.8)]
        pts = [(self.R(x + (a - 2) * k), self.R(y + (b - 2) * k)) for a, b in p]
        sh = [(a + self.R(1), b + self.R(1.5)) for a, b in pts]
        self.d.polygon(sh, fill=(0, 0, 0, int(70 * alpha)))
        self.d.polygon(pts, fill=(255, 255, 255, int(255 * alpha)), outline=(17, 19, 24, int(255 * alpha)),
                       width=max(1, self.R(1.4)))


def shadow(cv, x, y, w, h, r, a=0.10, blur=18, dy=8):
    """부드러운 그림자 (작은 그림을 흐리게 해서 붙임)"""
    pad = blur * 2
    sm = Image.new("L", (int((w + pad * 2) / 2), int((h + pad * 2) / 2)), 0)
    dd = ImageDraw.Draw(sm)
    dd.rounded_rectangle([pad / 2, pad / 2, (pad + w) / 2, (pad + h) / 2], radius=r / 2, fill=int(255 * a))
    sm = sm.filter(ImageFilter.GaussianBlur(blur / 4))
    sm = sm.resize((cv.R(w + pad * 2), cv.R(h + pad * 2)), Image.BILINEAR)
    blk = Image.new("RGBA", sm.size, (16, 20, 40, 255))
    blk.putalpha(sm)
    cv.im.paste(blk, (cv.R(x - pad), cv.R(y - pad + dy)), blk)


# ───────────────────────── 덱 (버튼 목록) ─────────────────────────
# (이름 키, 아이콘, 색) — 색: acc=강조색, ink=짙은 색, None=기본 칸
DECK = [
    ("b_hello", "chat", "acc"), ("b_shot", "camera", "ink"), ("b_calc", "calculator", None),
    ("b_date", "calendar", None), ("b_order", "table", "acc"), ("b_copy", "copy", None),
    ("b_paste", "paste", None), ("b_memo", "note", None), ("b_down", "download", None),
    ("b_play", "play", None), ("b_lock", "lock", None), ("b_ship", "ph-truck-bold", "acc"),
]
IDX = {k: i for i, (k, _, _) in enumerate(DECK)}


def tile_colors(kind, dark):
    if kind == "acc":
        return ACC, (255, 255, 255), (255, 255, 255)
    if kind == "ink":
        return ((46, 50, 60) if dark else (42, 47, 58)), (255, 255, 255), (255, 255, 255)
    if dark:
        return P_TILE, (242, 243, 246), P_NM
    return TILE_L, INK, INK


# ───────────────────────── PC 화면 (논리 1152×720) ─────────────────────────
PCW, PCH = 1152, 720


def wallpaper(cv):
    top, bot = (226, 231, 241), (240, 242, 247)
    for i in range(0, cv.im.height, 4):
        c = lerpc(top, bot, i / cv.im.height)
        cv.d.rectangle([0, i, cv.im.width, i + 4], fill=c)
    # 은은한 둥근 모양 (어두운 그라데이션 없이)
    cv.el(980, 120, 260, fill=(255, 255, 255, 60))
    cv.el(140, 640, 300, fill=(255, 255, 255, 50))


def taskbar(cv, L, active=None):
    y = PCH - 44
    cv.rect(0, y, PCW, 44, (243, 244, 247))
    cv.rect(0, y, PCW, 1, (214, 218, 226))
    names = ["start", "ph-magnifying-glass-bold", "folder", "globe", "hitdeck"]
    x0 = PCW / 2 - len(names) * 40 / 2
    for i, n in enumerate(names):
        cx, cy = x0 + i * 40 + 20, y + 22
        if active == n:
            cv.rr(cx - 17, cy - 17, 34, 34, 6, fill=(255, 255, 255, 200))
            cv.rr(cx - 6, y + 39, 12, 3, 1.5, fill=ACC)
        if n == "start":
            for a in (0, 1):
                for b in (0, 1):
                    cv.rr(cx - 9 + a * 10, cy - 9 + b * 10, 8, 8, 1.5, fill=(0, 120, 212))
        elif n == "hitdeck":
            cv.paste(logo("mark", cv.R(22)), cx - 11, cy - 11)
        else:
            col = (232, 178, 60) if n == "folder" else (60, 110, 200) if n == "globe" else (70, 74, 86)
            cv.ic(n if n != "ph-magnifying-glass-bold" else "search", cx, cy, 20, col)
    cv.tx(PCW - 16, y + 15, "14:32", 11, (40, 44, 54), anchor="ra")
    cv.tx(PCW - 16, y + 30, "2026-12-22", 10, (90, 96, 110), anchor="ra")


def win_frame(cv, x, y, w, h, title, L, dot=ACC, alpha=1.0, title_px=13):
    shadow(cv, x, y, w, h, 10, a=0.16 * alpha, blur=22, dy=10)
    cv.rr(x, y, w, h, 10, fill=(255, 255, 255, int(255 * alpha)), outline=(214, 218, 226, int(255 * alpha)))
    cv.el(x + 18, y + 20, 5, fill=rgba(dot, alpha))
    cv.tx(x + 30, y + 13, title, title_px, rgba(INK, alpha), bold=True)
    for i in range(3):
        cv.el(x + w - 46 + i * 12, y + 20, 2.2, fill=(160, 165, 178, int(255 * alpha)))
    cv.rect(x + 1, y + 39, w - 2, 1, (234, 236, 241, int(255 * alpha)))


def chat_window(cv, L, st, x=56, y=34, w=720, h=610):
    t = T[L]
    win_frame(cv, x, y, w, h, t["chat_head"], L, title_px=16)
    yy = y + 64
    fnt = cv.f(19)
    for who, text, k in st.get("msgs", []):
        if k <= 0:
            continue
        maxw = w * 0.62
        lines = wrap(text, fnt, maxw * cv.s, L)
        bw = max(fnt.getlength(s) for s in lines) / cv.s + 28
        bh = len(lines) * 27 + 22
        a = eout(k)
        oy = (1 - a) * 10
        if who == "c":
            bx = x + 20
            cv.rr(bx, yy + oy, bw, bh, 12, fill=(244, 245, 248, int(255 * a)), outline=(226, 229, 236, int(255 * a)))
            col = rgba(INK, a)
        else:
            bx = x + w - 20 - bw
            cv.rr(bx, yy + oy, bw, bh, 12, fill=rgba(ACC, a))
            col = (255, 255, 255, int(255 * a))
        for i, s in enumerate(lines):
            cv.tx(bx + 14, yy + oy + 10 + i * 27, s, 19, col)
        yy += bh + 14
    # 입력칸
    iy = y + h - 64
    cv.rr(x + 16, iy, w - 32, 48, 10, fill=(255, 255, 255), outline=(222, 225, 232))
    typed = st.get("typed", "")
    if typed:
        lines = wrap(typed, fnt, (w - 110) * cv.s, L)
        s = lines[-1]
        cv.tx(x + 30, iy + 24, s, 19, INK, anchor="lm")
        if st.get("caret", True):
            cx = x + 30 + cv.tw(s, 19) + 2
            cv.rect(cx, iy + 12, 1.8, 24, INK)
    cv.rr(x + w - 62, iy + 7, 38, 34, 8, fill=ACC)
    cv.ic("ph-arrow-right-bold", x + w - 43, iy + 24, 18, (255, 255, 255))


def calc_window(cv, L, k, x=810, y=80, w=300, h=440):
    if k <= 0:
        return
    a = eout(k)
    s = 0.94 + 0.06 * a
    cw, ch = w * s, h * s
    cx, cy = x + (w - cw) / 2, y + (h - ch) / 2
    t = T[L]
    win_frame(cv, cx, cy, cw, ch, t["calc"], L, dot=(70, 74, 86), alpha=a)
    cv.tx(cx + cw - 22, cy + 66, "0", 40, rgba(INK, a), anchor="ra")
    keys = ["%", "CE", "C", "÷", "7", "8", "9", "×", "4", "5", "6", "-", "1", "2", "3", "+", "±", "0", ".", "="]
    gx, gy = cx + 12, cy + 130
    kw, kh = (cw - 24 - 9) / 4, (ch - 142 - 12) / 5
    for i, kk in enumerate(keys):
        r, c = divmod(i, 4)
        fill = ACC if kk == "=" else (246, 247, 250) if kk.isdigit() or kk in ".±" else (236, 238, 243)
        cv.rr(gx + c * (kw + 3), gy + r * (kh + 3), kw, kh, 6, fill=rgba(fill, a))
        cv.tx(gx + c * (kw + 3) + kw / 2, gy + r * (kh + 3) + kh / 2, kk, 15,
              (255, 255, 255, int(255 * a)) if kk == "=" else rgba(INK, a), anchor="mm")


def sheet_window(cv, L, st, x=330, y=70, w=740, h=480, alpha=1.0):
    t = T[L]
    win_frame(cv, x, y, w, h, t["sheet"], L, dot=(33, 150, 83), alpha=alpha, title_px=16)
    cols = [0.24, 0.32, 0.16, 0.28]
    tx0, ty0 = x + 54, y + 56
    tw_ = w - 74
    rh = 46
    cv.rect(tx0, ty0, tw_, rh, rgba((246, 247, 250), alpha))
    xx = tx0
    for c, cn in zip(cols, t["cols"]):
        cv.tx(xx + c * tw_ / 2, ty0 + rh / 2, cn, 17, rgba(SUB_L, alpha), bold=True, anchor="mm")
        xx += c * tw_
    rows = list(t["rows"])
    if st.get("date3"):
        rows = rows + [[st["date3"], "", "", ""]]
    for r in range(int((h - 56 - rh) // rh)):
        ry = ty0 + rh * (r + 1)
        cv.tx(x + 32, ry + rh / 2, str(r + 1), 15, rgba(SUB_L, alpha), anchor="mm")
        cv.rect(x + 14, ry, w - 28, 1, rgba((236, 238, 242), alpha))
        if r < len(rows):
            xx = tx0
            for c, val in zip(cols, rows[r]):
                cv.tx(xx + 12, ry + rh / 2, val, 18, rgba(INK, alpha), anchor="lm")
                xx += c * tw_
    xx = tx0
    for c in cols[:-1]:
        xx += c * tw_
        cv.rect(xx, ty0, 1, h - 70, rgba((236, 238, 242), alpha))
    sel = st.get("sel")
    if sel is not None:
        r, c = sel
        sx = tx0 + sum(cols[:c]) * tw_
        cv.rr(sx, ty0 + rh * (r + 1), cols[c] * tw_, rh, 2, outline=rgba(ACC, alpha), width=2.2)


def snip_overlay(cv, L, k):
    if k <= 0:
        return
    a = ease(k)
    cv.rect(0, 0, PCW, PCH, (20, 24, 36, int(110 * a)))
    bw, bh = 250, 48
    bx, by = PCW / 2 - bw / 2, 18 + (1 - a) * -20
    cv.rr(bx, by, bw, bh, 10, fill=(250, 250, 252, int(255 * a)), outline=(214, 218, 226, int(255 * a)))
    ics = ["ph-selection-bold", "ph-square-bold", "ph-app-window-bold", "monitor"]
    for i, n in enumerate(ics):
        cx = bx + 30 + i * 46
        if i == 0:
            cv.rr(cx - 17, by + 7, 34, 34, 7, fill=(225, 229, 245, int(255 * a)))
        try:
            cv.ic(n, cx, by + 24, 20, (50, 56, 70), a)
        except FileNotFoundError:
            cv.ic("crop", cx, by + 24, 20, (50, 56, 70), a)
    cv.ln([(bx + 205, by + 14), (bx + 205, by + 34)], (214, 218, 226, int(255 * a)), 1)
    cv.xmark(bx + 228, by + 24, 11, rgba(INK, a), 1.6)


# ── 히트덱 PC 프로그램 창 (주간 테마) ──
HW = dict(x=34, y=20, w=1084, h=640)


def hd_tile(cv, x, y, sz, key, ico, kind, L, dark=False, alpha=1.0, press=0.0, fs=1.0):
    bg, icol, tcol = tile_colors(kind, dark)
    s = 1 - 0.08 * press
    w = sz * s
    ox, oy = x + (sz - w) / 2, y + (sz - w) / 2
    r = sz * (0.24 if dark else 0.15)
    bd = lerpc(P_BD if dark else LINE_L, ACC, press)
    cv.rr(ox, oy, w, w, r * s, fill=rgba(bg, alpha), outline=rgba(bd if kind is None or press > 0 else bg, alpha),
          width=1.2 if press <= 0 else 2.2)
    name = T[L][key]
    isz = w * (0.40 if dark else 0.34)
    px = w * (0.105 if dark else 0.12) * fs
    lines = wrap(name, cv.f(px, True), (w * 0.9) * cv.s, L)[:2]
    th = len(lines) * px * 1.2
    total = isz + px * 0.5 + th
    top = oy + (w - total) / 2
    cv.ic(ico, ox + w / 2, top + isz / 2, isz, icol, alpha)
    for i, s_ in enumerate(lines):
        cv.tx(ox + w / 2, top + isz + px * 0.5 + i * px * 1.2, s_, px, rgba(tcol, alpha), bold=True, anchor="ma")


def hitdeck_window(cv, L, st):
    t = T[L]
    x, y, w, h = HW["x"], HW["y"], HW["w"], HW["h"]
    shadow(cv, x, y, w, h, 10, a=0.18, blur=26, dy=12)
    cv.rr(x, y, w, h, 10, fill=BG_L, outline=(208, 212, 222))
    # 제목 줄
    cv.rr(x, y, w, 52, 10, fill=TITLE_L)
    cv.rect(x, y + 30, w, 22, TITLE_L)
    cv.rect(x, y + 52, w, 1, LINE_L)
    lg = logo("light", cv.R(26))
    cv.paste(lg, x + 16, y + 13)
    vx = x + 16 + lg.width / cv.s + 9
    vw = cv.tw("v0.32.0", 10) + 18
    cv.rr(vx, y + 16, vw, 20, 10, fill=TILE_L)
    cv.tx(vx + vw / 2, y + 26, "v0.32.0", 10, SUB_L, anchor="mm")
    # 오른쪽 버튼들
    rx = x + w - 12
    for lab in ["x", "-"]:
        rx -= 34
        if lab == "x":
            cv.xmark(rx + 17, y + 26, 10, SUB_L, 1.4)
        else:
            cv.ln([(rx + 12, y + 26), (rx + 22, y + 26)], SUB_L, 1.4)
    rx -= 34
    cv.ic("settings", rx + 17, y + 26, 16, (70, 74, 86))
    acct = st.get("account")
    if acct:
        aw = 34 + cv.tw(acct, 12) + 12
        rx -= aw + 6
        cv.el(rx + 18, y + 26, 13.5, fill=ACC)
        cv.tx(rx + 18, y + 26, acct[0].upper(), 12, (255, 255, 255), bold=True, anchor="mm")
        cv.tx(rx + 38, y + 26, acct, 12, INK, anchor="lm")
    else:
        lw = cv.tw(t["login"], 13) + 26
        rx -= lw + 8
        hot = st.get("login_hot", 0)
        cv.rr(rx, y + 12, lw, 30, 8, fill=lerpc((255, 255, 255), (232, 235, 255), hot),
              outline=lerpc(LINE_L, ACC, hot))
        cv.tx(rx + lw / 2, y + 27, t["login"], 13, INK, anchor="mm")
    ow = cv.tw(t["overlay"], 13) + 26
    rx -= ow + 8
    cv.rr(rx, y + 12, ow, 30, 8, fill=(255, 255, 255), outline=LINE_L)
    cv.tx(rx + ow / 2, y + 27, t["overlay"], 13, INK, anchor="mm")
    pw = cv.tw(t["phone_link"], 13) + 42
    rx -= pw + 8
    cv.rr(rx, y + 12, pw, 30, 8, fill=(255, 255, 255), outline=LINE_L)
    cv.el(rx + 17, y + 27, 4, fill=GREEN if st.get("pad_on", True) else SUB_L)
    cv.tx(rx + 28, y + 27, t["phone_link"], 13, INK, anchor="lm")
    # 왼쪽: 프리셋
    by = y + 53
    cv.rect(x + 1, by, 186, h - 54 - 8, (255, 255, 255))
    cv.rect(x + 187, by, 1, h - 54 - 8, LINE_L)
    cv.tx(x + 18, by + 22, t["preset"], 14, INK, bold=True, anchor="lm")
    cv.rr(x + 150, by + 10, 26, 24, 7, fill=(255, 255, 255), outline=LINE_L)
    cv.tx(x + 163, by + 22, "+", 15, INK, bold=True, anchor="mm")
    for i, pn in enumerate(t["presets"]):
        iy = by + 48 + i * 40
        if i == 0:
            cv.rr(x + 12, iy, 164, 36, 9, fill=ACC)
        cv.tx(x + 24, iy + 18, pn, 13.5, (255, 255, 255) if i == 0 else INK, bold=i == 0, anchor="lm")
    # 오른쪽: 버튼 추가
    lx = x + w - 262
    cv.rect(lx, by, 1, h - 54 - 8, LINE_L)
    cv.rect(lx + 1, by, 260, h - 54 - 9, (255, 255, 255))
    cv.tx(lx + 16, by + 24, t["add_buttons"], 14, INK, bold=True, anchor="lm")
    gw = cv.tw(t["gallery"], 11.5) + 18
    cv.rr(lx + 216 - gw, by + 12, gw, 24, 7, fill=(255, 255, 255), outline=LINE_L)
    cv.tx(lx + 216 - gw / 2, by + 24, t["gallery"], 11.5, INK, anchor="mm")
    cv.xmark(lx + 236, by + 24, 9, SUB_L, 1.4)
    cv.tx(lx + 16, by + 46, t["lib_hint"], 11, SUB_L)
    cv.rr(lx + 12, by + 68, 236, 34, 8, fill=(255, 255, 255), outline=LINE_L)
    sx = t["lib_search"]
    while cv.tw(sx, 11.5) > 210:
        sx = sx[:-2]
    cv.tx(lx + 24, by + 85, sx if sx == t["lib_search"] else sx + "…", 11.5, SUB_L, anchor="lm")
    for i, (k, ic_) in enumerate([("b_copy", "copy"), ("b_paste", "paste"), ("b_shot", "camera"),
                                  ("b_calc", "calculator"), ("b_memo", "note"), ("b_down", "download"),
                                  ("b_play", "play")]):
        iy = by + 116 + i * 46
        if iy + 40 > y + h - 60:
            break
        cv.rr(lx + 12, iy, 236, 40, 9, fill=TILE_L)
        cv.ic(ic_, lx + 34, iy + 20, 17, (60, 64, 76))
        cv.tx(lx + 54, iy + 20, T[L][k], 12.5, INK, bold=True, anchor="lm")
    cv.rr(lx + 12, y + h - 56, 236, 36, 8, fill=(255, 255, 255), outline=LINE_L)
    cv.tx(lx + 130, y + h - 38, t["blank_btn"], 12.5, INK, bold=True, anchor="mm")
    # 가운데: 덱
    cx0 = x + 188 + 24
    n = st.get("count", 11)
    cv.tx(cx0, by + 34, t["presets"][0], 21, INK, bold=True, anchor="ls")
    cv.tx(cx0 + cv.tw(t["presets"][0], 21, True) + 12, by + 32, t["count"].format(n, 20), 13, SUB_L, bold=True,
          anchor="ls")
    gx, gy = cx0 - 4, by + 54
    sz, gap = 96, 12
    cols = 4
    clip_y = y + h - 12
    tiles = st.get("tiles", 11)
    pop = st.get("pop", 1.0)
    press = st.get("press", {})
    for slot in range(20):
        r, c = divmod(slot, cols)
        tx_, ty_ = gx + c * (sz + gap), gy + r * (sz + gap)
        if ty_ + sz > clip_y:
            break
        if slot < tiles:
            k, ic_, kind = DECK[slot]
            if slot == 11 and pop < 1:
                a = eout(pop)
                sc = 0.6 + 0.4 * a
                tmp = Cv(sz, sz, cv.s, BG_L, L)
                hd_tile(tmp, 0, 0, sz, k, ic_, kind, L)
                im = tmp.im.resize((max(1, int(tmp.im.width * sc)), max(1, int(tmp.im.height * sc))), Image.LANCZOS)
                im = im.convert("RGBA")
                im.putalpha(int(255 * a))
                cv.im.paste(im, (cv.R(tx_ + sz * (1 - sc) / 2), cv.R(ty_ + sz * (1 - sc) / 2)), im)
            else:
                hd_tile(cv, tx_, ty_, sz, k, ic_, kind, L, press=press.get(slot, 0.0))
        else:
            hot = st.get("hot_slot") == slot
            cv.rr(tx_, ty_, sz, sz, 15, outline=ACC if hot else (205, 209, 218), width=1.6,
                  fill=(232, 235, 255) if hot else None)
            cv.tx(tx_ + sz / 2, ty_ + sz / 2, "+", 22, ACC if hot else (195, 199, 210), anchor="mm")


def edit_dialog(cv, L, st):
    k = st.get("dlg", 0)
    if k <= 0:
        return
    t = T[L]
    a = ease(k)
    cv.rect(HW["x"], HW["y"], HW["w"], HW["h"], (17, 19, 24, int(70 * a)))
    w, h = 640, 470
    x = HW["x"] + (HW["w"] - w) / 2
    y = HW["y"] + 70 + (1 - a) * 16
    shadow(cv, x, y, w, h, 14, a=0.22 * a, blur=24, dy=10)
    cv.rr(x, y, w, h, 14, fill=rgba((255, 255, 255), a), outline=rgba(LINE_L, a))
    # 왼쪽 미리보기
    cv.rr(x + 1, y + 1, 210, h - 2, 13, fill=rgba(BG_L, a))
    cv.rect(x + 150, y + 1, 61, h - 2, rgba(BG_L, a))
    cv.rect(x + 211, y + 1, 1, h - 2, rgba(LINE_L, a))
    cv.tx(x + 24, y + 26, t["edit_title"], 12, rgba(SUB_L, a), bold=True)
    name = st.get("name", "")
    if a > 0.99:
        prev = Cv(150, 150, cv.s, BG_L, L)
        bg, icol, tcol = ACC, (255, 255, 255), (255, 255, 255)
        prev.rr(0, 0, 150, 150, 22, fill=bg)
        prev.ic("ph-truck-bold", 75, 58 if name else 75, 50, icol)
        if name:
            prev.tx(75, 100, name, 15, tcol, bold=True, anchor="ma")
        cv.paste(prev.im, x + 30, y + 70)
    else:
        cv.rr(x + 30, y + 70, 150, 150, 22, fill=rgba(ACC, a))
    pv = t["edit_preview"]
    for i, s_ in enumerate(wrap(pv, cv.f(11), 160 * cv.s, L)[:2]):
        cv.tx(x + 105, y + 236 + i * 16, s_, 11, rgba(SUB_L, a), anchor="ma")
    # 오른쪽: 탭
    rx = x + 236
    tabs = [t["tab_action"], t["tab_look"], t["tab_gesture"]]
    tx_ = rx
    for i, tb in enumerate(tabs):
        tw_ = cv.tw(tb, 13, i == 0)
        cv.tx(tx_, y + 30, tb, 13, rgba(INK if i == 0 else SUB_L, a), bold=i == 0)
        if i == 0:
            cv.rr(tx_, y + 52, tw_, 3, 1.5, fill=rgba(ACC, a))
        tx_ += tw_ + 22
    cv.rect(rx, y + 55, w - 260, 1, rgba(LINE_L, a))
    fw = w - 236 - 24
    # 이름
    cv.tx(rx, y + 74, t["name"], 12, rgba(SUB_L, a), bold=True)
    foc = st.get("focus")
    cv.rr(rx, y + 94, fw, 38, 8, fill=rgba((255, 255, 255), a), outline=rgba(ACC if foc == "name" else LINE_L, a),
          width=1.6 if foc == "name" else 1)
    cv.tx(rx + 12, y + 113, name, 14, rgba(INK, a), anchor="lm")
    if foc == "name" and a > 0.9:
        cv.rect(rx + 13 + cv.tw(name, 14), y + 103, 1.5, 20, INK)
    # 동작
    cv.tx(rx, y + 146, t["when"], 12, rgba(SUB_L, a), bold=True)
    cv.rr(rx, y + 166, fw, 38, 8, fill=rgba((255, 255, 255), a), outline=rgba(ACC if foc == "combo" else LINE_L, a),
          width=1.6 if foc == "combo" else 1)
    ty = st.get("typ", t["type_text"])
    cv.tx(rx + 12, y + 185, ty, 14, rgba(INK, a), anchor="lm")
    cv.caret_down(rx + fw - 18, y + 185, 10, rgba(SUB_L, a))
    # 입력될 텍스트
    cv.tx(rx, y + 220, t["text_to_type"], 12, rgba(SUB_L, a), bold=True)
    cv.rr(rx, y + 240, fw, 96, 8, fill=rgba((255, 255, 255), a), outline=rgba(ACC if foc == "text" else LINE_L, a),
          width=1.6 if foc == "text" else 1)
    body = st.get("body", "")
    lines = wrap(body, cv.f(13.5), (fw - 26) * cv.s, L) if body else []
    for i, s_ in enumerate(lines[:4]):
        cv.tx(rx + 12, y + 252 + i * 20, s_, 13.5, rgba(INK, a))
    if foc == "text" and a > 0.9:
        last = lines[-1] if lines else ""
        cv.rect(rx + 13 + cv.tw(last, 13.5), y + 251 + max(0, len(lines) - 1) * 20, 1.5, 19, INK)
    # 체크
    cv.rr(rx, y + 350, 18, 18, 4, fill=rgba(ACC, a))
    cv.ln([(rx + 4.5, y + 359), (rx + 8, y + 363), (rx + 14, y + 355)], (255, 255, 255, int(255 * a)), 2)
    cv.tx(rx + 28, y + 359, t["enter_after"], 12.5, rgba(INK, a), anchor="lm")
    # 아래 버튼
    cv.rect(x + 212, y + h - 72, w - 213, 1, rgba(LINE_L, a))
    cv.tx(rx, y + h - 36, t["save_hint"], 11, rgba(SUB_L, a), anchor="lm")
    hot = st.get("save_hot", 0)
    sw_ = 112
    cv.rr(x + w - 24 - sw_, y + h - 57, sw_, 42, 9, fill=rgba(lerpc(ACC, (61, 71, 232), hot), a))
    cv.tx(x + w - 24 - sw_ / 2, y + h - 36, t["save"], 14, (255, 255, 255, int(255 * a)), bold=True, anchor="mm")
    cww = cv.tw(t["cancel"], 13) + 30
    cv.rr(x + w - 24 - sw_ - 10 - cww, y + h - 57, cww, 42, 9, fill=rgba((255, 255, 255), a), outline=rgba(LINE_L, a))
    cv.tx(x + w - 24 - sw_ - 10 - cww / 2, y + h - 36, t["cancel"], 13, rgba(INK, a), anchor="mm")
    # 드롭다운 목록
    dd = st.get("drop", 0)
    if dd > 0:
        opts = [t["type_text"], "…"]
        items = [T[L]["type_text"]]
        lab = {"ko": ["텍스트 자동 입력", "프로그램 실행", "웹사이트 열기", "단축키 보내기", "파일/폴더 열기"],
               "en": ["Type text", "Launch app", "Open website", "Send shortcut", "Open file/folder"],
               "ja": ["テキスト自動入力", "アプリを起動", "Webサイトを開く", "ショートカット送信", "ファイル/フォルダーを開く"]}[L]
        del opts, items
        b = ease(dd)
        cv.rr(rx, y + 206, fw, 34 * len(lab) + 8, 8, fill=(255, 255, 255, int(255 * b)), outline=rgba(LINE_L, b))
        for i, s_ in enumerate(lab):
            if i == st.get("drop_sel", -1):
                cv.rr(rx + 4, y + 210 + i * 34, fw - 8, 32, 6, fill=(232, 235, 255, int(255 * b)))
            cv.tx(rx + 14, y + 226 + i * 34, s_, 13.5, rgba(INK, b), anchor="lm")


def pc_screen(L, draw_fn, s=2):
    cv = Cv(PCW, PCH, s, (230, 234, 242), L)
    wallpaper(cv)
    draw_fn(cv)
    return cv.im


# ───────────────────────── 폰 패드 (논리 390×844) ─────────────────────────
PHW, PHH = 390, 844


def status_bar(cv, net="wifi"):
    cv.tx(26, 24, "14:32", 14, P_FG, bold=True, anchor="lm")
    x = PHW - 24
    # 배터리
    cv.rr(x - 24, 17, 22, 12, 3, outline=P_FG, width=1.2)
    cv.rr(x - 22, 19, 16, 8, 1.5, fill=P_FG)
    cv.rr(x - 1.5, 21, 2, 4, 1, fill=P_FG)
    x -= 32
    if net == "lte":
        cv.tx(x, 24, "LTE", 11.5, P_FG, bold=True, anchor="rm")
        x -= cv.tw("LTE", 11.5, True) + 6
    else:
        cv.ic("ph-wifi-high-bold", x - 8, 24, 16, P_FG)
        x -= 22
    for i in range(4):
        hh = 4 + i * 2.6
        cv.rr(x - 18 + i * 4.6, 30 - hh, 3.2, hh, 1, fill=P_FG)


def pad_screen(L, st, s=2):
    t = T[L]
    cv = Cv(PHW, PHH, s, P_BG, L)
    status_bar(cv, st.get("net", "wifi"))
    # .top
    y0 = 44
    lg = logo("white", cv.R(24))
    cv.paste(lg, 14, y0)
    dx = 14 + lg.width / cv.s + 8
    cv.el(dx + 4, y0 + 12, 4, fill=GREEN if st.get("on", True) else RED)
    # 오른쪽 버튼: PC 조작, 메뉴
    for i, kind in enumerate(["rc", "menu"]):
        bx = PHW - 14 - 36 - (1 - i) * 44
        cv.rr(bx, y0 - 6, 36, 36, 11, fill=P_TILE, outline=P_BD)
        if kind == "rc":
            cv.rr(bx + 12, y0 + 1, 12, 20, 6, outline=P_SUB, width=1.6)
            cv.ln([(bx + 18, y0 + 5), (bx + 18, y0 + 10)], P_SUB, 1.6)
        else:
            for j in range(3):
                cv.el(bx + 18, y0 + 5 + j * 6.5, 1.7, fill=P_SUB)
    # 탭
    ty = y0 + 44
    tx_ = 6
    for i, tb in enumerate(t["pad_tabs"]):
        w_ = cv.tw(tb, 14, i == 0) + 18
        cv.tx(tx_ + 9, ty + 21, tb, 14, P_FG if i == 0 else P_SUB, bold=i == 0, anchor="lm")
        if i == 0:
            cv.rr(tx_ + 9, ty + 39, w_ - 18, 3, 1.5, fill=ACC)
        tx_ += w_ + 6
    cv.rect(0, ty + 42, PHW, 1, P_BD)
    # 격자 (크게 보기: 3칸)
    cols = 3
    gx0, gy0 = 14, ty + 42 + 4 + 12
    gap_c, gap_r = 10, 11
    tw_ = (PHW - 28 - gap_c * (cols - 1)) / cols
    tiles = st.get("tiles", 12)
    pop = st.get("pop", 1.0)
    press = st.get("press", {})
    for i in range(tiles):
        r, c = divmod(i, cols)
        x = gx0 + c * (tw_ + gap_c)
        y = gy0 + r * (tw_ + gap_r)
        k, ic_, kind = DECK[i]
        if i == 11 and pop < 1:
            if pop <= 0:
                continue
            a = eout(pop)
            sc = 0.6 + 0.4 * a
            tmp = Cv(tw_, tw_, cv.s, P_BG, L)
            hd_tile(tmp, 0, 0, tw_, k, ic_, kind, L, dark=True, fs=1.15)
            im = tmp.im.resize((max(1, int(tmp.im.width * sc)), max(1, int(tmp.im.height * sc))), Image.LANCZOS)
            im = im.convert("RGBA")
            im.putalpha(int(255 * a))
            cv.im.paste(im, (cv.R(x + tw_ * (1 - sc) / 2), cv.R(y + tw_ * (1 - sc) / 2)), im)
        else:
            hd_tile(cv, x, y, tw_, k, ic_, kind, L, dark=True, press=press.get(i, 0.0), fs=1.15)
    # 누른 자리 물결
    for i, k in press.items():
        if 0 < k <= 1 and st.get("ripple", True):
            r, c = divmod(i, cols)
            cx = gx0 + c * (tw_ + gap_c) + tw_ / 2
            cy = gy0 + r * (tw_ + gap_r) + tw_ / 2
    rp = st.get("tap")
    if rp:
        i, k = rp
        if 0 < k < 1:
            r, c = divmod(i, cols)
            cx = gx0 + c * (tw_ + gap_c) + tw_ / 2
            cy = gy0 + r * (tw_ + gap_r) + tw_ / 2
            rad = 18 + 40 * eout(k)
            cv.el(cx, cy, rad, fill=(255, 255, 255, int(70 * (1 - k))))
            cv.el(cx, cy, 20, fill=(255, 255, 255, int(110 * (1 - seg(k, 0.4, 1)))))
    toast = st.get("toast")
    if toast:
        txt, k = toast
        a = clamp(min(seg(k, 0, 0.15), 1 - seg(k, 0.8, 1)))
        if a > 0:
            w_ = cv.tw(txt, 13) + 36
            cv.rr(PHW / 2 - w_ / 2, PHH - 70, w_, 38, 19, fill=rgba(ACC, a))
            cv.tx(PHW / 2, PHH - 51, txt, 13, (255, 255, 255, int(255 * a)), anchor="mm")
    return cv.im


def tile_center(i, cols=3):
    ty = 44 + 44
    gx0, gy0 = 14, ty + 42 + 4 + 12
    tw_ = (PHW - 28 - 10 * (cols - 1)) / cols
    r, c = divmod(i, cols)
    return gx0 + c * (tw_ + 10) + tw_ / 2, gy0 + r * (tw_ + 11) + tw_ / 2


def remote_screen(L, st, pc_img, s=2):
    """폰 원격 조작 화면 (.rc) — PC 화면 탭"""
    t = T[L]
    cv = Cv(PHW, PHH, s, P_BG, L)
    status_bar(cv, st.get("net", "lte"))
    y = 44
    # 탭 묶음
    sw = PHW - 20 - 40
    cv.rr(10, y, sw, 36, 12, fill=P_BG, outline=None)
    cv.rr(10, y, sw, 36, 12, fill=(24, 27, 33))
    segw = (sw - 6) / 3
    for i, lab in enumerate(t["rc_seg"]):
        bx = 13 + i * segw
        if i == 2:
            cv.rr(bx, y + 3, segw, 30, 9, fill=ACC)
        cv.tx(bx + segw / 2, y + 18, lab, 12 if L != "ja" else 10.5, (255, 255, 255) if i == 2 else P_SUB, bold=True,
              anchor="mm")
    cv.rr(PHW - 10 - 34, y + 1, 34, 34, 10, fill=P_TILE, outline=P_BD)
    cv.xmark(PHW - 27, y + 18, 11, P_FG, 1.8)
    # PC 화면
    sy = y + 44
    scw = PHW - 20
    sch = scw * PCH / PCW
    cv.rr(10, sy, scw, sch, 14, fill=(0, 0, 0))
    mini = pc_img.resize((cv.R(scw - 4), cv.R(sch - 4)), Image.LANCZOS)
    m = Image.new("L", mini.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, mini.width - 1, mini.height - 1], radius=cv.R(12), fill=255)
    cv.im.paste(mini, (cv.R(12), cv.R(sy + 2)), m)
    cur = st.get("cur")
    if cur:
        cx, cy = cur
        cv.cursor(12 + cx / PCW * (scw - 4), sy + 2 + cy / PCH * (sch - 4), k=0.9)
    # 손잡이
    gy = sy + sch + 6
    cv.rr(10, gy + 2, 34, 20, 10, fill=P_TILE, outline=P_BD)
    cv.ln([(27, gy + 6), (27, gy + 18)], P_SUB, 1.6)
    cv.rect(52, gy + 12, PHW - 62, 1, P_BD)
    # 단축 키
    ky = gy + 30
    kx = 10
    for kk in t["rc_keys"]:
        w_ = cv.tw(kk, 12, True) + 22
        if kx + w_ > PHW - 10:
            break
        hot = st.get("key_hot") == kk
        cv.rr(kx, ky, w_, 30, 9, fill=ACC if hot else P_TILE, outline=P_BD)
        cv.tx(kx + w_ / 2, ky + 15, kk, 12, P_FG, bold=True, anchor="mm")
        kx += w_ + 6
    # 트랙패드
    py = ky + 38
    ph = PHH - py - 14 - 44 - 8
    cv.rr(10, py, PHW - 20, ph, 20, fill=P_TILE, outline=P_BD)
    hint = wrap(t["rc_hint"], cv.f(12), (PHW - 90) * cv.s, L)
    for i, s_ in enumerate(hint[:3]):
        cv.tx(24, py + ph / 2 - (len(hint[:3]) - 1) * 9 + i * 18, s_, 12, P_SUB, anchor="lm")
    # 스크롤 손잡이
    jx = PHW - 10 - 7 - 28
    cv.rr(jx, py + ph * 0.12, 28, ph * 0.76, 9, fill=P_TILE, outline=P_BD, width=2)
    cv.rr(jx + 3, py + ph / 2 - 17, 22, 34, 4, outline=P_FG, width=3)
    # 손가락
    fin = st.get("finger")
    if fin:
        fx, fy, fa = fin
        if fa > 0:
            cv.el(10 + fx * (PHW - 60), py + fy * ph, 26, fill=(255, 255, 255, int(55 * fa)))
            cv.el(10 + fx * (PHW - 60), py + fy * ph, 14, fill=(255, 255, 255, int(120 * fa)))
    # 아래 버튼
    by = PHH - 14 - 44
    bw = (PHW - 20 - 8 * 3) / 3.55
    labs = t["rc_btns"]
    xx = 10
    for i, lab in enumerate(labs + ["kb"]):
        w_ = bw * (0.55 if lab == "kb" else 1)
        hot = st.get("btn_hot") == i
        cv.rr(xx, by, w_, 44, 14, fill=ACC if hot else P_TILE, outline=P_BD)
        if lab == "kb":
            cv.ic("keyboard", xx + w_ / 2, by + 22, 20, P_FG)
        else:
            cv.tx(xx + w_ / 2, by + 22, lab, 13, P_FG, bold=True, anchor="mm")
        xx += w_ + 8
    return cv.im


def login_sheet(L, k, s=2):
    """폰: 패드 앱 로그인 화면 (카카오·구글·Microsoft)"""
    t = T[L]
    cv = Cv(PHW, PHH, s, P_BG, L)
    status_bar(cv)
    lg = logo("white", cv.R(30))
    cv.paste(lg, PHW / 2 - lg.width / cv.s / 2, 200)
    cols = [((254, 229, 0), (25, 25, 25)), ((255, 255, 255), (31, 31, 31)), ((47, 47, 47), (255, 255, 255))]
    for i, p in enumerate(t["providers"]):
        y = 330 + i * 62
        hot = k is not None and i == 1 and k > 0
        bg, fg = cols[i]
        cv.rr(36, y, PHW - 72, 50, 14, fill=bg, outline=ACC if hot else None, width=2.5)
        cv.tx(PHW / 2, y + 25, p, 15, fg, bold=True, anchor="mm")
    return cv.im


# ───────────────────────── 무대 (배경·기기 틀·자막) ─────────────────────────
LAY = {
    "h": dict(W=1920, H=1080, cap=dict(x=100, y=70, align="l", size=62, sub=32, maxw=1180),
              modes={"both": dict(mon=(96, 282, 1104, 690), ph=(1400, 92, 400, 866)),
                     "phone": dict(mon=(96, 392, 832, 520), ph=(1260, 92, 400, 866))}),
    "v": dict(W=1080, H=1920, cap=dict(x=540, y=160, align="c", size=70, sub=36, maxw=980),
              modes={"both": dict(mon=(50, 450, 980, 612), ph=(330, 1132, 420, 909)),
                     "phone": dict(mon=(300, 450, 480, 300), ph=(309, 885, 462, 1000))}),
}


@lru_cache(maxsize=4)
def background(lay):
    L_ = LAY[lay]
    W, H = L_["W"], L_["H"]
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerpc((246, 247, 250), (236, 239, 245), y / H))
    glow = Image.new("L", (W // 4, H // 4), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W // 4 * 0.55, -H // 4 * 0.2, W // 4 * 1.2, H // 4 * 0.5], fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(40)).resize((W, H), Image.BILINEAR)
    tint = Image.new("RGB", (W, H), (226, 230, 255))
    im = Image.composite(tint, im, glow)
    return im


def rmode(lay, mk):
    """mk: {'both':w, 'phone':w} 섞기 → mon/ph 사각형"""
    modes = LAY[lay]["modes"]
    out = {}
    for key in ("mon", "ph"):
        acc = [0, 0, 0, 0]
        tot = sum(mk.values())
        for m, w in mk.items():
            for i in range(4):
                acc[i] += modes[m][key][i] * w / tot
        out[key] = tuple(acc)
    return out


def soft_shadow(img, box, r, a=0.16, blur=30, dy=14):
    x, y, w, h = box
    pad = blur * 2
    sm = Image.new("L", (int(w + pad * 2) // 4 + 1, int(h + pad * 2) // 4 + 1), 0)
    ImageDraw.Draw(sm).rounded_rectangle([pad / 4, pad / 4, (pad + w) / 4, (pad + h) / 4], radius=r / 4,
                                         fill=int(255 * a))
    sm = sm.filter(ImageFilter.GaussianBlur(blur / 8)).resize((int(w + pad * 2), int(h + pad * 2)), Image.BILINEAR)
    blk = Image.new("RGB", sm.size, (20, 24, 48))
    img.paste(blk, (int(x - pad), int(y - pad + dy)), sm)


def mask_rr(w, h, r, ss=3):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=64)
def mask_cached(w, h, r):
    return mask_rr(w, h, r)


def put_rr(img, src, x, y, r, alpha=1.0):
    m = mask_cached(src.width, src.height, int(r))
    if alpha < 1:
        m = m.point(lambda v: int(v * alpha))
    img.paste(src, (int(round(x)), int(round(y))), m)


def draw_monitor(img, rect, screen_im, alpha=1.0, label=None, L="ko", dim=0.0):
    x, y, w, h = rect
    bz = max(10, w * 0.014)
    ox, oy, ow, oh = x - bz, y - bz, w + bz * 2, h + bz * 2
    d = ImageDraw.Draw(img, "RGBA")
    # 받침
    nx = x + w / 2
    base_y = oy + oh
    sh = max(26, h * 0.06)
    d.polygon([(nx - w * 0.045, base_y), (nx + w * 0.045, base_y), (nx + w * 0.06, base_y + sh),
               (nx - w * 0.06, base_y + sh)], fill=(196, 201, 211, int(255 * alpha)))
    d.rounded_rectangle([nx - w * 0.17, base_y + sh - 2, nx + w * 0.17, base_y + sh + max(8, h * 0.016)],
                        radius=6, fill=(210, 214, 223, int(255 * alpha)))
    soft_shadow(img, (ox, oy, ow, oh), 20, a=0.18 * alpha)
    frame = Image.new("RGB", (int(ow), int(oh)), (21, 23, 28))
    put_rr(img, frame, ox, oy, max(12, bz * 1.3), alpha)
    scr = screen_im.resize((int(w), int(h)), Image.LANCZOS)
    if dim > 0:
        scr = Image.blend(scr, Image.new("RGB", scr.size, (236, 239, 245)), dim)
    put_rr(img, scr, x, y, 4, alpha)
    if label:
        f = font(L, True, max(18, w * 0.022))
        tw_ = f.getlength(label)
        bx, by = x + w / 2 - tw_ / 2 - 18, oy - f.size - 34
        d.rounded_rectangle([bx, by, bx + tw_ + 36, by + f.size + 20], radius=(f.size + 20) / 2,
                            fill=(255, 255, 255, int(255 * alpha)), outline=(214, 218, 226, int(255 * alpha)))
        d.text((x + w / 2, by + (f.size + 20) / 2), label, font=f, fill=rgba(INK, alpha), anchor="mm")


def draw_phone(img, rect, screen_im, alpha=1.0, label=None, L="ko", slide=0.0):
    x, y, w, h = rect
    bz = max(9, w * 0.035)
    ox, oy, ow, oh = x - bz, y - bz, w + bz * 2, h + bz * 2
    soft_shadow(img, (ox, oy, ow, oh), 50, a=0.22 * alpha, blur=34, dy=18)
    body = Image.new("RGB", (int(ow), int(oh)), (12, 13, 17))
    put_rr(img, body, ox, oy, w * 0.13, alpha)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([ox + 1, oy + 1, ox + ow - 2, oy + oh - 2], radius=w * 0.13, outline=(60, 64, 76, int(160 * alpha)),
                        width=2)
    scr = screen_im.resize((int(w), int(h)), Image.LANCZOS)
    put_rr(img, scr, x, y, w * 0.1, alpha)
    # 카메라 구멍
    d.ellipse([x + w / 2 - 6, y + 10, x + w / 2 + 6, y + 22], fill=(8, 8, 10, int(255 * alpha)))
    if label:
        f = font(L, True, max(18, w * 0.05))
        tw_ = f.getlength(label)
        bx, by = x + w / 2 - tw_ / 2 - 18, oy - f.size - 34
        d.rounded_rectangle([bx, by, bx + tw_ + 36, by + f.size + 20], radius=(f.size + 20) / 2,
                            fill=(255, 255, 255, int(255 * alpha)), outline=(214, 218, 226, int(255 * alpha)))
        d.text((x + w / 2, by + (f.size + 20) / 2), label, font=f, fill=rgba(INK, alpha), anchor="mm")


def caption(img, lay, L, lines, sub=None, chip=None, alpha=1.0, size=None, y=None, sub_color=None, dy=0.0):
    """자막: lines = [[(글, 0=검정|1=강조), ...], ...]"""
    if alpha <= 0:
        return
    c = LAY[lay]["cap"]
    W = LAY[lay]["W"]
    px = size or c["size"]
    d = ImageDraw.Draw(img, "RGBA")
    f = font(L, True, px)
    # 너무 길면 줄이기
    while True:
        widest = max(sum(f.getlength(s) for s, _ in ln) for ln in lines)
        if widest <= c["maxw"] or px < 30:
            break
        px -= 2
        f = font(L, True, px)
    yy = (y if y is not None else c["y"]) + dy
    for ln in lines:
        tw_ = sum(f.getlength(s) for s, _ in ln)
        x = c["x"] if c["align"] == "l" else c["x"] - tw_ / 2
        for s, col in ln:
            d.text((x, yy), s, font=f, fill=rgba(ACC if col else INK, alpha))
            x += f.getlength(s)
        yy += px * 1.24
    if sub or chip:
        fs = font(L, False, c["sub"])
        fb = font(L, True, c["sub"] * 0.82)
        yy += c["sub"] * 0.35
        parts = []
        cw_ = 0
        if chip:
            cw_ = fb.getlength(chip) + c["sub"] * 0.9
            parts.append(cw_ + 12)
        stw = fs.getlength(sub) if sub else 0
        tot = (cw_ + 12 if chip else 0) + stw
        x = c["x"] if c["align"] == "l" else c["x"] - tot / 2
        if chip:
            h_ = c["sub"] * 1.25
            d.rounded_rectangle([x, yy - 2, x + cw_, yy - 2 + h_], radius=h_ / 2, fill=rgba(INK, alpha))
            d.text((x + cw_ / 2, yy - 2 + h_ / 2), chip, font=fb, fill=(255, 255, 255, int(255 * alpha)), anchor="mm")
            x += cw_ + 12
        if sub:
            d.text((x, yy + c["sub"] * 0.6 - 2), sub, font=fs, fill=rgba(sub_color or SUB_L, alpha), anchor="lm")
        _ = W


def pill(img, cx, cy, text, L, px=24, fill=ACC, fg=(255, 255, 255), alpha=1.0, outline=None, icon_name=None,
         right=None):
    if alpha <= 0:
        return
    d = ImageDraw.Draw(img, "RGBA")
    f = font(L, True, px)
    tw_ = f.getlength(text)
    iw = px * 1.2 if icon_name else 0
    w, h = tw_ + px * 1.6 + iw, px * 2.0
    if right is not None:
        cx = right - w / 2
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h / 2, fill=rgba(fill, alpha),
                        outline=rgba(outline, alpha) if outline else None, width=2 if outline else 0)
    if icon_name:
        ic_ = icon(icon_name, int(px * 1.05), tuple(fg))
        ic_ = ic_.copy()
        ic_.putalpha(ic_.getchannel("A").point(lambda v: int(v * alpha)))
        img.paste(ic_, (int(cx - w / 2 + px * 0.8), int(cy - ic_.height / 2)), ic_)
    d.text((cx + iw / 2, cy), text, font=f, fill=rgba(fg, alpha), anchor="mm")


def fine(img, lay, L, alpha=1.0):
    W, H = LAY[lay]["W"], LAY[lay]["H"]
    f = font(L, False, 18 if lay == "h" else 20)
    d = ImageDraw.Draw(img, "RGBA")
    if lay == "h":
        d.text((W - 40, H - 26), T[L]["fine"], font=f, fill=(130, 136, 150, int(255 * alpha)), anchor="rs")
    else:
        d.text((W / 2, 52), T[L]["fine"], font=f, fill=(130, 136, 150, int(255 * alpha)), anchor="ms")


def link_line(img, p1, p2, k, label=None, L="ko", px=22, broken=False, alpha=1.0):
    """두 기기를 잇는 점선 (k: 0→1 그려지는 정도)"""
    if k <= 0 or alpha <= 0:
        return
    d = ImageDraw.Draw(img, "RGBA")
    (x1, y1), (x2, y2) = p1, p2
    L_ = math.hypot(x2 - x1, y2 - y1)
    n = int(L_ / 18)
    col = (170, 175, 188) if broken else ACC
    for i in range(n):
        a0, a1 = i / n, (i + 0.55) / n
        if a0 > k:
            break
        a1 = min(a1, k)
        d.line([(lerp(x1, x2, a0), lerp(y1, y2, a0)), (lerp(x1, x2, a1), lerp(y1, y2, a1))],
               fill=rgba(col, alpha), width=5)
    for (px_, py_) in (p1,) + ((p2,) if k >= 1 else ()):
        d.ellipse([px_ - 9, py_ - 9, px_ + 9, py_ + 9], fill=rgba(col, alpha))
    if label and k >= 0.6:
        a = seg(k, 0.6, 1) * alpha
        pill(img, (x1 + x2) / 2, (y1 + y2) / 2, label, L, px=px, alpha=a,
             fill=(255, 255, 255) if broken else ACC, fg=(120, 126, 140) if broken else (255, 255, 255),
             outline=(214, 218, 226) if broken else None)


def end_card(img, lay, L, k, show_plans=False):
    """끝 화면: 로고 + 무료로 시작 + 주소"""
    W, H = LAY[lay]["W"], LAY[lay]["H"]
    a = ease(k)
    if a <= 0:
        return img
    base = background(lay).copy()
    d = ImageDraw.Draw(base, "RGBA")
    lh = 150 if lay == "h" else 132
    lg = logo("light", lh)
    cy = H * (0.40 if lay == "h" else 0.40)
    base.paste(lg, (int(W / 2 - lg.width / 2), int(cy - lh - 30 + (1 - eout(k)) * 20)), lg)
    t = T[L]
    px = 44 if lay == "h" else 50
    f = font(L, True, px)
    tw_ = f.getlength(t["start_free"])
    bw, bh = tw_ + px * 2.4, px * 2.1
    by = cy + 40
    d.rounded_rectangle([W / 2 - bw / 2, by, W / 2 + bw / 2, by + bh], radius=bh / 2, fill=ACC)
    d.text((W / 2, by + bh / 2), t["start_free"], font=f, fill=(255, 255, 255), anchor="mm")
    fu = font("en", True, 40 if lay == "h" else 46)
    d.text((W / 2, by + bh + 70), URL, font=fu, fill=INK, anchor="mm")
    fw = font(L, False, 26 if lay == "h" else 30)
    d.text((W / 2, by + bh + 128), t["win"], font=fw, fill=SUB_L, anchor="mm")
    if show_plans:
        fp = font("ja" if L == "en" else L, False, 24 if lay == "h" else 26)  # Pretendard에 ₩ 글자가 없음
        txt = t["plans"]
        if fp.getlength(txt) > W - 120:
            parts = txt.split(" · ")
            d.text((W / 2, by + bh + 182), parts[0], font=fp, fill=SUB_L, anchor="mm")
            d.text((W / 2, by + bh + 222), " · ".join(parts[1:]), font=fp, fill=SUB_L, anchor="mm")
        else:
            d.text((W / 2, by + bh + 182), txt, font=fp, fill=SUB_L, anchor="mm")
    return Image.blend(img, base, a)


# ───────────────────────── 장면 ─────────────────────────
SHIP = 11  # 새로 만드는 '배송 안내' 버튼 자리


def type_k(text, k, lang):
    n = int(round(len(text) * clamp(k)))
    return text[:n]


def press_curve(t, t0, dur=0.32):
    """누름 정도: 빨리 눌렀다가 돌아옴"""
    k = seg(t, t0, t0 + dur)
    if k <= 0 or k >= 1:
        return 0.0
    return math.sin(k * math.pi)


def stage_both(img, lay, L, pc_im, ph_im, mk=None, mon_label=None, ph_label=None, mon_dim=0.0):
    r = rmode(lay, mk or {"both": 1})
    draw_monitor(img, r["mon"], pc_im, label=mon_label, L=L, dim=mon_dim)
    draw_phone(img, r["ph"], ph_im, label=ph_label, L=L)
    return r


def phone_point(r, lx, ly):
    x, y, w, h = r["ph"]
    return x + lx / PHW * w, y + ly / PHH * h


def mon_point(r, lx, ly):
    x, y, w, h = r["mon"]
    return x + lx / PCW * w, y + ly / PCH * h


# ── 장면 1: PC에서 버튼 만들기 (6.5초) ──
def sc_make(img, lay, L, t, cap=True):
    tt = T[L]
    name = tt["b_ship"]
    body = tt["reply"]
    # 시간표
    cur0 = (900, 640)
    slot_xy = (HW["x"] + 188 + 24 - 4 + 3 * 108 + 48, HW["y"] + 53 + 54 + 2 * 108 + 48)
    save_xy = (HW["x"] + (HW["w"] - 640) / 2 + 640 - 24 - 56, HW["y"] + 70 + 470 - 36)
    combo_xy = (HW["x"] + (HW["w"] - 640) / 2 + 236 + 160, HW["y"] + 70 + 185)
    opt_xy = (combo_xy[0] - 80, HW["y"] + 70 + 226)
    if t < 0.7:
        k = ease(seg(t, 0.05, 0.6))
        cur = (lerp(cur0[0], slot_xy[0], k), lerp(cur0[1], slot_xy[1], k))
    elif t < 1.9:
        cur = slot_xy
    elif t < 2.25:
        k = ease(seg(t, 1.9, 2.2))
        cur = (lerp(slot_xy[0], combo_xy[0], k), lerp(slot_xy[1], combo_xy[1], k))
    elif t < 2.75:
        k = ease(seg(t, 2.35, 2.6))
        cur = (lerp(combo_xy[0], opt_xy[0], k), lerp(combo_xy[1], opt_xy[1], k))
    elif t < 4.3:
        cur = opt_xy
    else:
        k = ease(seg(t, 4.3, 4.65))
        cur = (lerp(opt_xy[0], save_xy[0], k), lerp(opt_xy[1], save_xy[1], k))
    st = dict(count=11, tiles=11, hot_slot=SHIP if 0.45 < t < 0.95 else None)
    dlg = seg(t, 0.75, 1.0) * (1 - seg(t, 4.85, 5.1))
    st.update(dlg=dlg, name=type_k(name, seg(t, 1.05, 1.75), L), focus="name" if t < 2.2 else "combo" if t < 2.8 else "text",
              body=type_k(body, seg(t, 2.85, 4.25), L), drop=seg(t, 2.25, 2.4) * (1 - seg(t, 2.7, 2.8)),
              drop_sel=0 if t > 2.55 else -1, save_hot=seg(t, 4.7, 4.8) * (1 - seg(t, 4.9, 5.0)))
    if t >= 5.0:
        st.update(count=12, tiles=12, pop=seg(t, 5.0, 5.35))
    if t < 2.65 and st["drop"] <= 0 and t > 2.2:
        st["typ"] = tt["type_text"]

    def drawpc(cv):
        hitdeck_window(cv, L, st)
        edit_dialog(cv, L, st)
        taskbar(cv, L, active="hitdeck")
        cv.cursor(cur[0], cur[1], k=1.3)

    pc_im = pc_screen(L, drawpc)
    ph_im = pad_screen(L, dict(tiles=12 if t >= 5.05 else 11, pop=seg(t, 5.05, 5.4)))
    r = stage_both(img, lay, L, pc_im, ph_im)
    if cap:
        caption(img, lay, L, tt["u1_t"], sub=tt["u1_s"], alpha=1)
    # 폰 쪽 안내
    ca = seg(t, 5.2, 5.5)
    if ca > 0:
        cx, cy = phone_point(r, *tile_center(SHIP))
        pill(img, r["ph"][0] + r["ph"][2] / 2, r["ph"][1] + r["ph"][3] * (0.87 if lay == "h" else 0.8),
             tt["u1_chip"], L, px=21 if lay == "h" else 24, alpha=ca, fill=ACC)
        _ = (cx, cy)


# ── 장면 2: 폰 버튼 한 번으로 (텍스트·단축키·프로그램) ──
def sc_use(img, lay, L, t, cap=True, parts=("text", "shot", "calc"), title=None, sub=None):
    tt = T[L]
    times = {}
    tcur = 0.6
    for p in parts:
        times[p] = tcur
        tcur += {"text": 2.5, "shot": 1.9, "calc": 2.0, "date": 2.2, "text2": 2.0}[p]
    press = {}
    tap = None
    st_pc = dict(msgs=[("c", tt["q1"], 1)], typed="", caret=True)
    labels = []
    shot_k = 0
    calc_k = 0
    sheet = None
    for p, t0 in times.items():
        idx = {"text": IDX["b_ship"], "text2": IDX["b_ship"], "shot": IDX["b_shot"], "calc": IDX["b_calc"],
               "date": IDX["b_date"]}[p]
        pr = press_curve(t, t0)
        if pr > 0:
            press[idx] = pr
        if t0 <= t < t0 + 0.6:
            tap = (idx, seg(t, t0, t0 + 0.6))
        if p in ("text",):
            k = seg(t, t0 + 0.15, t0 + 0.75)
            if t >= t0 + 0.15:
                if k < 1:
                    st_pc["typed"] = type_k(tt["reply"], k, L)
                else:
                    st_pc["msgs"] = [("c", tt["q1"], 1), ("a", tt["reply"], seg(t, t0 + 0.8, t0 + 1.1)),
                                     ("c", tt["q2"], seg(t, t0 + 1.5, t0 + 1.8))]
            if t >= t0:
                labels.append((tt["u2_a"], seg(t, t0, t0 + 0.25) * (1 - seg(t, t0 + 2.3, t0 + 2.6))))
        if p == "text2" and t >= t0:
            k = seg(t, t0 + 0.15, t0 + 0.6)
            if k < 1:
                st_pc["msgs"] = [("c", tt["q1"], 1), ("a", tt["reply"], 1), ("c", tt["q2"], 1)]
                st_pc["typed"] = type_k(tt["reply"], k, L)
            else:
                st_pc["typed"] = ""
                st_pc["msgs"] = [("c", tt["q1"], 1), ("a", tt["reply"], 1), ("c", tt["q2"], 1),
                                 ("a", tt["reply"], seg(t, t0 + 0.65, t0 + 0.95))]
        if p == "shot" and t >= t0:
            shot_k = seg(t, t0 + 0.12, t0 + 0.4) * (1 - seg(t, t0 + 1.7, t0 + 2.0))
            labels.append((tt["u2_b"], seg(t, t0, t0 + 0.25) * (1 - seg(t, t0 + 1.7, t0 + 2.0))))
        if p == "calc" and t >= t0:
            calc_k = seg(t, t0 + 0.15, t0 + 0.5)
            labels.append((tt["u2_c"], seg(t, t0, t0 + 0.25) * (1 - seg(t, t0 + 1.9, t0 + 2.2))))
        if p == "date" and t >= t0:
            sheet = dict(sel=(2, 0), date3=type_k(tt["today"], seg(t, t0 + 0.15, t0 + 0.55), L))
            labels.append((T[L]["b_date"], seg(t, t0, t0 + 0.25)))
    if "date" in times and t < times["date"] and "order" not in times:
        pass
    if "date" in times and t >= times["date"] - 0.5:
        sheet = sheet or dict(sel=(2, 0))
        sheet_a = seg(t, times["date"] - 0.5, times["date"] - 0.2)
    else:
        sheet_a = 0
    if not st_pc["typed"]:
        st_pc["caret"] = (int(t * 2) % 2 == 0)

    def drawpc(cv):
        chat_window(cv, L, st_pc)
        if sheet_a > 0:
            sheet_window(cv, L, sheet, x=330, y=70, alpha=sheet_a)
        calc_window(cv, L, calc_k)
        taskbar(cv, L, active="hitdeck")
        snip_overlay(cv, L, shot_k)

    pc_im = pc_screen(L, drawpc)
    ph_im = pad_screen(L, dict(tiles=12, press=press, tap=tap))
    r = stage_both(img, lay, L, pc_im, ph_im)
    if cap:
        caption(img, lay, L, title or tt["u2_t"], sub=sub, alpha=1)
    # 지금 한 일 이름표 (PC 화면 위)
    for lab, a in labels:
        if a > 0:
            mx, my, mw, mh = r["mon"]
            pill(img, 0, my + (40 if lay == "h" else 38), lab, L, px=24 if lay == "h" else 24, right=mx + mw - 22,
                 fill=INK, alpha=a)


# ── 장면 3: 밖에서 폰으로 PC 화면 보고 조작 ──
def sc_remote(img, lay, L, t, cap=True, title=None, sub=None, chip=True, dur=5.5):
    tt = T[L]
    # 커서 경로 (PC 좌표) / 손가락 (트랙패드 비율)
    p0, p1, p2 = (900, 600), (520, 255), (440, 220)
    if t < 1.2:
        k = ease(seg(t, 0.3, 1.2))
        cur = (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k))
        fin = (lerp(0.75, 0.35, k), lerp(0.7, 0.35, k), seg(t, 0.2, 0.35))
    elif t < 2.6:
        k = ease(seg(t, 1.25, 1.9))
        cur = (lerp(p1[0], p2[0], k), lerp(p1[1], p2[1], k))
        fin = (lerp(0.35, 0.28, k), lerp(0.35, 0.30, k), 1 - seg(t, 2.3, 2.5))
    else:
        cur = p2
        fin = (0.28, 0.3, 0)
    sel = (2, 0) if t > 2.0 else None
    date3 = type_k(tt["today"], seg(t, 2.9, 3.6), L) if t > 2.9 else None
    key_hot = tt["rc_keys"][2] if 3.7 < t < 4.0 else None
    if t > 4.0:
        sel = (3, 0)
    st = dict(sel=sel, date3=date3)

    def drawpc(cv):
        sheet_window(cv, L, st, x=230, y=60, w=760, h=520)
        taskbar(cv, L)
        cv.cursor(cur[0], cur[1], k=1.3)

    pc_im = pc_screen(L, drawpc)
    tap_click = 1.95 < t < 2.15
    ph_im = remote_screen(L, dict(net="lte", cur=cur, finger=fin, key_hot=key_hot,
                                  btn_hot=0 if tap_click else None), pc_im)
    mk = {"both": 1 - ease(seg(t, 0, 0.5)) if t < 0.5 else 0.0001, "phone": ease(seg(t, 0, 0.5)) + 0.0001}
    r = stage_both(img, lay, L, pc_im, ph_im, mk=mk, mon_label=tt["office_pc"] if lay == "h" else None,
                   ph_label=tt["lte"] if lay == "h" else None)
    mx, my, mw, mh = r["mon"]
    px_, py_, pw_, ph_ = r["ph"]
    if lay == "h":
        p1_, p2_ = (mx + mw + 40, my + mh / 2), (px_ - 34, my + mh / 2)
    else:
        p1_, p2_ = (mx + mw / 2, my + mh + 70), (px_ + pw_ / 2, py_ - 40)
    link_line(img, p1_, p2_, seg(t, 0.4, 1.0), label=tt["via_net"] if lay == "h" else None, L=L, px=20)
    if cap:
        caption(img, lay, L, title or tt["u3_t"], sub=sub if sub is not None else tt["u3_s"],
                chip=tt["pro"] if chip else None)


# ── 장면 4: 같은 계정 → 자동 연결, 1PC = 1폰 ──
def device_card(img, cx, cy, w, h, kind, label, L, acct_k, state, alpha=1.0, login_hot=0.0):
    if alpha <= 0:
        return
    d = ImageDraw.Draw(img, "RGBA")
    x, y = cx - w / 2, cy - h / 2
    soft_shadow(img, (x, y, w, h), 26, a=0.12 * alpha, blur=26, dy=10)
    d.rounded_rectangle([x, y, x + w, y + h], radius=26, fill=(255, 255, 255, int(255 * alpha)),
                        outline=(222, 225, 232, int(255 * alpha)), width=2)
    isz = int(h * 0.30)
    ic_ = icon({"pc": "ph-desktop-bold", "laptop": "laptop", "phone": "ph-device-mobile-bold"}[kind], isz, INK).copy()
    ic_.putalpha(ic_.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(ic_, (int(cx - isz / 2), int(y + h * 0.12)), ic_)
    f = font(L, True, h * 0.085)
    d.text((cx, y + h * 0.52), label, font=f, fill=rgba(INK, alpha), anchor="mm")
    # 계정 줄
    ay = y + h * 0.70
    t = T[L]
    if acct_k <= 0:
        fl = font(L, True, h * 0.07)
        lw = fl.getlength(t["login"]) + h * 0.16
        d.rounded_rectangle([cx - lw / 2, ay - h * 0.06, cx + lw / 2, ay + h * 0.06], radius=h * 0.06,
                            fill=rgba(lerpc((255, 255, 255), (232, 235, 255), login_hot), alpha),
                            outline=rgba(lerpc(LINE_L, ACC, login_hot), alpha), width=2)
        d.text((cx, ay), t["login"], font=fl, fill=rgba(INK, alpha), anchor="mm")
    else:
        a = alpha * ease(acct_k)
        fa = font("en", False, h * 0.058)
        tw_ = fa.getlength(t["account"])
        r_ = h * 0.045
        tot = r_ * 2 + 10 + tw_
        sx = cx - tot / 2
        d.ellipse([sx, ay - r_, sx + 2 * r_, ay + r_], fill=rgba(ACC, a))
        d.text((sx + r_, ay), "H", font=font("en", True, r_ * 1.1), fill=(255, 255, 255, int(255 * a)), anchor="mm")
        d.text((sx + 2 * r_ + 10, ay), t["account"], font=fa, fill=rgba(SUB_L, a), anchor="lm")
    # 상태
    if state:
        on = state == "on"
        fs = font(L, True, h * 0.062)
        txt = t["connected"] if on else t["disconnected"]
        sw = fs.getlength(txt) + h * 0.16
        sy = y + h * 0.87
        d.rounded_rectangle([cx - sw / 2, sy - h * 0.05, cx + sw / 2, sy + h * 0.05], radius=h * 0.05,
                            fill=rgba((230, 245, 236) if on else (240, 241, 244), alpha))
        d.ellipse([cx - sw / 2 + h * 0.04, sy - 5, cx - sw / 2 + h * 0.04 + 10, sy + 5],
                  fill=rgba(GREEN if on else (160, 165, 178), alpha))
        d.text((cx + h * 0.025, sy), txt, font=fs, fill=rgba((30, 110, 70) if on else (110, 116, 130), alpha),
               anchor="mm")


def sc_account(img, lay, L, t, cap=True, title=None, sub=None, with_switch=True):
    tt = T[L]
    W, H = LAY[lay]["W"], LAY[lay]["H"]
    if lay == "h":
        cw, ch = 380, 420
        pc_c, ph_c, np_c = (560, 640), (1360, 640), (960, 640)
    else:
        cw, ch = 400, 440
        pc_c, ph_c, np_c = (290, 760), (540, 1460), (790, 760)
    # 시간표: 0.3 PC 로그인, 0.9 폰 로그인, 1.4 선 연결, 3.0 새 PC 등장(뒤), 3.4 새 PC 로그인, 3.8 선 옮김
    pc_acct = seg(t, 0.45, 0.7)
    ph_acct = seg(t, 0.95, 1.2)
    link_k = seg(t, 1.3, 1.9)
    sw_on = with_switch
    np_a = seg(t, 2.7, 3.0) if sw_on else 0
    np_acct = seg(t, 3.2, 3.45) if sw_on else 0
    moved = seg(t, 3.6, 4.1) if sw_on else 0
    if lay == "v" and not sw_on:
        pc_c, ph_c = (540, 720), (540, 1400)
    if lay == "h" and sw_on:
        # 새 PC 자리: 가운데 위쪽 → 카드 3장이 겹치지 않게 배치 이동
        k = ease(seg(t, 2.5, 3.0))
        pc_c = (lerp(560, 330, k), 640)
        ph_c = (lerp(1360, 1590, k), 640)
        np_c = (960, 640)
    st_pc = None
    if link_k >= 1:
        st_pc = "on"
    if moved > 0.5:
        st_pc = "off"
    st_ph = "on" if link_k >= 1 else None
    device_card(img, pc_c[0], pc_c[1], cw, ch, "pc", tt["dev_pc"], L, pc_acct, st_pc,
                login_hot=seg(t, 0.2, 0.4))
    device_card(img, ph_c[0], ph_c[1], cw * (0.8 if lay == "h" else 0.85), ch, "phone", tt["dev_phone"], L, ph_acct,
                st_ph, login_hot=seg(t, 0.7, 0.9))
    if np_a > 0:
        device_card(img, np_c[0], np_c[1] + (1 - eout(np_a)) * 30, cw, ch, "laptop", tt["dev_newpc"], L, np_acct,
                    "on" if moved >= 1 else None, alpha=np_a, login_hot=seg(t, 3.0, 3.15))
    # 선
    if lay == "h":
        a_pc = (pc_c[0] + cw / 2 + 14, pc_c[1])
        a_ph = (ph_c[0] - cw * 0.4 - 14, ph_c[1])
        a_np = (np_c[0] + cw / 2 + 14, np_c[1])
        if sw_on and t >= 2.5:
            # 옛 선: PC → 폰 (새 PC 카드 아래로 돌아가지 않게 위로 휘지 않고 끊김 표시만)
            pass
    else:
        a_pc = (pc_c[0], pc_c[1] + ch / 2 + 14)
        a_ph = (ph_c[0], ph_c[1] - ch / 2 - 14)
        a_np = (np_c[0], np_c[1] + ch / 2 + 14)
    if moved < 1:
        if lay == "h" and sw_on and t >= 2.5:
            # 카드가 움직이는 동안 선은 PC 아래쪽으로 돌아서 폰까지
            y_ = pc_c[1] + ch / 2 + 40
            p1_ = (pc_c[0], pc_c[1] + ch / 2 + 14)
            p2_ = (ph_c[0], ph_c[1] + ch / 2 + 14)
            fade = 1 - seg(t, 3.6, 4.0)
            d = ImageDraw.Draw(img, "RGBA")
            col = rgba(ACC, fade)
            for seg_ in [(p1_, (p1_[0], y_)), ((p1_[0], y_), (p2_[0], y_)), ((p2_[0], y_), p2_)]:
                (x1, y1), (x2, y2) = seg_
                n = max(1, int(math.hypot(x2 - x1, y2 - y1) / 18))
                for i in range(n):
                    d.line([(lerp(x1, x2, i / n), lerp(y1, y2, i / n)),
                            (lerp(x1, x2, (i + .55) / n), lerp(y1, y2, (i + .55) / n))], fill=col, width=5)
        else:
            link_line(img, a_pc, a_ph, link_k, L=L, alpha=1 - seg(t, 3.6, 4.0))
    if moved > 0:
        link_line(img, a_np, a_ph if lay == "h" else (ph_c[0] + 60, ph_c[1] - ch / 2 - 14), moved, L=L)
    if cap:
        caption(img, lay, L, title or tt["u4_t"], sub=sub if sub is not None else (tt["u4_s"] if t > 2.5 or not sw_on else None))
    _ = (W, H, a_np)


# ── 광고 훅 ──
def sc_hook_a(img, lay, L, t):
    """같은 답장을 손으로 계속 치는 모습"""
    tt = T[L]
    msgs = [("c", tt["q1"], 1)]
    typed = ""
    # 0.2~1.3 손으로 치기 → 보냄 → 새 질문 → 다시 치기
    k1 = seg(t, 0.15, 1.25)
    if k1 < 1:
        typed = type_k(tt["reply"], k1, L)
    else:
        msgs = [("c", tt["q1"], 1), ("a", tt["reply"], seg(t, 1.25, 1.45)), ("c", tt["q3"], seg(t, 1.5, 1.7))]
        k2 = seg(t, 1.75, 2.9)
        typed = type_k(tt["reply"], k2, L)
    st = dict(msgs=msgs, typed=typed)

    def drawpc(cv):
        chat_window(cv, L, st)
        taskbar(cv, L)

    pc_im = pc_screen(L, drawpc)
    ph_im = pad_screen(L, dict(tiles=12))
    stage_both(img, lay, L, pc_im, ph_im)


def sc_hook_b(img, lay, L, t):
    """꺼진 폰 → 켜지며 버튼패드"""
    tt = T[L]
    on = ease(seg(t, 1.2, 1.8))
    pad = pad_screen(L, dict(tiles=12))
    black = Image.new("RGB", pad.size, (5, 5, 7))
    ph_im = Image.blend(black, pad, on)
    r = rmode(lay, {"phone": 1})
    # 폰을 가운데 크게
    if lay == "h":
        rect = (1360, 100 + (1 - eout(seg(t, 0, 0.6))) * 80, 400, 866)
    else:
        rect = (270, 640 + (1 - eout(seg(t, 0, 0.6))) * 80, 540, 1169)
    draw_phone(img, rect, ph_im)
    _ = (r, tt)


def sc_hook_c(img, lay, L, t):
    sc_remote(img, lay, L, 0.6 + t * 0.9, cap=False)


# ───────────────────────── 영상 구성 ─────────────────────────
def V_use(lay, L):
    tt = T[L]
    return [
        (6.2, lambda im, t: sc_make(im, lay, L, t)),
        (7.0, lambda im, t: sc_use(im, lay, L, t, parts=("text", "shot", "calc"))),
        (5.2, lambda im, t: sc_remote(im, lay, L, t)),
        (4.4, lambda im, t: sc_account(im, lay, L, t)),
        (1.6, lambda im, t: end_card(im, lay, L, 1.0, show_plans=True)),
    ], tt


def V_adA(lay, L):
    tt = T[L]
    return [
        (3.0, lambda im, t: (sc_hook_a(im, lay, L, t), caption_big(im, lay, L, tt["a_hook"], t))),
        (4.4, lambda im, t: sc_use(im, lay, L, t, parts=("text", "text2"), title=tt["a_1"])),
        (4.6, lambda im, t: sc_use_date(im, lay, L, t, title=tt["a_2"], sub=tt["a_2s"])),
        (3.0, lambda im, t: end_card(im, lay, L, 1.0)),
    ], tt


def V_adB(lay, L):
    tt = T[L]
    return [
        (3.0, lambda im, t: (sc_hook_b(im, lay, L, t), caption_big(im, lay, L, tt["b_hook"], t,
                                                                    y=380 if lay == "h" else None))),
        (4.2, lambda im, t: sc_make_short(im, lay, L, t, title=tt["b_1"])),
        (4.8, lambda im, t: sc_use(im, lay, L, t, parts=("shot", "calc"), title=tt["b_2"])),
        (3.0, lambda im, t: end_card(im, lay, L, 1.0)),
    ], tt


def V_adC(lay, L):
    tt = T[L]
    return [
        (3.0, lambda im, t: (sc_hook_c(im, lay, L, t), caption_big(im, lay, L, tt["c_hook"], t, chip=tt["pro"]))),
        (4.6, lambda im, t: sc_remote(im, lay, L, t, title=tt["c_1"], sub="", chip=True)),
        (4.4, lambda im, t: sc_account(im, lay, L, t, title=tt["c_2"], sub=tt["c_2s"], with_switch=False)),
        (3.0, lambda im, t: end_card(im, lay, L, 1.0)),
    ], tt


def caption_big(img, lay, L, lines, t, chip=None, y=None):
    c = LAY[lay]["cap"]
    a = ease(seg(t, 0.0, 0.25))
    caption(img, lay, L, lines, chip=chip, alpha=a, size=c["size"] * 1.12, dy=(1 - eout(seg(t, 0, 0.4))) * 16, y=y)


def sc_make_short(img, lay, L, t, title):
    """광고 B: 이미 연 편집 창에서 저장 → PC와 폰에 동시에 생김 (짧게)"""
    sc_make(img, lay, L, 0.6 + t * (5.9 / 4.2) * 0.98 if t < 3.6 else 5.6 + (t - 3.6), cap=False)
    caption(img, lay, L, title)


def sc_use_date(img, lay, L, t, title, sub):
    """광고 A: 발주서에 날짜 넣기 → 계산기 열기"""
    tt = T[L]
    t0 = 0.7
    press = {}
    pr = press_curve(t, t0)
    if pr > 0:
        press[IDX["b_date"]] = pr
    tap = (IDX["b_date"], seg(t, t0, t0 + 0.6)) if t0 <= t < t0 + 0.6 else None
    t1 = 2.4
    pr = press_curve(t, t1)
    if pr > 0:
        press[IDX["b_order"]] = pr
    if t1 <= t < t1 + 0.6:
        tap = (IDX["b_order"], seg(t, t1, t1 + 0.6))
    st = dict(sel=(2, 0), date3=type_k(tt["today"], seg(t, t0 + 0.15, t0 + 0.5), L) if t > t0 else None)
    order_k = seg(t, t1 + 0.15, t1 + 0.5)

    def drawpc(cv):
        sheet_window(cv, L, st, x=150, y=60, w=760, h=500)
        if order_k > 0:
            a = eout(order_k)
            sheet_window(cv, L, dict(), x=330 + (1 - a) * 20, y=110 + (1 - a) * 20, w=760, h=500, alpha=a)
        taskbar(cv, L)

    pc_im = pc_screen(L, drawpc)
    ph_im = pad_screen(L, dict(tiles=12, press=press, tap=tap))
    r = stage_both(img, lay, L, pc_im, ph_im)
    caption(img, lay, L, title, sub=sub)
    mx, my, mw, mh = r["mon"]
    labs = [(tt["b_date"], seg(t, t0, t0 + 0.25) * (1 - seg(t, t1 - 0.3, t1))),
            (tt["b_order"], seg(t, t1, t1 + 0.25))]
    for lab, a in labs:
        if a > 0:
            pill(img, 0, my + (40 if lay == "h" else 38), lab, L, px=24 if lay == "h" else 24, right=mx + mw - 22,
                 fill=INK, alpha=a)


VIDEOS = {"use": V_use, "adA": V_adA, "adB": V_adB, "adC": V_adC}
XF = 0.3  # 장면 사이 겹침(초)


def make_frame(name, lay, L, tsec):
    segs, _ = VIDEOS[name](lay, L)
    W, H = LAY[lay]["W"], LAY[lay]["H"]
    starts = []
    acc = 0
    for dur, _fn in segs:
        starts.append(acc)
        acc += dur
    total = acc
    tsec = min(tsec, total - 1e-6)
    i = max(j for j, s in enumerate(starts) if s <= tsec)

    def render(j, lt):
        im = background(lay).copy()
        out = segs[j][1](im, lt)
        if isinstance(out, Image.Image):
            im = out
        if not (name != "use" and j == len(segs) - 1) and not (j == len(segs) - 1):
            fine(im, lay, L)
        elif name == "use" and j == len(segs) - 1:
            pass
        return im

    lt = tsec - starts[i]
    im = render(i, lt)
    if i > 0 and lt < XF:
        prev = render(i - 1, segs[i - 1][0] - 1e-3)
        im = Image.blend(prev, im, ease(lt / XF))
    return im


def total_len(name, lay="h", L="ko"):
    segs, _ = VIDEOS[name](lay, L)
    return sum(d for d, _ in segs)


def render_video(name, lay, L, out, crf=16, preset="medium", start=0, end=None, procs=1, proc_i=0):
    W, H = LAY[lay]["W"], LAY[lay]["H"]
    total = total_len(name, lay, L)
    n = int(round(total * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        im = make_frame(name, lay, L, f / FPS)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    return n


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "list":
        for k in VIDEOS:
            print(k, f"{total_len(k):.1f}s")
    elif a[0] == "frame":
        name, L, lay, tsec, out = a[1], a[2], a[3], float(a[4]), a[5]
        make_frame(name, lay, L, tsec).save(out)
    elif a[0] == "render":
        name, L, lay, out = a[1], a[2], a[3], a[4]
        print(render_video(name, lay, L, out), "frames")
