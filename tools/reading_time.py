#!/usr/bin/env python3
"""index.html 책 카드의 분량과 예상 독서 시간을 원고에서 다시 계산해 넣는다.

  python tools/reading_time.py

글은 한글 1분 500자(영어 1분 200단어), 본문의 수는 하나에 5초, 도해는 하나에 30초로 어림한다.
"""
import re, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def stat(book):
    cfg = tomllib.loads((book / "book.toml").read_text(encoding="utf-8"))
    outs, ko, en, boards, moves = cfg["output"], 0, 0, 0, 0
    for name in (c for o in outs for c in o["chapters"]):
        t = (book / "chapters" / name).read_text(encoding="utf-8").split("+++", 2)[2]
        boards += len(re.findall(r"^::: board", t, re.M))
        moves += len(re.findall(r"\]\(m:", t))
        t = re.sub(r"::: board.*?\n:::", "", t, flags=re.S)
        t = re.sub(r"\[[^\]]*\]\(m:[^)]*\)|\{[^}]*\}|<[^>]*>|\]\([^)]*\)", "", t)
        ko += len(re.findall("[가-힣]", t))
        en += len(re.findall("[A-Za-z]{2,}", t))
    minutes = ko / 500 + en / 200 + moves * 5 / 60 + boards / 2
    time = f"{round(minutes / 60)}시간" if minutes >= 90 else f"{max(1, round(minutes / 10)) * 10}분" if minutes < 55 else "1시간"
    pages = outs[-1]["last_page"] - outs[0]["first_page"] + 1
    return f"<span>{pages}쪽</span><span>체스판 {boards}개</span><span><b>약 {time}</b></span>"


index = ROOT / "index.html"
text = index.read_text(encoding="utf-8")
new = re.sub(r'(<p class="stat" data-book="([\w-]+)">).*?(</p>)', lambda m: m[1] + stat(ROOT / "books" / m[2]) + m[3], text)
index.write_text(new, encoding="utf-8")
for name, s in re.findall(r'<p class="stat" data-book="([\w-]+)">(.*?)</p>', new):
    print(name, re.sub("<[^>]+>", " ", s))
