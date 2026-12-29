#!/usr/bin/env python3
"""원문(books/책이름/original)과 번역 원고(chapters)가 어긋나지 않는지 본다.

  python tools/check_original.py

원문이 있는 책마다 장 파일, 도해(번호·국면), 원서 쪽 표시를 비교한다. 번역문의 뜻은 검사하지 않는다.
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []
for original in sorted((ROOT / "books").glob("*/original")):
    book, boards, pages = original.parent, 0, 0
    all_marks = ([], [])
    names = {p.name for p in original.glob("[0-9]*.md")}
    for name in sorted(names):
        translated = book / "chapters" / name
        if not translated.exists():
            errors.append(f"{book.name}/{name}: chapters 에 같은 이름의 장이 없습니다")
            continue
        a, b = (p.read_text(encoding="utf-8") for p in (original / name, translated))
        if "](m:" in a:
            errors.append(f"{book.name}/{name}: 원문에는 기보 링크를 넣지 않습니다")
        figures = [re.findall(r"^::: board #(\S+).*\nfen: (\S+)", t, re.M) for t in (a, b)]
        marks = [re.findall(r"\[\[p(?:age )?(\d+)\]\]", t) for t in (a, b)]
        boards += len(figures[0])
        for total, found in zip(all_marks, marks):
            total += found
        if figures[0] != figures[1]:
            errors.append(f"{book.name}/{name}: 도해가 원문과 다릅니다 {sorted(set(figures[0]) ^ set(figures[1]))[:5] or '(순서)'}")
    pages = len(all_marks[0])
    if all_marks[0] != all_marks[1]:  # 장 경계의 쪽 표시는 앞뒤 어느 장에 있어도 된다
        errors.append(f"{book.name}: 쪽 표시가 원문과 다릅니다 {sorted(set(all_marks[0]) ^ set(all_marks[1]), key=int)[:9] or '(순서)'}")
    print(f"{book.name}: 장 {len(names)}개, 도해 {boards}개, 쪽 표시 {pages}개 비교")
if errors:
    sys.exit("\n".join(errors))
